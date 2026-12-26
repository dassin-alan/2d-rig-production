from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from upscale_layers import upscale_active_layers, verify_upscale_contract


class UpscaleContractTests(unittest.TestCase):
    def test_hd_output_preserves_canvas_and_alpha_contract(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, output = root / "source.png", root / "output.png"
            image = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
            image.paste((10, 30, 120, 255), (100, 120, 260, 400))
            image.save(source)
            image.resize((2048, 2048), Image.Resampling.NEAREST).save(output)
            report = verify_upscale_contract(source, output, scale=4)
        self.assertEqual([2048, 2048], report["size"])

    def test_missing_engine_is_explicit_error(self) -> None:
        with self.assertRaisesRegex(RuntimeError, "UPSCALE DEPENDENCY MISSING"):
            upscale_active_layers(Path.cwd(), engine=Path("missing.exe"))


if __name__ == "__main__":
    unittest.main()
