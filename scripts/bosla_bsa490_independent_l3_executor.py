"""BSA490: independent one-shot L3 consumer, not a BSA400 Codex grant.

Only an already running separately authorized owner-context pythonw process
may invoke this. It reopens the original BSA489/BSA460 source case and live
BSA485 master, requires BSA488 no-Send physical preflight, creates an atomic
cross-host GitHub claim and an isolated clean worktree, then performs at most
ONE monitored first Codex Send through BSA465. A model output is only a code
proposal: no PR approval, protected merge, science signing or publication.
There is no recursion into BSA449/BSA400, no new scheduler, and no replay.
"""
from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile

from app_generator.runtime import bsa465_conditional_codex_invocation as selector
from app_generator.runtime.bsa449_headless_launch import (
    run_captured_without_console,
)
from scripts import bosla_bsa483_engineering_role_gate as role
from scripts import bosla_bsa489_engineering_handoff as handoff
from scripts import bosla_portable_development_governor as governor

REPO = "tlyoon/brilliant.org-style-learning-apps"
SHA40 = re.compile(r"[0-9a-f]{40}\Z")
SHA64 = re.compile(r"[0-9a-f]{64}\Z")
MAX_REQUESTS = 256


class L3ConsumeHold(ValueError):
    """No independent authority or sufficient live evidence for any model Send."""


def _safe_json(path: Path, limit: int = 12000) -> dict:
    if (path.is_symlink() or not path.is_file()
            or not 0 < path.stat().st_size <= limit):
        raise L3ConsumeHold("BSA490_MISSING_OR_UNSAFE_SOURCE_RECEIPT")
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError, UnicodeError) as exc:
        raise L3ConsumeHold("BSA490_MALFORMED_SOURCE_RECEIPT") from exc
    if type(value) is not dict:
        raise L3ConsumeHold("BSA490_NONOBJECT_SOURCE_RECEIPT")
    return value


def original_request(*, owner_state: Path, main_sha: str,
                     state_dir: Path) -> tuple[dict, dict]:
    """Reopen canonical BSA489 request AND its separately hashed BSA460 case."""
    if not SHA40.fullmatch(str(main_sha)):
        raise L3ConsumeHold("BSA490_INVALID_PROTECTED_MAIN")
    directory = owner_state / "BoslaBSA489" / "requests"
    if directory.is_symlink() or not directory.is_dir():
        raise L3ConsumeHold("BSA490_NO_GENUINE_ENGINEERING_HANDOFF")
    paths = list(directory.glob("request-*.json"))
    if len(paths) > MAX_REQUESTS:
        raise L3ConsumeHold("BSA490_UNBOUNDED_ENGINEERING_REQUESTS")
    matched = []
    for path in paths:
        request = _safe_json(path)
        raw = selector.canonical(request)
        if path.name != "request-" + sha256(raw).hexdigest() + ".json":
            raise L3ConsumeHold("BSA490_TAMPERED_IMMUTABLE_REQUEST")
        if request.get("protectedMainSha") != main_sha:
            continue
        if (request.get("kind") != "BSA489_INDEPENDENT_ENGINEERING_SOURCE_HANDOFF"
                or request.get("status") != "BSA489_UNCONSUMED_SOURCE_BOUND_REPAIR_REQUEST"
                or request.get("schemaVersion") != 1
                or request.get("requiresIndependentWorkerAuthorization") is not True
                or request.get("modelAuthorizationFromThisRecord") is not False
                or request.get("protectedMergeAuthorized") is not False
                or request.get("academicSigningAuthorized") is not False
                or request.get("studentPublicationAuthorized") is not False
                or request.get("newAcademicAdmissions") != 0
                or request.get("newProviderCalls") != 0
                or request.get("newScheduledTasks") != 0):
            raise L3ConsumeHold("BSA490_HANDOFF_CANNOT_AUTHORIZE_EXECUTION")
        # Reopen original case through BSA489's independent pin verification.
        selected = {
            "status": "BSA482_L1_SOURCE_BOUND_TASK_SELECTED",
            "sourceMainSha": main_sha,
            "decision": {
                "status": selector.STATUS_DISABLED,
                "sourceMainSha": main_sha,
                "caseSha256": request.get("caseSha256"),
                "codexLaunchPerformed": False, "newAcademicAdmissions": 0,
                "studentPublicationAuthorized": False,
            },
        }
        try:
            actual, digest, case = handoff._valid_case(selected, state_dir)
        except (ValueError, TypeError, KeyError) as exc:
            raise L3ConsumeHold("BSA490_ORIGINAL_CASE_NOT_REOPENED") from exc
        if (actual != main_sha or digest != request.get("caseSha256")
                or request.get("issue") != case.get("observedRootCause")
                or request.get("scienceAcceptedBefore") != case.get(
                    "academicAcceptedBefore")):
            raise L3ConsumeHold("BSA490_REQUEST_CASE_MISMATCH")
        matched.append((request, case))
    if len(matched) != 1:
        raise L3ConsumeHold("BSA490_CURRENT_REQUEST_COUNT_" + str(len(matched)))
    return matched[0]


