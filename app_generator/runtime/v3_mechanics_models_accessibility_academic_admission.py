"""BSA409 original Serway signed accessibility science tasks 100 and 101.

Exactly two distinct task roles, original PDF/frozen candidate, native signed
V36/registry, immutable HMAC receipts, independent 99/100 predecessors.
Only an authenticated current-head BOTH-CI-green CLI may call admission.
Quarantine the mismatched Newton-3 prerequisiteId; never admit that task here.
"""
from __future__ import annotations

import json
from pathlib import Path

from app_generator.runtime.v3_academic_proof_registry_receipt import (
    _STATUS as _REGISTRY_STATUS,verify_registry_audit,
)
from app_generator.runtime.v3_first_academic_proof_admission import _bound_inputs
from app_generator.runtime.v3_five_stage_completion import _hash
from app_generator.runtime.v3_incremental_signed_science_progress import (
    TOTAL,validate_independent_stage,
)
from app_generator.runtime.v3_long_horizon_development import (
    _SHA40,_read_signed,read_long_horizon_development,
)
from app_generator.runtime.v3_mechanics_models_feedback_academic_admission import (
    _CONFIG as _FEEDBACK_CONFIG,
    _source as _feedback_source,
    verify_feedback3,
)
from app_generator.runtime.v3_native_release_adapter import _v6_checkpoint
from app_generator.runtime.v3_revised_source_proof_rebinding import _signed
from app_generator.validation.full_semantic_proof_queue import SHA
from app_generator.validation.section91_formal_physics import (
    _SOURCE_SHA,_CANDIDATE_SHA,_digest,
)
from app_generator.validation.section91_mechanics_models_accessibility_science_proof import (
    _ACTIVITY,_SURFACE,_KINDS,
    independently_prove_mechanics_accessibility,
)

_CONFIG={
    index:{
        "count":100+index,
        "frontier":
            f"BOSLA_ACADEMIC_MECHANICS_MODELS_ACCESSIBILITY_STEP{index}_FRONTIER_V1.json",
        "receipt":
            f"BOSLA_ACADEMIC_MECHANICS_MODELS_ACCESSIBILITY_STEP{index}_A{100+index}_V1.json",
        "key":f"mechanicsModelsAccessibilityStep{index}ReceiptSha256",
        "previousKey":(
            _FEEDBACK_CONFIG[3]["key"] if index==0 else
            "mechanicsModelsAccessibilityStep0ReceiptSha256"),
    } for index in range(2)
}
_FRONTIER0=_CONFIG[0]["frontier"]
_FRONTIER1=_CONFIG[1]["frontier"]


def _prior(*,private:Path,head:str,index:int)->dict:
    previous=verify_feedback3(private=private) if index==0 else _verify(
        private=private,index=0)
    validate_independent_stage(
        result=previous,head=head,expected_count=_CONFIG[index]["count"]-1)
    if not SHA.fullmatch(str(previous.get(_CONFIG[index]["previousKey"]))):
        raise ValueError("BSA409_SIGNED_99_OR_100_PREDECESSOR_REQUIRED")
    return previous


def _source(*,private:Path,ready:dict,historical:bool)->tuple:
    folder,v36,part,feedback,audit=_feedback_source(
        private=private,ready=ready,historical=historical)
    _,_,_,pdf,candidate=_bound_inputs(
        private,ready,allow_historical=historical)
    accessible=independently_prove_mechanics_accessibility(
        source_pdf=pdf,candidate_path=candidate)
    if (accessible.get("status")!=
            "BSA409_TWO_ORIGINAL_SERWAY_ACCESSIBILITY_PROOFS_NOT_ADMITTED"
            or accessible.get("taskCount")!=2
            or accessible.get("academicAcceptanceAdvanced") is not False
            or accessible.get("newAcademicAdmissions")!=0
            or accessible.get("newProviderCalls")!=0
            or accessible.get("publicationAuthorized") is not False
            or accessible.get("sourceSha256")!=_SOURCE_SHA
            or accessible.get("candidateSha256")!=_CANDIDATE_SHA
            or accessible.get("blockedUnrelatedPrerequisite",{}).get(
                "academicAcceptanceAuthorized") is not False
            or audit.get("status")!=_REGISTRY_STATUS
            or audit.get("sourceBoundRegistryAudit",{}).get("signedV36Sha256")
               !=v36["integritySha256"]):
        raise ValueError("BSA409_EXACT_ORIGINAL_SERWAY_ACCESSIBILITY_SOURCE_INVALID")
    rows=part.get("activity",{}).get("evidenceRows")
    if not isinstance(rows,list):
        raise ValueError("BSA409_ORIGINAL_V36_ACCESSIBILITY_ROWS_MISSING")
    for i,task in enumerate(accessible["tasks"]):
        matching=[row for row in rows if row.get("taskId")==task["taskId"]]
        expected=(
            "EXACT_TRILINGUAL_SURFACE_BOUND_NOT_TRANSLATION_EQUIVALENCE"
            if i==0 else
            "SOURCE_DERIVED_FORMAL_ANSWER_MODEL_NOT_FULL_CLAUSE_TRUTH")
        if (len(matching)!=1
                or matching[0].get("kind")!=_KINDS[i]
                or matching[0].get("evidenceClass")!=expected
                or matching[0].get("surfaceSha256")!=task["surfaceSha256"]
                or matching[0].get("status")!=
                    "BOUNDED_SUPPORT_ONLY_REVIEW_REQUIRED"
                or task["surfacePath"]!=_SURFACE
                or task["activityId"]!=_ACTIVITY
                or task["kind"]!=_KINDS[i]
                or task["academicTaskAccepted"] is not False
                or task["publicationAuthorized"] is not False
                or not SHA.fullmatch(task["taskId"])):
            raise ValueError("BSA409_ORIGINAL_SIGNED_V36_ACCESSIBILITY_ROW_MISMATCH")
    return folder,v36,part,accessible,feedback,audit


