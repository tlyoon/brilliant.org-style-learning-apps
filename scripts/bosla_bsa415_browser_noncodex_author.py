"""BSA415: native no-Codex browser creative author, no new scheduled task.

Run manually after the live Drive master was authenticated in this session.
Dedicated Chrome stays open in --loop mode for one-time interactive login.
The worker never replays an uncertain Send or runs proposed code directly.
A model proposal is only quarantined; independent science and GitHub gates
must be executed before academic acceptance or protected main integration.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone, timedelta
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import time

from app_generator.runtime.v3_noncodex_browser_adapter import NonCodexChromeBrowser
from app_generator.runtime.v3_noncodex_existing_chrome_uia import ExistingChromeUIABrowser
from app_generator.runtime import v3_noncodex_browser_science_worker as protocol
from app_generator.runtime import v3_noncodex_browser_format_repair as format_repair
from app_generator.runtime import bsa442_oversized_deferral_registry as deferrals
from app_generator.runtime.v3_verified_unsigned_science_selector import (
    select_original_serway_unsigned_tasks,
)
from scripts import bosla_portable_development_governor as g
from scripts import bosla_bsa435_conversation_lifecycle as lifecycle
from scripts.bosla_bsa411_unsigned_science_preflight import (
    independently_reopen_latest_signed_stage,
)
from scripts.bosla_bsa400_continuation_supervisor import (
    _singleflight, SOURCE, CANDIDATE, SOURCE_SHA, CANDIDATE_SHA, PRIVATE,
)

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_STATE = (Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData/Local")))
                 / "Microvid" / "BoslaBSA415")
STATUS_FILE = "last.json"


def _verified_cross_task_conversation_collision(
        state: Path, original: protocol.SourceBoundJob, receipt: dict,
) -> bool:
    """BSA429: fail closed when two distinct task Sends reuse one browser chat.

    A distinct source-bound task must start a NEW project conversation.
    Never parse or repair an earlier task's assistant text as a later task.
    Keep every original possible-Send receipt untouched and do not replay.
    """
    if (receipt.get("status") != "MODEL_REPLY_REJECTED"
            or receipt.get("replyConfirmed") is not True
            or receipt.get("jobIdentity") != original.identity):
        return False
    url=receipt.get("conversationUrl")
    if (not isinstance(url, str) or
            not url.startswith(format_repair.PROJECT)
            or len(url) > 350):
        return False
    recorded=receipt.get("recordedAtUtc")
    if not isinstance(recorded, str):
        raise protocol.AuthorHold("BSA429_UNDATED_MODEL_SEND_CANNOT_CLASSIFY")
    paths=sorted(state.glob("attempt-*.json"))
    if len(paths) > 500:
        raise protocol.AuthorHold("BSA429_UNBOUNDED_ATTEMPT_COLLISION_HISTORY")
    for path in paths:
        if path == protocol.attempt_path(state, original):
            continue
        previous=protocol._read_json(path)
        if previous.get("conversationUrl") != url:
            continue
        other=previous.get("job")
        if not isinstance(other, dict):
            raise protocol.AuthorHold("BSA429_CROSS_CHAT_ATTEMPT_MISSING_JOB")
        if other.get("taskId") == original.task_id:
            continue
        if (previous.get("replyConfirmed") is not True
                or previous.get("status") not in
                    ("MODEL_REPLY_REJECTED", "PROPOSAL_QUARANTINED")):
            raise protocol.AuthorHold("BSA429_CHAT_COLLISION_NOT_TERMINALLY_RECONCILED")
        older=previous.get("recordedAtUtc")
        if not isinstance(older, str):
            raise protocol.AuthorHold("BSA429_CHAT_COLLISION_UNDATED_PREDECESSOR")
        if older >= recorded:
            continue  # only quarantine the later Send, never the prior one
        try:
            old_job=protocol.SourceBoundJob(
                task_id=other["taskId"], base_head=other["baseHead"],
                source_sha=other["originalSourceSha256"],
                candidate_sha=other["frozenCandidateSha256"],
                signed_count=other["independentlySignedCount"],
                activity_id=other["activityId"], kind=other["kind"],
                surface_path=other["surfacePath"],
                surface_sha=other["surfaceSha256"])
        except (KeyError, TypeError, ValueError) as exc:
            raise protocol.AuthorHold("BSA429_COLLISION_PREDECESSOR_MALFORMED") from exc
        if (previous.get("jobIdentity") != old_job.identity
                or path.name != "attempt-" + old_job.identity + ".json"
                or old_job.source_sha != original.source_sha
                or old_job.candidate_sha != original.candidate_sha
                or old_job.signed_count != original.signed_count):
            raise protocol.AuthorHold("BSA429_COLLISION_ATTEMPT_OR_SOURCE_TAMPERED")
        evidence={
            "status": "BSA429_CONFIRMED_DIFFERENT_TASKS_SAME_CHROME_CONVERSATION",
            "previousTaskId": old_job.task_id,
            "previousJobIdentity": old_job.identity,
            "laterTaskId": original.task_id,
            "laterJobIdentity": original.identity,
            "conversationUrl": url,
            "originalSourceSha256": original.source_sha,
            "frozenCandidateSha256": original.candidate_sha,
            "independentlySignedBefore": original.signed_count,
            "noDuplicateSend": True,
            "modelOutputNotTrusted": True,
            "academicAcceptanceAdvanced": False,
            "newAcademicAdmissions": 0,
            "publicationAuthorized": False,
        }
        target=state / ("conversation-collision-" + original.identity + ".json")
        if target.exists() or target.is_symlink():
            if protocol._read_json(target) != evidence:
                raise protocol.AuthorHold("BSA429_COLLISION_RECEIPT_TAMPERED")
        else:
            protocol._atomic_json(target, evidence)
        return True
    return False


def _aged_once_only_repair_can_be_deferred(
        state: Path, original: protocol.SourceBoundJob, receipt: dict,
        repair: dict, *, now: datetime | None = None,
        minimum_age_seconds: int = 20 * 60) -> bool:
    """BSA431: independent work can proceed while an old Send stays UNKNOWN.

    The repair itself is never declared failed or retried. The existing UIA
    adapter independently refuses leaving an actively generating chat, an
    unsent draft, or an unverifiable project conversation. This simply frees
    other disjoint source-bound work, not the uncertain academic task.
    """
    if (receipt.get("status") != "MODEL_REPLY_REJECTED"
            or receipt.get("replyConfirmed") is not True
            or receipt.get("jobIdentity") != original.identity
            or repair.get("status") != "REPAIR_OUTCOME_UNCERTAIN"
            or repair.get("possibleSend") is not True
            or repair.get("replyConfirmed") is not False):
        return False
    raw_sha = receipt.get("modelReplySha256")
    if not isinstance(raw_sha, str) or not protocol.SHA64.fullmatch(raw_sha):
        raise protocol.AuthorHold("BSA431_UNVERIFIED_ORIGINAL_REPAIR_SHA")
    key = format_repair.repair_id(original, raw_sha)
    if (repair.get("repairIdentity") != key
            or repair.get("originalIdentity") != original.identity
            or repair.get("originalReplySha256") != raw_sha
            or repair.get("originalJob") != original.as_dict()
            or repair.get("originalConversationUrl") != receipt.get("conversationUrl")
            or repair.get("repairMode") not in ("original_chat", "fresh_project")):
        raise protocol.AuthorHold("BSA431_UNCERTAIN_REPAIR_JOURNAL_TAMPERED")
    raw_time = repair.get("createdAtUtc") or receipt.get("recordedAtUtc")
    try:
        started = datetime.fromisoformat(raw_time)
    except (ValueError, KeyError, TypeError) as exc:
        raise protocol.AuthorHold("BSA431_UNDATED_UNCERTAIN_REPAIR") from exc
    now = now or datetime.now(timezone.utc)
    if started.tzinfo is None or now.tzinfo is None or started > now:
        raise protocol.AuthorHold("BSA431_UNCERTAIN_REPAIR_CLOCK_INVALID")
    age = (now - started).total_seconds()
    # Legacy repair receipts have no createdAtUtc; require a longer age
    # before selecting other tasks to avoid a fresh repair being interrupted.
    required = (minimum_age_seconds if repair.get("createdAtUtc")
                else max(minimum_age_seconds, 40 * 60))
    return age >= required


def _clear_journaled_aged_worker_repair_draft(
        state: Path, current: protocol.SourceBoundJob, browser) -> dict:
    """BSA432: resolve only the known unsent worker-owned composer residue.

    The original model and one-time repair Sends remain UNKNOWN/rejected as
    originally journaled; this operation never sends or signs anything.
    """
    prior=protocol.original_unfinished_attempt(state,current)
    if prior is None:
        raise protocol.AuthorHold("BSA432_UNCERTAIN_REPAIR_JOB_NOT_FOUND")
    receipt=protocol._read_json(protocol.attempt_path(state,prior))
    raw_sha=receipt.get("modelReplySha256")
    if not isinstance(raw_sha,str) or not protocol.SHA64.fullmatch(raw_sha):
        raise protocol.AuthorHold("BSA432_ORIGINAL_REPLY_SHA_INVALID")
    key=format_repair.repair_id(prior,raw_sha)
    journal=format_repair.repair_path(state,key)
    repair=protocol._read_json(journal)
    if not _aged_once_only_repair_can_be_deferred(
            state,prior,receipt,repair):
        raise protocol.AuthorHold("BSA432_UNCERTAIN_REPAIR_NOT_AGED_OR_BOUND")
    if repair.get("repairMode")!="original_chat":
        raise protocol.AuthorHold("BSA432_ONLY_ORIGINAL_CHAT_DRAFT_CAN_BE_CLEARED")
    if not hasattr(browser,"clear_exact_worker_owned_repair_draft"):
        raise protocol.AuthorHold("BSA432_REVIEWED_CHROME_DRAFT_ADAPTER_REQUIRED")
    original_raw=format_repair.original_reply_path(state,raw_sha).read_text(
        encoding="utf8")
    paths=format_repair.source_paths(original_raw)
    expected_prompt=format_repair.repair_prompt(prior,raw_sha,paths)
    expected_sha=repair.get("promptSha256")
    if (not isinstance(expected_sha,str)
            or format_repair.digest(expected_prompt)!=expected_sha):
        raise protocol.AuthorHold("BSA432_REPAIR_PROMPT_JOURNAL_MISMATCH")
    target=state/("known-worker-draft-"+key+".json")
    proof={
        "status":"BSA432_EXACT_WORKER_DRAFT_CLEAR_INTENT",
        "repairIdentity":key,
        "originalIdentity":prior.identity,
        "originalTaskId":prior.task_id,
        "originalReplySha256":raw_sha,
        "expectedPromptSha256":expected_sha,
        "originalConversationUrl":receipt["conversationUrl"],
        "originalSourceSha256":prior.source_sha,
        "frozenCandidateSha256":prior.candidate_sha,
        "independentlySignedBefore":prior.signed_count,
        "originalRepairStillUncertain":True,
        "newModelSends":0,"newAcademicAdmissions":0,
        "publicationAuthorized":False,
    }
    if target.exists() or target.is_symlink():
        previous=protocol._read_json(target)
        if (previous.get("repairIdentity")!=key
                or previous.get("expectedPromptSha256")!=expected_sha
                or previous.get("originalIdentity")!=prior.identity):
            raise protocol.AuthorHold("BSA432_WORKER_DRAFT_CLEAR_EVIDENCE_TAMPERED")
    else:
        protocol._atomic_json(target,proof)
    cleared=browser.clear_exact_worker_owned_repair_draft(
        conversation_url=receipt["conversationUrl"],
        repair_prompt=expected_prompt,
        journal_prompt_sha256=expected_sha)
    proof["status"]=(
        "BSA432_EXACT_WORKER_DRAFT_CLEARED_NO_REPLAY" if cleared
        else "BSA432_COMPOSER_ALREADY_EMPTY_NO_REPLAY")
    protocol._atomic_json(target,proof)
    return proof


def _reconcile_exact_old_worker_draft_on_launch(
        state: Path, browser) -> dict | None:
    """BSA432: startup reconciliation BEFORE selecting a new source task.

    The BSA426 selector correctly SKIPS aged uncertain repairs, so cleanup
    only in the *selected* task's main loop misses the old unsent repair
    prompt and BSA429's nonempty-draft guard blocks the next task. Reconcile
    the exact worker-owned draft from the old /c/ journal under one
    singleflight BEFORE selecting another unsigned source task.
    """
    if (not hasattr(browser, "clear_exact_worker_owned_repair_draft")
            or not hasattr(browser, "_url")):
        return None  # scripted/non-UIA test adapters never edit composer
    browser.attach()
    live_url=browser._url()
    if (not isinstance(live_url,str)
            or not live_url.startswith(format_repair.PROJECT)):
        return None
    attempts=sorted(state.glob("attempt-*.json"))
    if len(attempts)>500:
        raise protocol.AuthorHold("BSA432_UNBOUNDED_OLD_DRAFT_ATTEMPT_HISTORY")
    candidates=[]
    for path in attempts:
        receipt=protocol._read_json(path)
        if (receipt.get("status")!="MODEL_REPLY_REJECTED"
                or receipt.get("replyConfirmed") is not True
                or receipt.get("conversationUrl")!=live_url):
            continue
        old=receipt.get("job")
        if not isinstance(old,dict):
            raise protocol.AuthorHold("BSA432_OLD_DRAFT_JOB_MISSING")
        try:
            original=protocol.SourceBoundJob(
                task_id=old["taskId"],base_head=old["baseHead"],
                source_sha=old["originalSourceSha256"],
                candidate_sha=old["frozenCandidateSha256"],
                signed_count=old["independentlySignedCount"],
                activity_id=old["activityId"],kind=old["kind"],
                surface_path=old["surfacePath"],
                surface_sha=old["surfaceSha256"])
        except (TypeError,KeyError,ValueError) as exc:
            raise protocol.AuthorHold("BSA432_OLD_DRAFT_JOB_INVALID") from exc
        if (receipt.get("jobIdentity")!=original.identity
                or path.name!="attempt-"+original.identity+".json"
                or original.source_sha!=SOURCE_SHA
                or original.candidate_sha!=CANDIDATE_SHA):
            raise protocol.AuthorHold("BSA432_OLD_DRAFT_SOURCE_IDENTITY_CHANGED")
        raw_sha=receipt.get("modelReplySha256")
        if not isinstance(raw_sha,str) or not protocol.SHA64.fullmatch(raw_sha):
            raise protocol.AuthorHold("BSA432_OLD_DRAFT_REPLY_SHA_INVALID")
        journal=format_repair.repair_path(
            state,format_repair.repair_id(original,raw_sha))
        if not journal.exists():
            continue
        pending=protocol._read_json(journal)
        if pending.get("status")!="REPAIR_OUTCOME_UNCERTAIN":
            continue
        if _aged_once_only_repair_can_be_deferred(
                state,original,receipt,pending):
            candidates.append(original)
    if len(candidates)>1:
        raise protocol.AuthorHold("BSA432_AMBIGUOUS_OLD_WORKER_DRAFT_SOURCE")
    if not candidates:
        return None
    return _clear_journaled_aged_worker_repair_draft(
        state,candidates[0],browser)


def _terminal_model_lane(state: Path, proposed: protocol.SourceBoundJob) -> str | None:
    """Never infer a scientific failure from a malformed model response.

    A completed untrusted proposal belongs to independent review, and an
    exhausted one-time format repair belongs to a scoped technical quarantine.
    An uncertain or not-yet-repaired Send is NOT eligible for skipping.
    """
    prior = protocol.original_unfinished_attempt(state, proposed)
    if prior is None:
        return None
    receipt = protocol._read_json(protocol.attempt_path(state, prior))
    if receipt.get("jobIdentity") != prior.identity:
        raise protocol.AuthorHold("BSA426_ORIGINAL_SEND_RECEIPT_IDENTITY_CHANGED")
    if receipt.get("status") == "PROPOSAL_QUARANTINED":
        return "INDEPENDENT_SCIENCE_REVIEW_PENDING"
    if receipt.get("status") != "MODEL_REPLY_REJECTED":
        return None
    reply_sha = receipt.get("modelReplySha256")
    if not isinstance(reply_sha, str) or not protocol.SHA64.fullmatch(reply_sha):
        raise protocol.AuthorHold("BSA426_ORIGINAL_REJECTION_SHA_UNVERIFIED")
    if _verified_cross_task_conversation_collision(state, prior, receipt):
        return "BSA429_CROSS_TASK_CHROME_CONVERSATION_QUARANTINED"
    repair_key = format_repair.repair_id(prior, reply_sha)
    path = format_repair.repair_path(state, repair_key)
    if not path.exists():
        return None  # first repair is still eligible for BSA419
    repaired = protocol._read_json(path)
    if (repaired.get("repairIdentity") != repair_key
            or repaired.get("originalIdentity") != prior.identity
            or repaired.get("originalReplySha256") != reply_sha
            or repaired.get("originalJob") != prior.as_dict()):
        raise protocol.AuthorHold("BSA426_REPAIR_RECEIPT_TAMPERED")
    if repaired.get("status") == "REPAIR_MODEL_CODE_REJECTED":
        return "TERMINAL_UNTRUSTED_CODE_FORMAT_QUARANTINE"
    if repaired.get("status") == "REPAIR_CODE_QUARANTINED":
        return "INDEPENDENT_SCIENCE_REVIEW_PENDING"
    if (repaired.get("status") == "REPAIR_OUTCOME_UNCERTAIN"
            and _aged_once_only_repair_can_be_deferred(
                state, prior, receipt, repaired)):
        return "BSA431_AGED_UNCERTAIN_REPAIR_DEFERRED_NO_RESEND"
    return None  # unknown Send remains unresolved, never fabricate completion


def _select_independent_lane(*, queue: dict, state: Path,
                             head: str, source_sha: str,
                             candidate_sha: str,
                             exclude_task_id: str | None = None) -> protocol.SourceBoundJob:
    """Find an unattempted source-signed task without changing 106/429."""
    if (exclude_task_id is not None and
            (not isinstance(exclude_task_id,str) or
             not protocol.SHA64.fullmatch(exclude_task_id))):
        raise protocol.AuthorHold("BSA441_EXCLUSION_TASK_ID_NOT_SHA_BOUND")
    roster = queue.get("eligibleTasks")
    if (not isinstance(roster, list)
            or not roster
            or len(roster) != queue.get("eligibleNotYetIndependentlyProven")):
        raise protocol.AuthorHold("BSA426_FULL_SOURCE_ELIGIBLE_ROSTER_MISSING")
    # BSA442: verify every queued job against its signed source roster before
    # allowing a persisted technical hold to suppress a future browser Send.
    # The old BSA441 single-ID exclusion would bounce A -> B -> A if two
    # oversized original replies were encountered in the same or next run.
    source_jobs = {}
    for row in roster:
        if not isinstance(row, dict) or not isinstance(row.get("taskId"), str):
            raise protocol.AuthorHold("BSA426_INVALID_SOURCE_ROSTER_ENTRY")
        proposal = protocol.select_job(
            queue, head=head, source_sha=source_sha,
            candidate_sha=candidate_sha, requested_task_id=row["taskId"])
        if proposal.task_id in source_jobs:
            raise protocol.AuthorHold("BSA442_DUPLICATE_SOURCE_TASK_ID")
        source_jobs[proposal.task_id] = proposal
    deferred_ids = deferrals.active_ids(
        state, head=head, source_sha=source_sha,
        candidate_sha=candidate_sha, signed_count=queue["signedAcademicCount"],
        eligible_jobs=source_jobs)
    quarantined = []
    selected = None
    for row in roster:
        proposal = source_jobs[row["taskId"]]
        if proposal.task_id == exclude_task_id or proposal.task_id in deferred_ids:
            quarantined.append({"taskId": proposal.task_id,
                "reason": (deferrals.ACTIVE_STATUS
                           if proposal.task_id in deferred_ids else
                           "BSA441_OVERSIZED_FRESH_REPAIR_DEFERRED_NO_SEND")})
            continue
        hold = _terminal_model_lane(state, proposal)
        if hold:
            quarantined.append({"taskId": proposal.task_id, "reason": hold})
            continue
        selected = proposal
        break
    # Durable scoped disposition, never a fake academic admission. This is
    # also the restart receipt for cross-session debugging of stalled lanes.
    protocol._atomic_json(state / "lane-disposition.json", {
        "status": ("BSA426_DISTINCT_ELIGIBLE_LANE_SELECTED" if selected
                   else "BSA426_ALL_ELIGIBLE_MODEL_LANES_REQUIRE_REVIEW"),
        "verifiedSourceSha256": source_sha,
        "verifiedCandidateSha256": candidate_sha,
        "verifiedSignedCount": queue["signedAcademicCount"],
        "currentCodeHead": head,
        "technicalOrReviewHolds": quarantined,
        "selectedUnsignedTaskId": selected.task_id if selected else None,
        "newAcademicAdmissions": 0,
        "publicationAuthorized": False,
        "codexUsed": False,
    })
    if selected is None:
        raise protocol.AuthorHold("BSA426_ALL_ELIGIBLE_MODEL_LANES_REQUIRE_REVIEW")
    return selected


def _verified_source_task(*, root: Path, private: Path, source: Path,
                          candidate: Path, main_head: str,
                          state: Path | None = None,
                          exclude_task_id: str | None = None) -> tuple[
                              protocol.SourceBoundJob, object]:
    """Re-open original source, real signed owner and all canonical exclusions."""
    verified = independently_reopen_latest_signed_stage(private)
    queue = select_original_serway_unsigned_tasks(
        source_pdf=source, candidate_path=candidate,
        verified_stage=verified["stage"], current_head=verified["sourceHead"])
    if state is None:
        job = protocol.select_job(
            queue, head=main_head, source_sha=SOURCE_SHA,
            candidate_sha=CANDIDATE_SHA)
    else:
        job = _select_independent_lane(
            queue=queue, state=state, head=main_head,
            source_sha=SOURCE_SHA, candidate_sha=CANDIDATE_SHA,
            exclude_task_id=exclude_task_id)
    package = json.loads(candidate.read_bytes())
    if not isinstance(package, dict) or not isinstance(package.get("activities"), list):
        raise protocol.AuthorHold("BSA415_FROZEN_PACKAGE_ROSTER_MISSING")
    hits = [a for a in package["activities"]
            if isinstance(a, dict) and a.get("id") == job.activity_id]
    if len(hits) != 1:
        raise protocol.AuthorHold("BSA415_TASK_ACTIVITY_NOT_FOUND")
    surface = hits[0]
    for part in job.surface_path.split("/"):
        if isinstance(surface, dict) and part in surface:
            surface = surface[part]
        elif isinstance(surface, list) and part.isdecimal() and int(part) < len(surface):
            surface = surface[int(part)]
        else:
            raise protocol.AuthorHold("BSA415_SOURCE_FIELD_PATH_DOES_NOT_EXIST")
    # Re-check original inputs after reading the private user candidate.
    if (sha256(source.read_bytes()).hexdigest() != SOURCE_SHA
            or sha256(candidate.read_bytes()).hexdigest() != CANDIDATE_SHA):
        raise protocol.AuthorHold("BSA415_SOURCE_CHANGED_AFTER_TASK_SELECTION")
    return job, surface


def _basic_result(status: str, job: protocol.SourceBoundJob, **fields) -> dict:
    return {
        "status": status,
        "taskId": job.task_id,
        "independentlySignedBefore": job.signed_count,
        "baseMain": job.base_head,
        "sourceSha256": job.source_sha,
        "academicAcceptanceAdvanced": False,
        "codeMergedIntoMain": False,
        "noCodex": True,
        "paidApiCalls": 0,
        "newScheduledTasks": 0,
        "publicationAuthorized": False,
        **fields,
    }


def _cycle(*, browser: NonCodexChromeBrowser,
           job: protocol.SourceBoundJob, surface: object,
           state: Path, source_repo: Path, send: bool) -> dict:
    """One idempotent task cycle; only active account proof permits one Send."""
    # BSA418: a Git maintenance merge changes job.base_head and its SHA
    # identity WITHOUT changing the unsigned academic task. Resume the
    # original Send under its original head; never create a second A106 Send.
    prior_job = protocol.original_unfinished_attempt(state, job)
    sent_job = prior_job or job
    attempt = protocol.attempt_path(state, sent_job)
    if attempt.exists():
        existing = protocol._read_json(attempt)
        if existing.get("jobIdentity") != sent_job.identity:
            raise protocol.AuthorHold("BSA415_PRIOR_ATTEMPT_DIFFERENT_TASK")
        status = existing.get("status")
        if status in ("PROPOSAL_QUARANTINED", "MODEL_REPLY_REJECTED"):
            return _basic_result(
                "BSA415_PREVIOUS_PROPOSAL_REVIEW_REQUIRED", job,
                journalStatus=status, workerStarted=False)
        # Never recreate or resubmit this exact task even after crash.
        response, url = browser.reconcile(sent_job.identity)
        new = protocol.record_reply(state, sent_job, response, source_repo, url)
        return _basic_result(
            ("BSA415_MODEL_PROPOSAL_QUARANTINED" if
             new["status"] == "PROPOSAL_QUARANTINED" else
             "BSA417_COMPLETED_MODEL_REPLY_REJECTED" if
             new["status"] == "MODEL_REPLY_REJECTED" else
             "BSA415_AMBIGUOUS_ONE_SEND_NO_REPLAY"),
            job, journalStatus=new["status"],
            originalSendBaseHead=sent_job.base_head,
            resumedAcrossCodeMerge=sent_job.base_head != job.base_head,
            replyConfirmed=new.get("replyConfirmed", False),
            workerStarted=False)
    auth = browser.check_ready(job.identity)
    if not auth.authenticated:
        return _basic_result(
            "BSA415_BROWSER_AUTH_REQUIRED", job,
            loginVisible=auth.visible_login,
            composerReady=auth.composer_ready,
            accountControlVerified=auth.account_control,
            sendAttempted=False, workerStarted=False)
    if not send:
        return _basic_result(
            "BSA415_AUTHENTICATED_BROWSER_PROBE_ONLY", job,
            sendAttempted=False, workerStarted=False)
    prompt = protocol.build_prompt(job, surface)
    try:
        browser.prepare_send(job.identity, prompt)
    except protocol.AuthorHold as exc:
        # No Send happened and NO journal was created. A UI layout change is
        # recoverable after a reviewed selector repair, not an ambiguous call.
        return _basic_result(
            "BSA415_PRE_SEND_UI_NOT_READY", job,
            errorCode=str(exc), sendAttempted=False, workerStarted=False)
    protocol.record_send_intent(state, job, prompt)
    # A crash or failed click is ambiguous; never resend this job.
    try:
        response, url = browser.send_once(
            job.identity, prompt, journal_written=True)
    except protocol.AuthorHold as exc:
        protocol.record_reply(state, job, None, source_repo)
        return _basic_result(
            "BSA415_AMBIGUOUS_ONE_SEND_NO_REPLAY", job,
            errorCode=str(exc), sendAttempted=True, workerStarted=False)
    result = protocol.record_reply(state, job, response, source_repo, url)
    return _basic_result(
        "BSA415_MODEL_PROPOSAL_QUARANTINED" if
        result["status"] == "PROPOSAL_QUARANTINED" else
        "BSA417_COMPLETED_MODEL_REPLY_REJECTED" if
        result["status"] == "MODEL_REPLY_REJECTED" else
        "BSA415_MODEL_SEND_UNVERIFIED_OR_REJECTED",
        job, journalStatus=result["status"],
        replyConfirmed=result.get("replyConfirmed", False),
        sendAttempted=True, workerStarted=False)


def _independently_check_next_job(*, state: Path, previous: protocol.SourceBoundJob,
                                  root: Path, private: Path, source: Path,
                                  candidate: Path) -> tuple[
                                      protocol.SourceBoundJob, object] | None:
    """After a signed-count change, reverify the original source before A(n+1).

    BSA400 telemetry triggers a new check; never use it as a signature.
    No model answer or editable queued task is authoritative.
    """
    highwater = state.parent / "BoslaBSA400" / "last-completed.json"
    if not highwater.is_file():
        return None
    observation = protocol._read_json(highwater, maximum=200_000)
    count = observation.get("scientificAccepted")
    if type(count) is not int or count <= previous.signed_count:
        return None
    git = g.git_reconcile(root, fetch=False)
    if (git.get("localSha") != git.get("mainSha")
            or git.get("localSha") == previous.base_head
            or git.get("branch") not in ("", "main")):
        return None
    candidate_job, surface = _verified_source_task(
        root=root, private=private, source=source, candidate=candidate,
        main_head=git["localSha"])
    transition = protocol.dispatch_after_signed_acceptance(
        previous, candidate_job, candidate_job.signed_count)
    protocol._atomic_json(
        state / ("dispatch-" + previous.identity + ".json"), transition)
    return candidate_job, surface


def _dispatch_same_frontier_independent_lane(
    *, state: Path, previous: protocol.SourceBoundJob,
    root: Path, private: Path, source: Path, candidate: Path,
    exclude_task_id: str | None = None,
) -> tuple[protocol.SourceBoundJob, object] | None:
    """Advance technical proposals, never pretend the signed count advanced."""
    if (exclude_task_id is not None and
            exclude_task_id != previous.task_id):
        raise protocol.AuthorHold("BSA441_EXCLUSION_NOT_PREVIOUS_SOURCE_TASK")
    git = g.git_reconcile(root, fetch=False)
    if (git.get("localSha") != git.get("mainSha")
            or git.get("branch") not in ("", "main")):
        raise protocol.AuthorHold("BSA426_VERIFIED_PROTECTED_MAIN_REQUIRED")
    next_job, surface = _verified_source_task(
        root=root, private=private, source=source, candidate=candidate,
        main_head=git["localSha"], state=state,
        exclude_task_id=exclude_task_id)
    if next_job.task_id == previous.task_id:
        return None
    if (next_job.signed_count != previous.signed_count
            or next_job.source_sha != previous.source_sha
            or next_job.candidate_sha != previous.candidate_sha):
        raise protocol.AuthorHold("BSA426_SOURCE_OR_SIGNATURE_FRONTIER_CHANGED")
    receipt = {
        "status": "BSA426_INDEPENDENT_UNSIGNED_LANE_DISPATCHED",
        "previousTaskId": previous.task_id,
        "nextTaskId": next_job.task_id,
        "verifiedSignedCount": previous.signed_count,
        "currentMain": git["localSha"],
        "originalSourceSha256": previous.source_sha,
        "frozenCandidateSha256": previous.candidate_sha,
        "newAcademicAdmissions": 0,
        "codeMergedIntoMain": False,
        "publicationAuthorized": False,
    }
    protocol._atomic_json(state / ("lane-handoff-" + previous.identity + ".json"),
                          receipt)
    return next_job, surface


def _disengage_unusable_shared_window(
        state: Path, job: protocol.SourceBoundJob,
        outcome: dict) -> dict | None:
    """Stop only this worker on irreversible exclusive-window loss.

    Exit naturally: the UIA browser.close() resets local handles and does not
    close Chrome. All original Send/repair journals stay untouched, including
    any ongoing or ambiguous model reply. Never click Send or replay a request.
    """
    if (outcome.get("status")!="BSA415_BROWSER_OR_SOURCE_WORKER_HELD"
            or outcome.get("errorCode")!=
                "BSA416_REFUSE_SHARED_MULTI_TAB_BROWSER_WINDOW"):
        return None
    result={**outcome,
        "status":"BSA436_SOURCE_AUTHOR_DISENGAGED_SHARED_WINDOW",
        "nativeWorkerExiting":True,
        "modelSendsReplayed":False,
        "userTabsOrDraftsModified":False,
        "existingImmutableSendJournalsPreserved":True,
        "newAcademicAdmissions":0,
        "publicationAuthorized":False,
    }
    protocol._atomic_json(state/STATUS_FILE,result)
    return result


def run(*, root: Path, private: Path, source: Path, candidate: Path,
        master: Path, live_sha: str, live_revision: str,
        state: Path, browser: NonCodexChromeBrowser,
        send: bool, loop: bool = False, sleep_seconds: int = 60,
        monotonic=time.monotonic, sleeper=time.sleep,
        max_lease_seconds: int = 24 * 3600,
        continue_independent_lanes: bool = False,
        max_independent_lanes: int = 3) -> dict:
    """Stay alive for login in --loop, but never bypass the fresh-master lease."""
    boot = g.bootstrap(root, master, live_sha=live_sha,
                       live_revision=live_revision, tool="chatgpt-web",
                       state_dir=state / "bootstrap")
    if boot.get("status") != "BSA396_PORTABLE_FIVE_GATE_BOOTSTRAP_VERIFIED":
        raise protocol.AuthorHold("BSA415_FRESH_CONTRACT_BOOTSTRAP_FAILED")
    git = boot["git"]
    if (git.get("localSha") != git.get("mainSha")
            or git.get("branch") not in ("", "main")):
        raise protocol.AuthorHold("BSA415_CLEAN_PROTECTED_MAIN_REQUIRED")
    state.mkdir(parents=True, exist_ok=True)
    started = monotonic()
    count = 0
    lane_dispatches = 1  # Includes the initial source-authenticated task.
    if not 1 <= max_independent_lanes <= 10:
        raise protocol.AuthorHold("BSA426_UNBOUNDED_MODEL_LANE_BUDGET")
    with _singleflight(state / "singleflight.lock"):
        try:
            if send and loop and continue_independent_lanes:
                _reconcile_exact_old_worker_draft_on_launch(
                    state, browser)
            # BSA432 startup must clean only the exact old source-bound
            # worker draft BEFORE BSA426 selects an unrelated eligible task.
            job, surface = _verified_source_task(
                root=root, private=private, source=source,
                candidate=candidate, main_head=git["mainSha"],
                state=state if continue_independent_lanes else None)
            while True:
                if monotonic() - started > max_lease_seconds:
                    outcome = _basic_result(
                        "BSA415_FRESH_DRIVE_SESSION_LEASE_EXPIRED", job,
                        workerStarted=False)
                    protocol._atomic_json(state / STATUS_FILE, outcome)
                    return outcome
                count += 1
                try:
                    outcome = _cycle(
                        browser=browser, job=job, surface=surface,
                        state=state, source_repo=root, send=send)
                except (protocol.AuthorHold, OSError, ValueError, IndexError) as exc:
                    outcome = _basic_result(
                        "BSA415_BROWSER_OR_SOURCE_WORKER_HELD", job,
                        errorCode=str(exc)[:160], workerStarted=False)
                outcome.update(executedAtUtc=datetime.now(timezone.utc).isoformat(),
                               cycle=count, loopMode=loop)
                protocol._atomic_json(state / STATUS_FILE, outcome)
                # BSA436: shared or foreign user browser is an ABSOLUTE
                # no-interaction boundary. Exit before the BSA435 archival
                # reconciliation can make any attempt to inspect chat menus.
                # The browser.close() finally block only clears local UIA
                # handles and never closes the user's actual Chrome.
                if loop:
                    disengage = _disengage_unusable_shared_window(
                        state, job, outcome)
                    if disengage is not None:
                        return disengage
                # BSA435: classify every bounded set of model-owned chats
                # and archive the CURRENT chat only after exact raw bytes,
                # dependent format-repair completion and external independent
                # review have all been verified. No Delete control exists.
                if (count == 1 or count % 15 == 0
                        or outcome.get("journalStatus") in (
                            "PROPOSAL_QUARANTINED","MODEL_REPLY_REJECTED")):
                    try:
                        lifecycle.reconcile(
                            state=state, browser=browser if send else None,
                            archive_allowed=(send and
                                lifecycle.owner_scope_allows_archive(root)))
                    except (lifecycle.LifecycleHold, protocol.AuthorHold,
                            OSError,ValueError) as exc:
                        # Cleanup must NEVER discard a source-bound Send or
                        # block independent academic work.
                        outcome["conversationLifecycleHold"]=str(exc)[:165]
                        protocol._atomic_json(state / STATUS_FILE,outcome)
                if not loop:
                    return outcome
                # BSA419 eliminates the historical terminal-on-rejection
                # branch: a malformed model answer is a CONTINUE event to
                # a new, separately journaled repair, not a whole-run stop.
                original_record = None
                if outcome["status"] in (
                    "BSA417_COMPLETED_MODEL_REPLY_REJECTED",
                    "BSA415_PREVIOUS_PROPOSAL_REVIEW_REQUIRED"):
                    prior_for_task=protocol.original_unfinished_attempt(
                        state,job)
                    if prior_for_task is not None:
                        original_record=protocol._read_json(
                            protocol.attempt_path(state,prior_for_task))
                if (original_record is not None and
                        original_record.get("status")=="MODEL_REPLY_REJECTED"):
                    # BSA419: repair the REAL prior response in its original
                    # authenticated Chrome conversation. Do not stop on a
                    # known bad JSON answer or resend the original A106.
                    try:
                        repair_outcome=format_repair.drive_repair_cycle(
                            state=state,current=job,browser=browser,
                            source_repo=root,send=send)
                    except (protocol.AuthorHold, OSError, ValueError) as exc:
                        repair_outcome=_basic_result(
                            "BSA419_AUTONOMOUS_FORMAT_REPAIR_HELD",job,
                            errorCode=str(exc)[:170],workerStarted=False)
                    repair_outcome.update(
                        executedAtUtc=datetime.now(timezone.utc).isoformat(),
                        cycle=count,loopMode=loop)
                    protocol._atomic_json(state / STATUS_FILE,repair_outcome)
                    if repair_outcome["status"] == (
                            "BSA441_OVERSIZED_FRESH_REPAIR_DEFERRED_NO_SEND"):
                        # Persist a SHA-bound pre-Send deferral before attempting
                        # another lane; BSA400's next 15-min launch must not
                        # retry this task or bounce between multiple holds.
                        try:
                            deferrals.record(state, job=job, outcome=repair_outcome)
                        except (protocol.AuthorHold, OSError, ValueError) as exc:
                            repair_outcome["status"] = (
                                "BSA442_DEFERRAL_EVIDENCE_REQUIRED")
                            repair_outcome["errorCode"] = str(exc)[:170]
                            protocol._atomic_json(state / STATUS_FILE, repair_outcome)
                            return repair_outcome
                        # Same original signed frontier, but a different task.
                        # The original rejected reply stays untouched; no
                        # truncated repair or write-ahead Send is invented.
                        if not continue_independent_lanes:
                            return repair_outcome
                        if lane_dispatches >= max_independent_lanes:
                            repair_outcome["boundedLaneBudgetExhausted"] = True
                            protocol._atomic_json(state / STATUS_FILE,
                                                  repair_outcome)
                            return repair_outcome
                        try:
                            alternative = _dispatch_same_frontier_independent_lane(
                                state=state, previous=job, root=root,
                                private=private, source=source,
                                candidate=candidate,
                                exclude_task_id=job.task_id)
                        except (protocol.AuthorHold, g.GateStop, OSError,
                                ValueError, KeyError) as exc:
                            repair_outcome["independentLaneHold"] = str(exc)[:170]
                            protocol._atomic_json(state / STATUS_FILE,
                                                  repair_outcome)
                            return repair_outcome
                        if alternative is not None:
                            job, surface = alternative
                            lane_dispatches += 1
                            continue
                        repair_outcome["independentLaneHold"] = (
                            "BSA441_NO_DISTINCT_VERIFIED_UNSIGNED_TASK")
                        protocol._atomic_json(state / STATUS_FILE,
                                              repair_outcome)
                        return repair_outcome
                    if repair_outcome["status"] in (
                        "BSA419_REPAIR_OUTCOME_UNCERTAIN",
                        "BSA419_AUTHENTICATED_ORIGINAL_CHAT_REQUIRED"):
                        # BSA431: an old unresolved one-time repair must remain
                        # unresolved and must NEVER be resent. After bounded
                        # source-authenticated aging, unrelated science task
                        # proposals may advance using a NEW guarded chat.
                        # The strict BSA429/BSA430 UIA gate still forbids
                        # navigating away while the model is generating or
                        # a user-owned draft is present.
                        can_defer = False
                        if (continue_independent_lanes and
                                repair_outcome["status"] ==
                                    "BSA419_REPAIR_OUTCOME_UNCERTAIN"):
                            try:
                                can_defer = (_terminal_model_lane(state, job) ==
                                    "BSA431_AGED_UNCERTAIN_REPAIR_DEFERRED_NO_RESEND")
                            except (protocol.AuthorHold, OSError, ValueError) as exc:
                                repair_outcome["independentLaneHold"] = str(exc)[:170]
                                protocol._atomic_json(state / STATUS_FILE,
                                                      repair_outcome)
                        if can_defer:
                            if lane_dispatches >= max_independent_lanes:
                                repair_outcome["boundedLaneBudgetExhausted"] = True
                                protocol._atomic_json(state / STATUS_FILE,
                                                      repair_outcome)
                                return repair_outcome
                            try:
                                _clear_journaled_aged_worker_repair_draft(
                                    state, job, browser)
                                alternative = _dispatch_same_frontier_independent_lane(
                                    state=state, previous=job, root=root,
                                    private=private, source=source,
                                    candidate=candidate)
                            except (protocol.AuthorHold, g.GateStop, OSError,
                                    ValueError, KeyError) as exc:
                                repair_outcome["independentLaneHold"] = str(exc)[:170]
                                protocol._atomic_json(state / STATUS_FILE,
                                                      repair_outcome)
                                return repair_outcome
                            if alternative is not None:
                                job, surface = alternative
                                lane_dispatches += 1
                                continue
                        sleeper(max(10,min(sleep_seconds,3600)))
                        continue
                    # BSA426: one malformed proposal AND its already-attempted
                    # one-time repair cannot consume the global science queue.
                    # Move to a distinct independently unsigned source task.
                    if (continue_independent_lanes and repair_outcome["status"] in (
                            "BSA419_REPAIR_MODEL_CODE_REJECTED",
                            "BSA419_REPAIR_CODE_QUARANTINED")):
                        if lane_dispatches >= max_independent_lanes:
                            repair_outcome["boundedLaneBudgetExhausted"] = True
                            protocol._atomic_json(state / STATUS_FILE, repair_outcome)
                            return repair_outcome
                        try:
                            alternative = _dispatch_same_frontier_independent_lane(
                                state=state, previous=job, root=root,
                                private=private, source=source,
                                candidate=candidate)
                        except (protocol.AuthorHold, g.GateStop, OSError,
                                ValueError, KeyError) as exc:
                            repair_outcome["independentLaneHold"] = str(exc)[:170]
                            protocol._atomic_json(state / STATUS_FILE, repair_outcome)
                            return repair_outcome
                        if alternative is not None:
                            job, surface = alternative
                            lane_dispatches += 1
                            continue
                    return repair_outcome
                if outcome["status"] in (
                    "BSA415_MODEL_PROPOSAL_QUARANTINED",
                    "BSA415_PREVIOUS_PROPOSAL_REVIEW_REQUIRED"):
                    try:
                        next_verified = _independently_check_next_job(
                            state=state, previous=job, root=root, private=private,
                            source=source, candidate=candidate)
                    except (protocol.AuthorHold, g.GateStop, OSError,
                            ValueError, KeyError) as exc:
                        report = _basic_result(
                            "BSA415_INDEPENDENT_NEXT_TASK_VERIFICATION_HELD",
                            job, errorCode=str(exc)[:170], workerStarted=False)
                        protocol._atomic_json(state / STATUS_FILE, report)
                        return report
                    if next_verified is not None:
                        job, surface = next_verified
                        continue  # next real distinct source task in same worker
                    # The proof is untrusted or awaiting independent review;
                    # its review lane must not block unrelated signed-source
                    # technical proposals. Never increase academic acceptance.
                    if continue_independent_lanes:
                        if lane_dispatches >= max_independent_lanes:
                            outcome["boundedLaneBudgetExhausted"] = True
                            protocol._atomic_json(state / STATUS_FILE, outcome)
                            return outcome
                        try:
                            alternative = _dispatch_same_frontier_independent_lane(
                                state=state, previous=job, root=root,
                                private=private, source=source,
                                candidate=candidate)
                        except (protocol.AuthorHold, g.GateStop, OSError,
                                ValueError, KeyError) as exc:
                            outcome["independentLaneHold"] = str(exc)[:170]
                            protocol._atomic_json(state / STATUS_FILE, outcome)
                            return outcome
                        if alternative is not None:
                            job, surface = alternative
                            lane_dispatches += 1
                            continue
                elif (outcome["status"] == "BSA415_BROWSER_OR_SOURCE_WORKER_HELD"
                      and (
                          str(outcome.get("errorCode", "")).startswith("BSA416_")
                          or outcome.get("errorCode") in (
                              "BSA429_NEW_CHAT_PREVIOUS_REPLY_STILL_GENERATING",
                              "BSA429_PRE_SEND_REPLY_STILL_GENERATING",
                          ))):
                    # A source-bound chat cannot be replaced mid-generation.
                    # Wait for completion, then attempt only a verified fresh
                    # draft. Never click the same model Send twice.
                    pass
                elif outcome["status"] not in (
                    "BSA415_BROWSER_AUTH_REQUIRED",
                    "BSA415_PRE_SEND_UI_NOT_READY",
                    "BSA415_AMBIGUOUS_ONE_SEND_NO_REPLAY",
                    "BSA415_MODEL_SEND_UNVERIFIED_OR_REJECTED"):
                    return outcome
                sleeper(max(10, min(sleep_seconds, 3600)))
        finally:
            browser.close()


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--master", type=Path, required=True)
    p.add_argument("--live-sha", required=True)
    p.add_argument("--live-revision", required=True)
    p.add_argument("--private-root", type=Path, default=PRIVATE)
    p.add_argument("--source-pdf", type=Path, default=SOURCE)
    p.add_argument("--candidate", type=Path, default=CANDIDATE)
    p.add_argument("--state-dir", type=Path, default=DEFAULT_STATE)
    p.add_argument("--profile", type=Path)
    p.add_argument("--debug-port", type=int)
    p.add_argument("--existing-chrome-hwnd", type=int)
    p.add_argument("--existing-chrome-pid", type=int)
    p.add_argument("--probe", action="store_true")
    p.add_argument("--loop", action="store_true")
    p.add_argument("--poll-seconds", type=int, default=60)
    p.add_argument("--continue-independent-lanes", action="store_true")
    p.add_argument("--max-independent-lanes", type=int, default=3)
    a = p.parse_args(argv)
    if a.existing_chrome_hwnd is None and a.profile is None and a.debug_port is None:
        a.profile = a.state_dir / "ChromeProfile"
    try:
        if a.existing_chrome_hwnd is not None:
            if (a.profile is not None or a.debug_port is not None
                    or a.existing_chrome_pid is None):
                raise protocol.AuthorHold("BSA416_EXACT_EXISTING_CHROME_MODE_REQUIRED")
            browser = ExistingChromeUIABrowser(
                hwnd=a.existing_chrome_hwnd, expected_pid=a.existing_chrome_pid)
        else:
            if a.existing_chrome_pid is not None:
                raise protocol.AuthorHold("BSA416_CHROME_PID_WITHOUT_WINDOW_DENIED")
            browser = NonCodexChromeBrowser(
                profile=a.profile, debugger_port=a.debug_port)
        report = run(
            root=ROOT, private=a.private_root, source=a.source_pdf,
            candidate=a.candidate, master=a.master,
            live_sha=a.live_sha, live_revision=a.live_revision,
            state=a.state_dir, browser=browser, send=not a.probe,
            loop=a.loop, sleep_seconds=a.poll_seconds,
            continue_independent_lanes=a.continue_independent_lanes,
            max_independent_lanes=a.max_independent_lanes)
        print(json.dumps(report, sort_keys=True), flush=True)
        return 0 if report["status"] == "BSA415_MODEL_PROPOSAL_QUARANTINED" else 3
    except (g.GateStop, protocol.AuthorHold, OSError, KeyError,
            TypeError, ValueError, IndexError) as exc:
        result = {
            "status": "BSA415_VERIFIED_BROWSER_AUTHOR_NOT_STARTED",
            "errorCode": (exc.code if isinstance(exc, g.GateStop) else str(exc)[:170]),
            "academicAcceptanceAdvanced": False, "newScheduledTasks": 0,
            "codexUsed": False, "paidApiCalls": 0,
            "publicationAuthorized": False,
        }
        print(json.dumps(result, sort_keys=True), flush=True)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
