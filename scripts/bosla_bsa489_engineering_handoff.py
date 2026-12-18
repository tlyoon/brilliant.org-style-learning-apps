"""BSA489: durable BSA482 -> independent L3 engineering handoff.

This does NOT launch Codex, self-authorize a worker, create a scheduler, merge
a PR, sign science or publish. The consumer must independently verify current
main, real BSA483/BSA465 Send gates and global worker claims before any effect.
Unlike an always-repeated 'separate executor required' string, this creates
an immutable, deduplicated task for a separate authorized code executor.
"""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import re

from app_generator.runtime import bsa465_conditional_codex_invocation as gate

SHA40 = re.compile(r"[0-9a-f]{40}\Z")
SHA64 = re.compile(r"[0-9a-f]{64}\Z")
STAGEABLE = frozenset((gate.STATUS_DISABLED, gate.STATUS_READY))
MAX_CASE_BYTES = 12000


class HandoffHold(ValueError):
    """Missing or inconsistent source-bound handoff proof; no code dispatch."""


def _valid_case(source: dict, state_dir: Path) -> tuple[str, str, dict]:
    if type(source) is not dict or source.get("status") != "BSA482_L1_SOURCE_BOUND_TASK_SELECTED":
        raise HandoffHold("BSA489_UNVERIFIED_BSA482_SELECTION")
    main, plan = source.get("sourceMainSha"), source.get("decision")
    if type(plan) is not dict or type(main) is not str or not SHA40.fullmatch(main):
        raise HandoffHold("BSA489_INVALID_PROTECTED_SOURCE_HEAD")
    digest = plan.get("caseSha256")
    if (type(digest) is not str or not SHA64.fullmatch(digest)
            or plan.get("sourceMainSha") != main
            or plan.get("status") not in STAGEABLE
            or plan.get("codexLaunchPerformed") is not False
            or plan.get("newAcademicAdmissions") != 0
            or plan.get("studentPublicationAuthorized") is not False):
        raise HandoffHold("BSA489_UNTRUSTED_ENGINEERING_PLAN")
    folder = state_dir / gate.PROTECTED_CASE_DIR
    file = folder / ("case-" + digest + ".json")
    if (folder.is_symlink() or file.is_symlink() or not file.is_file()
            or not 0 < file.stat().st_size <= MAX_CASE_BYTES):
        raise HandoffHold("BSA489_SOURCE_CASE_MISSING_OR_UNSAFE")
    try:
        case = json.loads(file.read_text(encoding="utf8"))
    except (ValueError, OSError, UnicodeError) as exc:
        raise HandoffHold("BSA489_SOURCE_CASE_NOT_JSON") from exc
    if (type(case) is not dict or gate.sha(case) != digest
            or case.get("schemaVersion") != 1
            or case.get("dependencyClass") not in
                ("ENGINEERING_REPAIR_REQUIRED", "ENGINEERING_TRIAGE_REQUIRED")
            or case.get("newProviderCalls") != 0
            or case.get("currentProtectedMainSha") != main
            or case.get("requiresNewSourceCodePR") is not True
            or case.get("normalHandlerExecutionVerified") is not True
            or case.get("newAcademicAdmissions") != 0
            or case.get("studentPublicationAuthorized") is not False
            or case.get("rawModelCodeMayExecute") is not False):
        raise HandoffHold("BSA489_SOURCE_CASE_INCONSISTENT")
    if "caseKind" in case:
        from scripts import bosla_bsa496_technical_recovery_lane as technical
        try:
            technical.reopen_case(state_dir.parent, case)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise HandoffHold("BSA496_TECHNICAL_HANDOFF_UNVERIFIED") from exc
    return main, digest, case


