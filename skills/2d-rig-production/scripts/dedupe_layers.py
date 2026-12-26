"""Deterministically remove a known overlap mask from a copied RGBA layer."""
from __future__ import annotations

from pathlib import Path

from PIL import Image


def remove_masked_pixels(source: Path, mask: Path, output: Path) -> None:
    base = Image.open(source).convert("RGBA")
    blocker = Image.open(mask).convert("RGBA")
    if base.size != blocker.size:
        raise ValueError("Layer and overlap mask must share the same untrimmed canvas.")
    alpha = base.getchannel("A")
    mask_alpha = blocker.getchannel("A")
    alpha.putdata([0 if blocked else value for value, blocked in zip(alpha.getdata(), mask_alpha.getdata())])
    base.putalpha(alpha)
    output.parent.mkdir(parents=True, exist_ok=True)
    base.save(output)
