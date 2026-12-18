"""BSA465: conditional Codex decision for persistent BOSLA engineering.

Port the LOCAL-FIRST long-horizon rule from MAW: ordinary controller ticks
continue without Codex; only new evidence-grounded technical repair tasks
may require a creative coding worker. This is NOT a Codex authorization.
The installed BSA400 task and protected project policy currently forbid
Codex. Never interpret an owner request to build this decision engine as a
credential, an allowed new scheduler, or automatic permission to spend.
"""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from typing import Callable, Any

MAIN40 = re.compile(r"[0-9a-f]{40}\Z")
SHA64 = re.compile(r"[0-9a-f]{64}\Z")
MYT = timezone(timedelta(hours=8))
POLICY_PATH = "docs/bosla_bsa465_conditional_codex_policy.json"
PROTECTED_CASE_DIR = "bsa460-recovery-cases"
CLAIM_DIR = "BoslaBSA465/claims"
STATUS_NO_TASK = "BSA465_LOCAL_CONTINUATION_NO_CODEX_NEEDED"
STATUS_KNOWN = "BSA465_REUSE_REGISTERED_REPAIR_NO_CODEX"
STATUS_INTEGRATION = "BSA465_FINISH_EXISTING_INTEGRATION_NO_CODEX"
STATUS_WORKER = "BSA465_ACTIVE_WORKER_NO_DUPLICATE_CODEX"
STATUS_UNCERTAIN = "BSA465_RECONCILE_UNCERTAIN_WORKER_NO_REPLAY"
STATUS_DISABLED = "BSA465_CODEX_NOT_AUTHORIZED_ON_THIS_BOSLA_CONTROLLER"
STATUS_QUOTA = "BSA465_CODEX_QUOTA_OR_ISSUE_ATTEMPT_LIMIT"
STATUS_READY = "BSA465_CONDITIONAL_CODEX_ELIGIBLE_AFTER_GLOBAL_CLAIM"
STATUS_UNVERIFIED = "BSA465_UNTRUSTED_ENGINEERING_TASK_HELD"


class ConditionalCodexHold(ValueError):
    """Scope or evidence is not strong enough to invoke a model worker."""


def canonical(body: object) -> bytes:
    return json.dumps(body, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")


def sha(body: object) -> str:
    return sha256(canonical(body)).hexdigest()


def local_day(value: str) -> str:
    """Count all dated attempts in Asia/Kuala_Lumpur, not UTC midnight."""
    try:
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, AttributeError, ValueError) as exc:
        raise ConditionalCodexHold("BSA465_AMBIGUOUS_ATTEMPT_TIMESTAMP") from exc
    if stamp.tzinfo is None or stamp.utcoffset() is None:
        raise ConditionalCodexHold("BSA465_ATTEMPT_TIMESTAMP_MUST_HAVE_ZONE")
    return stamp.astimezone(MYT).date().isoformat()


def _json(path: Path, maximum: int = 20000) -> dict:
    if (path.is_symlink() or not path.is_file()
            or not 0 < path.stat().st_size <= maximum):
        raise ConditionalCodexHold("BSA465_UNSAFE_OR_MISSING_POLICY_OR_RECEIPT")
    try:
        obj = json.loads(path.read_text(encoding="utf8"))
    except (OSError, ValueError, UnicodeError) as exc:
        raise ConditionalCodexHold("BSA465_UNREADABLE_POLICY_OR_RECEIPT") from exc
    if not isinstance(obj, dict):
        raise ConditionalCodexHold("BSA465_NONOBJECT_POLICY_OR_RECEIPT")
    return obj


