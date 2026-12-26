"""PNG and layer-contract audit for a 2D rig project."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from PIL import Image

from common import Result, active_layers, asset_root, load_config


def audit_project(project: Path) -> Result:
    config = load_config(project)
    result = Result(details={"assets": {}, "missing": [], "invalidAlpha": [], "sizeMismatch": []})
    root = asset_root(project)
    canvas = config.get("canvas", {})
    active = active_layers(config)
    for name, layer in active.items():
        filename = layer.get("asset", "")
        path = root / filename
        if not path.is_file():
            result.add("ASSET_FILE_MISSING", "error", f"Active layer {name} is missing {filename}.", filename)
            result.details["missing"].append(filename)
            continue
        try:
            with Image.open(path) as image:
                image.load()
                if image.format != "PNG":
                    result.add("FORMAT_INVALID", "error", f"{filename} must contain PNG data.", filename)
                if image.mode != "RGBA":
                    result.add("PNG_ALPHA_MISSING", "error", f"{filename} must be RGBA; got {image.mode}.", filename)
                    result.details["invalidAlpha"].append(filename)
                alpha_bbox = image.getchannel("A").getbbox() if "A" in image.getbands() else None
                if "A" in image.getbands() and alpha_bbox is None:
                    result.add("PNG_ALPHA_EMPTY", "error", f"{filename} has no visible pixels.", filename)
                    result.details["invalidAlpha"].append(filename)
                logical = [layer.get("width"), layer.get("height")]
                expected = [canvas.get("width"), canvas.get("height")]
                if logical != expected:
                    result.add("RIG_LOGICAL_SIZE_MISMATCH", "error", f"{name} uses logical {logical}; expected canvas {expected}. Do not scale rig coordinates for HD assets.", filename)
                    result.details["sizeMismatch"].append(filename)
                result.details["assets"][name] = {
                    "file": filename, "mode": image.mode, "size": list(image.size), "alphaBBox": list(alpha_bbox) if alpha_bbox else None,
                }
        except OSError as error:
            result.add("PNG_READ_ERROR", "error", f"Cannot read {filename}: {error}", filename)
    for name, layer in config.get("layers", {}).items():
        if layer.get("available") is False:
            result.add("ASSET_REWORK_REQUIRED", "warning", f"Reserved layer {name} is unavailable: {layer.get('missingReason', 'art asset required')}", layer.get("asset"))
    return result


if __name__ == "__main__":
    import argparse
    import json
    parser = argparse.ArgumentParser()
    parser.add_argument("project", type=Path)
    args = parser.parse_args()
    print(json.dumps(audit_project(args.project).to_dict(), ensure_ascii=False, indent=2))
