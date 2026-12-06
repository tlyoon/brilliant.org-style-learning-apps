"""BSA420: verify original A106 Serway answerLogic scientific proof only.

The 105-signature predecessor and full unsigned source task are re-opened
independently. The candidate proof is never a signer or a release approval.
"""
from __future__ import annotations
import argparse
from pathlib import Path
import json

from scripts import bosla_portable_development_governor as governor
from scripts.bosla_bsa415_browser_noncodex_author import (
    _verified_source_task, ROOT, PRIVATE, SOURCE, CANDIDATE,
)
from app_generator.validation.section91_classification_answer_logic_full_science_proof import (
    independently_prove_answer_logic_full_science,
    TASK_ID, SURFACE, SURFACE_SHA, ACTIVITY, KIND,
)
from app_generator.runtime import v3_noncodex_browser_science_worker as protocol


def verify(*,master:Path,live_sha:str,live_revision:str)->dict:
    boot=governor.bootstrap(
        ROOT,master,live_sha=live_sha,live_revision=live_revision,
        tool="chatgpt-web")
    if boot.get("status")!="BSA396_PORTABLE_FIVE_GATE_BOOTSTRAP_VERIFIED":
        raise protocol.AuthorHold("BSA420_FRESH_MASTER_NOT_AUTHENTICATED")
    git=boot["git"]
    if git.get("branch") not in ("", "main") and not str(git.get("branch")).startswith("feature/"):
        raise protocol.AuthorHold("BSA420_UNVERIFIED_BRANCH_SOURCE")
    job,surface=_verified_source_task(
        root=ROOT,private=PRIVATE,source=SOURCE,
        candidate=CANDIDATE,main_head=git["mainSha"])
    if (job.task_id!=TASK_ID or job.signed_count!=105
            or job.activity_id!=ACTIVITY or job.surface_path!=SURFACE
            or job.surface_sha!=SURFACE_SHA or job.kind!=KIND):
        raise protocol.AuthorHold("BSA420_SIGNED_A105_TO_UNSIGNED_A106_CHANGED")
    science=independently_prove_answer_logic_full_science(
        source_pdf=SOURCE,candidate_path=CANDIDATE)
    if (science.get("taskId")!=job.task_id
            or science.get("surfaceSha256")!=job.surface_sha
            or science.get("academicTaskAccepted") is not False
            or science.get("newAcademicAdmissions")!=0
            or science.get("independentScienceReviewStillRequired") is not True
            or science.get("derivedPlacements")!=
                science["independentPhysics"]["derivedPlacements"]):
        raise protocol.AuthorHold("BSA420_SOURCE_PROOF_SELF_ADMISSION_FORBIDDEN")
    return {
        "status":"BSA420_A106_ORIGINAL_PDF_TRILINGUAL_SCIENCE_PROVED_UNADMITTED",
        "taskId":job.task_id,
        "originalSourceSha256":job.source_sha,
        "candidateSha256":job.candidate_sha,
        "surfaceSha256":job.surface_sha,
        "independentlySignedBefore":job.signed_count,
        "independentlySignedAfter":job.signed_count,
        "proofOriginHead":git["localSha"],
        "physics":science["independentPhysics"],
        "localeMeaningRoles":science["localeMeaningProofs"],
        "sourcePassageSha256":science["sourcePassageSha256"],
        "sourcePhysicsPremisesSha256":science["sourcePhysicsPremisesSha256"],
        "reviewAndAdmissionStillRequired":True,
        "academicAcceptanceAdvanced":False,
        "codexUsed":False,
        "paidApiCalls":0,
        "newScheduledTasks":0,
        "publicationAuthorized":False,
    }


def main(argv:list[str]|None=None)->int:
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--master",type=Path,required=True)
    p.add_argument("--live-sha",required=True)
    p.add_argument("--live-revision",required=True)
    args=p.parse_args(argv)
    try:
        result=verify(
            master=args.master,live_sha=args.live_sha,
            live_revision=args.live_revision)
    except (governor.GateStop,protocol.AuthorHold,ValueError,KeyError,
            OSError,IndexError,TypeError) as exc:
        print(json.dumps({
            "status":"BSA420_SOURCE_SCIENCE_PROOF_NOT_ADMITTED",
            "errorCode":str(exc)[:150],
            "academicAcceptanceAdvanced":False,
            "publicationAuthorized":False,
        },sort_keys=True),flush=True)
        return 3
    print(json.dumps(result,sort_keys=True),flush=True)
    return 0


if __name__=="__main__":
    raise SystemExit(main())