def first_send_eligibility(*, root: Path, owner_state: Path, main_sha: str,
                           master: dict, original: dict,
                           no_send: dict, verified_workers: dict,
                           now: datetime) -> dict:
    """First Send needs physical PREflight; real Send witness comes DURING Send.

    The existing BSA483 post-Send witness gate remains intact for further
    sends, and this pilot is limited to one source-bound case with a global
    GitHub claim and BSA465's local immutable reservation.
    """
    scope = role.verified_source_scope(root)
    if (scope.get("l3SourceDevelopmentAuthorized") is not True
            or scope.get("l2CodexAllowed") is not False
            or scope.get("protectedMergeAuthorized") is not False
            or not isinstance(now, datetime) or now.tzinfo is None
            or now.utcoffset() is None
            or type(master) is not dict
            or master.get("contractVerificationMode") != role.MASTER_STATUS
            or master.get("remoteFreshnessVerifiedThisCycle") is not True):
        raise L3ConsumeHold("BSA490_FRESH_L3_SOURCE_AND_MASTER_REQUIRED")
    if (type(original) is not dict
            or original.get("protectedMainSha") != main_sha
            or original.get("requiresIndependentWorkerAuthorization") is not True):
        raise L3ConsumeHold("BSA490_UNVERIFIED_SOURCE_HANDOFF")
    from scripts import bosla_bsa488_native_quiet_preflight as no_send_gate
    if (type(no_send) is not dict
            or no_send.get("status") != "BSA488_NO_SEND_HOST_OBSERVED"
            or no_send.get("sourceMainSha") != main_sha
            or no_send.get("noSendInputDesktopObserved") is not True
            or no_send.get("independentWitnessVerified") is not False
            or no_send.get("modelSendAuthorized") is not False
            or no_send.get("modelRequests") != 0
            or no_send.get("nodeSha256") != no_send_gate.NODE_SHA
            or no_send.get("codexJsSha256") != no_send_gate.CODEX_SHA
            or no_send.get("reason") != "BSA488_SEPARATE_REAL_SEND_WITNESS_REQUIRED"):
        raise L3ConsumeHold("BSA490_REAL_BSA488_NO_SEND_PREFLIGHT_REQUIRED")
    if (type(verified_workers) is not dict
            or verified_workers.get("activeCodeWorkerCount") != 0
            or verified_workers.get("otherUncertainSends") is not False):
        raise L3ConsumeHold("BSA490_UNCERTAIN_OR_ACTIVE_CODE_WORKER")
    _prior_claims_reconciled(
        owner_state, original["caseSha256"],
        current_main=main_sha, source_root=root)
    return {
        "status": "BSA490_ONE_MONITORED_FIRST_SEND_ELIGIBLE",
        "sourceMainSha": main_sha,
        "caseSha256": original["caseSha256"],
        "independentWitnessVerified": False,
        "actualModelSendNotYetAttempted": True,
        "globalGitHubClaimRequired": True,
        "newAcademicAdmissions": 0,
        "protectedMergeAuthorized": False,
        "studentPublicationAuthorized": False,
    }


