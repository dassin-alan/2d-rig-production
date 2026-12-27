from __future__ import annotations

import base64
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build_file_fallback import build_file_fallback


class FileFallbackTests(unittest.TestCase):
    def test_file_fallback_embeds_exact_json_bytes(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            config = root / "rig-config.json"
            output = root / "rig-config.local.js"
            payload = {"canvas": {"width": 512, "height": 512}, "note": "海神"}
            config.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
            build_file_fallback(config, output)
            token = re.search(r"atob\('([^']+)'\)", output.read_text(encoding="utf-8")).group(1)
            self.assertEqual(json.loads(base64.b64decode(token)), payload)

    def test_wrapper_is_lf_even_when_json_uses_crlf(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            config = Path(temp) / "rig-config.json"
            output = Path(temp) / "rig-config.local.js"
            config.write_bytes(b'{\r\n  "layers": {}\r\n}\r\n')
            build_file_fallback(config, output)
            raw = output.read_bytes()
            self.assertNotIn(b"\r", raw)
            token = re.search(rb"atob\('([^']+)'\)", raw).group(1)
            self.assertEqual(base64.b64decode(token), config.read_bytes())


if __name__ == "__main__":
    unittest.main()
