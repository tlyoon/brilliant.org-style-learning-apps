"""BSA468 finite, controller-independent MAW-style BOSLA source recovery.

Runs one finite readback and bounded local QA. Neither installs a scheduler
nor invokes Codex, Gemini, GitHub mutations, academic signing or publication.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from app_generator.runtime.bsa468_recovery_graph import (
    RecoveryHold, STAGES, digest, finite_bootstrap,
)

ROOT = Path(__file__).resolve().parents[1]
TASK = "BSA468-maw-independent-bootstrap"
FIXED_TEST = "test_bsa468_*.py"
QA_SOURCES = ("test_bsa468_recovery_graph.py", "test_bsa468_recovery_probe.py")
BASE_SHA = "d2cee3d09d4f238060b52657ac10262c7f6ef3a3"
SOURCE_PIN = "5fcf942631a34b466e7f00e0e8b0a9d5fc8702d9d40decc2bb75eba83b54d4fa"


def no_console() -> dict:
    args = {}
    if os.name == "nt":
        args["creationflags"] = subprocess.CREATE_NO_WINDOW
        startup = subprocess.STARTUPINFO()
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = subprocess.SW_HIDE
        args["startupinfo"] = startup
    return args


def read_command(argv: list[str], root: Path, timeout: int = 35) -> subprocess.CompletedProcess:
    return subprocess.run(argv, cwd=root, capture_output=True, text=True,
                          errors="replace", timeout=timeout, check=False,
                          env=dict(os.environ, GIT_TERMINAL_PROMPT="0",
                                   GCM_INTERACTIVE="Never"), **no_console())


class NativeSourcePorts:
    """Fixed readback-only operations; never deserialize a requested command."""
    def __init__(self, root: Path):
        self.root = root
        self.qa_result = None
        self.stage_calls = []

    def _source(self) -> dict:
        head = read_command(["git", "rev-parse", "HEAD"], self.root)
        status = read_command(["git", "status", "--porcelain"], self.root)
        expected = self.root / "docs" / "universal_master_source_pin.json"
        if (head.returncode != 0 or status.returncode != 0
                or status.stdout.strip() or not expected.is_file()
                or expected.is_symlink()):
            return {"state": "REPAIR_REQUIRED",
                    "reason": "BSA468_UNCLEAN_OR_UNATTESTED_SOURCE"}
        pin = json.loads(expected.read_text(encoding="utf8"))
        if pin.get("verifiedSourceSha256") != SOURCE_PIN:
            return {"state": "MISSING_PERMISSION",
                    "reason": "BSA468_LIVE_MASTER_SOURCE_PIN_UNVERIFIED"}
        # A local head and source pin is NOT a fresh remote GitHub readback.
        return {"state": "VERIFIED", "receiptSha256": digest({
            "localHead": head.stdout.strip(), "sourcePin": pin,
            "gitStatus": status.stdout.strip()})}

    def _qa(self) -> dict:
        runners = [self.root / "tests" / name for name in QA_SOURCES]
        if any(not runner.is_file() or runner.is_symlink() for runner in runners):
            return {"state": "REPAIR_REQUIRED", "reason": "BSA468_QA_SOURCE_MISSING"}
        proc = read_command(
            [sys.executable, "-B", "-m", "unittest", "discover",
             "-s", "tests", "-p", FIXED_TEST], self.root, timeout=60)
        evidence = {"argv": ["-B", "-m", "unittest", "discover", "-s", "tests",
                             "-p", FIXED_TEST], "returncode": proc.returncode,
                    "stdoutSha256": sha256(proc.stdout.encode()).hexdigest(),
                    "stderrSha256": sha256(proc.stderr.encode()).hexdigest(),
                    "testSourceSha256": {name:sha256((self.root / "tests" / name).read_bytes()).hexdigest() for name in QA_SOURCES}}
        self.qa_result = evidence
        if proc.returncode:
            return {"state": "REPAIR_REQUIRED", "reason": "BSA468_REAL_QA_FAILED"}
        return {"state": "VERIFIED", "receiptSha256": digest(evidence)}

    def step(self, stage: str) -> dict:
        if stage not in STAGES:
            raise RecoveryHold("BSA468_UNREGISTERED_BOOTSTRAP_STAGE")
        self.stage_calls.append(stage)
        if stage == "SOURCE":
            return self._source()
        if stage == "INDEPENDENT_QA":
            return self._qa()
        if stage == "INTEGRATION_READY":
            required = (
                "app_generator/runtime/bsa468_recovery_graph.py",
                "scripts/bosla_bsa468_recovery_probe.py",
                "tests/test_bsa468_recovery_graph.py",
            )
            if not all((self.root / p).is_file() for p in required):
                return {"state": "REPAIR_REQUIRED",
                        "reason": "BSA468_SOURCE_MILESTONE_INCOMPLETE"}
            return {"state": "VERIFIED",
                    "receiptSha256": digest({"files": list(required),
                                            "qa": self.qa_result})}
        if stage == "PR_REVIEW":
            # This command makes NO remote approval claim; the independent
            # authenticated BSA456/BSA444 technical release owns that gate.
            return {"state": "MISSING_PERMISSION",
                    "reason": "BSA468_AUTHENTIC_PROTECTED_RELEASE_READBACK_REQUIRED"}
        return {"state": "READY",
                "reason": "BSA468_PREVIOUS_PROTECTED_STAGE_UNVERIFIED"}


def verify_root(root: Path) -> Path:
    root = root.resolve(strict=True)
    if (root.is_symlink() or not root.is_dir()
            or not (root / ".git").exists()
            or not (root / "app_generator" / "runtime").is_dir()):
        raise RecoveryHold("BSA468_UNTRUSTED_SOURCE_ROOT")
    return root


def one_pass(root: Path, state: Path) -> dict:
    root = verify_root(root)
    state = state.resolve()
    if state.is_symlink() or state == root or root in state.parents:
        raise RecoveryHold("BSA468_STATE_CANNOT_MUTATE_SOURCE_TREE")
    head = read_command(["git", "rev-parse", "HEAD"], root)
    if head.returncode != 0:
        raise RecoveryHold("BSA468_GIT_HEAD_UNAVAILABLE")
    source = {"project": "tlyoon/brilliant.org-style-learning-apps",
              "task": TASK, "mainSha": head.stdout.strip(),
              "sourceSha256": SOURCE_PIN, "academicCount": 106,
              "academicAdmissionsAuthorized": False,
              "studentPublicationAuthorized": False}
    state.mkdir(parents=True, exist_ok=True)
    if state.is_symlink():
        raise RecoveryHold("BSA468_STATE_REDIRECTED")
    previous_file = state / ("current-" + source["mainSha"] + ".json")
    prior = None
    if previous_file.exists():
        if previous_file.is_symlink():
            raise RecoveryHold("BSA468_LAST_RECEIPT_REDIRECTED")
        prior = json.loads(previous_file.read_text(encoding="utf8"))
        previous_hash = prior.get("receiptSha256")
        if (type(previous_hash) is not str
                or previous_hash != digest({k:v for k,v in prior.items()
                                            if k != "receiptSha256"})
                or not (state / (previous_hash + ".json")).is_file()):
            raise RecoveryHold("BSA468_LAST_RECEIPT_UNTRUSTED_OR_MISSING")
        if (state / (previous_hash + ".json")).read_text(encoding="utf8") != (
                json.dumps(prior, indent=2, sort_keys=True, ensure_ascii=True) + "\n"):
            raise RecoveryHold("BSA468_LAST_RECEIPT_CHANGED")
    ports = NativeSourcePorts(root)
    receipt = finite_bootstrap(source, ports.step, prior=prior)
    receipt["evidenceScope"] = "LOCAL_ONLY_NO_REMOTE_RELEASE_OR_INSTALL"
    receipt["qa"] = ports.qa_result
    receipt["receiptSha256"] = digest({k: v for k, v in receipt.items()
                                      if k != "receiptSha256"})
    state.mkdir(parents=True, exist_ok=True)
    if state.is_symlink():
        raise RecoveryHold("BSA468_STATE_REDIRECTED")
    target = state / (receipt["receiptSha256"] + ".json")
    raw = json.dumps(receipt, indent=2, sort_keys=True, ensure_ascii=True) + "\n"
    if target.exists():
        if target.read_text(encoding="utf8") != raw:
            raise RecoveryHold("BSA468_PERSISTED_EVIDENCE_CHANGED")
    else:
        fd, temp = tempfile.mkstemp(prefix=".bsa468-", suffix=".tmp", dir=state)
        try:
            with os.fdopen(fd, "w", encoding="utf8") as out:
                out.write(raw)
                out.flush()
                os.fsync(out.fileno())
            os.replace(temp, target)
        finally:
            Path(temp).unlink(missing_ok=True)
    fd, temp = tempfile.mkstemp(prefix=".bsa468-current-", suffix=".tmp", dir=state)
    try:
        with os.fdopen(fd, "w", encoding="utf8") as out:
            out.write(raw)
            out.flush()
            os.fsync(out.fileno())
        os.replace(temp, previous_file)
    finally:
        Path(temp).unlink(missing_ok=True)
    return {"status": receipt["phase"], "stage": receipt["rows"][-1]["stage"],
            "sourceHead": source["mainSha"], "receiptPath": str(target),
            "receiptSha256": receipt["receiptSha256"],
            "localTestsPassed": bool(ports.qa_result and
                                     ports.qa_result["returncode"] == 0),
            "protectedReleaseVerified": False,
            "codexInvoked": False, "newAcademicAdmissions": 0}


def main(argv: list[str] | None = None) -> int:
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--source", type=Path, default=ROOT)
    args.add_argument("--state", required=True, type=Path)
    a = args.parse_args(argv)
    try:
        result = one_pass(a.source, a.state)
        print(json.dumps(result, sort_keys=True))
        return 0 if result["localTestsPassed"] else 3
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        print(json.dumps({"status": "BSA468_FINITE_PREINSTALL_HELD",
                          "reason": str(exc)[:160],
                          "newAcademicAdmissions": 0}), file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