def _prior_claims_reconciled(
        owner_state: Path, case_sha: str, *,
        current_main: str | None = None, source_root: Path | None = None) -> None:
    """Quarantine a task across Git revisions, not only one case SHA.

    The original two-argument fail-closed path remains for older diagnostic
    callers. Production always supplies exact verified current_main/root.
    """
    if current_main is not None or source_root is not None:
        if current_main is None or source_root is None:
            raise L3ConsumeHold("BSA494_CROSS_REVISION_SOURCE_SCOPE_MISSING")
        from scripts import bosla_bsa494_cross_revision_task_reconciliation as cross
        try:
            evidence = cross.reconcile(
                owner_state=owner_state, main_sha=current_main,
                case_sha=case_sha, root=source_root)
        except cross.CrossRevisionHold as exc:
            raise L3ConsumeHold(
                "BSA490_PRIOR_OWNER_CODEX_CLAIM_REQUIRES_RECONCILIATION:"
                + str(exc)[:105]) from exc
        if evidence.get("status") == cross.SAME_TASK:
            raise L3ConsumeHold(
                "BSA494_SAME_CANONICAL_TASK_ACROSS_MAIN_NO_REPLAY")
        if evidence.get("status") in (cross.DISTINCT_OK, cross.NO_PRIOR):
            return
        raise L3ConsumeHold(
            "BSA494_PRIOR_CLAIM_STILL_UNCERTAIN_NO_SEND:"
            + str(evidence.get("reason", evidence.get("status")))[:80])
    folder = owner_state / "BoslaBSA465" / "claims"
    if folder.is_symlink():
        raise L3ConsumeHold("BSA490_UNSAFE_CODEX_CLAIM_JOURNAL")
    paths = list(folder.glob("claim-*.json"))
    if len(paths) > MAX_REQUESTS:
        raise L3ConsumeHold("BSA490_UNBOUNDED_CODEX_CLAIMS")
    for path in paths:
        claim = _safe_json(path)
        digest = selector.sha(claim)
        if path.name != "claim-" + digest + ".json":
            raise L3ConsumeHold("BSA490_TAMPERED_CODEX_CLAIM")
        if claim.get("caseSha256") == case_sha:
            # BSA493 reuses the original BSA431/BSA432 no-resend rule.
            # Diagnose the immutable same-case claim and its real outcome;
            # never clear quota, delete global claims or restart this case.
            from scripts.bosla_bsa493_historical_uncertain_codex_recovery import (
                UncertainSendHold,
                reconcile as reconcile_old_codex_send,
            )
            original_main = claim.get("mainSha")
            try:
                evidence = reconcile_old_codex_send(
                    owner_state=owner_state,
                    case_sha=case_sha, main_sha=original_main,
                )
            except UncertainSendHold as exc:
                # Preserve the original anti-replay hold even when the
                # forensic journal is malformed or too damaged to classify.
                raise L3ConsumeHold(
                    "BSA490_PRIOR_OWNER_CODEX_CLAIM_REQUIRES_RECONCILIATION:"
                    + str(exc)[:100]) from exc
            if evidence.get("status") == (
                    "BSA493_AGED_UNCERTAIN_CODEX_DEFERRED_NO_RESEND"):
                raise L3ConsumeHold(
                    "BSA493_ORIGINAL_SEND_DEFERRED_SELECT_DISJOINT_TASK_NO_RESEND")
            raise L3ConsumeHold(
                "BSA493_ORIGINAL_SEND_REQUIRES_FURTHER_RECONCILIATION:"
                + str(evidence.get("status"))[:95])
        completed = owner_state / "BoslaBSA465" / "runs" / (
            "completed-" + digest + ".json")
        receipt = _safe_json(completed)
        if (receipt.get("claimSha256") != digest
                or receipt.get("status") != "BSA465_CODEX_PROCESS_COMPLETED"
                or receipt.get("exitCode") != 0
                or receipt.get("errorClass") is not None):
            raise L3ConsumeHold("BSA490_OTHER_CODEX_SEND_UNCERTAIN")


