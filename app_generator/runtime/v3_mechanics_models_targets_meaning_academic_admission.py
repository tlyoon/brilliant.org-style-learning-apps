"""BSA402: independently sign the first original-Serway matching target meaning.

Requires a current exact-head signed V36 and previous 89 real signed academic
proofs, original instructor-selected Serway and frozen V20, and a source-
bounded canonical V36 label row. New meaning proof itself is unadmitted until
the receipt is independently reconstructed and its immutable signed frontier
read back. No model, alternative PDF, Codex, paid API or course publication.
"""
from __future__ import annotations

from pathlib import Path
import json

from app_generator.runtime.v3_academic_proof_registry_receipt import (
    _RECEIPT as _REGISTRY_RECEIPT, _STATUS as _REGISTRY_STATUS,
    verify_registry_audit,
)
from app_generator.runtime.v3_first_academic_proof_admission import _bound_inputs
from app_generator.runtime.v3_five_stage_completion import _hash
from app_generator.runtime.v3_incremental_signed_science_progress import (
    TOTAL,validate_independent_stage,
)
from app_generator.runtime.v3_long_horizon_development import (
    _SHA40,_read_signed,read_long_horizon_development,
)
from app_generator.runtime.v3_mechanics_models_hints_meaning_academic_admission import (
    verify_hint1,_READBACK_RECEIPT_KEY as _PREVIOUS_RECEIPT_KEY,
)
from app_generator.runtime.v3_native_release_adapter import _v6_checkpoint
from app_generator.runtime.v3_post_v35_semantic_task_dispatch import _PREFIX
from app_generator.runtime.v3_revised_source_proof_rebinding import _signed
from app_generator.validation.full_semantic_proof_queue import SHA
from app_generator.validation.section91_formal_physics import _SOURCE_SHA,_CANDIDATE_SHA,_digest
from app_generator.validation.section91_mechanics_models_targets_meaning_proof import (
    _ACTIVITY,_POSITION,_KIND,_PATHS,
    independently_prove_mechanics_models_targets_meaning,
)

_COUNT=90
_FRONTIER="BOSLA_ACADEMIC_MECHANICS_MODELS_TARGET0_MEANING_FRONTIER_V1.json"
_RECEIPT="BOSLA_ACADEMIC_MECHANICS_MODELS_TARGET0_MEANING_A91_V1.json"
_STATUS="BSA402_SELECTED_SERWAY_TARGET0_TRILINGUAL_MEANING_ADMITTED"
_FRONTIER_STATUS="BSA402_ORIGINAL_TARGET0_MEANING_ACCEPTED"
_READBACK_RECEIPT_KEY="mechanicsModelsTarget0MeaningReceiptSha256"


def _prior(private:Path,head:str)->dict:
    old=verify_hint1(private=private)
    validate_independent_stage(result=old,head=head,expected_count=_COUNT-1)
    if not SHA.fullmatch(str(old.get(_PREVIOUS_RECEIPT_KEY))):
        raise ValueError("BSA402_89TH_INDEPENDENT_PREDECESSOR_RECEIPT_REQUIRED")
    return old


def _source_proofs(*,private:Path,ready:dict,historical:bool
                   )->tuple[Path,dict,dict,dict]:
    folder,v36,_,source,candidate=_bound_inputs(
        private,ready,allow_historical=historical)
    part=_signed(folder,f"{_PREFIX}{_POSITION:02}.json",ready)
    activity=part.get("activity",{})
    rows=activity.get("evidenceRows")
    index=v36.get("signedPartitionHashes")
    if (not isinstance(rows,list) or not isinstance(index,list) or len(index)!=18
            or index[_POSITION-1]!={"activityId":_ACTIVITY,
                                  "taskCount":len(rows),
                                  "signedEvidenceSha256":part["integritySha256"]}
            or part.get("status")!="V36_PRIVATE_BOUNDED_ACTIVITY_TASK_EVIDENCE_NOT_ACADEMIC_PASS"
            or part.get("sourceV35ReceiptSha256")!=v36.get("sourceV35ReceiptSha256")
            or part.get("sourceSha256")!=_SOURCE_SHA
            or part.get("candidateSha256")!=_CANDIDATE_SHA
            or part.get("academicPASS")!=0
            or part.get("publicationAuthorized") is not False
            or activity.get("activityId")!=_ACTIVITY
            or activity.get("completeAcademicPASS") is not False
            or activity.get("taskCount")!=len(rows)):
        raise ValueError("BSA402_CURRENT_OR_HISTORIC_SIGNED_V36_PARTITION_INVALID")
    result=independently_prove_mechanics_models_targets_meaning(
        source_pdf=source,candidate_path=candidate)
    if (result.get("status")!=
            "BSA402_THREE_SELECTED_SERWAY_TARGET_MEANINGS_PROVED_NOT_ADMITTED"
            or result.get("taskCount")!=3
            or result.get("sourceSha256")!=_SOURCE_SHA
            or result.get("candidateSha256")!=_CANDIDATE_SHA
            or result.get("academicAcceptanceAdvanced") is not False
            or result.get("publicationAuthorized") is not False
            or result.get("newProviderCalls")!=0):
        raise ValueError("BSA402_SOURCE_MEANINGS_NOT_INDEPENDENT")
    ids=set()
    for i,task in enumerate(result["tasks"]):
        matching=[r for r in rows if r.get("taskId")==task["taskId"]]
        if (task["taskId"] in ids
                or not SHA.fullmatch(task["taskId"])
                or task.get("activityId")!=_ACTIVITY
                or task.get("kind")!=_KIND
                or task.get("surfacePath")!=_PATHS[i]
                or task.get("activitySha256")!=activity.get("activitySha256")
                or task.get("academicTaskAccepted") is not False
                or task.get("publicationAuthorized") is not False
                or len(matching)!=1
                or matching[0].get("surfaceSha256")!=task["surfaceSha256"]
                or matching[0].get("kind")!=_KIND
                or matching[0].get("status")!="BOUNDED_SUPPORT_ONLY_REVIEW_REQUIRED"
                or matching[0].get("evidenceClass")!=
                   "EXACT_TRILINGUAL_SURFACE_BOUND_NOT_TRANSLATION_EQUIVALENCE"):
            raise ValueError("BSA402_TARGET_MEANING_OR_CANONICAL_SIGNED_V36_ROW_INVALID")
        ids.add(task["taskId"])
    return folder,v36,part,result


