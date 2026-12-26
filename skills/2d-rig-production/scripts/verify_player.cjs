/* Live browser evidence collector for a layered 2D rig player. */
const fs = require('fs');
const path = require('path');
const net = require('net');
const { spawn } = require('child_process');
const { pathToFileURL } = require('url');

function value(flag, fallback = null) {
  const index = process.argv.indexOf(flag);
  return index >= 0 ? process.argv[index + 1] : fallback;
}

const project = path.resolve(value('--project', '.'));
const reportDir = path.resolve(value('--report-dir', path.join(project, 'reports')));
const browserName = value('--browser', 'chromium');
const python = process.env.PYTHON || 'python';

function loadPlaywright() {
  try { return require('playwright'); }
  catch (firstError) {
    if (process.env.PLAYWRIGHT_NODE_PATH) {
      try { return require(path.join(process.env.PLAYWRIGHT_NODE_PATH, 'playwright')); } catch (_) { /* fall through */ }
    }
    throw new Error(`BROWSER DEPENDENCY MISSING: ${firstError.message}`);
  }
}

function freePort() {
  return new Promise((resolve, reject) => {
    const server = net.createServer();
    server.once('error', reject);
    server.listen(0, '127.0.0.1', () => {
      const { port } = server.address();
      server.close(() => resolve(port));
    });
  });
}

function sleep(ms) { return new Promise(resolve => setTimeout(resolve, ms)); }

async function openWithRetry(page, url) {
  let lastError;
  for (let attempt = 0; attempt < 12; attempt += 1) {
    try { await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 5000 }); return; }
    catch (error) { lastError = error; await sleep(300); }
  }
  throw lastError;
}

async function sample(page) {
  return page.evaluate(() => {
    const assets = [...document.querySelectorAll('[data-layer] img')];
    const transforms = [...document.querySelectorAll('[data-layer]')].map(node => ({
      id: node.dataset.layer,
      transform: getComputedStyle(node).transform,
    }));
    return {
      rigStatus: document.querySelector('#rigStatus')?.textContent?.trim() || '',
      actionStatus: document.querySelector('#actionStatus')?.textContent?.trim() || '',
      assetCount: assets.length,
      assets: assets.map(image => ({
        name: image.alt, width: image.naturalWidth, height: image.naturalHeight,
        quality: image.dataset.quality || 'unknown', src: image.currentSrc || image.src,
      })),
      transforms,
      fileFallback: Boolean(window.__FILE_RIG_CONFIG__),
    };
  });
}

async function verifyUrl(browser, url, label, screenshots, consoleErrors) {
  const page = await browser.newPage({ viewport: { width: 1440, height: 960 } });
  page.on('console', message => { if (message.type() === 'error') consoleErrors.push(`[${label}] ${message.text()}`); });
  page.on('pageerror', error => consoleErrors.push(`[${label}] ${error.message}`));
  await openWithRetry(page, url);
  await sleep(1200);
  const start = await sample(page);
  await page.screenshot({ path: path.join(screenshots, `${label}-idle-start.png`), fullPage: true });
  await sleep(650);
  const breath = await sample(page);
  await page.screenshot({ path: path.join(screenshots, `${label}-idle-peak.png`), fullPage: true });
  const play = await page.$('#play');
  let pauseResumePassed = false;
  if (play) {
    await play.click();
    const pausedA = await sample(page);
    await sleep(350);
    const pausedB = await sample(page);
    await play.click();
    await sleep(350);
    const resumed = await sample(page);
    pauseResumePassed = JSON.stringify(pausedA.transforms) === JSON.stringify(pausedB.transforms)
      && JSON.stringify(pausedB.transforms) !== JSON.stringify(resumed.transforms);
  }
  const weaponButton = await page.$('#previewWeapon');
  let weaponActionPassed = false;
  if (weaponButton && await weaponButton.isVisible()) {
    if (play) await play.click();
    const before = await sample(page);
    if (play) await play.click();
    await weaponButton.click();
    await page.screenshot({ path: path.join(screenshots, `${label}-weapon-start.png`), fullPage: true });
    await sleep(550);
    const peak = await sample(page);
    await page.screenshot({ path: path.join(screenshots, `${label}-weapon-peak.png`), fullPage: true });
    await sleep(900);
    await page.screenshot({ path: path.join(screenshots, `${label}-weapon-recovery.png`), fullPage: true });
    weaponActionPassed = await page.evaluate(([before, peak]) => {
      const angles = state => state.transforms.filter(t => t.id.startsWith('trident'))
        .map(t => new DOMMatrix(t.transform).b);
      return angles(before).some((angle, i) => Math.abs(angle - angles(peak)[i]) > 0.001);
    }, [before, peak]);
  }
  await sleep(1600);
  await page.screenshot({ path: path.join(screenshots, `${label}-loop-end.png`), fullPage: true });
  await page.close();
  return {
    start, breath,
    animationAdvancing: JSON.stringify(start.transforms) !== JSON.stringify(breath.transforms),
    pauseResumePassed, weaponActionPassed,
  };
}

