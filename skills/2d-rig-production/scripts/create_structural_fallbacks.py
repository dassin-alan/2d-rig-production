"""Mark generated structural layers as fallbacks; never present them as final art."""
from __future__ import annotations

import json
from pathlib import Path


def mark_generated_fallback(config_path: Path, layer_name: str, asset: str) -> None:
    config = json.loads(config_path.read_text(encoding="utf-8"))
    layer = config["layers"].setdefault(layer_name, {})
    layer["asset"] = asset
    layer["generatedFallback"] = True
    layer["occlusionPolicy"] = "behind-current-silhouette"
    config_path.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
