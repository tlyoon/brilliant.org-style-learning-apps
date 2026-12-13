"""BSA444/BSA445: narrowly owner-delegated or peer-approved technical merges.

A genuinely independent GitHub reviewer is mandatory for core/runtime changes.
BSA445 separately permits *only* owner-authored, new non-model validation
modules and new adversarial tests after exact-head dual GitHub CI verification.
Owner-delegated machine validation is never presented as human GitHub review.
Raw BSA415 model replies, scientific HMAC and publication remain unauthorized.
"""
from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess

from scripts import bosla_portable_development_governor as g
from scripts import bosla_portable_main_integrator as integrator
from scripts import bosla_bsa443_reviewed_integration_broker as legacy
from scripts import bosla_bsa455_stalled_integration_recovery as stalled
from scripts import bosla_bsa456_owner_delegated_core_review as owner456
from scripts.bosla_bsa470_state_io import _read, _write

REPO="tlyoon/brilliant.org-style-learning-apps"
POLICY=Path("docs/bosla_bsa444_reviewed_integration_authorization.json")
PIN=Path("docs/bosla_bsa444_reviewed_integration_pin.json")
STATUS="bsa444-integration-last.json"
SHA40=re.compile(r"[0-9a-f]{40}\Z")
MAX_FILES=40


class ReviewHold(RuntimeError):
    pass


def owner_policy(root: Path) -> dict:
    try:
        pin=g._load_json(root,PIN)
        raw=g._bytes(root,POLICY,limit=15000)
        config=json.loads(raw)
    except (g.GateStop,ValueError,TypeError) as exc:
        raise ReviewHold("BSA444_REVIEW_POLICY_UNAVAILABLE") from exc
    if (pin.get("schemaVersion")!=1
            or pin.get("policyFile")!=POLICY.as_posix()
            or pin.get("sha256")!=sha256(raw).hexdigest()):
        raise ReviewHold("BSA444_OWNER_POLICY_PIN_MISMATCH")
    expected={
        "schemaVersion":1,
        "project":REPO,
        "authorizedDate":"2026-12-10",
        "mode":"standing-independently-reviewed-technical-code-pr-only",
        "standingReviewedCodeIntegrationAuthorized":True,
        "requireGithubIndependentApproval":True,
        "ownerDelegatedLowRiskMachineCiRouteAuthorized":True,
        "ownerDelegatedOnlyOwnAuthoredPrs":"tlyoon",
        "ownerDelegatedMayModifyExistingPython":False,
        "ownerDelegatedMayPromoteRawBsa415ModelFiles":False,
        "ownerDelegatedRequiresManifestAndAdversarialTests":True,
        "ownerDelegatedMaxChangedFiles":12,
        "ownerDelegatedCodePrefixes":["app_generator/validation/"],
        "ownerDelegatedTestPrefixes":["tests/test_bsa"],
        "requireReviewerNotPrAuthor":True,
        "requireExactHeadReviewCommit":True,
        "requireReviewedCollaboratorPermission":True,
        "requireCurrentProtectedMain":True,
        "requireExactPushAndPullRequestCISuccess":True,
        "requireRegisteredTechnicalRepairManifestAndTests":True,
        "requireCleanIdleWorkersBeforeMergeAndCheckout":True,
        "requireDurableCrashSafeReconciliation":True,
        "unreviewedModelCodeMayBeExecuted":False,
        "automaticUnreviewedModelCodeMergeAuthorized":False,
        "scientificHmacAdmissionAuthorized":False,
        "studentPublicationAuthorized":False,
        "newScheduledTasksAuthorized":False,
        "paidModelApiCallsAllowed":False,
        "codexAllowed":False,
        "maxOpenPRsConsidered":50,
        "maxMergesPerScheduledRun":1,
        "minimumIndependentApprovalsNormal":1,
        "minimumIndependentApprovalsControllerCore":2,
        "neverMergePathPrefixes":[".github/","private/","secrets/","credentials/"],
        "neverMergePaths":[
            "docs/bosla_bsa400_owner_authorization.json",
            "docs/bosla_bsa431_existing_task_authorization.json",
            "docs/bosla_bsa443_reviewed_integration_authorization.json",
            "docs/bosla_bsa443_reviewed_integration_pin.json",
            "docs/bosla_bsa444_reviewed_integration_authorization.json",
            "docs/bosla_bsa444_reviewed_integration_pin.json",
            "docs/bosla_portable_development_policy_v9.json"],
        "requireEveryPRSeparateCIMergeProof":True,
    }
    if any(config.get(k)!=v for k,v in expected.items()):
        raise ReviewHold("BSA444_STANDING_REVIEW_PERMISSION_ESCALATION")
    return config


