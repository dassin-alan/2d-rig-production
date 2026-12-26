"""Unified entry point for 2D rig audit, build, upscale, and verification."""
from __future__ import annotations

import argparse
import html
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from audit_layers import audit_project
from build_file_fallback import build_project_fallback
from common import Result, write_json
from upscale_layers import upscale_active_layers
from validate_rig import validate_rig


SCRIPT_DIR = Path(__file__).resolve().parent


def run_browser(project: Path, report_dir: Path, browser: str) -> dict[str, Any]:
    node = shutil.which("node")
    if not node:
        return {"status": "fail", "error": "BROWSER DEPENDENCY MISSING: node executable was not found."}
    command = [node, str(SCRIPT_DIR / "verify_player.cjs"), "--project", str(project), "--report-dir", str(report_dir), "--browser", browser]
    completed = subprocess.run(command, text=True, capture_output=True, env={**os.environ, "PYTHON": sys.executable}, encoding="utf-8", errors="replace", timeout=120)
    (report_dir / "logs").mkdir(parents=True, exist_ok=True)
    (report_dir / "logs" / "verify-player.log").write_text(completed.stdout + "\n" + completed.stderr, encoding="utf-8")
    marker = "VERIFY_RESULT:"
    for line in completed.stdout.splitlines()[::-1]:
        if line.startswith(marker):
            return json.loads(line[len(marker):])
    return {"status": "fail", "error": f"BROWSER VERIFIER FAILED (exit {completed.returncode}): {completed.stderr.strip()}"}


def report_html(payload: dict[str, Any]) -> str:
    source = html.escape(json.dumps(payload, ensure_ascii=False, indent=2))
    return f"<!doctype html><meta charset=utf-8><title>2D Rig Production Report</title><style>body{{margin:32px;background:#08101b;color:#dcecff;font:14px/1.55 Consolas,monospace}}pre{{padding:18px;border:1px solid #345;background:#0d1b2b;white-space:pre-wrap}}</style><h1>2D Rig Production Report</h1><pre>{source}</pre>"


def collect(result: Result, name: str, payload: dict[str, Any]) -> dict[str, Any]:
    return {name: payload, "errors": [issue.to_dict() for issue in result.errors], "warnings": [issue.to_dict() for issue in result.warnings]}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("audit", "build", "upscale", "verify", "all"))
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--strict", dest="strict", action="store_true", default=True)
    parser.add_argument("--no-strict", dest="strict", action="store_false", help="Allow warnings without strict exit behavior.")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--report-dir", type=Path)
    parser.add_argument("--realesrgan-bin", type=Path)
    parser.add_argument("--browser", default="chromium")
    parser.add_argument("--allow-fallback-assets", action="store_true")
    parser.add_argument("--scale", type=int, default=4, choices=(2, 3, 4))
    args = parser.parse_args()
    project = args.project.resolve()
    report_dir = (args.report_dir or project / "reports").resolve()
    report_dir.mkdir(parents=True, exist_ok=True)
    log = report_dir / "logs" / "pipeline.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(f"Started {datetime.now(timezone.utc).isoformat()}\nmode={args.mode}\nproject={project}\n", encoding="utf-8")
    report: dict[str, Any] = {"status": "pass", "mode": args.mode, "project": str(project), "generatedAt": datetime.now(timezone.utc).isoformat(), "steps": {}, "errors": [], "warnings": []}
    try:
        audit = audit_project(project)
        validation = validate_rig(project)
        report["steps"]["audit"] = collect(audit, "details", audit.to_dict())
        report["steps"]["rig"] = collect(validation, "details", validation.to_dict())
        report["rig"] = validation.details
        for source in (audit, validation):
            report["errors"].extend(issue.to_dict() for issue in source.errors)
            report["warnings"].extend(issue.to_dict() for issue in source.warnings)

        fallback = validation.details.get("occlusionMode") == "SAFE_OCCLUSION_FALLBACK"
        if fallback and not args.allow_fallback_assets:
            report["errors"].append({"code": "FALLBACK_ASSETS_NOT_ALLOWED", "severity": "error", "message": "Fallback needs explicit acknowledgement.", "asset": None})
        if not report["errors"] and args.mode in ("build", "all"):
            fallback = build_project_fallback(project, dry_run=args.dry_run)
            report["steps"]["build"] = {"status": "dry-run" if args.dry_run else "pass", "fileFallback": str(fallback)}

        if not report["errors"] and args.mode in ("upscale", "all"):
            if args.dry_run and args.realesrgan_bin is None:
                report["steps"]["upscale"] = {"status": "dry-run", "note": "Engine check skipped in dry-run."}
            else:
                report["steps"]["upscale"] = upscale_active_layers(project, args.realesrgan_bin, args.scale, dry_run=args.dry_run)

        if not report["errors"] and not args.dry_run and args.mode in ("verify", "all"):
            browser_result = run_browser(project, report_dir, args.browser)
            report["steps"]["verify"] = browser_result
            if browser_result.get("status") != "pass":
                report["errors"].append({"code": "BROWSER_VERIFY_FAILED", "severity": "error", "message": browser_result.get("error", "Browser verification failed."), "asset": None})

        if report["errors"]:
            report["status"] = "fail"
        elif report["warnings"]:
            report["status"] = "warn"
        if report["errors"] or (args.strict and report["warnings"] and not args.allow_fallback_assets):
            exit_code = 1
        else:
            exit_code = 0
    except Exception as error:  # pipeline boundary: report every actionable dependency/config fault
        report["status"] = "fail"
        report["errors"].append({"code": "PIPELINE_EXCEPTION", "severity": "error", "message": str(error), "asset": None})
        exit_code = 1
    write_json(report_dir / "report.json", report)
    (report_dir / "report.html").write_text(report_html(report), encoding="utf-8")
    with log.open("a", encoding="utf-8") as handle:
        handle.write(f"status={report['status']}\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
