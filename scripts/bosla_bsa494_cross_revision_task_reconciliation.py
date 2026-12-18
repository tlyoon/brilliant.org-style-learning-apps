"""BSA494: keep immutable Codex Send identity stable across Git revisions.

A BSA460 case SHA includes currentProtectedMainSha. It is therefore a
*revision* identity, not a license to retry the same academic/engineering
task. Reopen every claimed source case, compare canonicalTaskId and source
provenance, and reuse BSA493's historical aged-uncertain no-replay journal.
This module can NEVER submit a model request, mutate a protected checkout,
delete prior evidence, sign science or create a new scheduler.
"""
from __future__ import annotations

from datetime import datetime
from hashlib import sha256
import os
from pathlib import Path
import re
import subprocess

from app_generator.runtime import bsa465_conditional_codex_invocation as gate
from app_generator.runtime.bsa449_headless_launch import no_console_subprocess_kwargs
from scripts import bosla_bsa489_engineering_handoff as handoff
from scripts import bosla_bsa493_historical_uncertain_codex_recovery as historical

SHA40 = re.compile(r"[0-9a-f]{40}\Z")
SHA64 = re.compile(r"[0-9a-f]{64}\Z")
MAX_PRIOR = 256
MAX_RECEIPT = 12000

SAME_TASK = "BSA494_SAME_CANONICAL_TASK_ACROSS_MAIN_NO_REPLAY"
DISTINCT_OK = "BSA494_DISTINCT_PRIOR_TASKS_RECONCILED"
NO_PRIOR = "BSA494_NO_PRIOR_CODEX_CLAIMS"
PRIOR_HOLD = "BSA494_PRIOR_CLAIM_STILL_UNCERTAIN_NO_SEND"


class CrossRevisionHold(ValueError):
    """Source/lineage/claim proof insufficient to classify task as distinct."""


def _case(owner_state: Path, main_sha: str, case_sha: str, root=None) -> dict:
    """Reopen original BSA460 SHA-pinned case via the existing BSA489 gate."""
    if (not SHA40.fullmatch(str(main_sha))
            or not SHA64.fullmatch(str(case_sha))):
        raise CrossRevisionHold("BSA494_INVALID_SOURCE_CASE_IDENTITY")
    selected = {
        "status": "BSA482_L1_SOURCE_BOUND_TASK_SELECTED",
        "sourceMainSha": main_sha,
        "decision": {
            "status": gate.STATUS_DISABLED, "sourceMainSha": main_sha,
            "caseSha256": case_sha, "codexLaunchPerformed": False,
            "newAcademicAdmissions": 0,
            "studentPublicationAuthorized": False,
        },
    }
    try:
        verified_main, digest, row = handoff._valid_case(
            selected, owner_state / "BoslaBSA400")
    except (ValueError, TypeError, KeyError, OSError) as exc:
        raise CrossRevisionHold("BSA494_IMMUTABLE_ORIGINAL_CASE_UNVERIFIED") from exc
    if verified_main != main_sha or digest != case_sha:
        raise CrossRevisionHold("BSA494_ORIGINAL_CASE_SOURCE_MISMATCH")
    if "caseKind" in row:
        from scripts import bosla_bsa496_technical_recovery_lane as technical
        try:
            technical.reopen_case(owner_state, row, root)
        except (OSError, ValueError, TypeError, KeyError) as exc:
            raise CrossRevisionHold("BSA496_TECHNICAL_PROVENANCE_MISSING") from exc
    else:
        for field in ("canonicalTaskId", "originalSourceSha256",
                      "frozenCandidateSha256", "sourceProofEvidenceSha256"):
            if not SHA64.fullmatch(str(row.get(field))):
                raise CrossRevisionHold("BSA494_STABLE_TASK_PROVENANCE_MISSING_" + field)
    if (row.get("noIdenticalRepairReplay") is not True
            or type(row.get("academicAcceptedBefore")) is not int
            or not 0 <= row["academicAcceptedBefore"] <= 429
            or type(row.get("observedRootCause")) is not str
            or not 1 <= len(row["observedRootCause"]) <= 128
            or row.get("requiresNewSourceCodePR") is not True
            or row.get("newAcademicAdmissions") != 0
            or row.get("newProviderCalls") != 0
            or row.get("studentPublicationAuthorized") is not False):
        raise CrossRevisionHold("BSA494_UNVERIFIED_SEMANTIC_TASK_CONTRACT")
    return row