def _check_controller(controller: dict,root: Path) -> dict:
    proof=controller.get("scienceEvidence") or {}
    count=controller.get("scientificAccepted")
    if (type(count) is not int or not 89 <= count <= 429
            or proof.get("status") not in (
                "BSA400_ORIGINAL_SERWAY_SIGNED_SCIENCE_REVERIFIED",
                "BSA470_ORIGINAL_SIGNED_SCIENCE_INDEPENDENTLY_REVERIFIED")
            or proof.get("independentlyAccepted") != count
            or proof.get("publicationAuthorized") is not False
            or controller.get("publicationAuthorized") is not False
            or controller.get("newAcademicAdmissions") != 0
            or controller.get("sourceMutationAuthorizedByThisCycle") is not False):
        raise ReviewHold("BSA444_INDEPENDENT_SCIENCE_PRECONDITION_MISSING")
    git=g.git_reconcile(root)
    if (git.get("mainSha")!=git.get("localSha")
            or git.get("localSha")!=controller.get("currentMainSha")
            or git.get("branch") not in ("","main")):
        raise ReviewHold("BSA444_NOT_CLEAN_PROTECTED_MAIN")
    return git


def _open_prs(root: Path, policy: dict) -> list[dict]:
    data=g._gh_json(root,[
        "pr","list","--repo",REPO,"--state","open",
        # Review-approved and owner-delegated source validation PRs must
        # both be discoverable. Never silently discard the second category.
        "--limit",str(policy["maxOpenPRsConsidered"]),"--json",
        "number,headRefOid,headRefName,baseRefName,baseRefOid,"
        "isDraft,reviewDecision,mergeStateStatus,createdAt,author"])
    if not isinstance(data,list) or len(data)>policy["maxOpenPRsConsidered"]:
        raise ReviewHold("BSA444_PR_REVIEW_QUEUE_NOT_BOUNDED")
    numbers=set()
    for row in data:
        n=row.get("number") if isinstance(row,dict) else None
        if type(n) is not int or n < 1 or n in numbers:
            raise ReviewHold("BSA444_UNTRUSTED_PR_REVIEW_QUEUE")
        numbers.add(n)
    return sorted(data,key=lambda x:(str(x.get("createdAt","")),x["number"]),
                  reverse=True)  # Newest candidates must not vanish behind old holds.


