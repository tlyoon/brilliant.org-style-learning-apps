"""BSA408: four signed original Serway feedback and answerLogic admissions.

Strict original source, signed V36/registry, prior signed 95-98 tasks,
unique canonical roster, independent HMAC frontier and cross-head readback.
Must be used only via an exact-CI, live-master authorized feature-head CLI.
No new model, Codex, scheduled tasks, paid provider or student publication.
"""
from __future__ import annotations
import json
from pathlib import Path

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
from app_generator.runtime.v3_mechanics_models_items_meaning_academic_admission import (
    verify_item2,_source as _items_source,_CONFIG as _ITEM_CONFIG,
)
from app_generator.runtime.v3_native_release_adapter import _v6_checkpoint
from app_generator.runtime.v3_revised_source_proof_rebinding import _signed
from app_generator.validation.full_semantic_proof_queue import SHA
from app_generator.validation.section91_formal_physics import (
    _SOURCE_SHA,_CANDIDATE_SHA,_digest,
)
from app_generator.validation.section91_mechanics_models_feedback_science_proof import (
    _ACTIVITY,_SURFACES,_TASK_KINDS,
    independently_prove_original_mechanics_feedback,
)

_COUNT_START=95
_CONFIG={
    i:{
        "count":96+i,
        "frontier":f"BOSLA_ACADEMIC_MECHANICS_MODELS_FEEDBACK_STEP{i}_FRONTIER_V1.json",
        "receipt":f"BOSLA_ACADEMIC_MECHANICS_MODELS_FEEDBACK_STEP{i}_SOURCE_A{97+i}_V1.json",
        "key":f"mechanicsModelsFeedbackStep{i}ReceiptSha256",
        "previousKey":(_ITEM_CONFIG[2]["key"] if i==0 else
                       f"mechanicsModelsFeedbackStep{i-1}ReceiptSha256"),
    } for i in range(4)
}
_FRONTIER0=_CONFIG[0]["frontier"]
_FRONTIER1=_CONFIG[1]["frontier"]
_FRONTIER2=_CONFIG[2]["frontier"]
_FRONTIER3=_CONFIG[3]["frontier"]


def _prior(private:Path,head:str,index:int)->dict:
    earlier=verify_item2(private=private) if index==0 else _verify(
        private=private,index=index-1)
    validate_independent_stage(
        result=earlier,head=head,expected_count=_CONFIG[index]["count"]-1)
    if not SHA.fullmatch(str(earlier.get(_CONFIG[index]["previousKey"]))):
        raise ValueError("BSA408_GENUINE_PREVIOUS_95_TO_98_SIGNED_TASK_REQUIRED")
    return earlier


