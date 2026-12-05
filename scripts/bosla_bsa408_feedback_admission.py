"""BSA408: exact source-bound original Serway feedback/logic next-task driver.

A clean reviewed feature SHA, authenticated live Drive master, two distinct
green hosted CI events, and current-head original Serway V36 MUST precede
each new private HMAC admission 96..99. No scheduled task or paid provider.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path

from app_generator.runtime.v3_long_horizon_development import (
    read_long_horizon_development,
)
from app_generator.runtime.v3_mechanics_models_feedback_academic_admission import (
    _CONFIG,admit_step,verify_step,
)
from scripts import bosla_portable_development_governor as governor
from scripts.bosla_portable_main_integrator import exact_hosted_ci


def main(argv:list[str]|None=None)->int:
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--master",type=Path,required=True)
    p.add_argument("--live-sha",required=True)
    p.add_argument("--live-revision",required=True)
    p.add_argument("--private-root",type=Path,required=True)
    p.add_argument("--admit-all",action="store_true")
    p.add_argument("--verify-all",action="store_true")
    a=p.parse_args(argv)
    try:
        if a.admit_all==a.verify_all:
            raise governor.GateStop("BSA408_EXACTLY_ONE_ADMIT_OR_VERIFY_MODE")
        authenticated=governor.bootstrap(
            governor.ROOT,a.master,live_sha=a.live_sha,
            live_revision=a.live_revision,tool="chatgpt-web")
        git=authenticated["git"]
        if (not git["branch"].startswith("feature/")
                or git["localSha"]==git["mainSha"]):
            raise governor.GateStop("BSA408_CLEAN_REVIEWED_FEATURE_HEAD_REQUIRED")
        exact_hosted_ci(governor.ROOT,git["branch"],git["localSha"])
        signed=read_long_horizon_development(a.private_root)
        if signed["gitHead"]!=git["localSha"]:
            raise governor.GateStop("BSA408_REAL_ORIGINAL_CURRENT_HEAD_V36_REQUIRED")
        results=[]
        for i in range(4):
            r=(admit_step(private=a.private_root,index=i)
               if a.admit_all else verify_step(private=a.private_root,index=i))
            cfg=_CONFIG[i]
            if (r.get("currentGitHead")!=git["localSha"]
                    or r.get("independentlyAcceptedAcademicTasks")!=cfg["count"]
                    or r.get("fullAcademicTasksStillOpen")!=429-cfg["count"]
                    or r.get("completeAcademicProofGatesStillOpen")!=90
                    or r.get("fullAcademicActivityPASS")!=0
                    or r.get("publicationAuthorized") is not False
                    or r.get("newProviderCalls")!=0
                    or not r.get(cfg["key"])):
                raise governor.GateStop("BSA408_ORIGINAL_96_99_RECEIPT_NOT_VERIFIED")
            results.append({
                "index":i,"count":cfg["count"],
                "receiptSha256":r[cfg["key"]],
            })
            print(json.dumps({
                "status":"BSA408_REAL_ORIGINAL_SERWAY_SCIENCE_TASK_REVERIFIED",
                "acceptedCount":cfg["count"],
                "remaining":429-cfg["count"],
                "nextDifferentTaskIndex":i+1 if i<3 else None,
                "receiptSha256":r[cfg["key"]],
                "providerCalls":0,"publicationAuthorized":False,
            },sort_keys=True),flush=True)
        print(json.dumps({
            "status":"BSA408_FOUR_DIFFERENT_ORIGINAL_SOURCE_TASKS_REVERIFIED",
            "academicAccepted":99,
            "remaining":330,"fullAcademicActivityPASS":0,
            "receipts":results,"publicationAuthorized":False,
            "providerCalls":0,
        },sort_keys=True),flush=True)
        return 0
    except (governor.GateStop,ValueError,KeyError,TypeError,IndexError,
            OSError) as exc:
        print(json.dumps({
            "status":"BSA408_NO_UNVERIFIED_ADMISSION",
            "failureCode":exc.code if isinstance(exc,governor.GateStop)
                       else type(exc).__name__,
            "providerCalls":0,"publicationAuthorized":False,
        },sort_keys=True),flush=True)
        return 3


if __name__=="__main__":
    raise SystemExit(main())
