"""Shared primitives for the 2D rig production pipeline."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class Issue:
    code: str
    severity: str
    message: str
    asset: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Result:
    errors: list[Issue] = field(default_factory=list)
    warnings: list[Issue] = field(default_factory=list)
    details: dict[str, Any] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.errors

    def add(self, code: str, severity: str, message: str, asset: str | None = None) -> None:
        target = self.errors if severity == "error" else self.warnings
        target.append(Issue(code, severity, message, asset))

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "errors": [issue.to_dict() for issue in self.errors],
            "warnings": [issue.to_dict() for issue in self.warnings],
            "details": self.details,
        }


def config_path(project: Path) -> Path:
    path = project / "rig-config.json"
    if not path.is_file():
        raise FileNotFoundError(f"RIG CONFIG MISSING: {path}")
    return path


def load_config(project: Path) -> dict[str, Any]:
    config = json.loads(config_path(project).read_text(encoding="utf-8"))
    for layer in active_layers(config).values():
        name = layer.get("asset", "")
        if not isinstance(name, str) or not name.lower().endswith(".png") or any(c in name for c in "/\\:?#%"):
            raise ValueError("Use a local PNG filename without path components")
        for folder in ("character", "character-hd"):
            root = project / "assets" / folder
            target = root / name
            if not root.resolve().is_relative_to(project.resolve()) or target.resolve().parent != root.resolve():
                raise ValueError("Layer path escapes its asset directory")
    return config


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def active_layers(config: dict[str, Any]) -> dict[str, dict[str, Any]]:
    layers = config.get("layers", {})
    if not isinstance(layers, dict):
        return {}
    return {
        name: layer for name, layer in layers.items()
        if isinstance(layer, dict)
        and layer.get("visible", True)
        and layer.get("available") is not False
        and not layer.get("legacyDisabled", False)
    }


def asset_root(project: Path) -> Path:
    return project / "assets" / "character"
