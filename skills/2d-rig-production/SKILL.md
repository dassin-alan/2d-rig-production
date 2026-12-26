---
name: 2d-rig-production
description: Use when building, auditing, upscaling, packaging, or debugging a layered 2D character rig with transparent PNG assets, hierarchical joints, render groups, GSAP animation, or browser-based playback. Use it whenever a user mentions 2D character layers, sprite-to-rig migration, weapon or cloth occlusion, idle animation, character PNG super-resolution, or a rig/player that must work from file:// as well as HTTP.
---

# 2D Rig Production

Use this Skill for production-style 2D character rigs, not for cycling full-character frames. Keep mechanics deterministic and report art defects honestly.

## Setup

Use Python 3.10+ and Pillow. Only browser verification needs Node.js, Playwright and a matching browser. The optional upscale stage needs the Real-ESRGAN NCNN executable and compatible models. Do not download, install or run untrusted binaries. Test a fresh demo with `python scripts/make_demo.py ./demo`. The starter uses browser-native animation and no remote code.

Check the project is trusted before running its HTML or JavaScript. Work on a copy for build and upscale, which replace generated files. The verifier serves the project on loopback while testing. Keep secrets, symlinks to private locations and unrelated files outside the test project. Reports can contain local paths.

## Choose a mode

Run all commands from this Skill directory, replacing `<project>` with the character project root.

```powershell
python scripts/run_pipeline.py audit --project <project> --strict
python scripts/run_pipeline.py build --project <project> --strict
python scripts/run_pipeline.py upscale --project <project> --scale 4 --realesrgan-bin <realesrgan.exe>
python scripts/run_pipeline.py verify --project <project> --allow-fallback-assets
python scripts/run_pipeline.py all --project <project> --realesrgan-bin <realesrgan.exe> --allow-fallback-assets
```

- `audit`: inspect PNG mode, Alpha, canvas consistency, missing files, and reserved art layers. Does not edit assets.
- `build`: regenerate the exact `file://` config fallback. Do not overwrite a custom player/editor casually.
- `upscale`: produce same-name RGBA HD files in `assets/character-hd`. Real-ESRGAN is required; never silently use a lower-quality resize.
- `verify`: collect real browser evidence in both HTTP and file modes.
- `all`: run the four stages in order. `--dry-run` skips generated assets and browser execution, but still writes reports.

Use `--report-dir <path>` to place evidence elsewhere. `--strict` is required for formal output. `--allow-fallback-assets` is an explicit acknowledgement that the result is not final art.

## Non-negotiable production rules

1. Never make an idle animation by looping complete-character PNG frames or a Sprite Sheet.
2. Use independent transparent PNGs, a joint tree, physical transform origins, and parent-child inheritance.
3. Cross-joint occlusion comes only from `render-back`, `render-middle`, and `render-front`; local z-index alone is not proof.
4. Split an object that needs to exist both in front of and behind the character. Do not fake it with CSS ordering.
5. Static Alpha separation is not dynamic proof. Verify real browser playback at breath, weapon, and loop timestamps.
6. Upscale individual layers. Preserve the untrimmed canvas, alpha, filenames, and logical rig coordinates.
7. Emit `ASSET REWORK REQUIRED` for holes, ghosts, missing hand/cloth layers, or unfinished art. Do not hide these with filters.
8. Ensure `file://` can load an embedded current config fallback.

## Occlusion classification

For a rig without trident layers, expect `NOT_APPLICABLE`. In the trident example, only report `FINAL_OCCLUSION` when real `trident_back`, `trident_front`, `hand_front`, and required front/back cloth layers exist and live verification passes.

Otherwise report `SAFE_OCCLUSION_FALLBACK`: keep the weapon behind the body/cloth silhouette, restrict large weapon gestures, and state that visual review and art separation remain required. Never call a generated structural fallback final art.

## Completion evidence

Read `reports/report.json` and inspect the screenshots/logs before claiming completion. A pass requires the expected layers to load, animations to advance, pause/resume to work, browser console to be clean, file and HTTP modes to work, and the report to classify occlusion truthfully.

Read the relevant reference before changing a contract:

- `references/rig-schema.md` for config and coordinate rules.
- `references/render-groups.md` for occlusion order.
- `references/layer-naming.md` for asset names.
- `references/acceptance-criteria.md` for browser evidence.
