from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from validate_rig import validate_config, validate_rig


FIXTURES = Path(__file__).parent / "fixtures"


class RigValidationTests(unittest.TestCase):
    def project(self, name: str) -> Path:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name) / name
        shutil.copytree(FIXTURES / name, root)
        return root

    def test_complete_layers_must_be_in_the_correct_global_groups(self) -> None:
        config = json.loads((FIXTURES / "valid-rig/rig-config.json").read_text())
        back = ("trident_back", "cloth_back_left", "cloth_back_right")
        front = ("trident_front", "hand_front", "cloth_front_left", "cloth_front_center", "cloth_front_right")
        for name in back + front:
            config["layers"][name] = dict(config["layers"]["body"], asset=name + ".png",
                                          renderGroup="render-back" if name in back else "render-front")
        valid = validate_config(config)
        self.assertTrue(valid.ok)
        self.assertEqual(valid.details["occlusionMode"], "FINAL_OCCLUSION")
        for name in back + front:
            with self.subTest(name=name):
                layer = config["layers"][name]
                original = layer["renderGroup"]
                layer["renderGroup"] = "render-middle"
                invalid = validate_config(config)
                self.assertFalse(invalid.ok)
                self.assertNotEqual(invalid.details["occlusionMode"], "FINAL_OCCLUSION")
                self.assertTrue(any(name in entry.message for entry in invalid.errors))
                layer["renderGroup"] = original

    def test_invalid_dimensions_are_not_coordinates(self) -> None:
        config = json.loads((FIXTURES / "valid-rig/rig-config.json").read_text())
        for obj, field, value in [
            (config["canvas"], "height", False), (config["canvas"], "width", 0),
            (config["layers"]["body"], "originX", float("nan")),
            (config["layers"]["body"], "width", 0),
            (config["layers"]["body"], "height", float("inf")),
        ]:
            with self.subTest(field=field, value=value):
                original, obj[field] = obj[field], value
                self.assertFalse(validate_config(config).ok)
                obj[field] = original

    def test_parent_cycle_is_rejected(self) -> None:
        result = validate_rig(self.project("invalid-joint-tree"))
        self.assertIn("JOINT_PARENT_CYCLE", [issue.code for issue in result.errors])

    def test_weapon_front_without_hand_is_safe_fallback_only(self) -> None:
        result = validate_rig(self.project("overlapping-trident"))
        self.assertEqual("SAFE_OCCLUSION_FALLBACK", result.details["occlusionMode"])
        self.assertIn("UNSAFE_WEAPON_FOREGROUND", [issue.code for issue in result.errors])

    def test_non_weapon_rig_is_valid(self) -> None:
        result = validate_rig(self.project("valid-rig"))
        self.assertTrue(result.ok)
        self.assertEqual("NOT_APPLICABLE", result.details["occlusionMode"])


if __name__ == "__main__":
    unittest.main()
