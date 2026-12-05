"""BSA406 finite no-schedule scientific continuation: original Serway items 93-95.

A real current-head signed V36, verified 92 original predecessors, exact
both hosted CI checks and live authenticated master are mandatory. Once a
genuine new item is signed, actually dispatch the next distinct reviewed
item during the same execution, without any ChatGPT scheduled-task quota.
This is bounded task science, not unrestricted AI code authorship.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from app_generator.runtime.v3_long_horizon_development import (
    read_long_horizon_development,
)
from app_generator.runtime.v3_mechanics_models_items_meaning_academic_admission import (
    admit_item,verify_item,_CONFIG,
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
        if a.admit_all == a.verify_all:
            raise governor.GateStop("BSA406_EXACTLY_ONE_ADMISSION_OR_VERIFICATION_MODE")
        boot=governor.bootstrap(
            governor.ROOT,a.master,live_sha=a.live_sha,
            live_revision=a.live_revision,tool="chatgpt-web")
        git=boot["git"]
        if (not git["branch"].startswith("feature/")
                or git["localSha"]==git["mainSha"]):
            raise governor.GateStop("BSA406_REVIEWED_FEATURE_HEAD_REQUIRED")
        exact_hosted_ci(governor.ROOT,git["branch"],git["localSha"])
        current=read_long_horizon_development(a.private_root)
        if current.get("gitHead")!=git["localSha"]:
            raise governor.GateStop("BSA406_CURRENT_HEAD_ORIGINAL_SIGNED_V36_REQUIRED")
        accepted=[]
        for i in range(3):
            result=(admit_item(private=a.private_root,index=i) if a.admit_all
                    else verify_item(private=a.private_root,index=i))
            cfg=_CONFIG[i]
            if (result.get("currentGitHead")!=git["localSha"]
                    or result.get("independentlyAcceptedAcademicTasks")!=cfg["count"]
                    or result.get("fullAcademicTasksStillOpen")!=429-cfg["count"]
                    or result.get("completeAcademicProofGatesStillOpen")!=90
                    or result.get("fullAcademicActivityPASS")!=0
                    or result.get("newProviderCalls")!=0
                    or result.get("publicationAuthorized") is not False
                    or not result.get(cfg["key"])):
                raise governor.GateStop("BSA406_CANNOT_COUNT_UNVERIFIED_ITEM")
            accepted.append({
                "index":i,"independentlyAccepted":cfg["count"],
                "receiptSha256":result[cfg["key"]],
                "sourceOwnerHead":result["batchProofOriginGitHead"],
            })
            print(json.dumps({
                "status":"BSA406_TRUE_ITEM_SIGNED_AND_INDEPENDENTLY_REVERIFIED",
                "itemIndex":i,"acceptedCount":cfg["count"],
                "nextEligibleTaskIndex":i+1 if i<2 else None,
                "receiptSha256":result[cfg["key"]],
                "publicationAuthorized":False,"providerCalls":0,
            },sort_keys=True),flush=True)
        print(json.dumps({
            "status":"BSA406_THREE_SOURCE_BOUND_ITEM_PROOFS_INDEPENDENTLY_REVERIFIED",
            "accepted":95,"pending":334,
            "items":accepted,"academicActivityPass":0,
            "nextKnownTaskProved":False,
            "publicationAuthorized":False,"providerCalls":0,
        },sort_keys=True),flush=True)
        return 0
    except (governor.GateStop,ValueError,KeyError,TypeError,
            IndexError,OSError) as exc:
        print(json.dumps({
            "status":"BSA406_SOURCE_BOUND_BATCH_HELD",
            "errorCode":exc.code if isinstance(exc,governor.GateStop)
                        else type(exc).__name__,
            "scientificAcceptanceAdvancedUnverified":False,
            "publicationAuthorized":False,"providerCalls":0,
        },sort_keys=True),flush=True)
        return 3


if __name__=="__main__":
    raise SystemExit(main())