def _change_scope(root:Path, pr_number:int,policy:dict,
                  *, allowed_owner_exact_paths:frozenset[str]=frozenset()) -> int:
    files=g._gh_json(root,["api",f"repos/{REPO}/pulls/{pr_number}/files?per_page=100",
                           "--jq","[.[] | {filename, status}]"])
    if not isinstance(files,list) or not 1<=len(files)<=MAX_FILES:
        raise ReviewHold("BSA444_UNBOUNDED_DIFF_SCOPE")
    names=[]
    for row in files:
        name=row.get("filename") if isinstance(row,dict) else None
        if (not isinstance(name,str) or not name
                or name.startswith("/") or ".." in name.split("/")
                or row.get("status") in ("removed","renamed")
                or any(name.startswith(p) for p in policy["neverMergePathPrefixes"])
                or (name in policy["neverMergePaths"]
                    and name not in allowed_owner_exact_paths)):
            raise ReviewHold("BSA444_PROTECTED_OR_DESTRUCTIVE_CODE_CHANGE")
        names.append(name)
    if len(set(names))!=len(names):
        raise ReviewHold("BSA444_DUPLICATE_CHANGED_PATH")
    if (not any(n.startswith("docs/code_pr_manifests/") and n.endswith(".json")
                for n in names)
            or not any(n.startswith("tests/test_bsa") and n.endswith(".py")
                       for n in names)
            or "docs/recurrence_registry.json" not in names
            or "docs/FAILURE_TO_FIX_LEDGER.md" not in names):
        raise ReviewHold("BSA444_REGISTERED_TECHNICAL_RECOVERY_EVIDENCE_MISSING")
    # BSA445: Only *new* non-model validation modules + new BSA regression
    # tests may use owner's standing machine-CI authorization. Source/core
    # controller changes still require genuinely distinct GitHub reviewers.
    # No model-worker bsa415_* payload can be silently promoted.
    added_code=[row for row in files if isinstance(row,dict)
                and row.get("filename","").startswith(
                    tuple(policy["ownerDelegatedCodePrefixes"]))]
    low_risk=(len(files)<=policy["ownerDelegatedMaxChangedFiles"]
              and added_code
              and any(n.startswith(tuple(policy["ownerDelegatedTestPrefixes"]))
                      for n in names)
              and all((row.get("filename","").startswith(
                             ("docs/","tests/","app_generator/validation/"))
                       and (not row["filename"].endswith(".py")
                            or row.get("status")=="added")
                       and not row["filename"].startswith(
                           ("app_generator/validation/bsa415_",
                            "tests/test_bsa415_")))
                      for row in files))
    if low_risk:
        return 0  # Distinctly labeled owner-delegated CI, NOT human review.
    high_risk=any(n.startswith(("scripts/","app_generator/runtime/"))
                  for n in names)
    return (policy["minimumIndependentApprovalsControllerCore"]
            if high_risk else policy["minimumIndependentApprovalsNormal"])


def _independent_approvals(root: Path, pr:dict, required:int) -> list[str]:
    if pr.get("reviewDecision")!="APPROVED":
        raise ReviewHold("BSA444_INDEPENDENT_GITHUB_APPROVAL_REQUIRED")
    author=pr.get("author")
    author_login=author.get("login") if isinstance(author,dict) else None
    head=pr.get("headRefOid")
    if (not isinstance(author_login,str) or not author_login
            or not isinstance(head,str) or not SHA40.fullmatch(head)):
        raise ReviewHold("BSA444_PR_AUTHOR_OR_HEAD_UNVERIFIED")
    reviews=g._gh_json(root,["api",f"repos/{REPO}/pulls/{pr['number']}/reviews?per_page=100",
                             "--jq","[.[] | {user:{login:.user.login},state,submitted_at,commit_id}]"])
    if not isinstance(reviews,list) or len(reviews)>100:
        raise ReviewHold("BSA444_UNBOUNDED_REVIEW_HISTORY")
    latest={}
    for row in reviews:
        if not isinstance(row,dict) or not isinstance(row.get("user"),dict):
            raise ReviewHold("BSA444_INVALID_REVIEW_RECORD")
        who=row["user"].get("login")
        state=row.get("state")
        when=row.get("submitted_at")
        if not isinstance(who,str) or not who or state not in (
                "APPROVED","CHANGES_REQUESTED","COMMENTED","DISMISSED","PENDING"):
            raise ReviewHold("BSA444_INVALID_REVIEW_RECORD")
        if when and isinstance(when,str):
            current=latest.get(who)
            if current is None or str(current.get("submitted_at","")) <= when:
                latest[who]=row
    reviewers=[]
    for who,review in sorted(latest.items()):
        if who==author_login or review.get("state")!="APPROVED":
            continue
        if review.get("commit_id")!=head:
            continue
        permission=g._gh_json(root,["api",f"repos/{REPO}/collaborators/{who}/permission"])
        if isinstance(permission,dict) and permission.get("permission") in (
                "write","maintain","admin"):
            reviewers.append(who)
    if len(reviewers)<required:
        raise ReviewHold("BSA444_NO_INDEPENDENT_CURRENT_HEAD_REVIEW")
    return reviewers