def reviewed_policy(root: Path) -> dict:
    """Repo policy is itself a review target, never source of standalone grant."""
    if root.is_symlink() or not root.is_dir():
        raise ConditionalCodexHold("BSA465_UNTRUSTED_WORKTREE")
    policy = _json(root / POLICY_PATH)
    expected = {
        "schemaVersion": 1,
        "ownerDirectiveDate": "2026-12-15",
        "selectionMode": "LOCAL_FIRST_CONDITIONAL_CODEX",
        "existingControllerCadenceMinutes": 15,
        "newScheduledTasksAuthorized": False,
        "allowedOutsideMainCheckout": True,
        "paidModelFallbackAllowed": False,
        "uncertainLaunchReplayAllowed": False,
        "noPopupsAndNoFocusChangeRequired": True,
        "requireOwnerMasterAndProjectOptIn": True,
        "newScienceAdmissionByCodeWorker": False,
        "studentPublicationAuthorized": False,
    }
    if any(policy.get(k) != v for k, v in expected.items()):
        raise ConditionalCodexHold("BSA465_POLICY_SCOPE_OR_CONTRACT_CHANGED")
    for cap in ("maxLaunchesPerMalaysiaDay", "maxAttemptsPerIssuePerMalaysiaDay"):
        n = policy.get(cap)
        if type(n) is not int or n < 0 or n > 20:
            raise ConditionalCodexHold("BSA465_INVALID_BOSLA_SPECIFIC_CODEX_QUOTA")
    if policy.get("enabled") not in (False, True):
        raise ConditionalCodexHold("BSA465_INVALID_CONDITIONAL_CODEX_SWITCH")
    if policy["enabled"] and (policy["maxLaunchesPerMalaysiaDay"] == 0
                              or policy["maxAttemptsPerIssuePerMalaysiaDay"] == 0):
        raise ConditionalCodexHold("BSA465_UNBOUNDED_OR_ZERO_ACTIVE_QUOTA")
    return policy


def _verified_case(state_dir: Path, repair: dict, main: str, count: int) -> dict:
    """Reopen BSA460's write-once case, never trust an advertised nextTask."""
    digest = repair.get("caseSha256")
    path = repair.get("casePath")
    if (not isinstance(digest, str) or not SHA64.fullmatch(digest)
            or not isinstance(path, str)):
        raise ConditionalCodexHold("BSA465_MISSING_SOURCE_BOUND_REPAIR_CASE")
    directory = state_dir / PROTECTED_CASE_DIR
    target = directory / ("case-" + digest + ".json")
    if (directory.is_symlink() or target.is_symlink()
            or Path(path).resolve() != target.resolve()):
        raise ConditionalCodexHold("BSA465_REPAIR_CASE_OUTSIDE_DURABLE_OWNER_STATE")
    item = _json(target, 12000)
    if (sha(item) != digest
            or item.get("schemaVersion") != 1
            or item.get("currentProtectedMainSha") != main
            or item.get("academicAcceptedBefore") != count
            or item.get("newAcademicAdmissions") != 0
            or item.get("studentPublicationAuthorized") is not False
            or item.get("rawModelCodeMayExecute") is not False
            or item.get("newProviderCalls") != 0
            or item.get("requiresNewSourceCodePR") is not True
            or item.get("dependencyClass") not in (
                "ENGINEERING_REPAIR_REQUIRED", "ENGINEERING_TRIAGE_REQUIRED")):
        raise ConditionalCodexHold("BSA465_FORGED_OR_STALE_REPAIR_CASE")
    if (repair.get("engineeringTaskPrepared") is not True
            or repair.get("caseSha256") != digest
            or repair.get("dependencyClass") != item["dependencyClass"]
            or repair.get("newAcademicAdmissions") != 0
            or repair.get("studentPublicationAuthorized") is not False):
        raise ConditionalCodexHold("BSA465_CONTROLLER_REPAIR_CLAIM_CONTRADICTS_CASE")
    if "caseKind" in item:
        from scripts import bosla_bsa496_technical_recovery_lane as technical
        try:
            technical.reopen_case(state_dir.parent, item)
        except (ValueError, OSError, KeyError, TypeError) as exc:
            raise ConditionalCodexHold("BSA496_TECHNICAL_PROBE_REOPEN_FAILED") from exc
    history = item.get("historicalRegisteredRemedyIds")
    if not isinstance(history, list) or len(history) > 20 or any(
            not isinstance(v, str) or not v.startswith("BSA-")
            for v in history):
        raise ConditionalCodexHold("BSA465_INVALID_HISTORICAL_REPAIR_LINKS")
    return item


