"""Per-layer Real-ESRGAN processing with an RGBA/coordinate contract."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from PIL import Image

from common import active_layers, asset_root, load_config


def _normalized_bbox(box: tuple[int, int, int, int] | None, size: tuple[int, int]) -> tuple[float, float, float, float] | None:
    if box is None:
        return None
    width, height = size
    return tuple(round(value / (width if index % 2 == 0 else height), 4) for index, value in enumerate(box))


def verify_upscale_contract(source: Path, output: Path, scale: int, tolerance: float = 0.012) -> dict:
    with Image.open(source) as input_image, Image.open(output) as output_image:
        source_rgba = input_image.convert("RGBA")
        if output_image.mode != "RGBA":
            raise RuntimeError(f"UPSCALE CONTRACT FAILED: {output.name} lost Alpha (mode={output_image.mode}).")
        expected = (source_rgba.width * scale, source_rgba.height * scale)
        if output_image.size != expected:
            raise RuntimeError(f"UPSCALE CONTRACT FAILED: {output.name} is {output_image.size}, expected {expected}.")
        before = _normalized_bbox(source_rgba.getchannel("A").getbbox(), source_rgba.size)
        after = _normalized_bbox(output_image.getchannel("A").getbbox(), output_image.size)
        if before != after:
            if before is None or after is None or any(abs(a - b) > tolerance for a, b in zip(before, after)):
                raise RuntimeError(f"UPSCALE CONTRACT FAILED: {output.name} Alpha silhouette drifted from {before} to {after}.")
        return {"file": output.name, "size": list(output_image.size), "alphaBBoxNormalized": after}


def _engine_or_error(engine: Path | None) -> Path:
    if engine is None or not engine.is_file():
        raise RuntimeError("UPSCALE DEPENDENCY MISSING: provide --realesrgan-bin pointing to realesrgan-ncnn-vulkan.exe.")
    return engine


def upscale_active_layers(project: Path, engine: Path | None, scale: int = 4, model: str = "realesrgan-x4plus-anime", dry_run: bool = False) -> dict:
    executable = _engine_or_error(engine)
    config = load_config(project)
    source_root = asset_root(project)
    output_root = project / "assets" / "character-hd"
    assets = []
    names: list[str] = []
    for layer in active_layers(config).values():
        asset = layer["asset"]
        if asset not in names:
            names.append(asset)
    if dry_run:
        return {"status": "dry-run", "scale": scale, "model": model, "assets": names}
    output_root.mkdir(parents=True, exist_ok=True)
    for asset in names:
        source = source_root / asset
        output = output_root / asset
        if not source.is_file():
            raise RuntimeError(f"UPSCALE INPUT MISSING: {source}")
        subprocess.run([str(executable), "-i", str(source), "-o", str(output), "-n", model, "-s", str(scale), "-f", "png", "-g", "0"], check=True)
        assets.append(verify_upscale_contract(source, output, scale))
    manifest = {"generator": "Real-ESRGAN NCNN Vulkan", "model": model, "scale": scale, "logicalCanvas": config.get("canvas"), "assets": assets}
    (output_root / "hd-manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"status": "pass", **manifest}