def _owner_delegated_low_risk(root:Path, pr:dict, policy:dict,
                              *, allow_approved:bool=False) -> None:
    """Owner-delegated CI is NOT a GitHub code review or science approval."""
    author=pr.get("author")
    login=author.get("login") if isinstance(author,dict) else None
    accepted_decisions = ("",None,"REVIEW_REQUIRED","APPROVED") if allow_approved else (
        "",None,"REVIEW_REQUIRED")
    if (login != policy["ownerDelegatedOnlyOwnAuthoredPrs"]
            or pr.get("reviewDecision") not in accepted_decisions):
        raise ReviewHold("BSA445_OWNER_SCOPE_OR_REVIEW_OBJECTION")
    reviews=g._gh_json(root,["api",
        f"repos/{REPO}/pulls/{pr['number']}/reviews?per_page=100",
        "--jq","[.[] | {user:{login:.user.login},state,submitted_at,commit_id}]"])
    if not isinstance(reviews,list) or len(reviews)>100:
        raise ReviewHold("BSA445_UNVERIFIED_REVIEW_OBJECTION_HISTORY")
    latest={}
    for record in reviews:
        if not isinstance(record,dict) or not isinstance(record.get("user"),dict):
            raise ReviewHold("BSA445_MALFORMED_REVIEW_HISTORY")
        who=record["user"].get("login")
        state=record.get("state")
        date=record.get("submitted_at")
        if (not isinstance(who,str) or not who
                or state not in ("APPROVED","CHANGES_REQUESTED",
                                 "COMMENTED","DISMISSED","PENDING")):
            raise ReviewHold("BSA445_MALFORMED_REVIEW_HISTORY")
        if who not in latest or str(date or "") >= str(
                latest[who].get("submitted_at") or ""):
            latest[who]=record
    if any(v.get("state")=="CHANGES_REQUESTED" for v in latest.values()):
        raise ReviewHold("BSA445_UNRESOLVED_INDEPENDENT_REVIEW_OBJECTION")


def _checkpoint(state:Path, body:dict) -> dict:
    result={**body,"recordedUtc":datetime.now(timezone.utc).isoformat(),
            "newAcademicAdmissions":0,"studentPublicationAuthorized":False,
            "scientificHmacAdmissionAuthorized":False,"paidApiCalls":0,
            "newScheduledTasks":0}
    _write(state/STATUS,result)
    return result


def _intent_file(state:Path,number:int) -> Path:
    return state/f"bsa444-reviewed-merge-intent-{number}.json"


def _record_intent(state:Path,number:int,head:str,before:str,
                   mode:str="INDEPENDENT_GITHUB_REVIEW") -> None:
    statuses={
        "INDEPENDENT_GITHUB_REVIEW":
            "BSA444_INDEPENDENTLY_REVIEWED_PR_MERGE_INTENT",
        "OWNER_DELEGATED_DUAL_CI":
            "BSA445_OWNER_DELEGATED_PR_MERGE_INTENT",
        "BSA456_OWNER_DELEGATED_BOUNDED_DUAL_CI":
            "BSA456_BOUNDED_TECHNICAL_MERGE_INTENT",
        "BSA456_EXPLICIT_OWNER_EXACT_HEAD_DUAL_CI":
            "BSA456_OWNER_EXACT_MERGE_INTENT",
    }
    if mode not in statuses:
        raise ReviewHold("BSA456_UNKNOWN_INTEGRATION_AUTHORIZATION")
    body=dict(status=statuses[mode],
              number=number,headSha=head,mainBefore=before,
              newAcademicAdmissions=0,studentPublicationAuthorized=False)
    path=_intent_file(state,number)
    if path.is_file():
        if _read(path)!=body:
            raise ReviewHold("BSA444_PRIOR_UNCERTAIN_MERGE_INTENT")
        # An identical intent is an uncertain effect; never resubmit.
        raise ReviewHold("BSA444_PRIOR_MERGE_INTENT_REQUIRES_READBACK")
    _write(path,body)


