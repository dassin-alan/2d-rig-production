from __future__ import annotations

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from audit_layers import audit_project


class AuditLayersTests(unittest.TestCase):
    def test_png_without_alpha_is_reported(self) -> None:
        fixture = Path(__file__).parent / "fixtures" / "missing-alpha"
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            shutil.copytree(fixture, root)
            target = root / "assets" / "character"
            target.mkdir(parents=True)
            Image.new("RGB", (512, 512), "navy").save(target / "body.png")
            report = audit_project(root)
        self.assertIn("PNG_ALPHA_MISSING", [issue.code for issue in report.errors])

    def test_rgba_layer_is_audited(self) -> None:
        fixture = Path(__file__).parent / "fixtures" / "valid-rig"
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            shutil.copytree(fixture, root)
            target = root / "assets" / "character"
            target.mkdir(parents=True)
            Image.new("RGBA", (512, 512), (0, 0, 0, 0)).save(target / "body.png")
            report = audit_project(root)
        self.assertIn("PNG_ALPHA_EMPTY", [issue.code for issue in report.errors])


if __name__ == "__main__":
    unittest.main()
