"""BSA406: ONE actual resident process, no ChatGPT/Windows scheduled task.

Run only after a live-authenticated Drive master and an independently reviewed
source-specific PR. The one process waits for both exact SHA hosted CI checks,
executes the pre-approved original-Serway V36, signs 93/94/95 in sequence,
performs guarded protected-main merge, refreshes clean owner checkout and
independently re-reads the signed high-water. No new AI, Codex, API spending,
course publication, scheduler creation or arbitrary creative code generation.

Does NOT promise continuing science after approved finite handlers are exhausted.
The unresolved general creative author must be reported separately.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from app_generator.runtime.v3_long_horizon_development import read_long_horizon_development
from app_generator.runtime import v3_incremental_signed_science_progress as science
from scripts import bosla_portable_development_governor as g
from scripts.bosla_portable_main_integrator import exact_hosted_ci
from scripts.bosla_bsa400_continuation_supervisor import _singleflight, _write

ROOT=Path(__file__).resolve().parents[1]
DEFAULT_STATE=Path(os.environ.get("LOCALAPPDATA",str(Path.home()/"AppData/Local")))/"Microvid"/"BoslaBSA406Resident"

class UnsafeStop(RuntimeError):
    pass


def _run_python(root:Path,script:str,args:list[str],timeout:int)->None:
    # Script allowlist: never accept arbitrary shell commands from model output.
    if script not in ("scripts.bosla_portable_sourcefree_v36",
                      "scripts.bosla_bsa406_items_continuation",
                      "scripts.bosla_portable_main_integrator"):
        raise UnsafeStop("BSA406_UNREVIEWED_EXECUTION_FORBIDDEN")
    proc=subprocess.run(
        [sys.executable,"-u","-m",script,*args],
        cwd=root,shell=False,timeout=timeout,
        capture_output=True,text=True,check=False)
    if proc.returncode:
        raise UnsafeStop(
            f"BSA406_{script.split('.')[-1]}_FAILED_RC_{proc.returncode}_"
            +proc.stdout[-300:].replace("\n"," ")[:300])


def _fail_closed_if_red_hosted_ci(root:Path,branch:str,sha:str)->None:
    """Check exact revision's latest push and PR events, not merely green count.

    The older CI check deliberately returns the SAME unsatisfied status for
    pending AND red events. BSA406 must distinguish those states so a red test
    instantly activates repair, instead of wasting its whole wait budget.
    """
    proc=subprocess.run(
        ["gh","run","list","--repo",g.REPO,
         "--branch",branch,"--limit","20",
         "--json","event,status,conclusion,headSha"],
        cwd=root,shell=False,capture_output=True,
        text=True,check=False,timeout=45)
    if proc.returncode:
        raise UnsafeStop("BSA406_HOSTED_CI_STATUS_QUERY_FAILED")
    try:
        runs=json.loads(proc.stdout)
    except (ValueError,TypeError) as exc:
        raise UnsafeStop("BSA406_HOSTED_CI_STATUS_UNPARSABLE") from exc
    if not isinstance(runs,list):
        raise UnsafeStop("BSA406_HOSTED_CI_STATUS_UNTRUSTED")
    seen=set()
    for row in runs:
        if (not isinstance(row,dict)
                or row.get("headSha")!=sha
                or row.get("event") not in ("push","pull_request")
                or row["event"] in seen):
            continue
        seen.add(row["event"])
        status=row.get("status")
        verdict=row.get("conclusion")
        if status=="completed" and verdict!="success":
            raise UnsafeStop("BSA406_EXACT_HEAD_HOSTED_RED_"+
                             row["event"].upper())
        if status not in ("completed","in_progress","queued","waiting","pending"):
            raise UnsafeStop("BSA406_UNTRUSTED_HOSTED_CI_STATE")


def _hosted_ci(*,root:Path,branch:str,sha:str,
               now=time.monotonic,sleeper=time.sleep,
               max_seconds:int=2400,step:int=20)->None:
    """Retry only pending; red exact-head GitHub jobs fail immediately."""
    start=now()
    while True:
        try:
            exact_hosted_ci(root,branch,sha)
            return
        except g.GateStop as exc:
            code=exc.code
            # Never bypass a red hosted job, wrong head, unrelated branch or
            # missing policy. Only an exact currently PENDING event is eligible.
            if code not in (
                    "BSA396_EXACT_HEAD_HOSTED_CHECKS_NOT_SUCCESSFUL",
                    "BSA396_EXACT_HEAD_PUSH_AND_PR_GREEN_REQUIRED",
                    "BSA396_HOSTED_CI_NOT_FINISHED",
                    "BSA396_PENDING_EXACT_CI",
                    "BSA396_EXACT_HEAD_PUSH_AND_PR_CI_REQUIRED"):
                raise UnsafeStop(f"BSA406_CI_FAIL_CLOSED:{code}") from exc
            _fail_closed_if_red_hosted_ci(root,branch,sha)
            if now()-start>=max_seconds:
                raise UnsafeStop("BSA406_HOSTED_CI_DEADLINE_UNMET") from exc
            sleeper(step)


def _args(a)->list[str]:
    return ["--master",str(a.master),"--live-sha",a.live_sha,
            "--live-revision",a.live_revision,
            "--private-root",str(a.private_root)]


def _progress(private:Path)->dict:
    owner=read_long_horizon_development(private)
    result=science.reconcile_independent_science(
        private=private,state={"scienceAcceptance":{"acceptedCount":92}},
        head=owner["gitHead"],now=datetime.now(timezone.utc).isoformat(),cycle=1)
    return result


def _refresh_main_checkout(checkout:Path)->str:
    """No service/scheduler changes; refresh only clean reviewed source."""
    if not checkout.is_dir() or checkout.is_symlink():
        raise UnsafeStop("BSA406_OWNER_CHECKOUT_MISSING_OR_UNSAFE")
    def git(*args):
        p=subprocess.run(["git","-C",str(checkout),*args],shell=False,
                         capture_output=True,text=True,check=False,timeout=90)
        if p.returncode:
            raise UnsafeStop("BSA406_GIT_REFRESH_FAILED")
        return p.stdout.strip()
    if git("status","--porcelain"):
        raise UnsafeStop("BSA406_OWNER_CHECKOUT_DIRTY")
    remote=git("ls-remote","origin","refs/heads/main").split()[0]
    git("fetch","--no-tags","origin","main")
    fetched=git("rev-parse","FETCH_HEAD")
    if fetched!=remote or len(fetched)!=40:
        raise UnsafeStop("BSA406_REMOTE_MAIN_CHANGED_DURING_REFRESH")
    git("checkout","--detach",fetched)
    if git("rev-parse","HEAD")!=fetched or git("status","--porcelain"):
        raise UnsafeStop("BSA406_OWNER_MAIN_NOT_CLEAN_AFTER_REFRESH")
    return fetched


def run_once(*,root:Path,private:Path,master:Path,
             live_sha:str,live_revision:str,
             source:Path,candidate:Path,
             reviewed_pr:int,reviewed_head:str,
             checkout:Path,state_dir:Path,
             ci_wait_seconds:int=2400)->dict:
    if (not 1<=reviewed_pr<=999999 or not g.SHA40.fullmatch(reviewed_head)
            or not master.is_absolute()
            or source.is_symlink() or candidate.is_symlink()
            or private.is_symlink()
            or state_dir.is_symlink()
            or root.is_symlink()):
        raise UnsafeStop("BSA406_UNSAFE_ARGUMENTS_OR_SOURCE")
    state_dir.mkdir(parents=True,exist_ok=True)
    status_file=state_dir/"last.json"
    with _singleflight(state_dir/"singleflight.lock"):
        def status(stage,**details):
            _write(status_file,{
                "status":stage,
                "observedUtc":datetime.now(timezone.utc).isoformat(),
                "featureHead":reviewed_head,"reviewedPr":reviewed_pr,
                "codexAllowed":False,"providerCalls":0,
                "publicationAuthorized":False,
                **details,
            })
        status("BSA406_NATIVE_UNSCHEDULED_WORKER_STARTED")
        boot=g.bootstrap(root,master,
                        live_sha=live_sha,live_revision=live_revision,
                        tool="chatgpt-web")
        git=boot["git"]
        if (git["localSha"]!=reviewed_head
                or git["branch"]!="feature/bsa406-persistent-science-worker"):
            raise UnsafeStop("BSA406_CHANGED_OR_DIRTY_REVIEWED_FEATURE")
        status("BSA406_AUTHENTICATED_MASTER_AND_FEATURE_VERIFIED")
        _hosted_ci(root=root,branch=git["branch"],sha=reviewed_head,
                   max_seconds=ci_wait_seconds)
        status("BSA406_EXACT_HOSTED_CI_BOTH_EVENTS_GREEN")
        params=_args(argparse.Namespace(
            master=master,live_sha=live_sha,
            live_revision=live_revision,private_root=private))
        source_cli=params+[
            "--source-pdf",str(source),"--frozen-candidate",str(candidate),
            "--run","--admit-hints"]
        old=read_long_horizon_development(private)
        if old.get("gitHead")!=reviewed_head:
            status("BSA406_REAL_ORIGINAL_SOURCE_V36_ACTIVE")
            _run_python(root,"scripts.bosla_portable_sourcefree_v36",
                        source_cli,timeout=1950)
        checkpoint=read_long_horizon_development(private)
        if (checkpoint["gitHead"]!=reviewed_head
                or not g.SHA64.fullmatch(
                    str(checkpoint.get("signedV36ReceiptSha256","")))):
            raise UnsafeStop("BSA406_REAL_CURRENT_HEAD_V36_NOT_SIGNED")
        status("BSA406_REAL_CURRENT_HEAD_V36_SIGNED")
        _run_python(root,"scripts.bosla_bsa406_items_continuation",
                    params+["--admit-all"],timeout=1200)
        signed=_progress(private)
        if (signed.get("acceptedCount")!=95
                or signed.get("status")!=
                   "BSA303_SIGNED_SCIENTIFIC_PROGRESS_RECONCILED"):
            raise UnsafeStop("BSA406_GENUINE_95TH_RECEIPT_NOT_REVERIFIED")
        status("BSA406_ORIGINAL_SERWAY_95TH_RECEIPT_REVERIFIED",
               academicAccepted=95,academicRemaining=334)
        _run_python(root,"scripts.bosla_portable_main_integrator",
                    ["--pr",str(reviewed_pr),"--head",reviewed_head,
                     "--master",str(master),"--live-sha",live_sha,
                     "--live-revision",live_revision,"--execute"],timeout=180)
        status("BSA406_GUARDED_PROTECTED_MAIN_MERGE_EXECUTED",
               academicAccepted=95)
        # Do not modify the checkout while the pre-existing read-only
        # BSA400 task is inside its own signed-source verification cycle.
        controller_lock=(state_dir.parent/"BoslaBSA400"/"singleflight.lock")
        refreshed=False
        for attempt in range(24):
            try:
                with _singleflight(controller_lock):
                    main=_refresh_main_checkout(checkout)
                refreshed=True
                break
            except RuntimeError as exc:
                if "ANOTHER_SUPERVISOR" not in str(exc):
                    raise
                time.sleep(5)
        if not refreshed:
            raise UnsafeStop("BSA406_VERIFIED_MERGE_OWNER_REFRESH_NOT_YET_SAFE")
        status("BSA406_CLEAN_OWNER_MAIN_REFRESHED",
               protectedMain=main,academicAccepted=95)
        # The normal BSA400 verifier has its own unique lock and will
        # independently reconcile the new source receipts on the next cycle.
        return {
            "status":"BSA406_NATIVE_UNSCHEDULED_BOUNDARY_COMPLETED",
            "academicAccepted":95,"academicRemaining":334,
            "protectedMain":main,
            "newProviderCalls":0,"publicationAuthorized":False,
            "nextRequiredProofHandler":"NOT_YET_REVIEWED",
            "generalCreativeCodeAuthorAvailable":False,
        }


def main(argv:list[str]|None=None)->int:
    p=argparse.ArgumentParser(description=__doc__)
    for option in ("master","private-root","source-pdf",
                   "frozen-candidate","owner-main"):
        p.add_argument("--"+option,required=True,type=Path)
    p.add_argument("--live-sha",required=True)
    p.add_argument("--live-revision",required=True)
    p.add_argument("--pr",type=int,required=True)
    p.add_argument("--feature-head",required=True)
    p.add_argument("--state-dir",type=Path,default=DEFAULT_STATE)
    p.add_argument("--ci-wait-seconds",type=int,default=2400)
    args=p.parse_args(argv)
    try:
        out=run_once(
            root=ROOT,private=args.private_root,master=args.master,
            live_sha=args.live_sha,live_revision=args.live_revision,
            source=args.source_pdf,candidate=args.frozen_candidate,
            reviewed_pr=args.pr,reviewed_head=args.feature_head,
            checkout=args.owner_main,state_dir=args.state_dir,
            ci_wait_seconds=args.ci_wait_seconds)
        print(json.dumps(out,sort_keys=True),flush=True)
        return 0
    except (g.GateStop,UnsafeStop,OSError,ValueError,KeyError,
            IndexError,subprocess.TimeoutExpired) as exc:
        record={
            "status":"BSA406_UNSCHEDULED_WORKER_HELD_WITHOUT_FAKE_SCIENCE",
            "errorCode":exc.code if isinstance(exc,g.GateStop) else str(exc)[:220],
            "newProviderCalls":0,"publicationAuthorized":False,
        }
        print(json.dumps(record,sort_keys=True),flush=True)
        return 3


if __name__=="__main__":
    raise SystemExit(main())
