"""BSA412: guarded original-Serway A105 one-task academic admission.

Do not sign until authenticated live Drive master, clean feature head,
both exact GitHub push and PR CI successes, original-source signed
V36 and HMAC 104 predecessor. No Codex, schedule, paid model or publication.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from app_generator.runtime.v3_long_horizon_development import read_long_horizon_development
from app_generator.runtime.v3_classification_accessibility_full_science_academic_admission import (
    _KEY, admit_classification_accessibility,verify_classification_accessibility,
)
from scripts import bosla_portable_development_governor as governor
from scripts.bosla_portable_main_integrator import exact_hosted_ci


def main(argv:list[str]|None=None)->int:
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--master",type=Path,required=True)
    p.add_argument("--live-sha",required=True)
    p.add_argument("--live-revision",required=True)
    p.add_argument("--private-root",type=Path,required=True)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--admit",action="store_true")
    mode.add_argument("--verify",action="store_true")
    a=p.parse_args(argv)
    try:
        auth=governor.bootstrap(governor.ROOT,a.master,
            live_sha=a.live_sha,live_revision=a.live_revision,
            tool="chatgpt-web")
        git=auth["git"]
        if (not git["branch"].startswith("feature/")
                or git["localSha"]==git["mainSha"]):
            raise governor.GateStop("BSA412_REVIEWED_FEATURE_HEAD_REQUIRED")
        exact_hosted_ci(governor.ROOT,git["branch"],git["localSha"])
        checkpoint=read_long_horizon_development(a.private_root)
        if checkpoint.get("gitHead")!=git["localSha"]:
            raise governor.GateStop("BSA412_CURRENT_SIGNED_SOURCE_V36_REQUIRED")
        result=(admit_classification_accessibility(private=a.private_root)
                if a.admit else
                verify_classification_accessibility(private=a.private_root))
        if (result.get("currentGitHead")!=git["localSha"]
                or result.get("independentlyAcceptedAcademicTasks")!=105
                or result.get("fullAcademicTasksStillOpen")!=324
                or result.get("completeAcademicProofGatesStillOpen")!=90
                or result.get("fullAcademicActivityPASS")!=0
                or result.get("newProviderCalls")!=0
                or result.get("publicationAuthorized") is not False
                or not result.get(_KEY)):
            raise governor.GateStop("BSA412_SIGNED_A105_SOURCE_READBACK_REQUIRED")
        print(json.dumps({
            "status":"BSA412_ORIGINAL_SERWAY_A105_SIGNED_AND_REVERIFIED",
            "academicAccepted":105,"academicRemaining":324,
            "newReceiptSha256":result[_KEY],
            "sourceProofHead":git["localSha"],
            "fullAcademicActivityPASS":0,"newProviderCalls":0,
            "publicationAuthorized":False,
        },sort_keys=True),flush=True)
        return 0
    except (governor.GateStop,ValueError,KeyError,TypeError,OSError,IndexError) as exc:
        print(json.dumps({
            "status":"BSA412_NO_UNVERIFIED_A105_ACADEMIC_ADMISSION",
            "failureCode":exc.code if isinstance(exc,governor.GateStop)
                else type(exc).__name__,
            "newProviderCalls":0,"publicationAuthorized":False,
        },sort_keys=True),flush=True)
        return 3


if __name__=="__main__":
    raise SystemExit(main())