def _body(*,index:int,ready:dict,previous:dict,source:tuple)->dict:
    cfg=_CONFIG[index]
    _,v36,part,proof,feedback,audit=source
    prior=previous["acceptedAcademicTaskIds"]
    task=proof["tasks"][index]
    if (len(prior)!=cfg["count"]-1 or len(set(prior))!=len(prior)
            or prior[89:92]!=proof["priorTargetTaskIds"]
            or prior[92:95]!=proof["priorItemTaskIds"]
            or prior[95:99]!=[r["taskId"] for r in feedback["tasks"]]
            or prior[99:99+index]!=[r["taskId"] for r in proof["tasks"][:index]]
            or task["taskId"] in prior
            or task.get("surfacePath")!=_SURFACE
            or task.get("kind")!=_KINDS[index]
            or task.get("activityId")!=_ACTIVITY
            or task.get("academicTaskAccepted") is not False
            or task.get("publicationAuthorized") is not False):
        raise ValueError("BSA409_ORIGINAL_SIGNED_99_TO_101_CHAIN_INCONSISTENT")
    return {
        **ready,
        "status":f"BSA409_ORIGINAL_SERWAY_ACCESSIBILITY_STEP{index}_ADMITTED",
        "sourceSha256":_SOURCE_SHA,
        "candidateSha256":_CANDIDATE_SHA,
        "signedV36Sha256":v36["integritySha256"],
        "eighteenthSourcePartitionSha256":part["integritySha256"],
        "sourceRegistryAuditSha256":audit["integritySha256"],
        "priorAcademicTaskIds":prior,
        "priorSignedReceiptSha256":previous[cfg["previousKey"]],
        "newOriginalAccessibilityProof":json.loads(
            json.dumps(task,ensure_ascii=False)),
        "bothAccessibilityScienceProofsSha256":_digest(proof["tasks"]),
        "independentOriginalPhysicsSha256":_digest(proof["independentPhysics"]),
        "quarantinedUnrelatedPrerequisite":json.loads(json.dumps(
            proof["blockedUnrelatedPrerequisite"])),
        "newIndependentlyAdmittedAcademicTasks":1,
        "totalAcademicTaskAcceptances":cfg["count"],
        "fullAcademicTasksStillOpen":TOTAL-cfg["count"],
        "completeAcademicProofGatesStillOpen":90,
        "fullAcademicActivityPASS":0,
        "newProviderCalls":0,
        "publicationAuthorized":False,
    }


def _frontier_body(index:int,ready:dict,receipt:dict)->dict:
    count=_CONFIG[index]["count"]
    return {
        **ready,
        "status":f"BSA409_ORIGINAL_ACCESSIBILITY_STEP{index}_ACCEPTED",
        "sourceSha256":_SOURCE_SHA,
        "candidateSha256":_CANDIDATE_SHA,
        "newSourceReceiptSha256":receipt["integritySha256"],
        "newAcceptedTaskId":receipt["newOriginalAccessibilityProof"]["taskId"],
        "cumulativeAcademicTasksAccepted":count,
        "fullAcademicTasksStillOpen":TOTAL-count,
        "completeAcademicProofGatesStillOpen":90,
        "fullAcademicActivityPASS":0,
        "publicationAuthorized":False,
    }


def _verify_receipt(*,index:int,private:Path,ready:dict,
                    historical:bool,previous:dict)->tuple:
    source=_source(private=private,ready=ready,historical=historical)
    receipt=_signed(source[0],_CONFIG[index]["receipt"],ready)
    expected=_body(index=index,ready=ready,previous=previous,source=source)
    if (receipt.get("integritySha256")!=_hash(expected)
            or receipt.get("newOriginalAccessibilityProof")!=
               expected["newOriginalAccessibilityProof"]):
        raise ValueError("BSA409_TAMPERED_ORIGINAL_ACCESSIBILITY_SIGNED_RECEIPT")
    return receipt,source


