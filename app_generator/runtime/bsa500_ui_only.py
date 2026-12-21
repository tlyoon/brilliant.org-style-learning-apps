"""BSA500 owner opt-out and source-only UI engineering handoff.

A pause can only remove permission; it cannot grant execution, merge,
academic acceptance, or replay. A handoff is a reviewed source-edit context,
not a model prompt, Send, worker start, or automated browser action.
"""
from pathlib import Path

MARKER = Path("BoslaBSA483") / "ui-only-pause.json"
PAUSED = "BSA500_OWNER_UI_ONLY_CODEX_PAUSED"


def codex_paused(owner_state: Path) -> bool:
    """Any marker, including malformed content, pauses; access errors hold."""
    try:
        parent = owner_state / MARKER.parent
        if owner_state.is_symlink() or parent.is_symlink():
            return True
        (owner_state / MARKER).lstat()
    except FileNotFoundError:
        return False
    except OSError:
        return True
    return True


def prepare_reviewed_ui_handoff(*, root: Path, state_dir: Path, main: str,
                                count: int, open_prs: list, verify_head) -> dict:
    """Source-free, exact-head reviewed backlog context for an authorized UI.

    The caller verifies the genuine signed frontier, protected source and PR
    inventory. Unknown previous model results remain immutable. This routine
    creates only an idempotent local record, never a model invocation or claim.
    """
    from scripts import bosla_bsa496_technical_recovery_lane as technical
    from scripts import bosla_bsa498_verified_engineering_backlog as backlog
    from app_generator.runtime import bsa465_conditional_codex_invocation as gate
    owner = state_dir.parent
    result = {"status": "BSA500_UI_HANDOFF_HELD", "modelRequests": 0,
              "newCodeWorkerStarted": False, "newAcademicAdmissions": 0,
              "protectedMergeAuthorized": False, "studentPublicationAuthorized": False}
    if not codex_paused(owner):
        return {**result, "reason": "BSA500_UI_ONLY_MODE_NOT_ACTIVE"}
    if (not gate.MAIN40.fullmatch(str(main)) or type(count) is not int
            or not 0 <= count <= 429 or verify_head() is not True
            or type(open_prs) is not list or len(open_prs) > 1000
            or any(type(p) is not dict for p in open_prs)):
        raise ValueError("BSA500_UI_CONTEXT_UNVERIFIED")
    discovery = backlog.discover(root=root, state_dir=state_dir, main=main,
                                 count=count, verify_head=verify_head)
    directory = state_dir / gate.PROTECTED_CASE_DIR
    if directory.is_symlink():
        raise ValueError("BSA500_UNSAFE_CASE_DIRECTORY")
    paths = sorted(directory.glob("case-*.json"))
    if len(paths) > 256:
        raise ValueError("BSA500_UNBOUNDED_CASE_SCAN")
    open_tasks = {row["taskId"] for row in discovery["checks"] if row["status"] == "OPEN"}
    candidates = []
    seen = set()
    for path in paths:
        case = technical._read(path)
        digest = gate.sha(case)
        if path.name != "case-" + digest + ".json":
            raise ValueError("BSA500_TAMPERED_CASE_NAME")
        if (case.get("caseKind") != backlog.KIND
                or case.get("currentProtectedMainSha") != main
                or case.get("academicAcceptedBefore") != count
                or case.get("canonicalTaskId") not in open_tasks):
            continue
        backlog.reopen_case(owner, case, root, live=True)
        task = case["canonicalTaskId"]
        if task in seen:
            raise ValueError("BSA500_AMBIGUOUS_CURRENT_UI_OBJECTIVE")
        seen.add(task)
        if any(task in str(pr.get("title", "")) or digest in str(pr.get("title", ""))
               for pr in open_prs):
            continue
        if (case.get("requiresNewSourceCodePR") is not True
                or case.get("rawModelCodeMayExecute") is not False
                or case.get("newAcademicAdmissions") != 0
                or case.get("studentPublicationAuthorized") is not False):
            raise ValueError("BSA500_UI_CASE_SCOPE_UNVERIFIED")
        candidates.append((technical.candidate_rank(case), digest, case))
    if not candidates:
        return {**result, "status": "BSA500_UI_NO_OPEN_OBJECTIVE_WITHOUT_PENDING_PR",
                "discovery": discovery}
    _, digest, selected = min(candidates, key=lambda item: (item[0], item[1]))
    evidence = selected["engineeringBacklogEvidence"]
    packet = {
        "schemaVersion": 1, "kind": "BOSLA_REVIEWED_UI_SOURCE_EDIT_CONTEXT",
        "sourceMainSha": main, "taskId": selected["canonicalTaskId"],
        "caseSha256": digest, "technicalEvidenceSha256": selected["technicalEvidenceSha256"],
        "entry": evidence["entry"], "observation": evidence["observation"],
        "sourceSha256": evidence["sourceSha256"], "testSha256": evidence["testSha256"],
        "requiredUIModel": "GPT-6.2 Sol", "requiredReasoningEffort": "high",
        "modelSelectionVerified": False, "modelSendAuthorized": False,
        "priorUncertainSendMayReplay": False, "rawModelCodeMayExecute": False,
        "requiresIndependentCIAndProtectedRelease": True,
        "newAcademicAdmissions": 0, "studentPublicationAuthorized": False,
    }
    if verify_head() is not True or not codex_paused(owner):
        raise ValueError("BSA500_UI_CONTEXT_CHANGED")
    key = gate.sha(packet)
    dest = owner / "BoslaBSA500" / "handoffs" / ("ui-" + key + ".json")
    created = technical._put(dest, packet)
    return {**result, "status": ("BSA500_UI_SOURCE_CONTEXT_CREATED" if created
                                else "BSA500_UI_SOURCE_CONTEXT_REUSED"),
            "taskId": packet["taskId"], "caseSha256": digest,
            "handoffSha256": key, "modelSelectionVerified": False,
            "discovery": discovery}
