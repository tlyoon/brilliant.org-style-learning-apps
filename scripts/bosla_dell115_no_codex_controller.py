"""BSA382: unattended Bosla engineering on Dell-115 without Codex.

Deliberately separate *running a development controller* from claiming that a
ChatGPT coding model continues in the background. This owner executes bounded
deterministic work, signed-source readback, and carefully pre-reviewed private
PR integration; a new scientific code producer without executable implementation
remains a visible, actionable dependency rather than a false academic PASS.

Only the separately named Dell-115 task may launch this module. It must never
invoke Codex, open an arbitrary queued command, merge main, or publish Bosla.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEV_BRANCH = "feature/bsa237-v16-pr-security-a11y"
REPO = "tlyoon/brilliant.org-style-learning-apps"
REMOTE = "https://github.com/" + REPO + ".git"
TASK = "BoslaPersistentDevelopment-Dell115-NoCodex"
STATUS_DIR = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData/Local"))) / "Microvid" / "BoslaDell115NoCodex"
PRIVATE = STATUS_DIR.parent / "BoslaV3ReviewYoga6"  # preserved authentic, old owner format
SOURCE = Path("G:/My Drive/Serway/Serway_8_14/9/9.1/source.pdf")
SOURCE_SHA = "cdbea066436ace273b94aedc2eb1b22f94d0fd5b0b3f810d6bfc27469a5e7b50"
CANDIDATE = Path.home() / "BoslaDevelopment" / "private" / "V20_FROZEN_CANDIDATE_LOCAL_TEST_ONLY.json"
CANDIDATE_SHA = "454715ec1a3e23ce19099d4f1ed56babb1de3c8561473b9072c6e01ffbae9c38"
SHA40 = re.compile(r"[0-9a-f]{40}\Z")
SHA64 = re.compile(r"[0-9a-f]{64}\Z")
_CI_EVENTS = {"push", "pull_request"}
_ALLOWED_REVIEWED_PATHS = (
    "app_generator/validation/", "app_generator/runtime/",
    "scripts/", "tests/", "docs/",
)
_FORBIDDEN_NAMES = (".env", "token", "credential", "secret", ".key", "source.pdf")
_RUNNING_TIMEOUT = 1500


class SafetyStop(Exception):
    def __init__(self, code: str):
        if not re.fullmatch(r"BSA38[23]_[A-Z0-9_]+", code):
            code = "BSA382_UNCLASSIFIED_FAILURE"
        super().__init__(code)
        self.code = code


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _atomic_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink() or path.parent.is_symlink():
        raise SafetyStop("BSA382_SYMLINK_STATE_PATH")
    fd, name = tempfile.mkstemp(prefix=".bosla382-", suffix=".json.tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf8", newline="\n") as out:
            json.dump(value, out, sort_keys=True, indent=2, ensure_ascii=True)
            out.write("\n")
            out.flush()
            os.fsync(out.fileno())
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def _load_state() -> dict:
    path = STATUS_DIR / "state.json"
    if not path.exists():
        return {
            "contract": "BSA382_DELL115_NO_CODEX", "cycle": 0,
            "host": "DELL-115", "codexAllowed": False,
            "academicCountConfirmedOnDell": None, "lastValidatedHead": None,
            "lastSignedHead": None, "lastProcessedReview": None,
            "state": "NEW", "lastErrorCode": None,
        }
    if path.is_symlink() or path.stat().st_size > 50000:
        raise SafetyStop("BSA382_UNSAFE_STATE")
    s = json.loads(path.read_text(encoding="utf8"))
    if s.get("contract") != "BSA382_DELL115_NO_CODEX" or s.get("codexAllowed") is not False:
        raise SafetyStop("BSA382_PRIOR_STATE_IDENTITY_CHANGED")
    return s


class SingleFlight:
    def __enter__(self):
        STATUS_DIR.mkdir(parents=True, exist_ok=True)
        self.file = (STATUS_DIR / "singleflight.lock").open("a+b")
        if os.name != "nt":
            raise SafetyStop("BSA382_WINDOWS_SINGLEFLIGHT_REQUIRED")
        import msvcrt
        self.file.seek(0)
        if self.file.read(1) == b"":
            self.file.seek(0)
            self.file.write(b"1")
            self.file.flush()
        self.file.seek(0)
        try:
            msvcrt.locking(self.file.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as exc:
            self.file.close()
            raise SafetyStop("BSA382_ANOTHER_OWNER_CYCLE_RUNNING") from exc
        return self

    def __exit__(self, exc_type, exc, tb):
        import msvcrt
        self.file.seek(0)
        msvcrt.locking(self.file.fileno(), msvcrt.LK_UNLCK, 1)
        self.file.close()


def _run(argv: list[str], *, timeout: int = 90, cwd: Path = ROOT) -> str:
    """Executable + argument allowlist: no shell, arbitrary commands or Codex."""
    if not isinstance(argv, list) or not argv:
        raise SafetyStop("BSA382_INVALID_PROCESS_ARGUMENTS")
    executable = Path(argv[0]).name.lower()
    if executable not in ("git.exe", "git", "gh.exe", "gh", "python.exe", "python"):
        raise SafetyStop("BSA382_UNAPPROVED_PROCESS_EXECUTABLE")
    if executable in ("python", "python.exe") and Path(argv[0]).resolve() != Path(sys.executable).resolve():
        raise SafetyStop("BSA382_UNAPPROVED_PYTHON_EXECUTABLE")
    if any(
        arg.casefold() in ("codex", "codex.exe", "codex.cmd")
        or "codex exec" in arg.casefold()
        or arg.lower() in ("--merge-to-main", "gh-pages")
        for arg in argv
    ):
        raise SafetyStop("BSA382_CODEX_AND_PUBLIC_ACTION_FORBIDDEN")
    if timeout < 1 or timeout > _RUNNING_TIMEOUT:
        raise SafetyStop("BSA382_UNBOUNDED_CHILD_EXECUTION")
    try:
        proc = subprocess.run(
            argv, cwd=str(cwd), shell=False, capture_output=True,
            text=True, encoding="utf8", errors="replace", timeout=timeout,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise SafetyStop("BSA382_APPROVED_CHILD_UNAVAILABLE_OR_TIMED_OUT") from exc
    if proc.returncode:
        raise SafetyStop("BSA382_APPROVED_CHILD_FAILED")
    return proc.stdout.strip()


def _bin(name: str) -> str:
    found = shutil.which(name)
    if not found:
        raise SafetyStop("BSA382_REQUIRED_TOOL_MISSING")
    return found


def _git(*args: str, timeout: int = 60) -> str:
    return _run([_bin("git"), *args], timeout=timeout)


def _gh(*args: str, timeout: int = 60) -> str:
    return _run([_bin("gh"), *args], timeout=timeout)


def _host_guard() -> None:
    if os.name != "nt" or os.environ.get("COMPUTERNAME", "").upper() != "DELL-115":
        raise SafetyStop("BSA382_NOT_AUTHORIZED_DELL115_HOST")
    # Cloud-backed Git was observed as deleted+untracked on Dell-115.
    r = ROOT.resolve()
    expected = (Path.home() / "BoslaDevelopment" / "repo").resolve()
    if r != expected or any(x in str(r).lower() for x in ("my drive", "onedrive")):
        raise SafetyStop("BSA382_NONLOCAL_OR_UNEXPECTED_REPOSITORY")
    if not (ROOT / "docs" / "BOSLA_DELL115_NO_CODEX_HANDOVER_20261202.md").is_file():
        raise SafetyStop("BSA382_NO_OWNER_NO_CODEX_CONTRACT")
    # Direct controller entry, not only the newer session runner, must see the
    # same portable global master plus Dell-only project policy on each run.
    from scripts.bosla_dell115_session_gate import (
        ContractStop, verify_contract, verify_universal_master_source,
    )
    try:
        verify_contract(ROOT)
        verify_universal_master_source(ROOT)
    except ContractStop as exc:
        raise SafetyStop("BSA382_UNIVERSAL_MASTER_OR_PROJECT_POLICY_STOP") from exc


def _repo_guard() -> str:
    if _git("branch", "--show-current") != DEV_BRANCH:
        raise SafetyStop("BSA382_WRONG_DEVELOPMENT_BRANCH")
    if _git("remote", "get-url", "origin") != REMOTE:
        raise SafetyStop("BSA382_REMOTE_IDENTITY_CHANGED")
    if _git("status", "--porcelain"):
        raise SafetyStop("BSA382_DIRTY_DEVELOPMENT_WORKTREE")
    head = _git("rev-parse", "HEAD")
    if not SHA40.fullmatch(head):
        raise SafetyStop("BSA382_INVALID_GIT_HEAD")
    return head


def _ci_state(head: str, branch: str = DEV_BRANCH) -> str:
    rows = json.loads(_gh(
        "run", "list", "--repo", REPO, "--branch", branch, "--limit", "16",
        "--json", "headSha,status,conclusion,event",
    ))
    exact = [x for x in rows if x.get("headSha") == head
             and x.get("event") in _CI_EVENTS]
    if not exact:
        return "BSA382_EXACT_HOSTED_CI_NOT_YET_OBSERVED"
    if any(x.get("conclusion") in ("failure", "cancelled", "timed_out", "action_required")
           for x in exact):
        return "BSA382_EXACT_HOSTED_CI_FAILED"
    if any(x.get("status") != "completed" for x in exact):
        return "BSA382_EXACT_HOSTED_CI_RUNNING"
    if not {"push", "pull_request"}.issubset(
        {x["event"] for x in exact if x.get("conclusion") == "success"}
    ):
        return "BSA382_BOTH_HOSTED_CI_RESULTS_REQUIRED"
    return "BSA382_EXACT_HOSTED_CI_PASSED"


def _maybe_fast_forward(head: str) -> str:
    remote_head_line = _git("ls-remote", "origin", "refs/heads/" + DEV_BRANCH)
    fields = remote_head_line.split()
    if len(fields) != 2 or not SHA40.fullmatch(fields[0]):
        raise SafetyStop("BSA382_REMOTE_BRANCH_IDENTITY_MISSING")
    target = fields[0]
    if target == head:
        return head
    if _ci_state(target) != "BSA382_EXACT_HOSTED_CI_PASSED":
        raise SafetyStop("BSA382_REMOTE_CODE_NOT_VERIFIED_FOR_UPGRADE")
    _git("fetch", "origin", DEV_BRANCH, timeout=100)
    if _git("rev-parse", "origin/" + DEV_BRANCH) != target:
        raise SafetyStop("BSA382_FETCHED_HEAD_CHANGED")
    _git("merge-base", "--is-ancestor", head, target)
    _git("merge", "--ff-only", "origin/" + DEV_BRANCH)
    if _repo_guard() != target:
        raise SafetyStop("BSA382_AFTER_FAST_FORWARD_HEAD_MISMATCH")
    return target


def _source_preflight() -> str:
    from hashlib import sha256
    for file, expected in ((SOURCE, SOURCE_SHA), (CANDIDATE, CANDIDATE_SHA)):
        if not file.is_file() or file.is_symlink():
            return "BSA382_SELECTED_ORIGINAL_SOURCE_NOT_READY"
        if sha256(file.read_bytes()).hexdigest() != expected:
            return "BSA382_SELECTED_SOURCE_HASH_MISMATCH"
    return "BSA382_ORIGINAL_SOURCE_VERIFIED"


def _owner_evidence_preflight() -> str:
    horizon = PRIVATE / "long-horizon-development" / "BOSLA_HORIZON_STATE.json"
    if not horizon.is_file() or horizon.is_symlink():
        return "BSA382_SIGNED_OWNER_EVIDENCE_MIGRATION_REQUIRED"
    # Check structural/hash integrity only. The independent science reader will
    # reopen every historical signed record and the original Serway source.
    from app_generator.runtime.v3_long_horizon_development import _read_signed
    _read_signed(horizon)
    return "BSA382_SIGNED_OWNER_HISTORY_PRESENT"


def _history_fingerprint() -> str:
    """Bounded read-only digest of durable signed-frontier inventory.

    This caches an *already successful* independent readback on the same
    reviewed code head. Any edit, addition or deletion in the signed frontier
    invalidates the cache and forces a new full original-Serway verification.
    """
    from hashlib import sha256
    root = PRIVATE / "long-horizon-development"
    paths = sorted(root.glob("*.json"))
    if not 60 <= len(paths) <= 300 or root.is_symlink():
        raise SafetyStop("BSA383_SIGNED_FRONTIER_INVENTORY_INCOMPLETE")
    digest = sha256()
    for file in paths:
        if file.is_symlink() or not file.is_file() or file.stat().st_size > 16000:
            raise SafetyStop("BSA383_UNSAFE_SIGNED_FRONTIER_FILE")
        digest.update(file.name.encode("utf8"))
        digest.update(file.read_bytes())
    return digest.hexdigest()


def _run_science_readback() -> tuple[str, int, str]:
    # The existing tool is a verifier, NOT the owner signer. Its source+SHA
    # evidence must never be treated as accepted if the CLI returns nonzero.
    raw = _run([sys.executable, "-B", "-m", "scripts.show_bosla_long_horizon"],
               timeout=_RUNNING_TIMEOUT)
    payload: dict[str, Any] | None = None
    for line in raw.splitlines()[::-1]:
        try:
            x = json.loads(line)
        except (TypeError, ValueError):
            continue
        if isinstance(x, dict) and "academicProofTasksAccepted" in x:
            payload = x
            break
    if payload is None:
        raise SafetyStop("BSA382_INDEPENDENT_OWNER_COUNT_MISSING")
    count = payload.get("academicProofTasksAccepted")
    if (type(count) is not int or not 0 <= count <= 429
        or payload.get("academicAcceptancesSource")
             != "SOURCE_BOUND_INDEPENDENT_ORIGINAL_SERWAY_TASK_RECEIPTS"
        or payload.get("academicActivityPASS") != 0
        or payload.get("publicationAuthorized") is not False):
        raise SafetyStop("BSA382_INDEPENDENT_SIGNED_READBACK_NOT_TRUSTED")
    verified_head = payload.get("gitHead")
    if not isinstance(verified_head, str) or not SHA40.fullmatch(verified_head):
        raise SafetyStop("BSA383_ACADEMIC_READBACK_HEAD_UNVERIFIED")
    return ("BSA382_INDEPENDENT_OWNER_SCIENCE_READBACK_PASS", count, verified_head)


def _run_code_regressions() -> str:
    tasks = [
        [sys.executable, "-B", "-m", "unittest", "discover",
         "-s", "tests", "-p", "test_v140_mechanics_models_explanation_meaning.py", "-q"],
        [sys.executable, "-B", "-m", "unittest", "discover",
         "-s", "tests", "-p", "test_v50_bosla_autonomous_academic_advance.py", "-q"],
        [sys.executable, "-B", "scripts/check_regression_contract.py"],
        [sys.executable, "-B", "scripts/validate_content.py"],
        [sys.executable, "-B", "scripts/lint.py"],
    ]
    for task in tasks:
        _run(task, timeout=_RUNNING_TIMEOUT)
    return "BSA382_EXACT_HEAD_CODE_REGRESSION_PASSED"


def _review_record() -> dict | None:
    """A manifest is a pinned human/chat-reviewed handoff, never model output."""
    path = STATUS_DIR / "reviewed-pr.json"
    if not path.exists():
        return None
    if path.is_symlink() or path.stat().st_size > 3000:
        raise SafetyStop("BSA382_UNSAFE_REVIEW_MANIFEST")
    data = json.loads(path.read_text(encoding="utf8"))
    if (data.get("intent") != "OWNER_REVIEWED_CODE_INTEGRATION"
        or data.get("approvedBy") != "EXPLICIT_USER_AUTHORIZATION"
        or not isinstance(data.get("prNumber"), int)
        or not 1 <= data["prNumber"] < 1000000
        or not SHA40.fullmatch(str(data.get("headSha")))
        or not SHA40.fullmatch(str(data.get("baseSha")))):
        raise SafetyStop("BSA382_REVIEW_MANIFEST_LACKS_EXPLICIT_APPROVAL")
    return data


def _safe_changed_path(name: str) -> bool:
    if (not isinstance(name, str) or name.startswith(("/", "\\"))
        or "\\" in name or ".." in name.split("/")
        or not any(name.startswith(prefix) for prefix in _ALLOWED_REVIEWED_PATHS)
        or any(token in Path(name).name.lower() for token in _FORBIDDEN_NAMES)):
        return False
    return True


def _process_reviewed_pr(current: str) -> str:
    record = _review_record()
    if record is None:
        return "BSA382_NO_REVIEWED_CODE_INTEGRATION_PENDING"
    if record["baseSha"] != current:
        return "BSA382_REVIEWED_CODE_BASE_CHANGED_QUARANTINED"
    pr = json.loads(_gh(
        "pr", "view", str(record["prNumber"]), "--repo", REPO,
        "--json", "state,baseRefName,headRefName,headRefOid,mergeable,files,statusCheckRollup",
    ))
    branch = pr.get("headRefName")
    if (pr.get("state") != "OPEN" or pr.get("baseRefName") != DEV_BRANCH
        or not isinstance(branch, str) or not branch.startswith("feature/bsa")
        or branch == DEV_BRANCH or pr.get("headRefOid") != record["headSha"]
        or pr.get("mergeable") != "MERGEABLE"):
        raise SafetyStop("BSA382_REVIEWED_PR_IDENTITY_OR_TARGET_CHANGED")
    names = [x.get("path") for x in pr.get("files", [])]
    if not names or len(names) > 40 or not all(_safe_changed_path(n) for n in names):
        raise SafetyStop("BSA382_REVIEWED_PR_CHANGED_FILES_UNSAFE")
    checks = pr.get("statusCheckRollup", [])
    if len(checks) < 2 or any(x.get("conclusion") != "SUCCESS" for x in checks):
        return "BSA382_REVIEWED_PR_EXACT_CI_NOT_GREEN"
    _gh("pr", "merge", str(record["prNumber"]), "--repo", REPO, "--merge",
        "--subject", "Bosla reviewed Dell-115 development: " + record["headSha"][:12],
        "--body", "BSA382 private development merge of independently reviewed, CI-green code; no public release.",
        timeout=100)
    # A GitHub merge changes remote HEAD, checked+ff-only in a later cycle.
    (STATUS_DIR / "reviewed-pr.json").rename(
        STATUS_DIR / ("consumed-review-" + record["headSha"] + ".json")
    )
    return "BSA382_REVIEWED_CODE_PRIVATE_PR_MERGED"


def _write_next_work(head: str, code: str, science: str, signed: int | None) -> None:
    # Planning metadata is explicitly NOT new authored code or academic proof.
    _atomic_json(STATUS_DIR / "next-work.json", {
        "status": "REQUIRES_REVIEWED_NON_CODEX_PROOF_AUTHOR",
        "nextFrontier": "INTERACTIVE09_MECHANICS_MODELS_HINTS_TRILINGUAL_MEANING",
        "isolated": ["INTERACTIVE09_ANSWER_LOGIC", "A39"],
        "verifiedDevelopmentHead": head,
        "sourceState": science,
        "currentCodeState": code,
        "independentlySignedTaskCountOnDell": signed,
        "codeAuthoringProviderReady": False,
        "codeAuthoringMechanism": "ACTIVE_CHAT_GPT6_HANDOFF_ONLY",
        "noCodex": True, "publicDeploymentAuthorized": False,
    })


def _one_cycle() -> dict:
    _host_guard()
    with SingleFlight():
        state = _load_state()
        state["cycle"] = int(state["cycle"]) + 1
        state["lastRunAt"] = utcnow()
        state["lastErrorCode"] = None
        try:
            head = _repo_guard()
            head = _maybe_fast_forward(head)
            ci = _ci_state(head)
            if ci != "BSA382_EXACT_HOSTED_CI_PASSED":
                state["state"] = ci
                return state
            code = "BSA382_ALREADY_VERIFIED_CURRENT_HEAD"
            if state.get("lastValidatedHead") != head:
                code = _run_code_regressions()
                state["lastValidatedHead"] = head
            source = _source_preflight()
            reviewed = _process_reviewed_pr(head)
            evidence = _owner_evidence_preflight() if source == "BSA382_ORIGINAL_SOURCE_VERIFIED" else source
            signed = state.get("academicCountConfirmedOnDell")
            if evidence == "BSA382_SIGNED_OWNER_HISTORY_PRESENT":
                receipt_fingerprint = _history_fingerprint()
                prior_verified = (
                    state.get("lastSignedReadbackForCodeHead") == head
                    and state.get("lastSignedEvidenceFingerprint") == receipt_fingerprint
                    and type(state.get("academicCountConfirmedOnDell")) is int
                )
                if prior_verified:
                    science = "BSA383_PREVIOUS_INDEPENDENT_READBACK_UNCHANGED"
                else:
                    science, actual_count, signed_head = _run_science_readback()
                    if signed is not None and actual_count < signed:
                        raise SafetyStop("BSA382_SIGNED_PROGRESS_REGRESSED")
                    signed = actual_count
                    state["academicCountConfirmedOnDell"] = actual_count
                    state["lastSignedHead"] = signed_head
                    state["lastSignedReadbackForCodeHead"] = head
                    state["lastSignedEvidenceFingerprint"] = receipt_fingerprint
                    state["lastDeepSignedReadbackAt"] = utcnow()
            else:
                science = evidence
            state.update({
                "state": "BSA382_ACTIVE_DETERMINISTIC_ENGINEERING_NO_CODEX",
                "lastHead": head, "lastCI": ci,
                "lastCodeVerification": code, "lastScience": science,
                "lastReviewedIntegration": reviewed,
                "nextAction": (
                    "TRANSFER_AND_INDEPENDENTLY_VERIFY_86_SIGNED_RECEIPTS"
                    if signed is None else
                    "REBUILD_ORIGINAL_SOURCE_OWNER_AT_CURRENT_GIT_HEAD_FOR_A88"
                    if state.get("lastSignedHead") != head else
                    "EXECUTE_EXACT_HEAD_SOURCE_BOUND_OWNER_ADMISSION_IF_ELIGIBLE"
                ),
                "unattendedModelCodingActive": False, "codexAllowed": False,
            })
            _write_next_work(head, code, science, signed)
            # Reviewed BSA384 deterministic repair: independently reprove the
            # original-source A88 science before attempting new-head admission.
            if signed is not None and evidence == "BSA382_SIGNED_OWNER_HISTORY_PRESENT":
                from scripts.bosla_dell115_autorepair import a88_preflight, RepairStop
                try:
                    state["a88OriginalSourcePreflight"] = a88_preflight(
                        current_head=head,
                        previous_signed_head=state.get("lastSignedHead"),
                        independently_signed_count=signed,
                        previous=state.get("a88OriginalSourcePreflight"),
                    )
                except RepairStop as exc:
                    # Quarantine only the proof step. Preserve independently
                    # verified previous receipts and keep other lanes working.
                    state["a88OriginalSourcePreflight"] = {
                        "status": exc.code, "academicAcceptanceAdvanced": False,
                        "publicationAuthorized": False,
                    }
            return state
        except SafetyStop as exc:
            state["state"] = exc.code
            state["lastErrorCode"] = exc.code
            state["unattendedModelCodingActive"] = False
            return state
        finally:
            state["lastFinishedAt"] = utcnow()
            _atomic_json(STATUS_DIR / "state.json", state)
            with (STATUS_DIR / "history.jsonl").open("a", encoding="utf8") as log:
                row = {k: state.get(k) for k in (
                    "cycle", "lastFinishedAt", "state", "lastHead",
                    "lastCodeVerification", "lastScience", "lastReviewedIntegration",
                    "academicCountConfirmedOnDell", "lastErrorCode"
                )}
                log.write(json.dumps(row, sort_keys=True) + "\n")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--once", action="store_true", required=True)
    args = ap.parse_args(argv)
    del args
    try:
        result = _one_cycle()
    except SafetyStop as exc:
        result = {"contract": "BSA382_DELL115_NO_CODEX", "state": exc.code,
                  "codexAllowed": False, "unattendedModelCodingActive": False}
    print(json.dumps(result, sort_keys=True))
    # CI running is an expected dependency, not a failed scheduler cycle.
    return 0 if result["state"] in (
        "BSA382_ACTIVE_DETERMINISTIC_ENGINEERING_NO_CODEX",
        "BSA382_EXACT_HOSTED_CI_RUNNING",
        "BSA382_EXACT_HOSTED_CI_NOT_YET_OBSERVED",
    ) else 2


if __name__ == "__main__":
    raise SystemExit(main())