def _recover_pending_inner(*,root:Path,state:Path) -> dict:
    """Guarded no-replay recovery of a GitHub merge already acknowledged.

    A new host checkout may be installed ONLY if an immutable old-head
    intent and GitHub main ancestor/readback prove the exact prior merge.
    No new merge request is ever submitted in this recovery function.
    """
    if not state.is_dir():
        return {"status":"BSA444_NO_OWNED_MERGE_INTENT"}
    intent_paths=sorted(state.glob("bsa444-reviewed-merge-intent-*.json"))
    if not intent_paths:
        return {"status":"BSA444_NO_OWNED_MERGE_INTENT"}
    if len(intent_paths)>30 or state.is_symlink():
        return _checkpoint(state,dict(
            status="BSA444_MERGE_RECONCILIATION_HELD",
            errorCode="BSA444_UNBOUNDED_OR_UNSAFE_MERGE_HISTORY",
            automaticCodeMerge=False))
    with legacy._singleflight(state):
        try:
            owner_policy(root)
            git=g.git_reconcile(root,fetch=False)
            if git["localSha"]==git["mainSha"]:
                return {"status":"BSA444_CURRENT_MAIN_ALREADY_DEPLOYED"}
            candidates=[]
            for path in intent_paths:
                if path.is_symlink():
                    raise ReviewHold("BSA444_MERGE_INTENT_SYMLINK")
                data=_read(path)
                number=data.get("number")
                head=data.get("headSha")
                before=data.get("mainBefore")
                if (type(number) is not int or number<1
                        or path!=_intent_file(state,number)
                        or data.get("status") not in (
                            "BSA444_INDEPENDENTLY_REVIEWED_PR_MERGE_INTENT",
                            "BSA445_OWNER_DELEGATED_PR_MERGE_INTENT",
                            "BSA456_BOUNDED_TECHNICAL_MERGE_INTENT",
                            "BSA456_OWNER_EXACT_MERGE_INTENT")
                        or not SHA40.fullmatch(str(head))
                        or not SHA40.fullmatch(str(before))
                        or data.get("newAcademicAdmissions")!=0
                        or data.get("studentPublicationAuthorized") is not False):
                    raise ReviewHold("BSA444_MERGE_INTENT_TAMPERED")
                if before==git["localSha"]:
                    candidates.append(data)
            if len(candidates)!=1:
                raise ReviewHold("BSA444_NO_UNIQUE_PRIOR_MERGE_ORIGINAL")
            intent=candidates[0]
            pr=integrator.get_pr(root,intent["number"])
            if (pr.get("state")!="MERGED"
                    or pr.get("headRefOid")!=intent["headSha"]):
                raise ReviewHold("BSA444_UNCERTAIN_MERGE_RESULT_NO_REPLAY")
            integrator.verify_protected_main(root)
            g._call(["git","fetch","--no-tags","origin","main"],cwd=root,timeout=180)
            actual=g._call(["git","rev-parse","FETCH_HEAD"],cwd=root)
            if actual!=git["mainSha"]:
                raise ReviewHold("BSA444_NEW_MAIN_CHANGED_DURING_READBACK")
            if subprocess.run(["git","merge-base","--is-ancestor",
                               intent["headSha"],actual],cwd=root,
                              capture_output=True,timeout=30,
                              creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0)).returncode:
                raise ReviewHold("BSA444_REVIEWED_HEAD_NOT_MAIN_ANCESTOR")
            legacy._refresh(root,intent["mainBefore"],actual)
            return _checkpoint(state,dict(
                status="BSA444_RECONCILED_PROTECTED_CODE_MERGE_NO_REPLAY",
                pr=intent["number"],headSha=intent["headSha"],
                mainAfter=actual,automaticCodeMerge=False,newMergeCalls=0,
                nextDeterministicExecution="EXISTING_SCHEDULE_ONLY"))
        except (ReviewHold,g.GateStop,OSError,ValueError,
                subprocess.SubprocessError) as exc:
            return _checkpoint(state,dict(
                status="BSA444_MERGE_RECONCILIATION_HELD",
                errorCode=getattr(exc,"code",str(exc))[:180],
                automaticCodeMerge=False))