async function main() {
  fs.mkdirSync(reportDir, { recursive: true });
  const screenshots = path.join(reportDir, 'screenshots');
  fs.mkdirSync(screenshots, { recursive: true });
  const result = { status: 'pass', runtime: {}, animation: {}, screenshots: [], consoleErrors: [] };
  let browser;
  let server;
  try {
    const playwright = loadPlaywright();
    if (!playwright[browserName]) throw new Error(`BROWSER UNSUPPORTED: ${browserName}`);
    browser = await playwright[browserName].launch({ headless: true });
    const port = await freePort();
    server = spawn(python, ['-m', 'http.server', String(port), '--bind', '127.0.0.1'], { cwd: project, stdio: 'ignore' });
    const http = await verifyUrl(browser, `http://127.0.0.1:${port}/`, 'http', screenshots, result.consoleErrors);
    const file = await verifyUrl(browser, pathToFileURL(path.join(project, 'index.html')).href, 'file', screenshots, result.consoleErrors);
    const toleratedConsoleErrors = result.consoleErrors.filter(error =>
      file.start.fileFallback && error.startsWith('[file] Fetch API cannot load file:')
    );
    const unexpectedConsoleErrors = result.consoleErrors.filter(error => !toleratedConsoleErrors.includes(error));
    result.runtime = { http: true, file: true, fileFallback: file.start.fileFallback, toleratedConsoleErrors };
    result.animation = {
      playing: http.animationAdvancing && file.animationAdvancing,
      pauseResumePassed: http.pauseResumePassed && file.pauseResumePassed,
      weaponActionPassed: http.weaponActionPassed && file.weaponActionPassed,
      loopSeamEvidenceCaptured: true,
    };
    result.layerCount = http.start.assetCount;
    result.assets = http.start.assets;
    result.rigStatus = http.start.rigStatus;
    result.visualReviewRequired = http.start.rigStatus.includes('REWORK');
    result.unexpectedConsoleErrors = unexpectedConsoleErrors;
    const config = JSON.parse(fs.readFileSync(path.join(project, 'rig-config.json'), 'utf8'));
    const expected = Object.entries(config.layers).filter(([, layer]) =>
      layer.visible !== false && layer.available !== false && !layer.legacyDisabled).map(([name]) => name).sort();
    const weapon = expected.some(name => name.startsWith('trident'));
    result.animation.weaponRequired = weapon;
    const valid = state => state.assetCount > 0 && state.rigStatus.includes('READY') &&
      state.assets.every(a => a.width > 0 && a.height > 0) &&
      JSON.stringify(state.transforms.map(t => t.id).sort()) === JSON.stringify(expected);
    if (!weapon) result.animation.weaponActionPassed = null;
    if (!file.start.fileFallback || !valid(file.start) || !valid(http.start) ||
        unexpectedConsoleErrors.length || !result.animation.playing || !result.animation.pauseResumePassed ||
        (weapon && !result.animation.weaponActionPassed)) result.status = 'fail';
    result.screenshots = fs.readdirSync(screenshots).sort();
  } catch (error) {
    result.status = 'fail';
    result.error = error.message;
  } finally {
    if (server) server.kill();
    if (browser) await browser.close();
  }
  fs.mkdirSync(path.join(reportDir, 'logs'), { recursive: true });
  fs.writeFileSync(path.join(reportDir, 'logs', 'browser-console.log'), result.consoleErrors.join('\n'));
  fs.writeFileSync(path.join(reportDir, 'browser-result.json'), JSON.stringify(result, null, 2));
  console.log(`VERIFY_RESULT:${JSON.stringify(result)}`);
  process.exitCode = result.status === 'pass' ? 0 : 1;
}

main();
