"""BSA421: reviewed GitHub CI-gated academic 106 source signature CLI.

Must be called ONLY on protected reviewed feature head with both exact
hosted CI push and PR successes, live Drive contract, signed A105 source,
original PDF+frozen candidate semantics, and no student release.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path

from app_generator.runtime.v3_classification_answer_logic_full_science_academic_admission import (
    KEY,admit_answer_logic_academic_science,
    verify_answer_logic_academic_admission,
)
from scripts import bosla_portable_development_governor as governor
from scripts.bosla_portable_main_integrator import exact_hosted_ci


def main(argv:list[str]|None=None)->int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--master",type=Path,required=True)
    parser.add_argument("--live-sha",required=True)
    parser.add_argument("--live-revision",required=True)
    parser.add_argument("--private-root",type=Path,required=True)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--admit",action="store_true")
    mode.add_argument("--verify",action="store_true")
    a=parser.parse_args(argv)
    try:
        boot=governor.bootstrap(
            governor.ROOT,a.master,live_sha=a.live_sha,
            live_revision=a.live_revision,tool="chatgpt-web")
        git=boot["git"]
        if (boot.get("status")!=
                "BSA396_PORTABLE_FIVE_GATE_BOOTSTRAP_VERIFIED"
                or not str(git.get("branch")).startswith("feature/")
                or git.get("localSha")==git.get("mainSha")):
            raise governor.GateStop("BSA421_REVIEWED_FEATURE_REQUIRED")
        # Independent protected Windows CI on the exact same code SHA.
        exact_hosted_ci(governor.ROOT,git["branch"],git["localSha"])
        if a.admit:
            result=admit_answer_logic_academic_science(
                private=a.private_root,reviewed_head=git["localSha"])
        else:
            result=verify_answer_logic_academic_admission(
                private=a.private_root)
        if (result.get("reviewedScienceCodeHead")!=git["localSha"]
                or result.get("independentlyAcceptedAcademicTasks")!=106
                or result.get("fullAcademicTasksStillOpen")!=323
                or result.get("completeAcademicProofGatesStillOpen")!=90
                or result.get("fullAcademicActivityPASS")!=0
                or result.get("newProviderCalls")!=0
                or result.get("publicationAuthorized") is not False
                or len(result.get("acceptedAcademicTaskIds",[]))!=106
                or len(set(result.get("acceptedAcademicTaskIds",[])))!=106
                or not result.get(KEY)):
            raise governor.GateStop("BSA421_GENUINE_SIGNED_A106_READBACK_NOT_VERIFIED")
        print(json.dumps({
            "status":"BSA421_ORIGINAL_SERWAY_A106_SIGNED_AND_REVERIFIED",
            "academicAccepted":106,
            "academicRemaining":323,
            "newReceiptSha256":result[KEY],
            "reviewedScienceCodeHead":git["localSha"],
            "fullAcademicActivityPASS":0,
            "newProviderCalls":0,
            "publicationAuthorized":False,
        },sort_keys=True),flush=True)
        return 0
    except (governor.GateStop,ValueError,KeyError,OSError,
            TypeError,IndexError) as e:
        print(json.dumps({
            "status":"BSA421_A106_NOT_SIGNED_OR_UNVERIFIED",
            "errorCode":e.code if isinstance(e,governor.GateStop)
                      else type(e).__name__,
            "newProviderCalls":0,
            "publicationAuthorized":False,
        },sort_keys=True),flush=True)
        return 3


if __name__=="__main__":
    raise SystemExit(main())