def _reconcile_inner(*,root:Path,state:Path,controller:dict,execute:bool=False,
                     expected_decision:dict|None=None) -> dict:
    """Bounded peer-reviewed or owner-delegated technical PR continuation."""
    with legacy._singleflight(state):
        try:
            policy=owner_policy(root)
            git=_check_controller(controller,root)
            candidates=_open_prs(root,policy)
            blocked=[]
            recovery_result=None
            for row in candidates:
                try:
                    # BSA455: classify every skipped candidate. Only the existing
                    # BSA445/peer code-scope gate may request a bounded CI repair;
                    # no scientific admission or protected-branch bypass follows.
                    disposition=stalled.precheck_hold(row,git["mainSha"])
                    if disposition is not None:
                        record={"pr":row["number"],"reason":disposition}
                        if (disposition=="BSA455_REQUIRED_CHECK_OR_REVIEW_BLOCKED"
                                and recovery_result is None):
                            needed=_change_scope(root,row["number"],policy)
                            if needed:
                                _independent_approvals(root,row,needed)
                            else:
                                _owner_delegated_low_risk(root,row,policy)
                            recovery_result=stalled.recover_cancelled_push_ci_once(
                                root=root,state=state,pr=row,
                                main_sha=git["mainSha"],
                                approved_code_scope=True,execute=execute)
                            record["ciRecovery"]=recovery_result
                        blocked.append(record)
                        continue
                    # BSA456: a genuine owner-directed, immutable exception
                    # is independent of a peer-review count. Authorization
                    # artifacts must exist outside the PR and match exact
                    # owner identity, head, main and complete changed path set.
                    exact_owner=None
                    owner_error=None
                    try:
                        exact_owner=owner456.owner_exact(
                            root=root,state=state,pr=row,main_sha=git["mainSha"])
                    except owner456.AuthorizationHold as exc:
                        owner_error=exc  # Exact grant failure is not an approval.
                    exceptional=frozenset((
                        exact_owner or {}).get("allowedExceptionalPaths",[]))
                    needed=_change_scope(
                        root,row["number"],policy,
                        allowed_owner_exact_paths=exceptional)
                    peer_error=None
                    peer_reviewers=None
                    # A valid peer review must never be vetoed by BSA445 owner
                    # eligibility, which applies only to the standing route.
                    # An exact-only protected path cannot borrow peer rights.
                    if not exceptional:
                        try:
                            peer_reviewers=_independent_approvals(
                                root,row,needed or policy["minimumIndependentApprovalsNormal"])
                        except ReviewHold as exc:
                            peer_error=exc
                    else:
                        peer_error=ReviewHold("BSA444_EXACT_ONLY_PATH_NOT_PEER_REVIEW")
                    if peer_reviewers is not None:
                        reviewers=peer_reviewers
                        authorization_mode="INDEPENDENT_GITHUB_REVIEW"
                    elif exact_owner:
                        # Exact owner authority is separate from standing CI;
                        # APPROVED aggregate state is not an objection.
                        # Detailed review history still blocks live objections.
                        _owner_delegated_low_risk(
                            root,row,policy,allow_approved=True)
                        reviewers=[]
                        authorization_mode=exact_owner["authorizationMode"]
                    elif needed:
                        try:
                            safe=owner456.standing_safe_new_technical(
                                root=root,pr=row,main_sha=git["mainSha"])
                            _owner_delegated_low_risk(root,row,policy)
                            reviewers=[]
                            authorization_mode=safe["authorizationMode"]
                        except (owner456.AuthorizationHold,ReviewHold) as safe_exc:
                            reasons=[str(x) for x in (owner_error,peer_error,safe_exc) if x]
                            raise ReviewHold(" | ".join(reasons)) from safe_exc
                    else:
                        _owner_delegated_low_risk(root,row,policy)
                        reviewers=[]
                        authorization_mode="OWNER_DELEGATED_DUAL_CI"
                    head=row["headRefOid"]
                    proof=integrator.premerge_review(root,row["number"],head)
                    if (proof.get("mainBefore")!=git["mainSha"]
                            or (proof.get("ci") or {}).get("status")
                               != "BSA396_EXACT_TWO_CI_GREEN"):
                        raise ReviewHold("BSA444_EXACT_PROTECTED_CODE_GATE_UNVERIFIED")
                    release_decision={
                        "pr":row["number"],"headSha":head,
                        "mainBefore":git["mainSha"],
                        "authorizationMode":authorization_mode,
                        "reviewers":sorted(reviewers),
                    }
                    if exact_owner and authorization_mode==(
                            "BSA456_EXPLICIT_OWNER_EXACT_HEAD_DUAL_CI"):
                        signed=exact_owner.get("ownerIssuerVerification")
                        if (type(signed) is not dict
                                or signed.get("status")!=
                                  "BSA473_INDEPENDENT_PINNED_OWNER_SIGNATURE_VERIFIED"
                                or not re.fullmatch(r"[0-9a-f]{64}",
                                    str(signed.get("exactReleasePayloadSha256", "")))):
                            raise ReviewHold("BSA473_OWNER_ISSUER_EVIDENCE_UNVERIFIED")
                        release_decision["ownerIssuerEvidenceSha256"]=(
                            signed["exactReleasePayloadSha256"])
                    if execute and expected_decision is not None:
                        if (type(expected_decision) is not dict
                                or release_decision!=expected_decision):
                            raise ReviewHold(
                                "BSA473_STAGED_RELEASE_DECISION_CHANGED_NO_MERGE")
                    elif not execute and expected_decision is not None:
                        raise ReviewHold("BSA473_DECISION_ONLY_VALID_FOR_EXECUTION")
                    if not execute:
                        return _checkpoint(state,dict(
                            releaseDecision=release_decision,
                            status="BSA444_STANDING_APPROVED_CODE_ELIGIBLE",
                            pr=row["number"],headSha=head,reviewers=reviewers,
                            authorizationMode=authorization_mode,
                            automaticCodeMerge=False))
                    legacy._worker_inventory()
                    _record_intent(state,row["number"],head,git["mainSha"],
                                   mode=authorization_mode)
                    merged=integrator.merge_verified_pr(root,row["number"],
                                                        head,execute=True)
                    legacy._refresh(root,merged["mainBefore"],merged["mainAfter"])
                    return _checkpoint(state,dict(
                        status="BSA444_APPROVED_CODE_MERGED_GUARDED_DEPLOYED",
                        pr=row["number"],headSha=head,reviewers=reviewers,
                        authorizationMode=authorization_mode,
                        mainBefore=merged["mainBefore"],
                        mainAfter=merged["mainAfter"],
                        automaticCodeMerge=True,
                        nextDeterministicExecution="EXISTING_SCHEDULE_ONLY"))
                except (ReviewHold,legacy.IntegrationHold,g.GateStop,OSError,ValueError) as exc:
                    blocked.append(dict(pr=row["number"],
                                        reason=getattr(exc,"code",str(exc))[:360]))
            return _checkpoint(state,dict(
                status=("BSA455_CI_RECOVERY_CHECKPOINTED"
                        if recovery_result is not None
                        else "BSA444_NO_INDEPENDENTLY_APPROVED_ELIGIBLE_CODE_PR"),
                eligibleApprovedPRs=0,technicalReviewHolds=blocked[:20],
                ciRecoveryOutcome=recovery_result,
                nextDeterministicExecution="EXISTING_SCHEDULE_ONLY",
                automaticCodeMerge=False))
        except (ReviewHold,legacy.IntegrationHold,g.GateStop,OSError,ValueError,subprocess.SubprocessError) as exc:
            return _checkpoint(state,dict(
                status="BSA444_STANDING_REVIEWED_CODE_INTEGRATION_HELD",
                errorCode=getattr(exc,"code",str(exc))[:180],
                automaticCodeMerge=False))


def reconcile(*,root:Path,state:Path,controller:dict,execute:bool=False,
              expected_decision:dict|None=None) -> dict:
    """Normal BSA400 entrypoint; lock contention is a durable safe hold."""
    try:
        return _reconcile_inner(root=root,state=state,controller=controller,
                                execute=execute,expected_decision=expected_decision)
    except legacy.IntegrationHold as exc:
        return _checkpoint(state,dict(
            status="BSA444_STANDING_REVIEWED_CODE_INTEGRATION_HELD",
            errorCode=str(exc)[:180],automaticCodeMerge=False))


def recover_pending(*,root:Path,state:Path) -> dict:
    """Startup crash reconciliation; never replay an uncertain merge."""
    try:
        return _recover_pending_inner(root=root,state=state)
    except legacy.IntegrationHold as exc:
        return _checkpoint(state,dict(
            status="BSA444_MERGE_RECONCILIATION_HELD",
            errorCode=str(exc)[:180],automaticCodeMerge=False))
