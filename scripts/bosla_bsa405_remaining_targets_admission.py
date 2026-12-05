"""Guarded BSA405 admission for original Serway matching target1 and target2.

Exact hosted PR+push CI for CLEAN feature head, original signed current-head
V36 and registry, and full independent 90/91 signed predecessors required.
No Codex, external provider, publication or reinterpretation of failed proof.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from app_generator.runtime.v3_long_horizon_development import (
    read_long_horizon_development,
)
from app_generator.runtime.v3_mechanics_models_remaining_targets_admission import (
    admit_target1,admit_target2,verify_target1,verify_target2,
    _READBACK_RECEIPT_KEY1,_READBACK_RECEIPT_KEY2,
)
from scripts import bosla_portable_development_governor as g
from scripts.bosla_portable_main_integrator import exact_hosted_ci


def main(argv:list[str]|None=None)->int:
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--master",required=True,type=Path)
    p.add_argument("--live-sha",required=True)
    p.add_argument("--live-revision",required=True)
    p.add_argument("--private-root",required=True,type=Path)
    p.add_argument("--admit",action="store_true")
    p.add_argument("--verify",action="store_true")
    p.add_argument("--target",type=int,choices=(1,2),required=True)
    a=p.parse_args(argv)
    try:
        if a.admit == a.verify:
            raise g.GateStop("BSA405_EXACTLY_ONE_ADMIT_OR_VERIFY_REQUIRED")
        verified_bootstrap=g.bootstrap(
            g.ROOT,a.master,live_sha=a.live_sha,
            live_revision=a.live_revision,tool="chatgpt-web")
        git=verified_bootstrap["git"]
        if (not git["branch"].startswith("feature/")
                or git["localSha"]==git["mainSha"]):
            raise g.GateStop("BSA405_CLEAN_FEATURE_HEAD_REQUIRED")
        exact_hosted_ci(g.ROOT,git["branch"],git["localSha"])
        checkpoint=read_long_horizon_development(a.private_root)
        if checkpoint["gitHead"]!=git["localSha"]:
            raise g.GateStop("BSA405_CURRENT_HEAD_SIGNED_V36_REQUIRED")
        action={(1,True):admit_target1,(2,True):admit_target2,
                (1,False):verify_target1,(2,False):verify_target2}
        result=action[(a.target,a.admit)](private=a.private_root)
        count=90+a.target
        key=_READBACK_RECEIPT_KEY1 if a.target==1 else _READBACK_RECEIPT_KEY2
        if (result.get("currentGitHead")!=git["localSha"]
                or result.get("independentlyAcceptedAcademicTasks")!=count
                or result.get("fullAcademicTasksStillOpen")!=429-count
                or result.get("completeAcademicProofGatesStillOpen")!=90
                or result.get("fullAcademicActivityPASS")!=0
                or result.get("newProviderCalls")!=0
                or result.get("publicationAuthorized") is not False
                or not result.get(key)):
            raise g.GateStop("BSA405_SOURCE_BOUND_SIGNED_READBACK_NOT_AUTHORIZED")
        print(json.dumps({
            "status":f"BSA405_ORIGINAL_SERWAY_TARGET{a.target}_INDEPENDENT_READBACK",
            "acceptedAcademicTasks":count,
            "pendingAcademicTasks":429-count,
            "originalSourceReceiptSha256":result[key],
            "proofOriginGitHead":result["batchProofOriginGitHead"],
            "currentGitHead":result["currentGitHead"],
            "fullAcademicActivityPASS":0,
            "providerCalls":0,
            "publicationAuthorized":False,
        },sort_keys=True))
        return 0
    except (g.GateStop,ValueError,KeyError,TypeError,IndexError,OSError) as exc:
        print(json.dumps({
            "status":"BSA405_NO_NEW_ACADEMIC_ADMISSION_VERIFIED",
            "failureCode":exc.code if isinstance(exc,g.GateStop)
                          else "BSA405_ORIGINAL_SOURCE_OR_CURRENT_SIGNED_CHAIN_INVALID",
            "publicationAuthorized":False,"providerCalls":0,
        },sort_keys=True))
        return 3

if __name__=="__main__":
    raise SystemExit(main())
