"""BSA410 original Serway full prompt and hints 102-104 academic CLI.

Authentic fresh Drive master, clean reviewed feature SHA, exact two hosted
CI greens, current source-free V36 and 101/102/103 signed predecessors
required. No scheduled task, Codex, paid provider or student publication.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path

from app_generator.runtime.v3_long_horizon_development import (
    read_long_horizon_development,
)
from app_generator.runtime.v3_mechanics_models_prompt_hints_full_academic_admission import (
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
            raise governor.GateStop("BSA410_EXACTLY_ONE_ADMIT_OR_VERIFY_MODE")
        auth=governor.bootstrap(
            governor.ROOT,a.master,live_sha=a.live_sha,
            live_revision=a.live_revision,tool="chatgpt-web")
        git=auth["git"]
        if (not git["branch"].startswith("feature/")
                or git["localSha"]==git["mainSha"]):
            raise governor.GateStop("BSA410_REVIEWED_FEATURE_HEAD_REQUIRED")
        exact_hosted_ci(governor.ROOT,git["branch"],git["localSha"])
        cp=read_long_horizon_development(a.private_root)
        if cp.get("gitHead")!=git["localSha"]:
            raise governor.GateStop("BSA410_CURRENT_SIGNED_SOURCE_V36_REQUIRED")
        receipts=[]
        for i in range(3):
            result=(admit_step(private=a.private_root,index=i)
                    if a.admit_all else verify_step(private=a.private_root,index=i))
            cfg=_CONFIG[i]
            if (result.get("currentGitHead")!=git["localSha"]
                    or result.get("independentlyAcceptedAcademicTasks")!=cfg["count"]
                    or result.get("fullAcademicTasksStillOpen")!=429-cfg["count"]
                    or result.get("completeAcademicProofGatesStillOpen")!=90
                    or result.get("fullAcademicActivityPASS")!=0
                    or result.get("newProviderCalls")!=0
                    or result.get("publicationAuthorized") is not False
                    or not result.get(cfg["key"])):
                raise governor.GateStop("BSA410_ORIGINAL_SCIENCE_RECEIPT_NOT_REVERIFIED")
            receipts.append({
                "index":i,"accepted":cfg["count"],
                "receiptSha256":result[cfg["key"]],
            })
            print(json.dumps({
                "status":"BSA410_ORIGINAL_SERWAY_FULL_SCIENCE_RECEIPT_VERIFIED",
                "accepted":cfg["count"],
                "pending":429-cfg["count"],
                "nextDistinctTaskIndex":i+1 if i<2 else None,
                "receiptSha256":result[cfg["key"]],
                "newProviderCalls":0,"publicationAuthorized":False,
            },sort_keys=True),flush=True)
        print(json.dumps({
            "status":"BSA410_THREE_FULL_SCIENCE_TASKS_SIGNED_AND_REVERIFIED",
            "academicAccepted":104,"academicRemaining":325,
            "fullAcademicActivityPASS":0,"receipts":receipts,
            "newProviderCalls":0,"publicationAuthorized":False,
        },sort_keys=True),flush=True)
        return 0
    except (governor.GateStop,ValueError,KeyError,TypeError,
            OSError,IndexError) as exc:
        print(json.dumps({
            "status":"BSA410_NO_UNVERIFIED_ACADEMIC_ADMISSION",
            "failureCode":exc.code if isinstance(exc,governor.GateStop)
                       else type(exc).__name__,
            "newProviderCalls":0,"publicationAuthorized":False,
        },sort_keys=True),flush=True)
        return 3


if __name__=="__main__":
    raise SystemExit(main())
