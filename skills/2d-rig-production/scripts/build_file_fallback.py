"""Create an exact file:// configuration fallback from rig-config.json."""
from __future__ import annotations

import base64
from pathlib import Path


def build_file_fallback(config_path: Path, output_path: Path) -> None:
    encoded = base64.b64encode(config_path.read_bytes()).decode("ascii")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        "/* Generated from rig-config.json; do not edit by hand. */\n"
        "window.__FILE_RIG_CONFIG__ = JSON.parse(\n"
        "  new TextDecoder('utf-8').decode(\n"
        f"    Uint8Array.from(atob('{encoded}'), byte => byte.charCodeAt(0))\n"
        "  )\n"
        ");\n",
        encoding="utf-8",
        newline="\n",
    )


def build_project_fallback(project: Path, dry_run: bool = False) -> Path:
    output = project / "rig-config.local.js"
    if not dry_run:
        build_file_fallback(project / "rig-config.json", output)
    return output