def _semantic_match(current: dict, prior: dict) -> bool:
    """Never mistake a changed Git SHA for a different source-bound task."""
    same_id = current["canonicalTaskId"] == prior["canonicalTaskId"]
    if "caseKind" in current or "caseKind" in prior:
        # Both technical cases were independently reopened and have task
        # IDs derived solely from their allowlisted probe, not academic data.
        if current.get("caseKind") != prior.get("caseKind"):
            if same_id:
                raise CrossRevisionHold("BSA496_CROSS_DOMAIN_IDENTITY_COLLISION")
            return False
        # An identical probe remains the same task across HEAD, evidence and
        # frontier changes; this never authorizes an ambiguous replay.
        return same_id
    same_source = (
        current["originalSourceSha256"] == prior["originalSourceSha256"]
        and current["academicAcceptedBefore"] == prior["academicAcceptedBefore"]
    )
    if (same_source and
            current["frozenCandidateSha256"] != prior["frozenCandidateSha256"]):
        # A changed task name/issue/Codex claim MUST NOT hide reuse of the
        # same original scientific source with a new candidate. That needs
        # independent explicit source review, not an automatic retry.
        raise CrossRevisionHold(
            "BSA494_SAME_SCIENTIFIC_SOURCE_CHANGED_CANDIDATE_UNREVIEWED")
    if same_id:
        # An ID reused with changed content is not a new task; it is an
        # identity collision and requires independent source reconciliation.
        for field in ("originalSourceSha256", "frozenCandidateSha256",
                      "sourceProofEvidenceSha256", "observedRootCause",
                      "academicAcceptedBefore"):
            if current[field] != prior[field]:
                raise CrossRevisionHold("BSA494_CANONICAL_TASK_IDENTITY_COLLISION_" + field)
    # Neither an issue-string rename nor a changed canonicalTaskId may
    # reauthorize the same scientific source/candidate and frontier.
    return same_id or same_source


def _ancestry(root: Path, prior_main: str, current_main: str) -> bool:
    """Genuinely verify older revisions; never infer ancestry from SHA length."""
    if prior_main == current_main:
        return True
    if not root.is_dir() or root.is_symlink():
        raise CrossRevisionHold("BSA494_NATIVE_GIT_SOURCE_ROOT_UNVERIFIED")
    try:
        p = subprocess.run(
            ["git", "merge-base", "--is-ancestor", prior_main, current_main],
            cwd=root, capture_output=True, text=True, shell=False,
            timeout=25, **no_console_subprocess_kwargs())
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        raise CrossRevisionHold("BSA494_ANCESTRY_READBACK_UNAVAILABLE") from exc
    if p.returncode != 0:
        raise CrossRevisionHold("BSA494_PRIOR_CLAIM_NOT_ON_CURRENT_PROTECTED_ANCESTRY")
    return True


def inspect(*, owner_state: Path, main_sha: str, case_sha: str,
            root: Path | None = None, now: datetime | None = None,
            worker_alive: bool | None = None,
            ancestry_checker=None) -> dict:
    """Only source and process readback. No receipt creation or model Send.

    In production, ancestry comes from actual native Git. Injected process
    inventory/ancestry is available only for offline fault-injection tests.
    """
    if owner_state.is_symlink() or not SHA40.fullmatch(str(main_sha)):
        raise CrossRevisionHold("BSA494_UNTRUSTED_OWNER_OR_PROTECTED_MAIN")
    current = _case(owner_state, main_sha, case_sha, root)
    try:
        claims = gate.read_claims(owner_state)
    except (ValueError, OSError, TypeError) as exc:
        raise CrossRevisionHold("BSA494_TAMPERED_OR_UNVERIFIED_ORIGINAL_CLAIM_JOURNAL") from exc
    if len(claims) > MAX_PRIOR:
        raise CrossRevisionHold("BSA494_UNBOUNDED_PRIOR_CODEX_HISTORY")
    details = []
    for claim in claims:
        prior_main, prior_case = claim["mainSha"], claim["caseSha256"]
        source = _case(owner_state, prior_main, prior_case, root)
        if (claim.get("issue") != source["observedRootCause"]
                or claim.get("academicAcceptanceAuthorized") is not False
                or claim.get("studentPublicationAuthorized") is not False):
            raise CrossRevisionHold("BSA494_CLAIM_ORIGINAL_CASE_CONTRADICTION")
        same = _semantic_match(current, source)
        if not same:
            # Even an unrelated old unknown Send must have a verified
            # ancestor; otherwise a forked/stale worker may be active.
            if (root is None and ancestry_checker is None):
                raise CrossRevisionHold("BSA494_DISJOINT_SOURCE_ANCESTRY_REQUIRED")
            verify = _ancestry if ancestry_checker is None else ancestry_checker
            if verify(root, prior_main, main_sha) is not True:
                raise CrossRevisionHold("BSA494_UNVERIFIED_CROSS_HEAD_ANCESTRY")
        try:
            seen = historical.inspect(
                owner_state=owner_state, case_sha=prior_case,
                main_sha=prior_main, now=now, worker_alive=worker_alive)
        except (historical.UncertainSendHold, OSError, ValueError) as exc:
            raise CrossRevisionHold("BSA494_OLD_SEND_NOT_SAFELY_CLASSIFIABLE:"
                                    + str(exc)[:100]) from exc
        state = seen.get("status")
        age_qualified = state == "BSA493_AGED_UNCERTAIN_CODEX_DEFERRED_NO_RESEND"
        terminal_success = (
            state == "BSA493_ORIGINAL_SEND_ALREADY_HAS_TERMINAL_RECEIPT"
            and seen.get("terminalStatus") == "BSA465_CODEX_PROCESS_COMPLETED"
            and seen.get("modelRequestOutcomeCertain") is True)
        if terminal_success:
            # The older BSA493 report checks exit code and academic flags;
            # a separate *distinct* Send additionally needs the original
            # completed receipt's errorClass to be genuinely null.
            terminal = historical._file_json(
                owner_state / "BoslaBSA465" / "runs" /
                ("completed-" + gate.sha(claim) + ".json"))
            if (terminal.get("claimSha256") != gate.sha(claim)
                    or terminal.get("errorClass") is not None
                    or terminal.get("exitCode") != 0
                    or terminal.get("newAcademicAdmissions") != 0
                    or terminal.get("studentPublicationAuthorized") is not False):
                raise CrossRevisionHold(
                    "BSA494_PRIOR_TERMINAL_SUCCESS_PROOF_INCONSISTENT")
        if not (age_qualified or terminal_success):
            return {
                "status": PRIOR_HOLD,
                "sourceMainSha": main_sha, "caseSha256": case_sha,
                "priorCaseSha256": prior_case, "priorMainSha": prior_main,
                "reason": str(state)[:110],
                "mayReplayOriginalCase": False,
                "newModelRequests": 0,
                "newCodeWorkerStarted": False,
            }
        details.append({
            "priorMainSha": prior_main,
            "priorCaseSha256": prior_case,
            "priorClaimSha256": gate.sha(claim),
            "priorCanonicalTaskId": source["canonicalTaskId"],
            "sameSemanticTask": same,
            "originalOutcomeStatus": state,
            "originalOutcomeStillUncertain": age_qualified,
        })
    matching = [p for p in details if p["sameSemanticTask"]]
    return {
        "status": SAME_TASK if matching else (DISTINCT_OK if details else NO_PRIOR),
        "sourceMainSha": main_sha,
        "caseSha256": case_sha,
        "canonicalTaskId": current["canonicalTaskId"],
        "originalSourceSha256": current["originalSourceSha256"],
        "frozenCandidateSha256": current["frozenCandidateSha256"],
        "priorClaims": details,
        "sameTaskPriorClaims": len(matching),
        "mayReplayOriginalCase": False,
        "maySelectDifferentSourceBoundTask": bool(matching),
        "newModelRequests": 0,
        "newCodeWorkerStarted": False,
        "newAcademicAdmissions": 0,
        "studentPublicationAuthorized": False,
        "protectedMergeAuthorized": False,
        "newScheduledTasks": 0,
    }