def _last_receipt(owner_state: Path, event: dict) -> None:
    """Atomic owner-private progress/hold receipt; do not mask real failures."""
    state = owner_state / "BoslaBSA490"
    if state.is_symlink() or owner_state.is_symlink():
        raise L3ConsumeHold("BSA490_UNSAFE_RECEIPT_DIRECTORY")
    state.mkdir(parents=True, exist_ok=True)
    body = {
        "schemaVersion": 1,
        "checkedAtUtc": datetime.now(timezone.utc).isoformat(),
        **event,
        "newAcademicAdmissions": 0,
        "protectedMergeAuthorized": False,
        "studentPublicationAuthorized": False,
    }
    fd, temp = tempfile.mkstemp(prefix=".bsa490-", dir=state)
    try:
        with os.fdopen(fd, "w", encoding="utf8") as out:
            json.dump(body, out, sort_keys=True, ensure_ascii=True)
            out.write("\n")
            out.flush()
            os.fsync(out.fileno())
        os.replace(temp, state / "last.json")
    finally:
        Path(temp).unlink(missing_ok=True)


def atomic_global_claim(*, root: Path, case_sha: str, main_sha: str,
                        stable_technical_task: str | None = None,
                        backlog_case: dict | None = None, owner_state: Path | None = None,
                        runner=run_captured_without_console) -> str:
    """Atomic, cross-PC GitHub first-creator-wins lease; NEVER overwrite."""
    if not SHA64.fullmatch(case_sha) or not SHA40.fullmatch(main_sha):
        raise L3ConsumeHold("BSA490_UNVERIFIED_GLOBAL_CLAIM_IDENTITY")
    executable = shutil.which("gh")
    if not executable or Path(executable).is_symlink():
        raise L3ConsumeHold("BSA490_AUTHENTICATED_GITHUB_CLI_UNAVAILABLE")
    if stable_technical_task is not None:
        from scripts import bosla_bsa496_technical_recovery_lane as technical
        if backlog_case is not None:
            from scripts import bosla_bsa498_verified_engineering_backlog as backlog
            try:
                if (owner_state is None or selector.sha(backlog_case) != case_sha
                        or backlog_case["currentProtectedMainSha"] != main_sha
                        or backlog_case["canonicalTaskId"] != stable_technical_task):
                    raise ValueError("BSA498_GLOBAL_CLAIM_MISMATCH")
                backlog.reopen_case(owner_state, backlog_case, root, live=True)
            except (ValueError, OSError, KeyError, TypeError) as exc:
                raise L3ConsumeHold("BSA498_UNVERIFIED_GLOBAL_BACKLOG_TASK") from exc
        elif stable_technical_task not in {
                technical.task_id(issue) for issue in technical.PROBES}:
            raise L3ConsumeHold("BSA496_UNREVIEWED_GLOBAL_TECHNICAL_ID")
        # Same regression cannot get a second global claim from a different
        # source head or another PC, even with a fresh local case hash.
        ref = "refs/heads/bosla-l3-tech-claim-" + stable_technical_task
    else:
        if backlog_case is not None:
            raise L3ConsumeHold("BSA498_MISSING_STABLE_BACKLOG_TASK_ID")
        ref = "refs/heads/bosla-l3-claim-" + case_sha
    cmd = [executable, "api", "--method", "POST",
           "repos/" + REPO + "/git/refs", "-f", "ref=" + ref,
           "-f", "sha=" + main_sha]
    try:
        result = runner(cmd, cwd=root, timeout=30)
    except (OSError, ValueError) as exc:
        raise L3ConsumeHold("BSA490_GLOBAL_CLAIM_UNCERTAIN_NO_REPLAY") from exc
    if result.returncode != 0 or len(result.stdout or "") > 2000:
        raise L3ConsumeHold("BSA490_GLOBAL_CLAIM_ALREADY_EXISTS_OR_FAILED")
    try:
        claimed = json.loads(result.stdout)
    except ValueError as exc:
        raise L3ConsumeHold("BSA490_GLOBAL_CLAIM_RESPONSE_NOT_JSON") from exc
    if (type(claimed) is not dict or claimed.get("ref") != ref
            or (claimed.get("object") or {}).get("sha") != main_sha):
        raise L3ConsumeHold("BSA490_GLOBAL_CLAIM_RESPONSE_NOT_VERIFIED")
    # Bound to original HTTPS GitHub result, not a user asserted boolean.
    return sha256(selector.canonical({"ref": ref, "mainSha": main_sha,
                                      "caseSha256": case_sha})).hexdigest()


