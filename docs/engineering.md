# Eight layers can still draw in the wrong order

A front hand inside the middle group cannot cover a weapon in the front group, even if its local zIndex is larger. The validator checks each of the eight required parts against its global group before reporting FINAL_OCCLUSION. A wrong assignment yields INVALID_OCCLUSION and a named error. Zero-sized canvases, zero-sized layers and non-finite coordinates also fail validation.

The three-layer robot exercises playback without a weapon. Open the [example](../examples/robot/index.html) from a local checkout. Keep its configuration and assets together. From the repository root, run the same checks as CI with Python 3.12 and Node 24.

~~~sh
python -m pip install "Pillow>=10,<14"
python -m unittest discover -s skills/2d-rig-production/tests -v
npm ci --prefix checks/browser --ignore-scripts
node checks/browser/node_modules/playwright/cli.js install chromium
~~~

For the browser run in PowerShell, point the verifier to the isolated dependency installation.

~~~powershell
$env:PLAYWRIGHT_NODE_PATH = (Resolve-Path checks/browser/node_modules).Path
python skills/2d-rig-production/scripts/run_pipeline.py verify --project examples/robot --strict
~~~

The generated JavaScript uses LF line endings on every platform. The embedded configuration keeps its original bytes, including CRLF when present.

The browser run checks HTTP and file playback, natural image dimensions and pause/resume. The full occlusion case is a separate synthetic configuration test. It moves one layer at a time to the wrong group and checks all eight failures. Human visual review is still needed for overlapping artwork. This example uses no upscaler.

[Render groups](../skills/2d-rig-production/references/render-groups.md) · [Validation cases](../skills/2d-rig-production/tests/test_validate_rig.py)

[Baseline b5ccd8f](https://github.com/dassin-alan/2d-rig-production/tree/b5ccd8f5569a447127e5efcd1301b8bddd7a5ea0) · AI assistance was used for this change and its tests.
