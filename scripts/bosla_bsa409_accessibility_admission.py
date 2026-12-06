"""BSA409 authenticated original Serway accessibility academic batch 100/101.

No scheduled task, Codex, paid provider or public course material. Only
after exact reviewed feature head, two GitHub CI greens and current-head
original-source signed private V36/registry with genuine 99 predecessor.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path

from app_generator.runtime.v3_long_horizon_development import (
    read_long_horizon_development,
)
from app_generator.runtime.v3_mechanics_models_accessibility_academic_admission import (
    _CONFIG,admit_step,verify_step,
)
from scripts import bosla_portable_development_governor as governor
from scripts.bosla_portable_main_integrator import exact_hosted_ci


def main(argv:list[str]|None=None)->int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--master",type=Path,required=True)
    parser.add_argument("--live-sha",required=True)
    parser.add_argument("--live-revision",required=True)
    parser.add_argument("--private-root",type=Path,required=True)
    parser.add_argument("--admit-all",action="store_true")
    parser.add_argument("--verify-all",action="store_true")
    args=parser.parse_args(argv)
    try:
        if args.admit_all==args.verify_all:
            raise governor.GateStop("BSA409_EXACTLY_ONE_ADMIT_OR_VERIFY_MODE")
        approved=governor.bootstrap(
            governor.ROOT,args.master,live_sha=args.live_sha,
            live_revision=args.live_revision,tool="chatgpt-web")
        git=approved["git"]
        if (not git["branch"].startswith("feature/")
                or git["localSha"]==git["mainSha"]):
            raise governor.GateStop("BSA409_CLEAN_REVIEWED_HEAD_REQUIRED")
        exact_hosted_ci(governor.ROOT,git["branch"],git["localSha"])
        signed=read_long_horizon_development(args.private_root)
        if signed["gitHead"]!=git["localSha"]:
            raise governor.GateStop("BSA409_ORIGINAL_SERWAY_CURRENT_HEAD_V36_REQUIRED")
        results=[]
        for i in range(2):
            result=(admit_step(private=args.private_root,index=i) if args.admit_all
                    else verify_step(private=args.private_root,index=i))
            cfg=_CONFIG[i]
            if (result.get("currentGitHead")!=git["localSha"]
                    or result.get("independentlyAcceptedAcademicTasks")!=cfg["count"]
                    or result.get("fullAcademicTasksStillOpen")!=429-cfg["count"]
                    or result.get("completeAcademicProofGatesStillOpen")!=90
                    or result.get("fullAcademicActivityPASS")!=0
                    or result.get("newProviderCalls")!=0
                    or result.get("publicationAuthorized") is not False
                    or not result.get(cfg["key"])):
                raise governor.GateStop("BSA409_INDEPENDENT_SOURCE_RECEIPT_NOT_ACCEPTED")
            results.append({
                "step":i,"accepted":cfg["count"],
                "receiptSha256":result[cfg["key"]],
            })
            print(json.dumps({
                "status":"BSA409_ORIGINAL_SERWAY_ACCESSIBILITY_SIGNED_REVERIFIED",
                "academicAccepted":cfg["count"],
                "academicRemaining":429-cfg["count"],
                "nextTask":i+1 if i==0 else None,
                "receiptSha256":result[cfg["key"]],
                "providerCalls":0,"publicationAuthorized":False,
            },sort_keys=True),flush=True)
        print(json.dumps({
            "status":"BSA409_BOTH_ORIGINAL_SOURCE_ACCESSIBILITY_TASKS_VERIFIED",
            "accepted":101,"pending":328,
            "fullAcademicActivityPASS":0,"receipts":results,
            "quarantinedPrerequisite":True,
            "providerCalls":0,"publicationAuthorized":False,
        },sort_keys=True),flush=True)
        return 0
    except (governor.GateStop,ValueError,KeyError,TypeError,
            IndexError,OSError) as exc:
        print(json.dumps({
            "status":"BSA409_UNVERIFIED_ACADEMIC_ADMISSION_HELD",
            "errorCode":exc.code if isinstance(exc,governor.GateStop)
                        else type(exc).__name__,
            "providerCalls":0,"publicationAuthorized":False,
        },sort_keys=True),flush=True)
        return 3


if __name__=="__main__":
    raise SystemExit(main())