def isolated_worktree(*, root: Path, owner_state: Path, main_sha: str,
                      case_sha: str, runner=run_captured_without_console) -> Path:
    """Separate real Git worktree; never run a model inside production main."""
    workdir = owner_state / "BoslaBSA465" / "worktrees" / ("case-" + case_sha)
    if (workdir.exists() or workdir.is_symlink()
            or workdir.parent.is_symlink()
            or not SHA40.fullmatch(main_sha) or not SHA64.fullmatch(case_sha)):
        raise L3ConsumeHold("BSA490_AMBIGUOUS_OR_UNSAFE_ISOLATED_WORKTREE")
    workdir.parent.mkdir(parents=True, exist_ok=True)
    try:
        result = runner(["git", "worktree", "add", "--detach",
                         str(workdir), main_sha], cwd=root, timeout=120)
        if result.returncode != 0:
            raise L3ConsumeHold("BSA490_ISOLATED_WORKTREE_CREATE_FAILED")
        status = runner(["git", "-C", str(workdir), "status", "--porcelain"],
                        cwd=root, timeout=30)
        exact = runner(["git", "-C", str(workdir), "rev-parse", "HEAD"],
                       cwd=root, timeout=30)
    except (OSError, ValueError) as exc:
        raise L3ConsumeHold("BSA490_ISOLATED_WORKTREE_UNCERTAIN") from exc
    if (status.returncode != 0 or status.stdout.strip()
            or exact.returncode != 0 or exact.stdout.strip() != main_sha):
        raise L3ConsumeHold("BSA490_ISOLATED_WORKTREE_NOT_CLEAN_OR_EXACT")
    return workdir