def prepare(*, selected: dict, state_dir: Path,
            owner_state: Path) -> dict:
    """Write a one-time non-authorizing request for an independent worker.

    Never requeue this exact source-bound case on each 15-minute tick; preserve
    prior request even after a crash. A changed protected main requires a new
    independently verified case. Files are not executable instructions.
    """
    # BSA493: reuse the established BSA431/BSA432 recovery for an already
    # reserved Codex Send. An uncertain status is NOT a new task permission.
    # Independently reopen the immutable BSA460 case, then reconcile the
    # actual BSA465 claim. Never recreate a request or repeat that Send.
    plan = selected.get("decision") if type(selected) is dict else None
    if type(plan) is dict and plan.get("status") == gate.STATUS_UNCERTAIN:
        if (plan.get("nextAction") ==
                "RECONCILE_PREVIOUS_REVISION_SAME_CANONICAL_TASK"):
            verified = {
                **selected,
                "decision": {**plan, "status": gate.STATUS_DISABLED},
            }
            main, digest, current_case = _valid_case(verified, state_dir)
            from scripts import bosla_bsa494_cross_revision_task_reconciliation as cross
            try:
                evidence = cross.reconcile(
                    owner_state=owner_state, main_sha=main,
                    case_sha=digest,
                    root=Path(__file__).resolve().parents[1])
            except cross.CrossRevisionHold as exc:
                raise HandoffHold(
                    "BSA489_CROSS_HEAD_ORIGINAL_CLAIM_UNVERIFIED:"
                    + str(exc)[:110]) from exc
            if (evidence.get("status") != cross.SAME_TASK
                    or evidence.get("canonicalTaskId") !=
                        current_case.get("canonicalTaskId")
                    or evidence.get("mayReplayOriginalCase") is not False):
                raise HandoffHold("BSA489_CROSS_HEAD_QUARANTINE_NOT_PROVEN")
            return {
                "status": "BSA489_CROSS_HEAD_CANONICAL_TASK_DEFERRED_NO_RESEND",
                "sourceMainSha": main,
                "caseSha256": digest,
                "canonicalTaskId": current_case["canonicalTaskId"],
                "reconciliationSha256": evidence["reconciliationSha256"],
                "mayReplayOriginalCase": False,
                "newCodeWorkerStarted": False, "modelRequests": 0,
                "newAcademicAdmissions": 0,
            }
        if plan.get("nextAction") != "RECONCILE_ALREADY_RESERVED_CODEX_TASK":
            raise HandoffHold("BSA489_UNRELATED_UNCERTAIN_EXECUTION_UNVERIFIED")
        verified = {
            **selected,
            "decision": {**plan, "status": gate.STATUS_DISABLED},
        }
        main, digest, _case = _valid_case(verified, state_dir)
        from scripts.bosla_bsa493_historical_uncertain_codex_recovery import (
            reconcile as reconcile_old_codex_send,
        )
        evidence = reconcile_old_codex_send(
            owner_state=owner_state, case_sha=digest, main_sha=main)
        if evidence["status"] != "BSA493_AGED_UNCERTAIN_CODEX_DEFERRED_NO_RESEND":
            return {
                "status": "BSA489_PRIOR_CODEX_CLAIM_NOT_YET_RECONCILED",
                "reason": evidence["status"],
                "caseSha256": digest,
                "newCodeWorkerStarted": False, "modelRequests": 0,
                "newAcademicAdmissions": 0,
            }
        return {
            "status": "BSA489_PRIOR_CODEX_CLAIM_DEFERRED_NO_RESEND",
            "caseSha256": digest,
            "reconciliationSha256": evidence["reconciliationSha256"],
            "mayReplayOriginalCase": False,
            "newCodeWorkerStarted": False, "modelRequests": 0,
            "newAcademicAdmissions": 0,
        }
    main, digest, case = _valid_case(selected, state_dir)
    issue = case.get("observedRootCause")
    if (type(issue) is not str or not 1 <= len(issue) <= 128
            or any(ord(c) < 32 or ord(c) > 126 for c in issue)
            or any(c in issue for c in "\r\n\t{}<>\\\"'")):
        raise HandoffHold("BSA489_UNSAFE_FAILURE_ISSUE")
    record = {
        "schemaVersion": 1,
        "kind": "BSA489_INDEPENDENT_ENGINEERING_SOURCE_HANDOFF",
        "status": "BSA489_UNCONSUMED_SOURCE_BOUND_REPAIR_REQUEST",
        "protectedMainSha": main,
        "caseSha256": digest,
        "issue": issue,
        "scienceAcceptedBefore": case.get("academicAcceptedBefore"),
        "requiresIndependentWorkerAuthorization": True,
        "modelAuthorizationFromThisRecord": False,
        "protectedMergeAuthorized": False,
        "academicSigningAuthorized": False,
        "studentPublicationAuthorized": False,
        "newAcademicAdmissions": 0,
        "newProviderCalls": 0,
        "newScheduledTasks": 0,
    }
    if (type(record["scienceAcceptedBefore"]) is not int or
            not 0 <= record["scienceAcceptedBefore"] <= 429):
        raise HandoffHold("BSA489_UNVERIFIED_SIGNED_FRONTIER")
    canonical = gate.canonical(record)
    target = owner_state / "BoslaBSA489" / "requests"
    if (owner_state.is_symlink() or target.is_symlink()
            or target.parent.is_symlink()):
        raise HandoffHold("BSA489_UNSAFE_HANDOFF_STORAGE")
    target.mkdir(parents=True, exist_ok=True)
    path = target / ("request-" + sha256(canonical).hexdigest() + ".json")
    if path.is_symlink():
        raise HandoffHold("BSA489_UNSAFE_EXISTING_REQUEST")
    try:
        fd = os.open(path, os.O_CREAT | os.O_WRONLY | os.O_EXCL, 0o600)
    except FileExistsError:
        if (path.is_symlink() or not path.is_file()
                or path.stat().st_size != len(canonical)
                or path.read_bytes() != canonical):
            raise HandoffHold("BSA489_EXISTING_REQUEST_TAMPERED")
        return {"status": "BSA489_EXISTING_HANDOFF_REUSED",
                "requestSha256": sha256(canonical).hexdigest(),
                "newCodeWorkerStarted": False, "modelRequests": 0,
                "newAcademicAdmissions": 0}
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(canonical)
            f.flush()
            os.fsync(f.fileno())
    except BaseException:
        # Unknown partial write is never silently replayed as a fresh request.
        raise
    return {"status": "BSA489_SOURCE_BOUND_HANDOFF_CREATED",
            "requestSha256": sha256(canonical).hexdigest(),
            "newCodeWorkerStarted": False, "modelRequests": 0,
            "newAcademicAdmissions": 0}