def _receipt_body(*,ready:dict,v36:dict,part:dict,full:dict,
                  prior:dict,audit_sha:str)->dict:
    new=full["tasks"][0]
    previous=prior["acceptedAcademicTaskIds"]
    if (len(previous)!=_COUNT-1 or new["taskId"] in previous
            or new["sourceHintTaskIds"]!=previous[-2:]
            or len(previous)!=len(set(previous))):
        raise ValueError("BSA402_PRIOR_89_SIGNED_TASKS_OR_TARGET_CONTEXT_CHANGED")
    return {
        **ready,
        "status":_STATUS,
        "sourceSha256":_SOURCE_SHA,
        "candidateSha256":_CANDIDATE_SHA,
        "signedV36Sha256":v36["integritySha256"],
        "eighteenthSignedV36PartitionSha256":part["integritySha256"],
        "signedRegistryAuditSha256":audit_sha,
        "previousAcademicTaskIds":previous,
        "previousSignedReceiptSha256":prior[_PREVIOUS_RECEIPT_KEY],
        # BSA404: signed payloads must be JSON-native BEFORE idempotent compare;
        # SI dimension tuples otherwise turn into lists on disk and an
        # unchanged, independently valid receipt appears "corrupt" on retry.
        "newTargetMeaningProof":json.loads(json.dumps(new,ensure_ascii=False)),
        "fullThreeTargetMeaningProofDigest":_digest(full["tasks"]),
        "sourcePhysicsControlSha256":_digest(full["physicsControl"]),
        "newIndependentlyAdmittedAcademicTasks":1,
        "totalAcademicTaskAcceptances":_COUNT,
        "fullAcademicTasksStillOpen":TOTAL-_COUNT,
        "completeAcademicProofGatesStillOpen":90,
        "fullAcademicActivityPASS":0,
        "newProviderCalls":0,
        "publicationAuthorized":False,
    }


def _frontier_body(ready:dict,receipt:dict)->dict:
    return {
        **ready,
        "status":_FRONTIER_STATUS,
        "sourceSha256":_SOURCE_SHA,
        "candidateSha256":_CANDIDATE_SHA,
        "newMeaningReceiptSha256":receipt["integritySha256"],
        "newAcceptedTaskId":receipt["newTargetMeaningProof"]["taskId"],
        "cumulativeAcademicTasksAccepted":_COUNT,
        "fullAcademicTasksStillOpen":TOTAL-_COUNT,
        "completeAcademicProofGatesStillOpen":90,
        "fullAcademicActivityPASS":0,
        "publicationAuthorized":False,
    }


def _verify_receipt(*,private:Path,ready:dict,historical:bool,
                    prior:dict)->tuple[dict,dict]:
    folder,v36,part,full=_source_proofs(
        private=private,ready=ready,historical=historical)
    audit=_signed(folder,_REGISTRY_RECEIPT,ready)
    if (audit.get("status")!=_REGISTRY_STATUS
            or audit.get("independentlyPreviouslyAcceptedAcademicTasks")!=2
            or audit.get("sourceBoundRegistryAudit",{}).get("signedV36Sha256")
               !=v36["integritySha256"]):
        raise ValueError("BSA402_AUTHENTIC_AUDITED_SOURCE_REGISTRY_REQUIRED")
    receipt=_signed(folder,_RECEIPT,ready)
    expected=_receipt_body(ready=ready,v36=v36,part=part,full=full,
                           prior=prior,audit_sha=audit["integritySha256"])
    if receipt["integritySha256"]!=_hash(expected):
        raise ValueError("BSA402_SIGNED_TARGET0_RECEIPT_MISMATCH")
    return receipt,full