def read_claims(owner_state: Path) -> list[dict]:
    """Read immutable pre-Send claims; absence of an outcome never allows retry."""
    folder = owner_state / CLAIM_DIR
    if folder.is_symlink():
        raise ConditionalCodexHold("BSA465_CLAIM_ROOT_IS_SYMLINK")
    if not folder.exists():
        return []
    files = sorted(folder.glob("claim-*.json"))
    if len(files) > 10000:
        raise ConditionalCodexHold("BSA465_UNBOUNDED_LAUNCH_HISTORY")
    results = []
    for path in files:
        body = _json(path, 4000)
        if (path.name != "claim-" + sha(body) + ".json"
                or body.get("schemaVersion") != 1
                or body.get("status") != "BSA465_RESERVED_BEFORE_POSSIBLE_SEND"
                or not MAIN40.fullmatch(str(body.get("mainSha", "")))
                or not SHA64.fullmatch(str(body.get("caseSha256", "")))
                or not SHA64.fullmatch(str(body.get("globalClaimSha256", "")))
                or not isinstance(body.get("issue"), str)
                or not 1 <= len(body["issue"]) <= 128):
            raise ConditionalCodexHold("BSA465_TAMPERED_OR_UNKNOWN_LAUNCH_HISTORY")
        local_day(body.get("createdAtUtc"))
        results.append(body)
    return results


