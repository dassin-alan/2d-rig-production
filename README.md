# 2D Rig Production

**[Iris, the night courier](examples/iris/index.html)** runs from disk. Choose one of eight clips, scrub a pose, show the joints or export the current frame as PNG. A two-link solver clamps each elbow and knee to 8–148 degrees and reconstructs the endpoint with forward kinematics. The overlay reports knee flexion, planted-foot drift between successive samples and vertical contact error in stage pixels. The walk advances one stride before resetting. The turn swaps foreground limbs in a stylized front view.

Run `node --test examples/iris/rig.test.cjs` for 241 samples per action plus an unreachable target. This checks segment lengths, flexion, reach and foot contact. It does not assess drawing quality or certify video export.

[Eight layers can still draw in the wrong order](docs/engineering.md) · [CI](https://github.com/dassin-alan/2d-rig-production/actions/workflows/ci.yml)

[Download the repository ZIP](https://github.com/dassin-alan/2d-rig-production/archive/refs/heads/main.zip), extract it and open [examples/robot/index.html](examples/robot/index.html). The robot runs from disk with its bundled layers.

![Three-layer robot running in Chromium](docs/robot.png)

Audit a layered PNG rig, preserve logical coordinates during upscaling, and verify a portable HTML player. The [agent skill](skills/2d-rig-production/SKILL.md) also works as a standalone Python toolkit. No character art, model weights or external runtime scripts are bundled.

**中文** · 逐层检查 PNG 透明度、关节树和遮挡顺序。用原创几何机器人试跑，在浏览器中检查暂停、恢复和本地文件回退。工具输出的截图仍需人工判断穿帮和接缝。

## Try the robot

From a fresh clone, use Python 3.10+ in a virtual environment. Choose a new demo directory. The example refuses to replace an existing one.

```sh
cd skills/2d-rig-production
python -m pip install "Pillow>=10"
python scripts/make_demo.py demo
python scripts/run_pipeline.py audit --project demo
python scripts/run_pipeline.py build --project demo
python -m unittest discover -s tests
```

Open `demo/index.html` directly. The example uses three full-canvas layers, a root and neck joint, and a procedural idle motion. The starter applies static offsets through the joint tree. Custom actions and production artwork belong in your own project.

## Verify playback

With Node.js 20+ and npm, install the optional test dependency from the skill directory. Run this only on a trusted, isolated project. The verifier starts a temporary HTTP server on loopback and loads the player again from disk.

```sh
npm install --no-save --package-lock=false playwright
npx playwright install chromium
python scripts/run_pipeline.py verify --project demo --strict
```

Look in `demo/reports` for the latest JSON and HTML summary, browser logs and screenshot sequences. A nonzero exit requires investigation. The demo has no weapon. The weapon test only applies to trident layers. See [acceptance criteria](skills/2d-rig-production/references/acceptance-criteria.md).

## Use with an agent

Copy the complete `skills/2d-rig-production` folder into your agent’s skills directory before generating examples, or ask `$skill-installer` to install that path from `dassin-alan/2d-rig-production`. Preserve any local version first. Try “Use `$2d-rig-production` to audit the layers of my copied rig and show any broken joint references.”

## Bring your own rig

Follow the [schema](skills/2d-rig-production/references/rig-schema.md). Use local PNG filenames under `assets/character/`. Rebuild the fallback after each config change. The optional upscale command requires a separately supplied Real-ESRGAN NCNN executable and compatible model. It writes `assets/character-hd/`. To use verified HD files with the starter, set `useHD` to `true` in the config and rebuild. Keep the original logical canvas. The example trident rules are specific to split front/back weapons.
