"""BSA408 source-bound non-scheduled owner science 96-99 continuation.

Only a single launched native Python process; no Task Scheduler/Automations
API, Codex, model/provider calls, alternate textbook or student publication.
Exact live Drive master, two CI-green events, original-source signed V36,
true 95..98 predecessors and protected-main merge are mandatory.
"""
from __future__ import annotations

import argparse
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from app_generator.runtime.v3_long_horizon_development import (
    read_long_horizon_development,
)
from app_generator.runtime.v3_incremental_signed_science_progress import (
    reconcile_independent_science,
)
from scripts import bosla_portable_development_governor as governor
from scripts.bosla_bsa406_unscheduled_singleflight_driver import (
    _hosted_ci,_refresh_main_checkout,UnsafeStop,
)
from scripts.bosla_bsa400_continuation_supervisor import _singleflight,_write

ROOT=Path(__file__).resolve().parents[1]
DEFAULT_STATE=Path(os.environ.get("LOCALAPPDATA",str(Path.home()/"AppData/Local")))/"Microvid"/"BoslaBSA408Resident"
_ALLOWED={
    "scripts.bosla_portable_sourcefree_v36",
    "scripts.bosla_bsa408_feedback_admission",
    "scripts.bosla_portable_main_integrator",
}


def _reviewed_command(root:Path,module:str,argv:list[str],timeout:int)->None:
    if module not in _ALLOWED:
        raise UnsafeStop("BSA408_UNREVIEWED_NONCODEX_COMMAND_FORBIDDEN")
    finished=subprocess.run(
        [sys.executable,"-u","-m",module,*argv],cwd=root,
        shell=False,capture_output=True,text=True,
        check=False,timeout=timeout)
    if finished.returncode:
        raise UnsafeStop("BSA408_"+module.split(".")[-1]+
                         "_FAILED_RC_"+str(finished.returncode)+"_"+
                         finished.stdout[-280:].replace("\n"," "))