def inspect(*, root: Path, owner_state: Path, state_dir: Path,
            report: dict, previous: dict, project_policy: dict,
            owner_authorization: dict, master_attestation: dict,
            now: datetime, actual_worker: dict | None = None,
            open_prs: list[dict] | None = None) -> dict:
    """One source-safe decision every BSA400 cycle; zero external calls."""
    if (not isinstance(now, datetime) or now.tzinfo is None
            or now.utcoffset() is None
            or not isinstance(report, dict) or not isinstance(previous, dict)
            or report.get("newAcademicAdmissions") != 0
            or report.get("publicationAuthorized") is not False
            or type(report.get("scientificAccepted")) is not int
            or not 0 <= report["scientificAccepted"] <= 429
            or not MAIN40.fullmatch(str(report.get("currentMainSha", "")))):
        raise ConditionalCodexHold("BSA465_UNVERIFIED_CONTROLLER_OR_FRONTIER")
    policy = reviewed_policy(root)
    main = report["currentMainSha"]
    base = {
        "schemaVersion": 1,
        "sourceMainSha": main,
        "scienceAcceptedUnchanged": report["scientificAccepted"],
        "decisionAtUtc": now.astimezone(timezone.utc).isoformat(),
        "newCodexCalls": 0,
        "newAcademicAdmissions": 0,
        "studentPublicationAuthorized": False,
        "newSchedulerCreated": False,
        "userDesktopTouched": False,
        "codexLaunchPerformed": False,
    }
    def done(status: str, action: str, **extra: Any) -> dict:
        return {**base, "status": status, "nextAction": action, **extra}

    # Only an externally checked fresh process receipt may prove activity.
    if actual_worker is not None:
        if (actual_worker.get("mainSha") == main
                and actual_worker.get("workerProcessAlive") is True
                and actual_worker.get("ownerIsolatedWorktreeVerified") is True
                and actual_worker.get("headlessFocusInvariantVerified") is True):
            return done(STATUS_WORKER, "LEAVE_GENUINE_EXISTING_WORKER_RUNNING")
        return done(STATUS_UNCERTAIN, "RECONCILE_WORKER_LIVENESS_WITHOUT_NEW_SEND")
    if previous.get("conditionalCodexInvocation", {}).get("codexLaunchPerformed") is True:
        return done(STATUS_UNCERTAIN, "RECONCILE_PREVIOUS_LAUNCH_WITHOUT_REPLAY")

    # A pending merge/CI/code-review handoff must be finished, not reopened
    # as a new creative task; caller must provide genuine scoped evidence.
    integration = report.get("standingReviewedCodeIntegration")
    if isinstance(integration, dict) and integration.get("taskBoundPendingIntegration") is True:
        return done(STATUS_INTEGRATION, "COMPLETE_EXACT_HEAD_CI_AND_PROTECTED_INTEGRATION")
    repair = report.get("automaticStructuralRepair")
    if not isinstance(repair, dict) or repair.get("engineeringTaskPrepared") is not True:
        return done(STATUS_NO_TASK, "CONTINUE_VERIFIED_LOCAL_REPAIR_AND_CI_LANES")
    try:
        case = _verified_case(state_dir, repair, main, report["scientificAccepted"])
    except ConditionalCodexHold as exc:
        return done(STATUS_UNVERIFIED, "RECONCILE_ORIGINAL_REPAIR_CASE", reason=str(exc))
    # Only PRs fetched from the real paginated read may suppress launching
    # another coding agent for a task that is already under integration.
    # Missing/failed PR inventory is a HOLD, never proof that there is no PR.
    if open_prs is not None and (
            not isinstance(open_prs, list) or len(open_prs) > 1000 or
            any(not isinstance(p, dict) for p in open_prs)):
        return done(STATUS_UNVERIFIED, "RECONCILE_PAGINATED_PR_INVENTORY")
    if open_prs is not None:
        case_key = repair["caseSha256"]
        registered = case.get("registeredIncidentId")
        for p in open_prs:
            title = p.get("title")
            if (isinstance(title, str) and
                    (case_key in title or
                     (case.get("caseKind") == "BSA496_VERIFIED_TECHNICAL_REGRESSION"
                      and case["canonicalTaskId"] in title) or
                     (isinstance(registered, str) and
                      len(registered) >= 12 and registered in title))):
                return done(STATUS_INTEGRATION,
                            "REVIEW_EXISTING_EXACT_TASK_PR_AND_CI",
                            caseSha256=case_key, pendingPR=p.get("number"))
    # BSA482: an existing registered handler is not proof of a successful
    # repair.  The original immutable case explicitly shows the handler ran,
    # the same cause persisted, and a NEW source PR is required.  Never
    # re-select that already exhausted remedy on every 900-second tick.
    exhausted = (case.get("normalHandlerExecutionVerified") is True
                 and case.get("requiresNewSourceCodePR") is True
                 and repair.get("normalRegisteredHandlerExecuted") is True
                 and repair.get("cause") == case.get("observedRootCause")
                 and case.get("registeredIncidentId") in
                     case["historicalRegisteredRemedyIds"])
    if case["historicalRegisteredRemedyIds"] and not exhausted:
        return done(STATUS_KNOWN, "REUSE_REGISTERED_REPAIR_WITH_REGRESSION_FIRST",
                    caseSha256=repair["caseSha256"])
    try:
        claims = read_claims(owner_state)
    except ConditionalCodexHold as exc:
        return done(STATUS_UNCERTAIN, "RECONCILE_TAMPERED_CODEX_JOURNAL", reason=str(exc))
    if any(claim["caseSha256"] == repair["caseSha256"] for claim in claims):
        return done(STATUS_UNCERTAIN, "RECONCILE_ALREADY_RESERVED_CODEX_TASK",
                    caseSha256=repair["caseSha256"])
    if claims:
        # BSA494: a Git main change creates a fresh BSA460 case hash, NOT a
        # fresh canonicalTaskId or permission to replay an unknown model Send.
        # This read-only check reopens original source cases and never grants
        # L2 Codex execution. Normal BSA489 will persist the no-replay proof.
        try:
            from scripts import bosla_bsa494_cross_revision_task_reconciliation as cross
            historic = cross.inspect(
                owner_state=owner_state, main_sha=main,
                case_sha=repair["caseSha256"], root=root)
        except (ValueError, OSError) as exc:
            return done(
                STATUS_UNCERTAIN,
                "HOLD_UNVERIFIED_CROSS_REVISION_CODEX_HISTORY_NO_SEND",
                caseSha256=repair["caseSha256"],
                reason=str(exc)[:140])
        if historic.get("status") == cross.SAME_TASK:
            return done(
                STATUS_UNCERTAIN,
                "RECONCILE_PREVIOUS_REVISION_SAME_CANONICAL_TASK",
                caseSha256=repair["caseSha256"],
                canonicalTaskId=historic["canonicalTaskId"],
                sameTaskPriorClaims=historic["sameTaskPriorClaims"])
        if historic.get("status") == cross.PRIOR_HOLD:
            return done(
                STATUS_UNCERTAIN,
                "HOLD_UNRECONCILED_PRIOR_CODEX_CLAIM_NO_SEND",
                caseSha256=repair["caseSha256"],
                reason=historic.get("reason"))
        if historic.get("status") != cross.DISTINCT_OK:
            return done(
                STATUS_UNCERTAIN, "HOLD_UNKNOWN_CROSS_HEAD_CODEX_STATE_NO_SEND",
                caseSha256=repair["caseSha256"])

    # BSA483: the old provider-free BSA400 task always stays no-Codex.
    # A separately SHA-pinned source engineering role may be evaluated by
    # independently bootstrapped L1/L3. Its physical/runtime Send gates
    # remain separate; selector eligibility is not a model execution.
    legacy_role = (project_policy.get("codexAllowed") is True
                   and owner_authorization.get("codexAllowed") is True)
    independent_role = separately_authorized_independent_l3(
        root, project_policy, owner_authorization)
    enabled = (policy["enabled"] is True
               and (legacy_role or independent_role)
               and master_attestation.get("contractVerificationMode") ==
                   "WITHIN_RECENT_LIVE_ATTESTATION_WINDOW"
               and master_attestation.get("remoteFreshnessVerifiedThisCycle") is True)
    if not enabled:
        return done(STATUS_DISABLED, "CONTINUE_NON_CODEX_ENGINEERING_AND_HOLD_CODEX",
                    caseSha256=repair["caseSha256"], codexAuthorizationVerified=False)
    if (open_prs is None or
            report.get("independentCodeWorkerIdleConfirmed") is not True):
        return done(STATUS_UNCERTAIN,
                    "RECONCILE_OPEN_PRS_AND_LIVE_WORKER_BEFORE_CODEX",
                    caseSha256=repair["caseSha256"])
    today = now.astimezone(MYT).date().isoformat()
    used = sum(local_day(c["createdAtUtc"]) == today for c in claims)
    issue = case["observedRootCause"]
    per_issue = sum(local_day(c["createdAtUtc"]) == today and c["issue"] == issue
                    for c in claims)
    if (used >= policy["maxLaunchesPerMalaysiaDay"]
            or per_issue >= policy["maxAttemptsPerIssuePerMalaysiaDay"]):
        return done(STATUS_QUOTA, "WAIT_FOR_NEXT_AUTHORIZED_MALAYSIA_DAY",
                    usedToday=used, issueAttemptsToday=per_issue,
                    caseSha256=repair["caseSha256"])
    return done(STATUS_READY, "RESERVE_GLOBAL_EXACT_TASK_CLAIM_BEFORE_ANY_CODEX_SEND",
                codexAuthorizationVerified=True,
                caseSha256=repair["caseSha256"], issue=issue,
                **({"technicalCaseKind": case["caseKind"],
                    "technicalProbePath": case["technicalRegressionEvidence"]["testPath"],
                    "technicalTaskId": case["canonicalTaskId"]}
                   if "caseKind" in case else {}),
                dailyBudget=policy["maxLaunchesPerMalaysiaDay"],
                perIssueBudget=policy["maxAttemptsPerIssuePerMalaysiaDay"],
                usedToday=used, issueAttemptsToday=per_issue,
                globalTaskClaimStillRequired=True,
                isolatedCleanWorktreeStillRequired=True,
                verifiedNoPopupLauncherStillRequired=True)


