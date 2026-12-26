from __future__ import annotations

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from validate_rig import validate_rig


FIXTURES = Path(__file__).parent / "fixtures"


class RigValidationTests(unittest.TestCase):
    def project(self, name: str) -> Path:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name) / name
        shutil.copytree(FIXTURES / name, root)
        return root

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
