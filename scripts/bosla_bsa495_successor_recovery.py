"""Select a real independent successor after BSA494 quarantine.

Crucially, a deferred A107 is NOT a new model task. This selector only
reuses existing immutable current-head cases, reopens the signed frontier
and the original BSA494 disposition, and sends the candidate through the
existing BSA465 decision and BSA489 consumer. It creates no case or claim.
"""
from pathlib import Path

from app_generator.runtime import bsa465_conditional_codex_invocation as gate


def find_successor(*, root: Path, state_dir: Path, report: dict, plan: dict,
                   decide, read, cross=None, signed_read=None) -> tuple[dict, dict]:
    """Bounded scan, preserve an existing handoff or choose one verified case."""
    info = {"status": "BSA495_SUCCESSOR_NOT_REQUIRED", "newCodeWorkerStarted": False,
            "newModelRequests": 0, "newAcademicAdmissions": 0,
            "studentPublicationAuthorized": False}
    if (plan.get("status") != gate.STATUS_UNCERTAIN
            or plan.get("nextAction") != "RECONCILE_PREVIOUS_REVISION_SAME_CANONICAL_TASK"):
        return plan, info
    main, old = plan.get("sourceMainSha"), plan.get("caseSha256")
    count = report.get("scientificAccepted")
    owner = state_dir.parent
    if (not gate.MAIN40.fullmatch(str(main)) or not gate.SHA64.fullmatch(str(old))
            or report.get("currentMainSha") != main or type(count) is not int
            or not 0 <= count <= 429):
        raise ValueError("BSA495_UNVERIFIED_SUCCESSOR_SCOPE")
    path = owner / "BoslaBSA494" / "reconciled" / ("task-" + old + ".json")
    if any(p.is_symlink() for p in (owner, state_dir, path, path.parent, path.parent.parent)):
        raise ValueError("BSA495_UNSAFE_SUCCESSOR_RECEIPT")
    if not path.is_file():
        return plan, {**info, "status": "BSA495_COMPLETE_ORIGINAL_NO_REPLAY_RECONCILIATION"}
    if cross is None:
        from scripts import bosla_bsa494_cross_revision_task_reconciliation as cross
    fact = cross.inspect(owner_state=owner, main_sha=main, case_sha=old, root=root)
    if (fact.get("status") != cross.SAME_TASK
            or fact.get("canonicalTaskId") != plan.get("canonicalTaskId")
            or fact.get("mayReplayOriginalCase") is not False
            or fact.get("maySelectDifferentSourceBoundTask") is not True
            or gate.canonical(read(path, limit=12000)) != gate.canonical(fact)):
        raise ValueError("BSA495_ORIGINAL_NO_REPLAY_PROOF_CHANGED")
    if signed_read is None:
        from scripts.bosla_bsa411_unsigned_science_preflight import (
            independently_reopen_latest_signed_stage as signed_read,
        )
    signed = signed_read(owner / "BoslaV3ReviewYoga6")
    if type(signed.get("verifiedCount")) is not int or signed["verifiedCount"] != count:
        raise ValueError("BSA495_SIGNED_FRONTIER_CHANGED")
    directory = state_dir / gate.PROTECTED_CASE_DIR
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError("BSA495_ORIGINAL_CASE_DIRECTORY_UNAVAILABLE")
    paths = sorted(directory.glob("case-*.json"))
    if len(paths) > 256:
        raise ValueError("BSA495_UNBOUNDED_CASE_SCAN")
    requests = owner / "BoslaBSA489" / "requests"
    if requests.is_symlink() or requests.parent.is_symlink():
        raise ValueError("BSA495_UNSAFE_REQUEST_DIRECTORY")
    current = []
    if requests.is_dir():
        request_paths = sorted(requests.glob("request-*.json"))
        if len(request_paths) > 256:
            raise ValueError("BSA495_UNBOUNDED_EXISTING_REQUESTS")
        for rp in request_paths:
            request = read(rp, limit=12000)
            if rp.name != "request-" + gate.sha(request) + ".json":
                raise ValueError("BSA495_TAMPERED_EXISTING_HANDOFF")
            if request.get("protectedMainSha") == main:
                current.append(request.get("caseSha256"))
    if len(current) > 1:
        return plan, {**info, "status": "BSA495_MULTIPLE_EXISTING_HANDOFFS_REQUIRE_RECONCILIATION"}
    eligible = []
    for candidate_path in paths:
        candidate = read(candidate_path, limit=12000)
        digest = gate.sha(candidate)
        if candidate_path.name != "case-" + digest + ".json":
            raise ValueError("BSA495_TAMPERED_SUCCESSOR_CASE")
        if (digest == old or candidate.get("currentProtectedMainSha") != main
                or candidate.get("academicAcceptedBefore") != count
                or candidate.get("requiresNewSourceCodePR") is not True
                or candidate.get("dependencyClass") not in (
                    "ENGINEERING_REPAIR_REQUIRED", "ENGINEERING_TRIAGE_REQUIRED")):
            continue
        if current and digest != current[0]:
            continue
        repair = {"casePath": str(candidate_path), "caseSha256": digest,
                  "cause": candidate.get("observedRootCause"),
                  "normalRegisteredHandlerExecuted": candidate.get("normalHandlerExecutionVerified"),
                  "engineeringTaskPrepared": True,
                  "dependencyClass": candidate["dependencyClass"],
                  "newAcademicAdmissions": 0, "studentPublicationAuthorized": False}
        gate._verified_case(state_dir, repair, main, count)
        if candidate.get("normalHandlerExecutionVerified") is not True:
            continue
        # BSA494 verifies stable identity, source/candidate/proof and actual
        # ancestry. Same-source renaming, collisions and stale claims remain
        # quarantined. Never turn them into new worker claims.
        disposition = cross.inspect(owner_state=owner, main_sha=main,
                                    case_sha=digest, root=root)
        if disposition.get("status") != cross.DISTINCT_OK:
            continue
        decision = decide({**report, "automaticStructuralRepair": repair})
        if (decision.get("caseSha256") == digest
                and decision.get("sourceMainSha") == main
                and decision.get("status") in (gate.STATUS_DISABLED, gate.STATUS_READY)
                and decision.get("codexLaunchPerformed") is False
                and decision.get("newAcademicAdmissions") == 0
                and decision.get("studentPublicationAuthorized") is False):
            from scripts import bosla_bsa496_technical_recovery_lane as technical
            eligible.append((technical.candidate_rank(candidate), decision))
    # BSA490 still expects a single current request; do not stage competing
    # work. Preserve unrelated integration and authorization holds.
    if not eligible:
        return plan, {**info, "status": "BSA495_NO_DISTINCT_VERIFIED_SUCCESSOR",
                      "verifiedDistinctCandidates": 0,
                      "originalCaseSha256": old}
    # Every member already passed the real selector; stable case digest is
    # a deterministic tie-break, not permission or an extra model request.
    # A previously staged single handoff pins the same choice on restart.
    selected = min(eligible, key=lambda item: (item[0], item[1]["caseSha256"]))[1]
    return selected, {**info, "status": "BSA495_DISTINCT_SUCCESSOR_SELECTED",
                      "originalCaseSha256": old,
                      "successorCaseSha256": selected["caseSha256"],
                      "verifiedDistinctCandidates": len(eligible)}
