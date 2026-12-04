"""BSA396: CI review manifest and permanent blocker-repair registry gate."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
REVIEW_DIR = Path("docs/code_pr_manifests")
CODE_PREFIXES = ("app_generator/", "scripts/", "selenium_pipeline/", ".github/")
TEST_PREFIXES = ("tests/",)
VALID_ID = re.compile(r"BSA[0-9]{3,5}(-[a-z0-9-]+)?\Z")


class ReviewGateStop(ValueError):
    pass


def changed_paths(root: Path, base: str) -> list[str]:
    if not re.fullmatch(r"[A-Za-z0-9_./-]+", base) or base.startswith("-"):
        raise ReviewGateStop("INVALID_BASE_BRANCH")
    cmd = ["git", "diff", "--name-only", "--diff-filter=ACMR",
           "refs/remotes/origin/" + base + "...HEAD"]
    result = subprocess.run(cmd, cwd=root, text=True, capture_output=True,
                            timeout=50, check=False)
    if result.returncode:
        raise ReviewGateStop("BASE_DIFF_UNAVAILABLE_OR_UNFETCHED")
    return [x.strip().replace("\\", "/") for x in result.stdout.splitlines()
            if x.strip()]


def validate_review_manifest(root: Path, relative: str) -> dict:
    if not relative.startswith(REVIEW_DIR.as_posix() + "/"):
        raise ReviewGateStop("REVIEW_MANIFEST_PATH_UNTRUSTED")
    path = root / relative
    if path.is_symlink() or not path.is_file():
        raise ReviewGateStop("REVIEW_MANIFEST_MISSING_OR_SYMLINK")
    try:
        obj = json.loads(path.read_text(encoding="utf-8-sig"))
    except ValueError as exc:
        raise ReviewGateStop("REVIEW_MANIFEST_JSON_INVALID") from exc
    if (not isinstance(obj, dict)
            or obj.get("schemaVersion") != 1
            or not VALID_ID.fullmatch(str(obj.get("changeId", "")))
            or obj.get("mainIntegrationRequired") is not True
            or obj.get("reviewedSourceBoundaries") is not True
            or not obj.get("failureMode")
            or not obj.get("rootCause")
            or not isinstance(obj.get("tests"), list)
            or not isinstance(obj.get("negativeTests"), list)
            or not obj["tests"] or not obj["negativeTests"]):
        raise ReviewGateStop("REVIEW_MANIFEST_REQUIRED_EVIDENCE_MISSING")
    for test in obj["tests"] + obj["negativeTests"]:
        if (not isinstance(test, str)
                or not test.startswith("tests/")
                or not test.endswith(".py")
                or not (root / test).is_file()):
            raise ReviewGateStop("REVIEW_MANIFEST_TEST_NOT_EXECUTABLE")
    if obj.get("fixesBlocker") is True:
        registry_id = obj.get("registryIncidentId")
        if not isinstance(registry_id, str) or not registry_id:
            raise ReviewGateStop("REPAIR_MUST_LINK_HISTORICAL_REGISTRY")
        registry = json.loads((root/"docs/recurrence_registry.json").read_text(encoding="utf-8"))
        incidents = [x for x in registry.get("incidents", [])
                     if x.get("id") == registry_id]
        if len(incidents) != 1:
            raise ReviewGateStop("REPAIR_REGISTRY_ENTRY_NOT_FOUND")
        item = incidents[0]
        rem = item.get("automaticRemedy") or {}
        handler = rem.get("runtimePath")
        regressions = item.get("regressions") or []
        if (not handler or not (root/handler).is_file()
                or not rem.get("normalEntryPoints")
                or not regressions
                or not item.get("class")):
            raise ReviewGateStop("REPAIR_EXECUTABLE_EVIDENCE_INCOMPLETE")
        for entry in regressions:
            path = entry.get("path", "")
            marker = entry.get("marker", "")
            if not path or not marker or not (root/path).is_file():
                raise ReviewGateStop("REPAIR_REGRESSION_MISSING")
            if marker not in (root/path).read_text(encoding="utf-8-sig"):
                raise ReviewGateStop("REPAIR_NEGATIVE_TEST_MARKER_MISSING")
    return {"status": "BSA396_REVIEW_MANIFEST_VERIFIED",
            "changeId": obj["changeId"], "fixesBlocker": obj.get("fixesBlocker") is True}


def ci_check(root: Path, base: str) -> dict:
    changes = changed_paths(root, base)
    is_code = any(f.startswith(CODE_PREFIXES) and f.endswith((".py", ".yml", ".yaml", ".ps1"))
                  for f in changes)
    manifests = [p for p in changes if p.startswith(REVIEW_DIR.as_posix()+"/")
                 and p.endswith(".json")]
    if is_code and not manifests:
        raise ReviewGateStop("CODE_PR_REVIEW_MANIFEST_REQUIRED")
    validated = [validate_review_manifest(root, path) for path in manifests]
    return {"status": "BSA396_CI_REPAIR_AND_REVIEW_GATE_PASS",
            "codeChanged": is_code, "verifiedManifests": validated}


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base", default=os.environ.get("GITHUB_BASE_REF", ""))
    a = p.parse_args(argv)
    try:
        if not a.base:
            print(json.dumps({"status": "BSA396_NON_PR_EVENT_NO_BASE_REF"}))
            return 0
        print(json.dumps(ci_check(ROOT, a.base), sort_keys=True))
        return 0
    except (ReviewGateStop, OSError) as exc:
        print(json.dumps({"status":"BSA396_CI_REVIEW_REJECTED",
                          "errorCode": str(exc)}), file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
