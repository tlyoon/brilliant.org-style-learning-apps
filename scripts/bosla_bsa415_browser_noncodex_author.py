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
from app_generator.runtime.v3_verified_unsigned_science_selector import (
    select_original_serway_unsigned_tasks,
)
from scripts import bosla_portable_development_governor as g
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


def _verified_source_task(*, root: Path, private: Path, source: Path,
                          candidate: Path, main_head: str) -> tuple[
                              protocol.SourceBoundJob, object]:
    """Re-open original source, real signed owner and all canonical exclusions."""
    verified = independently_reopen_latest_signed_stage(private)
    queue = select_original_serway_unsigned_tasks(
        source_pdf=source, candidate_path=candidate,
        verified_stage=verified["stage"], current_head=verified["sourceHead"])
    job = protocol.select_job(
        queue, head=main_head, source_sha=SOURCE_SHA,
        candidate_sha=CANDIDATE_SHA)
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


def run(*, root: Path, private: Path, source: Path, candidate: Path,
        master: Path, live_sha: str, live_revision: str,
        state: Path, browser: NonCodexChromeBrowser,
        send: bool, loop: bool = False, sleep_seconds: int = 60,
        monotonic=time.monotonic, sleeper=time.sleep,
        max_lease_seconds: int = 24 * 3600) -> dict:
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
    job, surface = _verified_source_task(
        root=root, private=private, source=source, candidate=candidate,
        main_head=git["mainSha"])
    state.mkdir(parents=True, exist_ok=True)
    started = monotonic()
    count = 0
    with _singleflight(state / "singleflight.lock"):
        try:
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
                    if repair_outcome["status"] in (
                        "BSA419_REPAIR_OUTCOME_UNCERTAIN",
                        "BSA419_AUTHENTICATED_ORIGINAL_CHAT_REQUIRED"):
                        sleeper(max(10,min(sleep_seconds,3600)))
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
                elif (outcome["status"] == "BSA415_BROWSER_OR_SOURCE_WORKER_HELD"
                      and str(outcome.get("errorCode", "")).startswith("BSA416_")):
                    # Transient existing-window/UIA loss is a scoped browser
                    # lane, not a reason to kill the whole native continuation.
                    # Any ambiguous Send already has a durable journal and
                    # cannot be replayed by _cycle.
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
            loop=a.loop, sleep_seconds=a.poll_seconds)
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