def run_once(*, root: Path, owner_state: Path) -> dict:
    """Operational separate L3 entry, never called by old BSA449/BSA400."""
    if os.name != "nt" or Path(sys.executable).name.lower() != "pythonw.exe":
        raise L3ConsumeHold("BSA490_INDEPENDENT_WINDOWS_PYTHONW_PROCESS_REQUIRED")
    from app_generator.runtime.bsa500_ui_only import codex_paused, PAUSED
    if codex_paused(owner_state):
        raise L3ConsumeHold(PAUSED)
    from scripts.bosla_bsa465_conditional_codex_worker import execute_once
    from scripts.bosla_bsa490_monitored_first_send import MonitoredFirstSend
    from scripts.bosla_bsa485_authenticated_master_transport import (
        fetch_current_authenticated_master,
    )
    from app_generator.runtime.bsa487_scoped_google_adc import scoped_drive_adc
    from scripts.bosla_bsa488_native_quiet_preflight import (
        _safe_prior, NODE, CODEX, NODE_SHA, CODEX_SHA,
    )
    from scripts.bosla_bsa411_unsigned_science_preflight import (
        independently_reopen_latest_signed_stage,
    )

    git = governor.git_reconcile(root, fetch=True)
    main = git.get("mainSha")
    if (not isinstance(main, str) or not SHA40.fullmatch(main)
            or git.get("localSha") != main
            or git.get("branch") not in ("main", "")):
        raise L3ConsumeHold("BSA490_CURRENT_PROTECTED_MAIN_NOT_VERIFIED")
    request, case = original_request(
        owner_state=owner_state, main_sha=main,
        state_dir=owner_state / "BoslaBSA400")
    # BSA494 runs *before* any new model claim, worktree, GitHub mutation,
    # or even a new Google request. A Git main advance changes the case hash,
    # but not the cryptographically frozen academic task's canonicalTaskId.
    from scripts import bosla_bsa494_cross_revision_task_reconciliation as cross
    try:
        history = cross.reconcile(
            owner_state=owner_state, main_sha=main,
            case_sha=request["caseSha256"], root=root)
    except cross.CrossRevisionHold as exc:
        event = {
            "status": "BSA490_CROSS_REVISION_EVIDENCE_UNVERIFIED_NO_SEND",
            "sourceMainSha": main, "caseSha256": request["caseSha256"],
            "reason": str(exc)[:180], "mayReplay": False,
            "newCodeWorkerStarted": False, "modelRequests": 0,
        }
        _last_receipt(owner_state, event)
        return event
    if history.get("status") in (cross.SAME_TASK, cross.PRIOR_HOLD):
        same = history["status"] == cross.SAME_TASK
        event = {
            "status": ("BSA490_CROSS_HEAD_TASK_QUARANTINED_NO_SEND" if same
                       else "BSA490_PRIOR_CLAIM_UNCERTAIN_NO_SEND"),
            "sourceMainSha": main, "caseSha256": request["caseSha256"],
            "canonicalTaskId": case["canonicalTaskId"],
            "priorClaims": history.get("priorClaims", []),
            "priorCaseSha256": history.get("priorCaseSha256"),
            "reconciliationSha256": history.get("reconciliationSha256"),
            "reason": history.get("reason"),
            "mayReplay": False, "newCodeWorkerStarted": False,
            "modelRequests": 0, "newScheduledTasks": 0,
            "nextSafeAction": ("SELECT_DIFFERENT_VERIFIED_SOURCE_BOUND_TASK"
                               if same else "RECONCILE_ORIGINAL_SEND_NO_REPLAY"),
        }
        _last_receipt(owner_state, event)
        return event
    if history.get("status") not in (cross.NO_PRIOR, cross.DISTINCT_OK):
        raise L3ConsumeHold("BSA494_INVALID_CROSS_HEAD_CLASSIFICATION")
    with scoped_drive_adc(owner_state / "BoslaBSA449"):
        master = fetch_current_authenticated_master(root)
    no_send = _safe_prior(owner_state / "BoslaBSA488" /
                          ("no-send-" + main + ".json"), main)
    # A genuine model Send still requires complete Windows process inventory.
    # The older unknown task is quarantined above, before any model action.
    try:
        import psutil
    except ImportError as exc:
        raise L3ConsumeHold("BSA490_NATIVE_PROCESS_INVENTORY_UNAVAILABLE") from exc
    # Inspect actual host processes, never claim inventory empty by default.
    active = 0
    for proc in psutil.process_iter(["pid", "cmdline"]):
        try:
            args = proc.info["cmdline"] or []
            if ("codex.js" in " ".join(args)
                    and (" exec " in " " + " ".join(args) + " ")):
                active += 1
        except (psutil.Error, OSError):
            raise L3ConsumeHold("BSA490_WORKER_LIVENESS_UNCERTAIN")
    if active:
        raise L3ConsumeHold("BSA490_ACTIVE_CODEX_WORKER_EXISTS")
    before = datetime.now(timezone.utc)
    eligible = first_send_eligibility(
        root=root, owner_state=owner_state, main_sha=main,
        master=master, original=request, no_send=no_send,
        verified_workers={"activeCodeWorkerCount": active,
                          "otherUncertainSends": False}, now=before)
    signed = independently_reopen_latest_signed_stage(
        owner_state / "BoslaV3ReviewYoga6")
    if signed.get("verifiedCount") != case.get("academicAcceptedBefore"):
        raise L3ConsumeHold("BSA490_SIGNED_FRONTIER_CHANGED")
    report = {
        "currentMainSha": main,
        "scientificAccepted": signed["verifiedCount"],
        "newAcademicAdmissions": 0, "publicationAuthorized": False,
        "independentCodeWorkerIdleConfirmed": True,
        "automaticStructuralRepair": {
            "caseSha256": request["caseSha256"],
            "casePath": str(owner_state / "BoslaBSA400" /
                            selector.PROTECTED_CASE_DIR /
                            ("case-" + request["caseSha256"] + ".json")),
            "engineeringTaskPrepared": True,
            "normalRegisteredHandlerExecuted": True,
            "cause": request["issue"],
            "dependencyClass": case["dependencyClass"],
            "newAcademicAdmissions": 0,
            "studentPublicationAuthorized": False,
        },
    }
    project = role._json(root, role.PROJECT)
    owner = role._json(root, role.ROLE)
    prs = governor.audit_open_prs(root)
    decision = selector.inspect(
        root=root, owner_state=owner_state,
        state_dir=owner_state / "BoslaBSA400",
        report=report, previous={}, project_policy=project,
        owner_authorization=owner, master_attestation=master,
        now=before, open_prs=prs)
    if (decision.get("status") != selector.STATUS_READY
            or decision.get("caseSha256") != eligible["caseSha256"]):
        raise L3ConsumeHold("BSA490_INDEPENDENT_CODEX_SELECTOR_NOT_READY")
    # Local filesystem worktree first; global GitHub claim then BSA465's
    # O_EXCL reservation. Any partial effect is durable and must NOT replay.
    worktree = isolated_worktree(
        root=root, owner_state=owner_state, main_sha=main,
        case_sha=request["caseSha256"])
    from scripts import bosla_bsa496_technical_recovery_lane as technical
    from scripts import bosla_bsa498_verified_engineering_backlog as backlog
    claim_fields = {}
    if technical.is_technical_case(case):
        claim_fields["stable_technical_task"] = case["canonicalTaskId"]
    if case.get("caseKind") == backlog.KIND:
        claim_fields.update(backlog_case=case, owner_state=owner_state)
    if codex_paused(owner_state):
        raise L3ConsumeHold(PAUSED)
    global_digest = atomic_global_claim(
        root=root, case_sha=request["caseSha256"], main_sha=main, **claim_fields)
    # Reopen protected main once more AT THE POSSIBLE SEND BOUNDARY.
    # A changed source must hold, even though the global claim is consumed.
    last_head = governor.git_reconcile(root, fetch=True)
    if (last_head.get("mainSha") != main
            or last_head.get("localSha") != main
            or last_head.get("branch") not in ("main", "")):
        raise L3ConsumeHold("BSA490_MAIN_CHANGED_AFTER_GLOBAL_CLAIM_NO_REPLAY")
    physical = MonitoredFirstSend()
    outcome = execute_once(
        decision_receipt=decision, owner_state=owner_state,
        policy_root=root, authenticated_project_policy=project,
        authenticated_owner_scope=owner, live_master=master,
        protected_main_sha=main,
        worktree=worktree, node=NODE, codex_js=CODEX,
        expected_node_sha256=NODE_SHA, expected_codex_sha256=CODEX_SHA,
        current_head_verified=True,
        clean_isolated_worktree_verified=True,
        global_claim_sha256=global_digest, global_claim_verified=True,
        quiet_host_attestation_sha256=sha256(
            selector.canonical(no_send)).hexdigest(),
        quiet_host_tested_on_this_head=True, now=before,
        command_runner=physical)
    result = {
        "status": "BSA490_FIRST_SEND_ATTEMPT_COMPLETE_NOT_INTEGRATED",
        "sourceMainSha": main, "caseSha256": request["caseSha256"],
        "modelExecution": outcome.get("status"),
        "modelExitCode": outcome.get("exitCode"),
        "hostObservation": physical.report,
        "newAcademicAdmissions": 0,
        "protectedMergeAuthorized": False,
        "studentPublicationAuthorized": False,
        "mayReplay": False,
    }
    _last_receipt(owner_state, result)
    return result


if __name__ == "__main__":
    # This standalone entry cannot silently relabel the legacy BSA400 task.
    # Only a separately authorized owner-context launcher may invoke it.
    if sys.argv[1:] != ["--once"]:
        raise SystemExit(3)
    try:
        result = run_once(
            root=Path(__file__).resolve().parents[1],
            owner_state=Path(os.environ.get(
                "LOCALAPPDATA", str(Path.home() / "AppData" / "Local")))
                / "Microvid")
        raise SystemExit(0 if result.get("modelExitCode") == 0 else 3)
    except (L3ConsumeHold, ValueError, OSError) as exc:
        _last_receipt(
            Path(os.environ.get(
                "LOCALAPPDATA", str(Path.home() / "AppData" / "Local")))
                / "Microvid",
            {"status": "BSA490_INDEPENDENT_L3_HELD_NO_UNSAFE_REPLAY",
             "reason": (str(exc)[:120]
                        if type(exc).__name__ in
                        ("L3ConsumeHold", "PilotHold") else type(exc).__name__),
             "newCodeWorkerStarted": False, "newAcademicAdmissions": 0})
        raise SystemExit(3)