def admit_target0(*,private:Path)->dict:
    """Owner-only signed admission; CLI must establish exact hosted CI first."""
    frontier=private/"long-horizon-development"/_FRONTIER
    if frontier.parent.is_symlink() or frontier.is_symlink():
        raise ValueError("BSA402_UNSAFE_SIGNED_FRONTIER_PATH")
    if frontier.exists():
        return verify_target0(private=private)
    checkpoint=read_long_horizon_development(private)
    now={k:checkpoint[k] for k in ("gitHead","proposalSha256")}
    prior=_prior(private,now["gitHead"])
    audit=verify_registry_audit(private=private)
    folder,v36,part,full=_source_proofs(private=private,ready=now,historical=False)
    if (audit.get("gitHead")!=now["gitHead"]
            or audit.get("signedV36Sha256")!=v36["integritySha256"]
            or checkpoint.get("signedV36ReceiptSha256")!=v36["integritySha256"]
            or audit.get("independentlyAcceptedAcademicTasks")!=2):
        raise ValueError("BSA402_CURRENT_SOURCE_REGISTRY_OR_V36_NOT_VERIFIED")
    receipt=_v6_checkpoint(
        folder/_RECEIPT,
        _receipt_body(ready=now,v36=v36,part=part,full=full,
                      prior=prior,audit_sha=audit["registryReceiptSha256"]),
    )
    checked,_=_verify_receipt(
        private=private,ready=now,historical=False,prior=prior)
    if checked!=receipt:
        raise ValueError("BSA402_NEW_RECEIPT_CHANGED_BEFORE_FINAL_SIGNATURE")
    _v6_checkpoint(frontier,_frontier_body(now,checked))
    return verify_target0(private=private)


def verify_target0(*,private:Path)->dict:
    """Independently reopen origin evidence and prove current code equivalence."""
    frontier=_read_signed(private/"long-horizon-development"/_FRONTIER)
    checkpoint=read_long_horizon_development(private)
    origin={k:frontier.get(k) for k in ("gitHead","proposalSha256")}
    now={k:checkpoint[k] for k in origin}
    if (frontier.get("status")!=_FRONTIER_STATUS
            or checkpoint.get("sourceSha256")!=_SOURCE_SHA
            or checkpoint.get("candidateSha256")!=_CANDIDATE_SHA
            or not _SHA40.fullmatch(str(origin["gitHead"]))
            or not SHA.fullmatch(str(origin["proposalSha256"]))):
        raise ValueError("BSA402_ORIGINAL_SIGNED_TARGET0_FRONTIER_INVALID")
    prior=_prior(private,now["gitHead"])
    receipt,origin_proof=_verify_receipt(
        private=private,ready=origin,historical=origin!=now,prior=prior)
    v36_sha=receipt["signedV36Sha256"]
    if origin!=now:
        _,v36,_,current_proof=_source_proofs(
            private=private,ready=now,historical=False)
        if (current_proof["tasks"]!=origin_proof["tasks"]
                or current_proof["physicsControl"]!=origin_proof["physicsControl"]):
            raise ValueError("BSA402_TARGET_SCIENCE_CHANGED_ACROSS_HEADS")
        v36_sha=v36["integritySha256"]
    if (v36_sha!=checkpoint.get("signedV36ReceiptSha256")
            or frontier["integritySha256"]!=
                _digest(_frontier_body(origin,receipt))):
        raise ValueError("BSA402_SIGNED_TARGET0_FRONTIER_CHANGED")
    return {
        "status":"BSA402_ORIGINAL_TARGET0_MEANING_REVERIFIED",
        "currentGitHead":now["gitHead"],
        "batchProofOriginGitHead":origin["gitHead"],
        "carriedAcrossGitHead":origin!=now,
        "acceptedAcademicTaskIds":[*prior["acceptedAcademicTaskIds"],
                                   origin_proof["tasks"][0]["taskId"]],
        _READBACK_RECEIPT_KEY:receipt["integritySha256"],
        "independentlyAcceptedAcademicTasks":_COUNT,
        "fullAcademicTasksStillOpen":TOTAL-_COUNT,
        "completeAcademicProofGatesStillOpen":90,
        "fullAcademicActivityPASS":0,
        "newProviderCalls":0,
        "publicationAuthorized":False,
    }
