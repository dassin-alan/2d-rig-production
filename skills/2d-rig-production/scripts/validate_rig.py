"""Validate a hierarchical 2D rig and classify its occlusion state."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from common import Result, active_layers, load_config


FINAL_GROUPS = {
    "trident_back": "render-back",
    "cloth_back_left": "render-back",
    "cloth_back_right": "render-back",
    "trident_front": "render-front",
    "hand_front": "render-front",
    "cloth_front_left": "render-front",
    "cloth_front_center": "render-front",
    "cloth_front_right": "render-front",
}
VALID_GROUPS = {"render-back", "render-middle", "render-front"}


def _parent_graph_errors(joints: list[dict[str, Any]], result: Result) -> dict[str, dict[str, Any]]:
    by_id: dict[str, dict[str, Any]] = {}
    for joint in joints:
        joint_id = joint.get("id")
        if not joint_id or joint_id in by_id:
            result.add("JOINT_ID_INVALID", "error", f"Joint id is missing or duplicated: {joint_id!r}")
            continue
        by_id[joint_id] = joint
    for joint_id, joint in by_id.items():
        parent = joint.get("parent")
        if parent is not None and parent not in by_id:
            result.add("JOINT_PARENT_MISSING", "error", f"Joint {joint_id} references missing parent {parent}.")
    state: dict[str, int] = {}

    def visit(node_id: str) -> None:
        state[node_id] = 1
        parent = by_id[node_id].get("parent")
        if parent in by_id:
            if state.get(parent) == 1:
                result.add("JOINT_PARENT_CYCLE", "error", f"Joint parent cycle includes {node_id} and {parent}.")
            elif state.get(parent) != 2:
                visit(parent)
        state[node_id] = 2

    for joint_id in by_id:
        if state.get(joint_id) is None:
            visit(joint_id)
    return by_id


def _occlusion_state(config: dict[str, Any], result: Result) -> str:
    active = active_layers(config)
    weapon_present = any(name.startswith("trident") or name == "trident" for name in config.get("layers", {}))
    if not weapon_present:
        return "NOT_APPLICABLE"
    final_ready = FINAL_GROUPS.keys() <= active.keys()
    front_weapon = active.get("trident_front")
    if final_ready:
        for name, group in FINAL_GROUPS.items():
            if active[name].get("renderGroup") != group:
                code = "FINAL_WEAPON_FRONT_GROUP_INVALID" if name == "trident_front" else "FINAL_LAYER_GROUP_INVALID"
                result.add(code, "error", f"Final {name} must use {group}.", name)
        return "FINAL_OCCLUSION" if result.ok else "INVALID_OCCLUSION"
    if front_weapon and front_weapon.get("renderGroup") == "render-front":
        result.add("UNSAFE_WEAPON_FOREGROUND", "error", "trident_front cannot enter render-front before hand_front and cloth foreground layers exist.")
    elif front_weapon and front_weapon.get("renderGroup") == "render-middle":
        result.add("SAFE_OCCLUSION_FALLBACK", "warning", "Weapon uses safe behind-silhouette ordering; final hand/cloth layers are still missing.")
    else:
        result.add("SAFE_OCCLUSION_FALLBACK", "warning", "Weapon foreground layer is unavailable; visual review is still required.")
    return "SAFE_OCCLUSION_FALLBACK"


def validate_config(config: dict[str, Any]) -> Result:
    result = Result()
    canvas = config.get("canvas", {})
    if not all(type(canvas.get(key)) is int and canvas[key] > 0 for key in ("width", "height")):
        result.add("CANVAS_INVALID", "error", "canvas.width and canvas.height must be positive integer dimensions.")
    groups = {group.get("id") for group in config.get("renderGroups", []) if isinstance(group, dict)}
    if not VALID_GROUPS.issubset(groups):
        result.add("RENDER_GROUPS_INVALID", "error", "render-back, render-middle, and render-front are required.")
    joints = _parent_graph_errors(config.get("joints", []), result)
    layers = config.get("layers", {})
    if not isinstance(layers, dict) or not layers:
        result.add("LAYERS_INVALID", "error", "layers must be a non-empty object.")
        layers = {}
    for name, layer in layers.items():
        if not isinstance(layer, dict):
            result.add("LAYER_INVALID", "error", f"Layer {name} must be an object.")
            continue
        if layer.get("parent") not in joints:
            result.add("LAYER_PARENT_MISSING", "error", f"Layer {name} references missing parent {layer.get('parent')}.", name)
        if layer.get("renderGroup") not in VALID_GROUPS:
            result.add("LAYER_RENDER_GROUP_INVALID", "error", f"Layer {name} has invalid renderGroup.", name)
        if not layer.get("asset"):
            result.add("LAYER_ASSET_MISSING", "error", f"Layer {name} has no asset filename.", name)
        for key in ("originX", "originY", "width", "height"):
            value = layer.get(key)
            numeric = type(value) is int or (type(value) is float and math.isfinite(value))
            size = key in ("width", "height")
            if not numeric or (value <= 0 if size else value < 0):
                bound = "positive" if size else "non-negative"
                result.add("LAYER_COORDINATE_INVALID", "error", f"Layer {name}.{key} must be finite and {bound}.", name)
    if not active_layers(config):
        result.add("NO_ACTIVE_LAYER", "error", "At least one layer must be visible and available.")
    result.details["occlusionMode"] = _occlusion_state(config, result)
    result.details["jointCount"] = len(joints)
    result.details["layerCount"] = len(layers)
    return result


def validate_rig(project: Path) -> Result:
    return validate_config(load_config(project))


if __name__ == "__main__":
    import argparse
    import json
    parser = argparse.ArgumentParser()
    parser.add_argument("project", type=Path)
    args = parser.parse_args()
    print(json.dumps(validate_rig(args.project).to_dict(), ensure_ascii=False, indent=2))
