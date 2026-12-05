"""BSA402 guarded original Serway target0 admission after hosted exact-head CI.

This CLI cannot synthesize V36 or old 89 signed predecessors. Do not invoke
on main, outside the clean reviewed feature HEAD, or without authenticated
latest master and TWO successfully verified exact hosted push/PR CI events.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path

from app_generator.runtime.v3_long_horizon_development import read_long_horizon_development
from app_generator.runtime.v3_mechanics_models_targets_meaning_academic_admission import (
    admit_target0,verify_target0,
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
    a=p.parse_args(argv)
    try:
        if a.admit == a.verify:
            raise g.GateStop("BSA402_EXACTLY_ONE_ADMISSION_OR_VERIFICATION_MODE_REQUIRED")
        bootstrap=g.bootstrap(
            g.ROOT,a.master,live_sha=a.live_sha,
            live_revision=a.live_revision,tool="chatgpt-web")
        git=bootstrap["git"]
        if (not git["branch"] or not git["branch"].startswith("feature/")
                or git["localSha"] == git["mainSha"]):
            raise g.GateStop("BSA402_CLEAN_NEW_EXACT_CI_FEATURE_HEAD_REQUIRED")
        exact_hosted_ci(g.ROOT,git["branch"],git["localSha"])
        checkpoint=read_long_horizon_development(a.private_root)
        if checkpoint.get("gitHead")!=git["localSha"]:
            raise g.GateStop("BSA402_CURRENT_HEAD_SOURCE_SIGNED_V36_NOT_VERIFIED")
        verified=admit_target0(private=a.private_root) if a.admit else verify_target0(private=a.private_root)
        if (verified["currentGitHead"]!=git["localSha"]
                or verified["independentlyAcceptedAcademicTasks"]!=90
                or verified["fullAcademicTasksStillOpen"]!=339
                or verified["fullAcademicActivityPASS"]!=0
                or verified["publicationAuthorized"] is not False
                or verified["newProviderCalls"]!=0):
            raise g.GateStop("BSA402_NEW_SIGNED_SCIENCE_READBACK_DIVERGED")
        print(json.dumps({
            "status":"BSA402_ORIGINAL_TARGET0_EXACT_HEAD_SIGNED_ADMISSION_REVERIFIED",
            "academicTaskProofAccepted":90,
            "remainingAcademicTasks":339,
            "newSignedProofOrHistoricReadback":"SIGNED_RECEIPT_VERIFIED",
            "currentGitHead":verified["currentGitHead"],
            "signedReceipt":verified["mechanicsModelsTarget0MeaningReceiptSha256"],
            "completeAcademicActivityPASS":0,
            "paidProviderCalls":0,"publicationAuthorized":False,
        },sort_keys=True))
        return 0
    except (g.GateStop,ValueError,OSError,KeyError,TypeError,IndexError) as exc:
        print(json.dumps({
            "status":"BSA402_ACADEMIC_ADMISSION_NOT_VERIFIED",
            "errorCode":exc.code if isinstance(exc,g.GateStop) else
                        "BSA402_AUTHENTIC_ORIGINAL_SOURCE_OR_SIGNED_CHAIN_NOT_AVAILABLE",
            "academicAcceptanceAdvanced":False,
            "paidProviderCalls":0,"publicationAuthorized":False,
        },sort_keys=True))
        return 3

if __name__=="__main__":
    raise SystemExit(main())