def reconcile(*, owner_state: Path, main_sha: str, case_sha: str,
              root: Path | None = None, now: datetime | None = None,
              worker_alive: bool | None = None,
              ancestry_checker=None) -> dict:
    """Record one no-replay same-task classification, leave all claims intact."""
    fact = inspect(
        owner_state=owner_state, main_sha=main_sha, case_sha=case_sha,
        root=root, now=now, worker_alive=worker_alive,
        ancestry_checker=ancestry_checker)
    if fact["status"] not in (SAME_TASK, DISTINCT_OK, NO_PRIOR):
        return fact
    for previous in fact["priorClaims"]:
        if previous["originalOutcomeStillUncertain"]:
            evidence = historical.reconcile(
                owner_state=owner_state,
                case_sha=previous["priorCaseSha256"],
                main_sha=previous["priorMainSha"],
                now=now, worker_alive=worker_alive)
            if (evidence.get("status") !=
                    "BSA493_AGED_UNCERTAIN_CODEX_DEFERRED_NO_RESEND"
                    or evidence.get("claimSha256") !=
                       previous["priorClaimSha256"]
                    or evidence.get("mayReplayOriginalCase") is not False):
                raise CrossRevisionHold("BSA494_HISTORICAL_DEFERRAL_CHANGED")
    if fact["status"] != SAME_TASK:
        return fact
    directory = owner_state / "BoslaBSA494" / "reconciled"
    if directory.is_symlink() or directory.parent.is_symlink():
        raise CrossRevisionHold("BSA494_UNSAFE_OWNER_RECONCILIATION_DIR")
    directory.mkdir(parents=True, exist_ok=True)
    file = directory / ("task-" + case_sha + ".json")
    if file.is_symlink():
        raise CrossRevisionHold("BSA494_TAMPERED_RECONCILIATION_SYMLINK")
    raw = gate.canonical(fact)
    if len(raw) > MAX_RECEIPT:
        raise CrossRevisionHold("BSA494_UNBOUNDED_RECONCILIATION")
    try:
        fd = os.open(file, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        if (not file.is_file() or file.stat().st_size != len(raw)
                or file.read_bytes() != raw):
            raise CrossRevisionHold("BSA494_RECONCILIATION_PROOF_CHANGED")
        return {**fact, "reconciliationReused": True,
                "reconciliationSha256": sha256(raw).hexdigest()}
    with os.fdopen(fd, "wb") as handle:
        handle.write(raw)
        handle.flush()
        os.fsync(handle.fileno())
    return {**fact, "reconciliationReused": False,
            "reconciliationSha256": sha256(raw).hexdigest()}
