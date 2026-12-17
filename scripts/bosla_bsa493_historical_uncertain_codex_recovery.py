"""BSA493 — reuse BSA431/BSA432 immutable uncertain-Send recovery for Codex.

A write-ahead outcome with no terminal receipt is genuinely UNKNOWN even if
the log is empty. This module does NOT clear, rewrite, retry or declare that
Codex was never called. It verifies the original BSA465 claim, outcome, live
same-case worker inventory and age, then creates exactly one deduplicated,
non-authorizing deferral receipt. A separate source-bound task may subsequently
be selected by the already registered engineering-recovery mechanism.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re

from app_generator.runtime import bsa465_conditional_codex_invocation as gate

SHA40 = re.compile(r"[0-9a-f]{40}\Z")
SHA64 = re.compile(r"[0-9a-f]{64}\Z")
MIN_AGE = timedelta(minutes=20)
MAX_LOCAL_BYTES = 4000
MAX_CODEX_LOG_BYTES = 20_000_000


class UncertainSendHold(ValueError):
    """Evidence is inconsistent or too recent to defer even disjoint work."""


def _file_json(path: Path) -> dict:
    if (path.is_symlink() or not path.is_file()
            or not 0 < path.stat().st_size <= MAX_LOCAL_BYTES):
        raise UncertainSendHold("BSA493_UNSAFE_OR_MISSING_IMMUTABLE_RECEIPT")
    try:
        row = json.loads(path.read_text(encoding="utf8"))
    except (OSError, ValueError, UnicodeError) as exc:
        raise UncertainSendHold("BSA493_IMMUTABLE_RECEIPT_UNREADABLE") from exc
    if type(row) is not dict:
        raise UncertainSendHold("BSA493_IMMUTABLE_RECEIPT_NOT_OBJECT")
    return row


def _native_running_codex(worktree: Path) -> bool:
    """Do not let a stale model status mask a still-live actual worker.

    psutil is an optional dependency in portable CI, but its absence on a
    real host must NEVER be interpreted as proof that no Codex process runs.
    """
    try:
        import psutil
    except ImportError as exc:
        raise UncertainSendHold("BSA493_PROCESS_INVENTORY_UNAVAILABLE") from exc
    for process in psutil.process_iter(["pid", "cmdline"]):
        try:
            args = process.info["cmdline"] or []
            if ("codex.js" in " ".join(args)
                    and "exec" in args and "-C" in args):
                index = args.index("-C") + 1
                if index < len(args) and Path(args[index]).resolve() == worktree.resolve():
                    return True
        except (psutil.Error, OSError, ValueError, RuntimeError) as exc:
            raise UncertainSendHold("BSA493_NATIVE_CODEX_LIVENESS_UNKNOWN") from exc
    return False


def inspect(*, owner_state: Path, case_sha: str, main_sha: str,
            now: datetime | None = None, worker_alive: bool | None = None) -> dict:
    """Source/policy-bound *read-only* result; no provider calls or writes.

    Worker liveness must come from an actual owner native inventory, except
    when an offline adversarial test explicitly injects a measured boolean.
    """
    if (not SHA64.fullmatch(str(case_sha))
            or not SHA40.fullmatch(str(main_sha))
            or owner_state.is_symlink()):
        raise UncertainSendHold("BSA493_INVALID_CASE_MAIN_OR_PRIVATE_ROOT")
    timestamp = datetime.now(timezone.utc) if now is None else now
    if (not isinstance(timestamp, datetime) or timestamp.tzinfo is None
            or timestamp.utcoffset() is None):
        raise UncertainSendHold("BSA493_UNTRUSTED_CURRENT_TIME")
    try:
        claims = gate.read_claims(owner_state)
    except (ValueError, OSError) as exc:
        raise UncertainSendHold("BSA493_ORIGINAL_CLAIM_UNVERIFIED") from exc
    matching = [c for c in claims if c.get("caseSha256") == case_sha
                and c.get("mainSha") == main_sha]
    if not matching:
        if any(c.get("caseSha256") == case_sha for c in claims):
            raise UncertainSendHold("BSA493_ORIGINAL_CASE_HEAD_MISMATCH")
        return {
            "status": "BSA493_NO_ORIGINAL_CASE_CLAIM",
            "caseSha256": case_sha, "sourceMainSha": main_sha,
            "modelRequestOutcomeCertain": False,
            "mayReplayOriginalCase": False, "newModelRequests": 0,
        }
    if len(matching) != 1:
        raise UncertainSendHold("BSA493_MULTIPLE_ORIGINAL_CASE_CLAIMS")
    claim = matching[0]
    # BSA465's canonical original-file SHA is the claim identity. This
    # timestamp is NOT a retry window; age only permits unrelated work.
    digest = gate.sha(claim)
    claim_path = owner_state / gate.CLAIM_DIR / ("claim-" + digest + ".json")
    if _file_json(claim_path) != claim:
        raise UncertainSendHold("BSA493_ORIGINAL_CLAIM_CHANGED")
    try:
        started = datetime.fromisoformat(claim["createdAtUtc"].replace("Z", "+00:00"))
    except (ValueError, TypeError, KeyError) as exc:
        raise UncertainSendHold("BSA493_MISSING_ORIGINAL_SEND_TIMESTAMP") from exc
    if started.tzinfo is None or started > timestamp:
        raise UncertainSendHold("BSA493_FUTURE_OR_NAIVE_SEND_TIMESTAMP")
    runs = owner_state / "BoslaBSA465" / "runs"
    if runs.is_symlink():
        raise UncertainSendHold("BSA493_UNSAFE_CODEX_RUNS_DIRECTORY")
    journal = _file_json(runs / ("outcome-" + digest + ".json"))
    if (journal.get("status") != "BSA465_CODEX_RESULT_MAY_BE_UNKNOWN"
            or journal.get("claimSha256") != digest
            or journal.get("exitCode") is not None
            or journal.get("newAcademicAdmissions") != 0
            or journal.get("studentPublicationAuthorized") is not False):
        raise UncertainSendHold("BSA493_ORIGINAL_OUTCOME_JOURNAL_CHANGED")
    completed = runs / ("completed-" + digest + ".json")
    terminal_unknown = False
    terminal_error = None
    if completed.exists() or completed.is_symlink():
        receipt = _file_json(completed)
        if (receipt.get("claimSha256") != digest
                or receipt.get("status") not in
                ("BSA465_CODEX_PROCESS_COMPLETED",
                 "BSA465_CODEX_PROCESS_FAILED_OR_UNCERTAIN")
                or receipt.get("newAcademicAdmissions") != 0
                or receipt.get("studentPublicationAuthorized") is not False):
            raise UncertainSendHold("BSA493_TERMINAL_RECEIPT_TAMPERED")
        if (receipt["status"] == "BSA465_CODEX_PROCESS_FAILED_OR_UNCERTAIN"
                and receipt.get("exitCode") is None):
            # The BSA465 post-reservation handler may now record a
            # terminal *failed/uncertain* receipt after an exception.
            # It is still an UNKNOWN Send and must obey the same BSA431
            # age and no-active-worker rule, never a new-send permit.
            terminal_unknown = True
            terminal_error = receipt.get("errorClass")
        else:
            return {
                "status": "BSA493_ORIGINAL_SEND_ALREADY_HAS_TERMINAL_RECEIPT",
                "caseSha256": case_sha, "sourceMainSha": main_sha,
                "claimSha256": digest, "terminalStatus": receipt["status"],
                "modelRequestOutcomeCertain": receipt["exitCode"] == 0,
                "mayReplayOriginalCase": False, "newModelRequests": 0,
            }
    worktree = (owner_state / "BoslaBSA465" / "worktrees" /
                ("case-" + case_sha))
    active = (_native_running_codex(worktree)
              if worker_alive is None else worker_alive)
    if type(active) is not bool:
        raise UncertainSendHold("BSA493_WORKER_INVENTORY_UNTRUSTED")
    if active:
        return {
            "status": "BSA493_ORIGINAL_CODEX_PROCESS_STILL_ACTIVE",
            "caseSha256": case_sha, "sourceMainSha": main_sha,
            "claimSha256": digest, "modelRequestOutcomeCertain": False,
            "mayReplayOriginalCase": False, "newModelRequests": 0,
        }
    if timestamp - started < MIN_AGE:
        return {
            "status": "BSA493_ORIGINAL_OUTCOME_TOO_RECENT_TO_DEFER",
            "caseSha256": case_sha, "sourceMainSha": main_sha,
            "claimSha256": digest, "modelRequestOutcomeCertain": False,
            "mayReplayOriginalCase": False, "newModelRequests": 0,
        }
    logfile = runs / ("codex-" + digest + ".log")
    if (logfile.is_symlink() or not logfile.is_file()
            or logfile.stat().st_size > MAX_CODEX_LOG_BYTES):
        raise UncertainSendHold("BSA493_CODEX_LOG_MISSING_OR_UNSAFE")
    summary = runs / ("codex-" + digest + "-summary.txt")
    if summary.is_symlink():
        raise UncertainSendHold("BSA493_SUMMARY_IS_SYMLINK")
    # Log size is only forensic context, NEVER proof that a model Send was
    # or was not performed. Preserve original logs and worktree unchanged.
    return {
        "status": "BSA493_AGED_UNCERTAIN_CODEX_DEFERRED_NO_RESEND",
        "caseSha256": case_sha, "sourceMainSha": main_sha,
        "claimSha256": digest,
        "originalCreatedAtUtc": claim["createdAtUtc"],
        "journalStatus": journal["status"],
        "terminalUnknownRecorded": terminal_unknown,
        "terminalErrorClass": terminal_error,
        "logBytes": logfile.stat().st_size,
        "summaryExists": summary.is_file(),
        "originalOutcomeStillUncertain": True,
        "modelRequestOutcomeCertain": False,
        "mayReplayOriginalCase": False,
        "maySelectDifferentSourceBoundTask": True,
        "independentTechnicalReviewRequired": True,
        "studentPublicationAuthorized": False,
        "newAcademicAdmissions": 0,
        "newModelRequests": 0,
    }


def reconcile(*, owner_state: Path, case_sha: str, main_sha: str,
              now: datetime | None = None,
              worker_alive: bool | None = None) -> dict:
    """Deduplicate one BSA431-style age-qualified deferral without replay."""
    observation = inspect(
        owner_state=owner_state, case_sha=case_sha, main_sha=main_sha,
        now=now, worker_alive=worker_alive)
    if observation["status"] != "BSA493_AGED_UNCERTAIN_CODEX_DEFERRED_NO_RESEND":
        return observation
    # No changing clock or liveness facts are included in the stored record:
    # exactly one immutable receipt can be reconstructed on every tick.
    stable = dict(observation)
    encoded = gate.canonical(stable)
    digest = sha256(encoded).hexdigest()
    folder = owner_state / "BoslaBSA493" / "reconciled"
    if (folder.is_symlink() or folder.parent.is_symlink()):
        raise UncertainSendHold("BSA493_UNSAFE_RECONCILIATION_STORAGE")
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / ("reconciliation-" + observation["claimSha256"] + ".json")
    if path.is_symlink():
        raise UncertainSendHold("BSA493_RECONCILIATION_IS_SYMLINK")
    try:
        fd = os.open(path, os.O_CREAT | os.O_WRONLY | os.O_EXCL, 0o600)
    except FileExistsError:
        existing = _file_json(path)
        if existing != stable:
            # A changed post-attempt log/summary is new forensic evidence.
            # Never silently reuse an older receipt as if nothing changed.
            raise UncertainSendHold("BSA493_PRIOR_RECONCILIATION_TAMPERED")
        return {
            **existing, "reconciliationReused": True,
            "reconciliationSha256": gate.sha(existing),
        }
    with os.fdopen(fd, "wb") as file:
        file.write(encoded)
        file.flush()
        os.fsync(file.fileno())
    return {
        **stable, "reconciliationReused": False,
        "reconciliationSha256": digest,
    }
