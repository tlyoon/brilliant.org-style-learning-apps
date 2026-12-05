"""BSA406: independent 93-95 source-bound trilingual matching ITEM admissions.

New signed source evidence is permitted ONLY on a fully CI-green feature HEAD
with genuine owner V36 and original Serway source, followed by independent
ordered 92->93->94->95 academic predecessors. This is a finite semantic
producer, NOT a general AI author or public publication authority.
"""
from __future__ import annotations

import json
from pathlib import Path

from app_generator.runtime.v3_academic_proof_registry_receipt import (
    _RECEIPT as _REGISTRY_RECEIPT,_STATUS as _REGISTRY_STATUS,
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
from app_generator.runtime.v3_mechanics_models_remaining_targets_admission import (
    _canonical_source as _previous_source,
    verify_target2,_READBACK_RECEIPT_KEY2,
)
from app_generator.runtime.v3_native_release_adapter import _v6_checkpoint
from app_generator.runtime.v3_revised_source_proof_rebinding import _signed
from app_generator.validation.full_semantic_proof_queue import SHA
from app_generator.validation.section91_formal_physics import (
    _SOURCE_SHA,_CANDIDATE_SHA,_digest,
)
from app_generator.validation.section91_mechanics_models_items_meaning_proof import (
    _ACTIVITY,_KIND,_PATHS,
    independently_prove_mechanics_models_items_meaning,
)

_CONFIG={
 i:{
   "count":93+i,
   "frontier":f"BOSLA_ACADEMIC_MECHANICS_MODELS_ITEM{i}_MEANING_FRONTIER_V1.json",
   "receipt":f"BOSLA_ACADEMIC_MECHANICS_MODELS_ITEM{i}_MEANING_A{94+i}_V1.json",
   "key":f"mechanicsModelsItem{i}MeaningReceiptSha256",
   "previousKey":(_READBACK_RECEIPT_KEY2 if i==0 else
                   f"mechanicsModelsItem{i-1}MeaningReceiptSha256"),
 } for i in range(3)
}
_FRONTIER0=_CONFIG[0]["frontier"]
_FRONTIER1=_CONFIG[1]["frontier"]
_FRONTIER2=_CONFIG[2]["frontier"]


def _prior(*,private:Path,head:str,index:int)->dict:
    earlier=verify_target2(private=private) if index==0 else _verify(
        private=private,index=index-1)
    validate_independent_stage(
        result=earlier,head=head,expected_count=_CONFIG[index]["count"]-1)
    if not SHA.fullmatch(str(earlier.get(_CONFIG[index]["previousKey"]))):
        raise ValueError("BSA406_REQUIRED_AUTHENTIC_PREVIOUS_92_TO_94_SIGNATURE")
    return earlier


def _source(*,private:Path,ready:dict,historical:bool)->tuple:
    folder,v36,part,targets,audit=_previous_source(
        private=private,ready=ready,historical=historical)
    _,_,_,source,candidate=_bound_inputs(
        private,ready,allow_historical=historical)
    new=independently_prove_mechanics_models_items_meaning(
        source_pdf=source,candidate_path=candidate)
    rows=part.get("activity",{}).get("evidenceRows")
    if (new.get("status")!=
           "BSA406_ORIGINAL_SERWAY_THREE_TRILINGUAL_ITEM_MEANINGS_PROVED_NOT_ADMITTED"
            or new.get("taskCount")!=3
            or new.get("newAcademicAdmissions")!=0
            or new.get("academicAcceptanceAdvanced") is not False
            or new.get("newProviderCalls")!=0
            or new.get("publicationAuthorized") is not False
            or new.get("sourceSha256")!=_SOURCE_SHA
            or new.get("candidateSha256")!=_CANDIDATE_SHA
            or not isinstance(rows,list)
            or audit.get("status")!=_REGISTRY_STATUS
            or audit.get("sourceBoundRegistryAudit",{}).get("signedV36Sha256")
               !=v36["integritySha256"]):
        raise ValueError("BSA406_AUTHENTIC_SERWAY_ITEM_SOURCE_CHAIN_REQUIRED")
    for i,task in enumerate(new["tasks"]):
        matches=[row for row in rows if row.get("taskId")==task["taskId"]]
        if (len(matches)!=1
                or matches[0].get("kind")!=_KIND
                or matches[0].get("surfaceSha256")!=task["surfaceSha256"]
                or matches[0].get("evidenceClass")!=
                   "EXACT_TRILINGUAL_SURFACE_BOUND_NOT_TRANSLATION_EQUIVALENCE"
                or matches[0].get("status")!=
                   "BOUNDED_SUPPORT_ONLY_REVIEW_REQUIRED"
                or task.get("reusedSourceTargetProofId")!=
                   targets["tasks"][i]["taskId"]
                or task.get("surfacePath")!=_PATHS[i]):
            raise ValueError("BSA406_ORIGINAL_CANONICAL_SIGNED_ITEM_ROW_MISMATCH")
    return folder,v36,part,new,audit


def _body(*,index:int,ready:dict,previous:dict,source:tuple)->dict:
    cfg=_CONFIG[index]
    _,v36,part,full,audit=source
    old=previous["acceptedAcademicTaskIds"]
    new=full["tasks"][index]
    prior_items=[r["taskId"] for r in full["tasks"][:index]]
    if (len(old)!=cfg["count"]-1 or len(set(old))!=len(old)
            or old[92:92+index]!=prior_items
            or new["taskId"] in old
            or new.get("reusedSourceTargetProofId")!=old[89+index]
            or new.get("activityId")!=_ACTIVITY
            or new.get("kind")!=_KIND
            or new.get("surfacePath")!=_PATHS[index]
            or new.get("academicTaskAccepted") is not False
            or new.get("publicationAuthorized") is not False
            or not SHA.fullmatch(new["taskId"])):
        raise ValueError("BSA406_WRONG_SOURCE_ITEM_OR_UNIQUE_PREDECESSOR")
    return {
       **ready,
       "status":f"BSA406_ORIGINAL_SERWAY_ITEM{index}_MEANING_ADMITTED",
       "sourceSha256":_SOURCE_SHA,
       "candidateSha256":_CANDIDATE_SHA,
       "signedV36Sha256":v36["integritySha256"],
       "eighteenthSignedV36PartitionSha256":part["integritySha256"],
       "sourceRegistryAuditSha256":audit["integritySha256"],
       "priorAcademicTaskIds":old,
       "priorReceiptSha256":previous[cfg["previousKey"]],
       "newOriginalItemMeaningProof":json.loads(
           json.dumps(new,ensure_ascii=False)),
       "originalThreeItemMeaningsSha256":_digest(full["tasks"]),
       "separateExactSIControlSha256":_digest(full["physicsControl"]),
       "newIndependentlyAdmittedAcademicTasks":1,
       "totalAcademicTaskAcceptances":cfg["count"],
       "fullAcademicTasksStillOpen":TOTAL-cfg["count"],
       "completeAcademicProofGatesStillOpen":90,
       "fullAcademicActivityPASS":0,
       "newProviderCalls":0,
       "publicationAuthorized":False,
    }


def _frontier_body(*,index:int,ready:dict,receipt:dict)->dict:
    count=_CONFIG[index]["count"]
    return {
        **ready,
        "status":f"BSA406_ORIGINAL_ITEM{index}_MEANING_ACCEPTED",
        "sourceSha256":_SOURCE_SHA,
        "candidateSha256":_CANDIDATE_SHA,
        "newMeaningReceiptSha256":receipt["integritySha256"],
        "newAcceptedTaskId":receipt["newOriginalItemMeaningProof"]["taskId"],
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
            or receipt.get("newOriginalItemMeaningProof")!=
               expected["newOriginalItemMeaningProof"]):
        raise ValueError("BSA406_CHANGED_OR_TAMPERED_SOURCE_RECEIPT")
    return receipt,src


def _admit(*,private:Path,index:int)->dict:
    """Owner-private signer: must only be called via exact-CI authenticated CLI."""
    cfg=_CONFIG[index]
    frontier=private/"long-horizon-development"/cfg["frontier"]
    if frontier.parent.is_symlink() or frontier.is_symlink():
        raise ValueError("BSA406_UNSAFE_PRIVATE_FRONTIER")
    if frontier.exists():
        return _verify(private=private,index=index)
    checkpoint=read_long_horizon_development(private)
    ready={k:checkpoint[k] for k in ("gitHead","proposalSha256")}
    previous=_prior(private=private,head=ready["gitHead"],index=index)
    src=_source(private=private,ready=ready,historical=False)
    registry=verify_registry_audit(private=private)
    if (registry.get("gitHead")!=ready["gitHead"]
            or registry.get("signedV36Sha256")!=src[1]["integritySha256"]
            or checkpoint.get("signedV36ReceiptSha256")!=src[1]["integritySha256"]
            or registry.get("registryReceiptSha256")!=src[4]["integritySha256"]
            or registry.get("independentlyAcceptedAcademicTasks")!=2):
        raise ValueError("BSA406_CURRENT_HEAD_V36_SOURCE_REGISTRY_NOT_VERIFIED")
    receipt=_v6_checkpoint(
        src[0]/cfg["receipt"],
        _body(index=index,ready=ready,previous=previous,source=src))
    reopened,_=_verify_receipt(index=index,private=private,ready=ready,
                               historical=False,previous=previous)
    if receipt!=reopened:
        raise ValueError("BSA406_NEW_RECEIPT_NOT_INDEPENDENTLY_REVERIFIED")
    _v6_checkpoint(frontier,_frontier_body(
        index=index,ready=ready,receipt=receipt))
    return _verify(private=private,index=index)


def _verify(*,private:Path,index:int)->dict:
    cfg=_CONFIG[index]
    frontier=_read_signed(private/"long-horizon-development"/cfg["frontier"])
    checkpoint=read_long_horizon_development(private)
    origin={k:frontier.get(k) for k in ("gitHead","proposalSha256")}
    now={k:checkpoint[k] for k in ("gitHead","proposalSha256")}
    if (frontier.get("status")!=
            f"BSA406_ORIGINAL_ITEM{index}_MEANING_ACCEPTED"
            or not _SHA40.fullmatch(str(origin["gitHead"]))
            or not SHA.fullmatch(str(origin["proposalSha256"]))
            or checkpoint.get("sourceSha256")!=_SOURCE_SHA
            or checkpoint.get("candidateSha256")!=_CANDIDATE_SHA):
        raise ValueError("BSA406_SOURCE_BOUND_ORIGINAL_FRONTIER_INVALID")
    previous=_prior(private=private,head=now["gitHead"],index=index)
    receipt,old=_verify_receipt(
        index=index,private=private,ready=origin,
        historical=origin!=now,previous=previous)
    signed_v36=receipt["signedV36Sha256"]
    if origin!=now:
        latest=_source(private=private,ready=now,historical=False)
        if (latest[3]["tasks"]!=old[3]["tasks"]
                or latest[3]["physicsControl"]!=old[3]["physicsControl"]):
            raise ValueError("BSA406_CROSS_HEAD_ORIGINAL_ITEM_MEANING_CHANGED")
        signed_v36=latest[1]["integritySha256"]
    if (signed_v36!=checkpoint.get("signedV36ReceiptSha256")
            or frontier.get("integritySha256")!=
               _digest(_frontier_body(index=index,ready=origin,receipt=receipt))):
        raise ValueError("BSA406_SIGNED_ITEM_FRONTIER_OR_V36_CHANGED")
    return {
        "status":f"BSA406_ORIGINAL_ITEM{index}_MEANING_REVERIFIED",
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


def admit_item(*,private:Path,index:int)->dict:
    if index not in _CONFIG:
        raise ValueError("BSA406_UNREVIEWED_ACADEMIC_ITEM")
    return _admit(private=private,index=index)


def verify_item(*,private:Path,index:int)->dict:
    if index not in _CONFIG:
        raise ValueError("BSA406_UNREVIEWED_ACADEMIC_ITEM")
    return _verify(private=private,index=index)


def admit_item0(*,private:Path)->dict:
    return _admit(private=private,index=0)


def admit_item1(*,private:Path)->dict:
    return _admit(private=private,index=1)


def admit_item2(*,private:Path)->dict:
    return _admit(private=private,index=2)


def verify_item0(*,private:Path)->dict:
    return _verify(private=private,index=0)


def verify_item1(*,private:Path)->dict:
    return _verify(private=private,index=1)


def verify_item2(*,private:Path)->dict:
    return _verify(private=private,index=2)