def _source(*,private:Path,ready:dict,historical:bool)->tuple:
    folder,v36,part,items,audit=_items_source(
        private=private,ready=ready,historical=historical)
    _,_,_,pdf,candidate=_bound_inputs(private,ready,allow_historical=historical)
    source=independently_prove_original_mechanics_feedback(
        source_pdf=pdf,candidate_path=candidate)
    # Bind 96-99 to the exact three previously source-grounded item task IDs;
    # checking only the four NEW IDs could accept a forged 95th predecessor.
    source={**source,"sourceItemTaskIds":[
        item["taskId"] for item in items["tasks"]]}
    if (len(source["sourceItemTaskIds"])!=3
            or len(set(source["sourceItemTaskIds"]))!=3
            or source.get("status")!=
            "BSA408_FOUR_ORIGINAL_SERWAY_TRILINGUAL_SCIENCE_PROOFS_NOT_ADMITTED"
            or source.get("taskCount")!=4
            or source.get("academicAcceptanceAdvanced") is not False
            or source.get("newProviderCalls")!=0
            or source.get("publicationAuthorized") is not False
            or source.get("sourceSha256")!=_SOURCE_SHA
            or source.get("candidateSha256")!=_CANDIDATE_SHA
            or audit.get("status")!=_REGISTRY_STATUS
            or audit.get("sourceBoundRegistryAudit",{}).get("signedV36Sha256")
               !=v36["integritySha256"]):
        raise ValueError("BSA408_ORIGINAL_SCIENTIFIC_FEEDBACK_CHAIN_REQUIRED")
    rows=part.get("activity",{}).get("evidenceRows")
    if not isinstance(rows,list):
        raise ValueError("BSA408_SOURCE_PARTITION_ROWS_NOT_VERIFIED")
    for i,task in enumerate(source["tasks"]):
        matching=[row for row in rows if row.get("taskId")==task["taskId"]]
        expected_class=(
            "EXACT_TRILINGUAL_SURFACE_BOUND_NOT_TRANSLATION_EQUIVALENCE"
            if task["kind"]=="TRILINGUAL_MEANING_EQUIVALENCE"
            else "SOURCE_DERIVED_FORMAL_ANSWER_MODEL_NOT_FULL_CLAUSE_TRUTH")
        if (len(matching)!=1
                or matching[0].get("kind")!=task["kind"]
                or matching[0].get("evidenceClass")!=expected_class
                or matching[0].get("surfaceSha256")!=task["surfaceSha256"]
                or matching[0].get("status")!=
                   "BOUNDED_SUPPORT_ONLY_REVIEW_REQUIRED"
                or task.get("activityId")!=_ACTIVITY
                or task.get("surfacePath")!=_SURFACES[i//2]
                or task.get("kind")!=_TASK_KINDS[i%2]
                or task.get("academicTaskAccepted") is not False
                or task.get("publicationAuthorized") is not False
                or not SHA.fullmatch(task["taskId"])):
            raise ValueError("BSA408_CANONICAL_FEEDBACK_SCIENCE_V36_NOT_VERIFIED")
    return folder,v36,part,source,audit


def _body(*,index:int,ready:dict,previous:dict,source:tuple)->dict:
    cfg=_CONFIG[index]
    _,v36,part,full,audit=source
    prior=previous["acceptedAcademicTaskIds"]
    task=full["tasks"][index]
    if (len(prior)!=cfg["count"]-1 or len(set(prior))!=len(prior)
            or prior[92:95]!=full["sourceItemTaskIds"]
            or prior[95:95+index]!=[
                row["taskId"] for row in full["tasks"][:index]]
            or task["taskId"] in prior
            or task["activityId"]!=_ACTIVITY
            or task["surfacePath"]!=_SURFACES[index//2]
            or task["kind"]!=_TASK_KINDS[index%2]
            or task.get("academicTaskAccepted") is not False
            or task.get("publicationAuthorized") is not False):
        raise ValueError("BSA408_PREVIOUS_SIGNED_CHAIN_OR_DISTINCT_SCIENCE_CHANGED")
    return {
        **ready,
        "status":f"BSA408_ORIGINAL_SERWAY_FEEDBACK_STEP{index}_ADMITTED",
        "sourceSha256":_SOURCE_SHA,
        "candidateSha256":_CANDIDATE_SHA,
        "signedV36Sha256":v36["integritySha256"],
        "eighteenthSignedPartitionSha256":part["integritySha256"],
        "registryAuditSha256":audit["integritySha256"],
        "priorAcademicTaskIds":prior,
        "priorSignedReceiptSha256":previous[cfg["previousKey"]],
        "newOriginalFeedbackMeaning":json.loads(
            json.dumps(task,ensure_ascii=False)),
        "completeFourSourceMeaningsSha256":_digest(full["tasks"]),
        "independentPhysicsSha256":_digest(full["independentPhysics"]),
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
        "status":f"BSA408_ORIGINAL_FEEDBACK_STEP{index}_ACCEPTED",
        "sourceSha256":_SOURCE_SHA,
        "candidateSha256":_CANDIDATE_SHA,
        "newMeaningReceiptSha256":receipt["integritySha256"],
        "newAcceptedTaskId":receipt["newOriginalFeedbackMeaning"]["taskId"],
        "cumulativeAcademicTasksAccepted":count,
        "fullAcademicTasksStillOpen":TOTAL-count,
        "completeAcademicProofGatesStillOpen":90,
        "fullAcademicActivityPASS":0,
        "publicationAuthorized":False,
    }


def _verify_receipt(*,index:int,private:Path,ready:dict,
                    historical:bool,previous:dict)->tuple:
    src=_source(private=private,ready=ready,historical=historical)
    receipt=_signed(src[0],_CONFIG[index]["receipt"],ready)
    expected=_body(index=index,ready=ready,previous=previous,source=src)
    if (receipt.get("integritySha256")!=_hash(expected)
            or receipt.get("newOriginalFeedbackMeaning")!=
               expected["newOriginalFeedbackMeaning"]):
        raise ValueError("BSA408_TAMPERED_OR_CHANGED_ORIGINAL_FEEDBACK_RECEIPT")
    return receipt,src


def _admit(*,private:Path,index:int)->dict:
    cfg=_CONFIG[index]
    frontier=private/"long-horizon-development"/cfg["frontier"]
    if frontier.is_symlink() or frontier.parent.is_symlink():
        raise ValueError("BSA408_UNSAFE_PRIVATE_SIGNATURE_PATH")
    if frontier.exists():
        return _verify(private=private,index=index)
    cp=read_long_horizon_development(private)
    ready={k:cp[k] for k in ("gitHead","proposalSha256")}
    previous=_prior(private=private,head=ready["gitHead"],index=index)
    src=_source(private=private,ready=ready,historical=False)
    audit=verify_registry_audit(private=private)
    if (audit.get("gitHead")!=ready["gitHead"]
            or audit.get("signedV36Sha256")!=src[1]["integritySha256"]
            or audit.get("registryReceiptSha256")!=src[4]["integritySha256"]
            or cp.get("signedV36ReceiptSha256")!=src[1]["integritySha256"]
            or audit.get("independentlyAcceptedAcademicTasks")!=2):
        raise ValueError("BSA408_CURRENT_SOURCE_V36_AND_REGISTRY_INVALID")
    receipt=_v6_checkpoint(
        src[0]/cfg["receipt"],
        _body(index=index,ready=ready,previous=previous,source=src))
    verified,_=_verify_receipt(
        index=index,private=private,ready=ready,
        historical=False,previous=previous)
    if receipt!=verified:
        raise ValueError("BSA408_NEW_SOURCE_RECEIPT_CHANGED_BEFORE_FRONTIER")
    _v6_checkpoint(frontier,_frontier_body(index,ready,receipt))
    return _verify(private=private,index=index)


def _verify(*,private:Path,index:int)->dict:
    cfg=_CONFIG[index]
    frontier=_read_signed(private/"long-horizon-development"/cfg["frontier"])
    cp=read_long_horizon_development(private)
    origin={key:frontier.get(key) for key in ("gitHead","proposalSha256")}
    now={key:cp[key] for key in ("gitHead","proposalSha256")}
    if (frontier.get("status")!=
            f"BSA408_ORIGINAL_FEEDBACK_STEP{index}_ACCEPTED"
            or cp.get("sourceSha256")!=_SOURCE_SHA
            or cp.get("candidateSha256")!=_CANDIDATE_SHA
            or not _SHA40.fullmatch(str(origin["gitHead"]))
            or not SHA.fullmatch(str(origin["proposalSha256"]))):
        raise ValueError("BSA408_ORIGINAL_SOURCE_FRONTIER_INVALID")
    previous=_prior(private=private,head=now["gitHead"],index=index)
    receipt,old=_verify_receipt(
        index=index,private=private,ready=origin,
        historical=origin!=now,previous=previous)
    current_v36=receipt["signedV36Sha256"]
    if origin!=now:
        current=_source(private=private,ready=now,historical=False)
        if (current[3]["tasks"]!=old[3]["tasks"]
                or current[3]["independentPhysics"]!=old[3]["independentPhysics"]):
            raise ValueError("BSA408_FEEDBACK_SOURCE_MEANING_CHANGED_ACROSS_HEADS")
        current_v36=current[1]["integritySha256"]
    if (current_v36!=cp.get("signedV36ReceiptSha256")
            or frontier.get("integritySha256")!=
               _digest(_frontier_body(index,origin,receipt))):
        raise ValueError("BSA408_ORIGINAL_SIGNED_FEEDBACK_FRONTIER_CHANGED")
    return {
        "status":f"BSA408_ORIGINAL_FEEDBACK_STEP{index}_REVERIFIED",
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
        raise ValueError("BSA408_UNREVIEWED_SCIENCE_STEP")
    return _admit(private=private,index=index)


def verify_step(*,private:Path,index:int)->dict:
    if index not in _CONFIG:
        raise ValueError("BSA408_UNREVIEWED_SCIENCE_STEP")
    return _verify(private=private,index=index)


def verify_feedback0(*,private:Path)->dict:
    return _verify(private=private,index=0)


def verify_feedback1(*,private:Path)->dict:
    return _verify(private=private,index=1)


def verify_feedback2(*,private:Path)->dict:
    return _verify(private=private,index=2)


def verify_feedback3(*,private:Path)->dict:
    return _verify(private=private,index=3)