def _admit(*,private:Path,index:int)->dict:
    cfg=_CONFIG[index]
    frontier=private/"long-horizon-development"/cfg["frontier"]
    if frontier.is_symlink() or frontier.parent.is_symlink():
        raise ValueError("BSA409_UNSAFE_PRIVATE_HMAC_FRONTIER")
    if frontier.exists():
        return _verify(private=private,index=index)
    checkpoint=read_long_horizon_development(private)
    ready={k:checkpoint[k] for k in ("gitHead","proposalSha256")}
    previous=_prior(private=private,head=ready["gitHead"],index=index)
    source=_source(private=private,ready=ready,historical=False)
    registry=verify_registry_audit(private=private)
    if (registry.get("gitHead")!=ready["gitHead"]
            or registry.get("signedV36Sha256")!=source[1]["integritySha256"]
            or registry.get("registryReceiptSha256")!=source[5]["integritySha256"]
            or checkpoint.get("signedV36ReceiptSha256")!=source[1]["integritySha256"]
            or registry.get("independentlyAcceptedAcademicTasks")!=2):
        raise ValueError("BSA409_CURRENT_HEAD_SIGNED_SERWAY_V36_REGISTRY_INVALID")
    receipt=_v6_checkpoint(
        source[0]/cfg["receipt"],
        _body(index=index,ready=ready,previous=previous,source=source))
    reopened,_=_verify_receipt(
        index=index,private=private,ready=ready,
        historical=False,previous=previous)
    if receipt!=reopened:
        raise ValueError("BSA409_NEW_RECEIPT_READBACK_FAILED")
    _v6_checkpoint(frontier,_frontier_body(index,ready,receipt))
    return _verify(private=private,index=index)


def _verify(*,private:Path,index:int)->dict:
    cfg=_CONFIG[index]
    frontier=_read_signed(
        private/"long-horizon-development"/cfg["frontier"])
    checkpoint=read_long_horizon_development(private)
    origin={k:frontier.get(k) for k in ("gitHead","proposalSha256")}
    now={k:checkpoint[k] for k in ("gitHead","proposalSha256")}
    if (frontier.get("status")!=
            f"BSA409_ORIGINAL_ACCESSIBILITY_STEP{index}_ACCEPTED"
            or not _SHA40.fullmatch(str(origin["gitHead"]))
            or not SHA.fullmatch(str(origin["proposalSha256"]))
            or checkpoint.get("sourceSha256")!=_SOURCE_SHA
            or checkpoint.get("candidateSha256")!=_CANDIDATE_SHA):
        raise ValueError("BSA409_SIGNED_ACCESSIBILITY_FRONTIER_INVALID")
    previous=_prior(private=private,head=now["gitHead"],index=index)
    receipt,old=_verify_receipt(
        index=index,private=private,ready=origin,
        historical=origin!=now,previous=previous)
    v36_sha=receipt["signedV36Sha256"]
    if origin!=now:
        current=_source(private=private,ready=now,historical=False)
        if (current[3]["tasks"]!=old[3]["tasks"]
                or current[3]["independentPhysics"]!=old[3]["independentPhysics"]
                or current[3]["blockedUnrelatedPrerequisite"]!=
                   old[3]["blockedUnrelatedPrerequisite"]):
            raise ValueError("BSA409_CROSS_HEAD_SOURCE_MEANING_CHANGED")
        v36_sha=current[1]["integritySha256"]
    if (v36_sha!=checkpoint.get("signedV36ReceiptSha256")
            or frontier.get("integritySha256")!=
               _digest(_frontier_body(index,origin,receipt))):
        raise ValueError("BSA409_CHANGED_SIGNED_ACCESSIBILITY_FRONTIER")
    return {
        "status":f"BSA409_ORIGINAL_ACCESSIBILITY_STEP{index}_REVERIFIED",
        "currentGitHead":now["gitHead"],
        "batchProofOriginGitHead":origin["gitHead"],
        "carriedAcrossGitHead":origin!=now,
        "acceptedAcademicTaskIds":[
            *previous["acceptedAcademicTaskIds"],
            old[3]["tasks"][index]["taskId"]],
        cfg["key"]:receipt["integritySha256"],
        "independentlyAcceptedAcademicTasks":cfg["count"],
        "fullAcademicTasksStillOpen":TOTAL-cfg["count"],
        "completeAcademicProofGatesStillOpen":90,
        "fullAcademicActivityPASS":0,
        "newProviderCalls":0,
        "publicationAuthorized":False,
    }


def admit_step(*,private:Path,index:int)->dict:
    if index not in _CONFIG:
        raise ValueError("BSA409_UNREVIEWED_OR_QUARANTINED_TASK")
    return _admit(private=private,index=index)


def verify_step(*,private:Path,index:int)->dict:
    if index not in _CONFIG:
        raise ValueError("BSA409_UNREVIEWED_OR_QUARANTINED_TASK")
    return _verify(private=private,index=index)


def verify_accessibility0(*,private:Path)->dict:
    return _verify(private=private,index=0)


def verify_accessibility1(*,private:Path)->dict:
    return _verify(private=private,index=1)