def separately_authorized_independent_l3(root: Path, project: dict,
                                          owner: dict) -> bool:
    """BSA483: validate the source-pinned OWNER L1/L3 role, not old BSA400.

    A stale owner/policy copy, arbitrary caller-supplied "codexAllowed" boolean,
    or SHA-named but unreviewed role dict does not suffice.
    """
    if project.get("independentEngineeringCodexAllowed") is not True:
        return False
    from scripts import bosla_bsa483_engineering_role_gate as role
    admitted = role.verified_source_scope(root)
    project_on_disk = role._json(root, role.PROJECT)
    owner_on_disk = role._json(root, role.ROLE)
    return (
        admitted["l2CodexAllowed"] is False
        and admitted["l3SourceDevelopmentAuthorized"] is True
        and project == project_on_disk
        and owner == owner_on_disk
        and owner.get("existingBSA400NoCodexTaskRemainsUnchanged") is True
        and owner.get("protectedCoreMergeAuthorizedByThisRecord") is False
        and project.get("codexAllowed") is False
    )


@contextmanager
def _quota_lock(folder: Path):
    """Cross-process local quota lock; global task claims cover other PCs."""
    folder.mkdir(parents=True, exist_ok=True)
    file = folder / "launch-quota.lock"
    if file.is_symlink():
        raise ConditionalCodexHold("BSA465_UNSAFE_QUOTA_LOCK")
    with file.open("a+b") as handle:
        handle.seek(0, 2)
        if handle.tell() == 0:
            handle.write(b"0")
            handle.flush()
        handle.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise ConditionalCodexHold("BSA465_CONCURRENT_QUOTA_RESERVATION") from exc
        try:
            yield
        finally:
            handle.seek(0)
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def reserve(*, decision: dict, owner_state: Path, global_claim_sha256: str,
            global_claim_verified: bool, isolated_worktree_verified: bool,
            quiet_launcher_verified: bool, now: datetime) -> dict:
    """O_EXCL claim *before* possible model Send; no launcher call here.

    Reopen policy/worker/remote-global locks in the actual worker immediately
    before invoking; a cached ready decision NEVER authorizes a command.
    """
    if (not isinstance(decision, dict) or decision.get("status") != STATUS_READY
            or decision.get("codexAuthorizationVerified") is not True
            or not isinstance(global_claim_sha256, str)
            or not SHA64.fullmatch(global_claim_sha256)
            or global_claim_verified is not True
            or isolated_worktree_verified is not True
            or quiet_launcher_verified is not True
            or not isinstance(now, datetime) or now.tzinfo is None
            or now.utcoffset() is None):
        raise ConditionalCodexHold("BSA465_CODEX_PRELAUNCH_EVIDENCE_INCOMPLETE")
    folder = owner_state / CLAIM_DIR
    if folder.is_symlink():
        raise ConditionalCodexHold("BSA465_CLAIM_ROOT_IS_SYMLINK")
    with _quota_lock(folder):
        claims = read_claims(owner_state)
        if any(c["caseSha256"] == decision["caseSha256"] for c in claims):
            raise ConditionalCodexHold("BSA465_CODEX_TASK_ALREADY_RESERVED")
        today = now.astimezone(MYT).date().isoformat()
        if sum(local_day(c["createdAtUtc"]) == today for c in claims) >= decision["dailyBudget"]:
            raise ConditionalCodexHold("BSA465_LAUNCH_QUOTA_EXCEEDED_AT_SEND_BOUNDARY")
        issue_limit = decision.get("perIssueBudget")
        if type(issue_limit) is not int or not 1 <= issue_limit <= 20:
            raise ConditionalCodexHold("BSA465_INVALID_PER_ISSUE_SEND_LIMIT")
        if (sum(local_day(c["createdAtUtc"]) == today
                and c["issue"] == decision["issue"] for c in claims)
                >= issue_limit):
            raise ConditionalCodexHold("BSA465_PER_ISSUE_QUOTA_EXCEEDED_AT_SEND_BOUNDARY")
        body = {
            "schemaVersion": 1,
            "status": "BSA465_RESERVED_BEFORE_POSSIBLE_SEND",
            "mainSha": decision["sourceMainSha"],
            "caseSha256": decision["caseSha256"],
            "issue": decision["issue"],
            "globalClaimSha256": global_claim_sha256,
            "createdAtUtc": now.astimezone(timezone.utc).isoformat(),
            "academicAcceptanceAuthorized": False,
            "studentPublicationAuthorized": False,
        }
        path = folder / ("claim-" + sha(body) + ".json")
        # The running BSA400's kernel lock is necessary for same-host quota
        # atomicity; a separate authenticated GitHub global task claim is also
        # mandatory across hosts. Never retry an uncertain launch.
        try:
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError as exc:
            raise ConditionalCodexHold("BSA465_CODEX_CLAIM_ALREADY_EXISTS") from exc
        try:
            with os.fdopen(fd, "wb") as out:
                out.write(canonical(body))
                out.flush()
                os.fsync(out.fileno())
        except BaseException:
            # Reservation may have reached storage; leave file for reconciliation.
            raise
    return {"status": "BSA465_CODEX_PRE_SEND_RESERVED",
            "claimPath": str(path), "claimSha256": sha(body),
            "sendOutcome": "NOT_YET_OBSERVED", "mayReplay": False,
            "newAcademicAdmissions": 0, "studentPublicationAuthorized": False}
