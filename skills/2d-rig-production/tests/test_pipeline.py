import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from make_demo import create


class Pipeline(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "demo with spaces"
        create(self.root)

    def invoke(self, *args, rc=0):
        run = subprocess.run([sys.executable, "-X", "utf8", SCRIPTS / "run_pipeline.py",
                              *args, "--project", self.root], text=True, capture_output=True, encoding="utf8")
        self.assertEqual(run.returncode, rc, run.stderr + run.stdout)
        return json.loads(run.stdout)

    def test_demo_roundtrip(self):
        self.assertEqual(self.invoke("audit")["status"], "pass")
        self.assertEqual(self.invoke("build")["rig"]["layerCount"], 3)
        with self.assertRaises(FileExistsError):
            create(self.root)

    def test_invalid_asset_stops_build_even_in_relaxed_mode(self):
        config = self.root / "rig-config.json"
        data = json.loads(config.read_text())
        data["layers"]["head"]["asset"] = "absent.png"
        config.write_text(json.dumps(data))
        fallback = self.root / "rig-config.local.js"
        before = fallback.read_bytes()
        self.assertEqual(self.invoke("build", "--no-strict", rc=1)["status"], "fail")
        self.assertEqual(before, fallback.read_bytes())

    def test_reject_external_asset(self):
        config = self.root / "rig-config.json"
        config.write_text(config.read_text().replace("arms.png", "../other.png"))
        self.assertIn("local PNG", self.invoke("audit", rc=1)["errors"][0]["message"])

    def test_dry_run_skips_browser(self):
        report = self.invoke("all", "--dry-run")
        self.assertNotIn("verify", report["steps"])
        self.assertEqual(report["steps"]["upscale"]["status"], "dry-run")
