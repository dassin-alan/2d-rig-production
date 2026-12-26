# Rig schema

`rig-config.json` contains `canvas`, `joints`, `layers`, and `renderGroups`.

- `canvas.width` and `canvas.height` are logical pixels, usually 512.
- Every joint has a unique `id` and either a valid parent id or `null`; parent cycles are invalid.
- Every layer has `asset`, `parent`, `renderGroup`, `width`, `height`, `originX`, and `originY`.
- Layer `width`/`height` remain logical canvas values even when `asset` points to a 2048px HD bitmap.
- Keep every source layer on the same untrimmed canvas. Do not crop transparent margins.
