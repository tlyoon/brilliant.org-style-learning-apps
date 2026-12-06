"""BSA409 original Serway accessibility proof continuation, no schedules.

One already authorized native source-specific Python process, not a general
unattended AI author. Wait exact push+PR CI, run original-source V36, sign
distinct 100 and 101, guarded-merge protected GitHub main, refresh clean
owner PC and preserve signed high-water. Fail closed on unknown/red CI,
no Codex, paid provider, public student release or new scheduled tasks.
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
DEFAULT_STATE=Path(
    os.environ.get("LOCALAPPDATA",str(Path.home()/"AppData/Local"))
)/"Microvid"/"BoslaBSA409Resident"
_ALLOWED={
    "scripts.bosla_portable_sourcefree_v36",
    "scripts.bosla_bsa409_accessibility_admission",
    "scripts.bosla_portable_main_integrator",
}


def _command(root:Path,module:str,args:list[str],timeout:int)->None:
    if module not in _ALLOWED:
        raise UnsafeStop("BSA409_UNREVIEWED_NATIVE_COMMAND_FORBIDDEN")
    proc=subprocess.run(
        [sys.executable,"-u","-m",module,*args],
        cwd=root,shell=False,capture_output=True,text=True,
        check=False,timeout=timeout)
    if proc.returncode:
        raise UnsafeStop(
            "BSA409_"+module.split(".")[-1]+
            "_FAILED_RC_"+str(proc.returncode)+"_"+
            proc.stdout[-280:].replace("\n"," "))


def run_once(*,root:Path,private:Path,master:Path,
             live_sha:str,live_revision:str,
             source:Path,candidate:Path,
             reviewed_pr:int,reviewed_head:str,
             checkout:Path,state_dir:Path,
             ci_wait_seconds:int=2400)->dict:
    if (not root.is_absolute() or root.is_symlink()
            or private.is_symlink() or master.is_symlink()
            or source.is_symlink() or candidate.is_symlink()
            or state_dir.is_symlink()
            or not 1<=reviewed_pr<=999999
            or not governor.SHA40.fullmatch(reviewed_head)):
        raise UnsafeStop("BSA409_UNSAFE_ORIGINAL_SOURCE_OR_PR_ARGUMENT")
    state_dir.mkdir(parents=True,exist_ok=True)
    with _singleflight(state_dir/"singleflight.lock"):
        def status(stage,**extra):
            _write(state_dir/"last.json",{
                "status":stage,
                "observedUtc":datetime.now(timezone.utc).isoformat(),
                "featureHead":reviewed_head,
                "reviewedPr":reviewed_pr,
                "newProviderCalls":0,
                "codexAllowed":False,
                "newScheduledTaskCreated":False,
                "publicationAuthorized":False,
                **extra,
            })
        status("BSA409_NATIVE_UNSCHEDULED_STARTED")
        boot=governor.bootstrap(
            root,master,live_sha=live_sha,
            live_revision=live_revision,tool="chatgpt-web")
        git=boot["git"]
        if (git["branch"]!="feature/bsa409-serway-accessibility"
                or git["localSha"]!=reviewed_head
                or git["localSha"]==git["mainSha"]):
            raise UnsafeStop("BSA409_CHANGED_OR_DIRTY_REVIEWED_HEAD")
        status("BSA409_AUTHENTICATED_MASTER_AND_CLEAN_FEATURE")
        _hosted_ci(root=root,branch=git["branch"],sha=reviewed_head,
                   max_seconds=ci_wait_seconds)
        status("BSA409_EXACT_PUSH_AND_PR_CI_GREEN")
        params=["--master",str(master),"--live-sha",live_sha,
                "--live-revision",live_revision,
                "--private-root",str(private)]
        prior=read_long_horizon_development(private)
        if prior.get("gitHead")!=reviewed_head:
            status("BSA409_REAL_ORIGINAL_SERWAY_V36_ACTIVE")
            _command(
                root,"scripts.bosla_portable_sourcefree_v36",
                params+["--source-pdf",str(source),
                        "--frozen-candidate",str(candidate),
                        "--run","--admit-hints"],timeout=1950)
        current=read_long_horizon_development(private)
        if (current.get("gitHead")!=reviewed_head
                or not governor.SHA64.fullmatch(
                    str(current.get("signedV36ReceiptSha256","")))):
            raise UnsafeStop("BSA409_CURRENT_HEAD_SIGNED_SERWAY_V36_REQUIRED")
        status("BSA409_SIGNED_ORIGINAL_V36_ESTABLISHED")
        _command(
            root,"scripts.bosla_bsa409_accessibility_admission",
            params+["--admit-all"],timeout=1200)
        progress=reconcile_independent_science(
            private=private,state={"scienceAcceptance":{"acceptedCount":99}},
            head=current["gitHead"],
            now=datetime.now(timezone.utc).isoformat(),cycle=1)
        if (progress.get("status")!=
                "BSA303_SIGNED_SCIENTIFIC_PROGRESS_RECONCILED"
                or progress.get("acceptedCount")!=101):
            raise UnsafeStop("BSA409_GENUINE_101ST_ORIGINAL_RECEIPT_NOT_REVERIFIED")
        status("BSA409_SIGNED_ORIGINAL_101_REVERIFIED",
               academicAccepted=101,academicRemaining=328)
        _command(
            root,"scripts.bosla_portable_main_integrator",
            ["--pr",str(reviewed_pr),"--head",reviewed_head,
             "--master",str(master),"--live-sha",live_sha,
             "--live-revision",live_revision,"--execute"],timeout=210)
        status("BSA409_GUARDED_PROTECTED_MAIN_MERGED",academicAccepted=101)
        controller_lock=state_dir.parent/"BoslaBSA400"/"singleflight.lock"
        refreshed=False
        for _ in range(24):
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
            raise UnsafeStop("BSA409_CLEAN_MAIN_REFRESH_OWNED_BY_VERIFIER")
        status("BSA409_CLEAN_OWNER_MAIN_REFRESHED",
               protectedMain=main,academicAccepted=101,academicRemaining=328)
        return {
            "status":"BSA409_UNSCHEDULED_ORIGINAL_SCIENCE_COMPLETED",
            "academicAccepted":101,
            "academicRemaining":328,
            "protectedMain":main,
            "quarantinedPrerequisiteUnmodified":True,
            "generalCreativeCodeAuthorAvailable":False,
            "providerCalls":0,
            "newScheduledTaskCreated":False,
            "publicationAuthorized":False,
        }


def main(argv:list[str]|None=None)->int:
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("master","private-root","source-pdf",
                 "frozen-candidate","owner-main"):
        parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--live-sha",required=True)
    parser.add_argument("--live-revision",required=True)
    parser.add_argument("--pr",type=int,required=True)
    parser.add_argument("--feature-head",required=True)
    parser.add_argument("--state-dir",type=Path,default=DEFAULT_STATE)
    parser.add_argument("--ci-wait-seconds",type=int,default=2400)
    args=parser.parse_args(argv)
    try:
        result=run_once(
            root=ROOT,private=args.private_root,
            master=args.master,live_sha=args.live_sha,
            live_revision=args.live_revision,
            source=args.source_pdf,candidate=args.frozen_candidate,
            reviewed_pr=args.pr,reviewed_head=args.feature_head,
            checkout=args.owner_main,state_dir=args.state_dir,
            ci_wait_seconds=args.ci_wait_seconds)
        print(json.dumps(result,sort_keys=True),flush=True)
        return 0
    except (governor.GateStop,UnsafeStop,ValueError,KeyError,
            TypeError,IndexError,OSError,subprocess.TimeoutExpired) as exc:
        print(json.dumps({
            "status":"BSA409_NATIVE_HELD_NO_FABRICATED_SCIENCE",
            "failureCode":exc.code if isinstance(exc,governor.GateStop)
                          else str(exc)[:220],
            "newProviderCalls":0,"newScheduledTaskCreated":False,
            "publicationAuthorized":False,
        },sort_keys=True),flush=True)
        return 3


if __name__=="__main__":
    raise SystemExit(main())