def run_once(*,root:Path,private:Path,master:Path,
             live_sha:str,live_revision:str,
             source:Path,candidate:Path,
             reviewed_pr:int,reviewed_head:str,
             checkout:Path,state_dir:Path,
             ci_wait_seconds:int=2400)->dict:
    if (not root.is_absolute() or root.is_symlink()
            or private.is_symlink() or master.is_symlink()
            or source.is_symlink() or candidate.is_symlink()
            or not 1<=reviewed_pr<=999999
            or not governor.SHA40.fullmatch(reviewed_head)
            or state_dir.is_symlink()):
        raise UnsafeStop("BSA408_UNSAFE_OWNER_SOURCE_OR_FEATURE_ARGUMENT")
    state_dir.mkdir(parents=True,exist_ok=True)
    with _singleflight(state_dir/"singleflight.lock"):
        def save(stage,**details):
            _write(state_dir/"last.json",{
                "status":stage,
                "observedUtc":datetime.now(timezone.utc).isoformat(),
                "featureHead":reviewed_head,
                "reviewedPr":reviewed_pr,
                "newProviderCalls":0,
                "codexAllowed":False,
                "newScheduledTaskCreated":False,
                "publicationAuthorized":False,
                **details,
            })
        save("BSA408_NATIVE_UNSCHEDULED_WORKER_STARTED")
        boot=governor.bootstrap(
            root,master,live_sha=live_sha,
            live_revision=live_revision,tool="chatgpt-web")
        git=boot["git"]
        if (git["branch"]!="feature/bsa408-serway-feedback-meaning"
                or git["localSha"]!=reviewed_head
                or git["localSha"]==git["mainSha"]):
            raise UnsafeStop("BSA408_REVIEWED_FEATURE_HEAD_CHANGED")
        save("BSA408_AUTHENTICATED_MASTER_AND_CLEAN_FEATURE")
        _hosted_ci(root=root,branch=git["branch"],sha=reviewed_head,
                   max_seconds=ci_wait_seconds)
        save("BSA408_PUSH_AND_PR_EXACT_HEAD_CI_GREEN")
        params=["--master",str(master),"--live-sha",live_sha,
                "--live-revision",live_revision,
                "--private-root",str(private)]
        prior=read_long_horizon_development(private)
        if prior.get("gitHead")!=reviewed_head:
            save("BSA408_REAL_ORIGINAL_SOURCE_V36_ACTIVE")
            _reviewed_command(
                root,"scripts.bosla_portable_sourcefree_v36",
                params+["--source-pdf",str(source),
                        "--frozen-candidate",str(candidate),
                        "--run","--admit-hints"],timeout=1950)
        current=read_long_horizon_development(private)
        if (current.get("gitHead")!=reviewed_head
                or not governor.SHA64.fullmatch(
                     str(current.get("signedV36ReceiptSha256","")))):
            raise UnsafeStop("BSA408_CURRENT_SIGNED_ORIGINAL_SOURCE_V36_ABSENT")
        save("BSA408_SIGNED_ORIGINAL_V36_ESTABLISHED")
        _reviewed_command(root,"scripts.bosla_bsa408_feedback_admission",
                          params+["--admit-all"],timeout=1800)
        receipt=reconcile_independent_science(
            private=private,state={"scienceAcceptance":{"acceptedCount":95}},
            head=current["gitHead"],
            now=datetime.now(timezone.utc).isoformat(),cycle=1)
        if (receipt.get("status")!=
                "BSA303_SIGNED_SCIENTIFIC_PROGRESS_RECONCILED"
                or receipt.get("acceptedCount")!=99):
            raise UnsafeStop("BSA408_ORIGINAL_SIGNED_99TH_TASK_NOT_REVERIFIED")
        save("BSA408_REAL_ORIGINAL_SIGNED_99_REVERIFIED",
             academicAccepted=99,academicRemaining=330)
        _reviewed_command(root,"scripts.bosla_portable_main_integrator",
                          ["--pr",str(reviewed_pr),
                           "--head",reviewed_head,
                           "--master",str(master),
                           "--live-sha",live_sha,
                           "--live-revision",live_revision,
                           "--execute"],timeout=210)
        save("BSA408_PROTECTED_MAIN_MERGED",
             academicAccepted=99)
        owner_lock=(state_dir.parent/"BoslaBSA400"/"singleflight.lock")
        installed=False
        for _ in range(24):
            try:
                with _singleflight(owner_lock):
                    main=_refresh_main_checkout(checkout)
                installed=True
                break
            except RuntimeError as exc:
                if "ANOTHER_SUPERVISOR" not in str(exc):
                    raise
                time.sleep(5)
        if not installed:
            raise UnsafeStop("BSA408_OWNER_REFRESH_CONCURRENT_VERIFIER")
        save("BSA408_CLEAN_OWNER_MAIN_REFRESHED",
             academicAccepted=99,academicRemaining=330,
             protectedMain=main)
        return {
            "status":"BSA408_UNSCHEDULED_ORIGINAL_SCIENCE_CONTINUATION_COMPLETED",
            "academicAccepted":99,
            "academicRemaining":330,
            "protectedMain":main,
            "generalCreativeCodeAuthorAvailable":False,
            "providerCalls":0,"newScheduledTaskCreated":False,
            "publicationAuthorized":False,
        }


def main(argv:list[str]|None=None)->int:
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("master","private-root","source-pdf",
                "frozen-candidate","owner-main"):
        p.add_argument("--"+key,type=Path,required=True)
    p.add_argument("--live-sha",required=True)
    p.add_argument("--live-revision",required=True)
    p.add_argument("--pr",type=int,required=True)
    p.add_argument("--feature-head",required=True)
    p.add_argument("--state-dir",type=Path,default=DEFAULT_STATE)
    p.add_argument("--ci-wait-seconds",type=int,default=2400)
    a=p.parse_args(argv)
    try:
        result=run_once(
            root=ROOT,private=a.private_root,
            master=a.master,live_sha=a.live_sha,
            live_revision=a.live_revision,
            source=a.source_pdf,candidate=a.frozen_candidate,
            reviewed_pr=a.pr,reviewed_head=a.feature_head,
            checkout=a.owner_main,state_dir=a.state_dir,
            ci_wait_seconds=a.ci_wait_seconds)
        print(json.dumps(result,sort_keys=True),flush=True)
        return 0
    except (governor.GateStop,UnsafeStop,ValueError,KeyError,
            OSError,TypeError,IndexError,subprocess.TimeoutExpired) as exc:
        print(json.dumps({
            "status":"BSA408_NATIVE_UNSCHEDULED_PROCESS_HELD_WITHOUT_FALSE_SCIENCE",
            "errorCode":exc.code if isinstance(exc,governor.GateStop)
                        else str(exc)[:220],
            "newProviderCalls":0,"newScheduledTaskCreated":False,
            "publicationAuthorized":False,
        },sort_keys=True),flush=True)
        return 3


if __name__=="__main__":
    raise SystemExit(main())
