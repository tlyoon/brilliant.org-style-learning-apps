"""BSA405: source-bound, signed 91st and 92nd trilingual matching target proofs.

The BSA402 producer already independently establishes all three original
Serway target meanings. THIS module only accepts target1 and target2 in
order, each with a fresh private receipt and independent source re-reading.
A completed CI review, current-head signed V36 and 90/91 predecessors are
mandatory. It cannot author arbitrary future scientific proof code.
"""
from __future__ import annotations

import json
from pathlib import Path

from app_generator.runtime.v3_academic_proof_registry_receipt import (
    _RECEIPT as _REGISTRY_RECEIPT, _STATUS as _REGISTRY_STATUS,
    verify_registry_audit,
)
from app_generator.runtime.v3_five_stage_completion import _hash
from app_generator.runtime.v3_incremental_signed_science_progress import (
    TOTAL, validate_independent_stage,
)
from app_generator.runtime.v3_long_horizon_development import (
    _SHA40,_read_signed,read_long_horizon_development,
)
from app_generator.runtime.v3_mechanics_models_targets_meaning_academic_admission import (
    _source_proofs, verify_target0, _READBACK_RECEIPT_KEY as _TARGET0_KEY,
)
from app_generator.runtime.v3_native_release_adapter import _v6_checkpoint
from app_generator.runtime.v3_revised_source_proof_rebinding import _signed
from app_generator.validation.full_semantic_proof_queue import SHA
from app_generator.validation.section91_formal_physics import (
    _SOURCE_SHA, _CANDIDATE_SHA, _digest,
)
from app_generator.validation.section91_mechanics_models_targets_meaning_proof import (
    _ACTIVITY, _KIND, _PATHS,
)

_FRONTIER1 = "BOSLA_ACADEMIC_MECHANICS_MODELS_TARGET1_MEANING_FRONTIER_V1.json"
_FRONTIER2 = "BOSLA_ACADEMIC_MECHANICS_MODELS_TARGET2_MEANING_FRONTIER_V1.json"
_RECEIPT1 = "BOSLA_ACADEMIC_MECHANICS_MODELS_TARGET1_MEANING_A92_V1.json"
_RECEIPT2 = "BOSLA_ACADEMIC_MECHANICS_MODELS_TARGET2_MEANING_A93_V1.json"
_READBACK_RECEIPT_KEY1 = "mechanicsModelsTarget1MeaningReceiptSha256"
_READBACK_RECEIPT_KEY2 = "mechanicsModelsTarget2MeaningReceiptSha256"

_CONFIG={
    1:{"count":91,"frontier":_FRONTIER1,"receipt":_RECEIPT1,
       "key":_READBACK_RECEIPT_KEY1,"prior":_TARGET0_KEY},
    2:{"count":92,"frontier":_FRONTIER2,"receipt":_RECEIPT2,
       "key":_READBACK_RECEIPT_KEY2,"prior":_READBACK_RECEIPT_KEY1},
}


def _previous(*,private:Path,head:str,index:int)->dict:
    prior=verify_target0(private=private) if index==1 else verify_target1(private=private)
    validate_independent_stage(
        result=prior,head=head,expected_count=_CONFIG[index]["count"]-1)
    if not SHA.fullmatch(str(prior.get(_CONFIG[index]["prior"]))):
        raise ValueError("BSA405_PREVIOUS_INDEPENDENT_SIGNED_TARGET_REQUIRED")
    return prior


def _canonical_source(*,private:Path,ready:dict,historical:bool)->tuple:
    folder,v36,part,full=_source_proofs(
        private=private,ready=ready,historical=historical)
    if (full.get("taskCount")!=3
            or full.get("academicAcceptanceAdvanced") is not False
            or full.get("newProviderCalls")!=0
            or full.get("publicationAuthorized") is not False
            or full.get("sourceSha256")!=_SOURCE_SHA
            or full.get("candidateSha256")!=_CANDIDATE_SHA):
        raise ValueError("BSA405_ORIGINAL_SOURCE_THREE_MEANINGS_NOT_VERIFIED")
    audit=_signed(folder,_REGISTRY_RECEIPT,ready)
    if (audit.get("status")!=_REGISTRY_STATUS
            or audit.get("independentlyPreviouslyAcceptedAcademicTasks")!=2
            or audit.get("sourceBoundRegistryAudit",{}).get("signedV36Sha256")
               !=v36["integritySha256"]):
        raise ValueError("BSA405_ORIGINAL_SIGNED_SOURCE_REGISTRY_INVALID")
    return folder,v36,part,full,audit


def _body(*,index:int,ready:dict,prior:dict,source:tuple)->dict:
    config=_CONFIG[index]
    _,v36,part,full,audit=source
    previous=prior["acceptedAcademicTaskIds"]
    new=full["tasks"][index]
    accepted_targets=[row["taskId"] for row in full["tasks"][:index]]
    if (len(previous)!=config["count"]-1
            or len(set(previous))!=len(previous)
            or previous[89:89+index]!=accepted_targets
            or new.get("sourceHintTaskIds")!=previous[87:89]
            or new["taskId"] in previous
            or new.get("surfacePath")!=_PATHS[index]
            or new.get("activityId")!=_ACTIVITY
            or new.get("kind")!=_KIND
            or not SHA.fullmatch(new["taskId"])
            or new.get("academicTaskAccepted") is not False
            or new.get("publicationAuthorized") is not False):
        raise ValueError("BSA405_ORIGINAL_90_91_CHAIN_OR_TARGET_MEANING_INVALID")
    return {
        **ready,
        "status":f"BSA405_SELECTED_SERWAY_TARGET{index}_MEANING_ADMITTED",
        "sourceSha256":_SOURCE_SHA,
        "candidateSha256":_CANDIDATE_SHA,
        "signedV36Sha256":v36["integritySha256"],
        "eighteenthSignedV36PartitionSha256":part["integritySha256"],
        "signedRegistryAuditSha256":audit["integritySha256"],
        "previousAcademicTaskIds":previous,
        "previousSignedReceiptSha256":prior[config["prior"]],
        "newTargetMeaningProof":json.loads(json.dumps(new,ensure_ascii=False)),
        "originalAllThreeTargetMeaningsSha256":_digest(full["tasks"]),
        "sourcePhysicsControlSha256":_digest(full["physicsControl"]),
        "newIndependentlyAdmittedAcademicTasks":1,
        "totalAcademicTaskAcceptances":config["count"],
        "fullAcademicTasksStillOpen":TOTAL-config["count"],
        "completeAcademicProofGatesStillOpen":90,
        "fullAcademicActivityPASS":0,
        "newProviderCalls":0,
        "publicationAuthorized":False,
    }


def _frontier_body(*,index:int,ready:dict,receipt:dict)->dict:
    count=_CONFIG[index]["count"]
    return {
        **ready,
        "status":f"BSA405_ORIGINAL_TARGET{index}_MEANING_ACCEPTED",
        "sourceSha256":_SOURCE_SHA,
        "candidateSha256":_CANDIDATE_SHA,
        "newMeaningReceiptSha256":receipt["integritySha256"],
        "newAcceptedTaskId":receipt["newTargetMeaningProof"]["taskId"],
        "cumulativeAcademicTasksAccepted":count,
        "fullAcademicTasksStillOpen":TOTAL-count,
        "completeAcademicProofGatesStillOpen":90,
        "fullAcademicActivityPASS":0,
        "publicationAuthorized":False,
    }


def _verify_receipt(*,index:int,private:Path,ready:dict,historical:bool,
                    previous:dict)->tuple:
    source=_canonical_source(private=private,ready=ready,historical=historical)
    folder=source[0]
    receipt=_signed(folder,_CONFIG[index]["receipt"],ready)
    expected=_body(index=index,ready=ready,prior=previous,source=source)
    if (receipt.get("integritySha256")!=_hash(expected)
            or receipt.get("newTargetMeaningProof")!=expected["newTargetMeaningProof"]):
        raise ValueError("BSA405_ORIGINAL_SIGNED_NEXT_TARGET_RECEIPT_CHANGED")
    return receipt,source


def _admit(*,private:Path,index:int)->dict:
    """Only execute after the guarded exact-head hosted CI CLI bootstrap."""
    cfg=_CONFIG[index]
    frontier=private/"long-horizon-development"/cfg["frontier"]
    if frontier.parent.is_symlink() or frontier.is_symlink():
        raise ValueError("BSA405_UNSAFE_PRIVATE_FRONTIER")
    if frontier.exists():
        return _verify(private=private,index=index)
    checkpoint=read_long_horizon_development(private)
    now={key:checkpoint[key] for key in ("gitHead","proposalSha256")}
    previous=_previous(private=private,head=now["gitHead"],index=index)
    folder,v36,part,full,audit=_canonical_source(
        private=private,ready=now,historical=False)
    registry=verify_registry_audit(private=private)
    if (registry.get("gitHead")!=now["gitHead"]
            or checkpoint.get("signedV36ReceiptSha256")!=v36["integritySha256"]
            or registry.get("signedV36Sha256")!=v36["integritySha256"]
            or registry.get("registryReceiptSha256")!=audit["integritySha256"]
            or registry.get("independentlyAcceptedAcademicTasks")!=2):
        raise ValueError("BSA405_CURRENT_HEAD_SOURCE_REGISTRY_NOT_VERIFIED")
    expected=_body(
        index=index,ready=now,prior=previous,
        source=(folder,v36,part,full,audit))
    receipt=_v6_checkpoint(folder/cfg["receipt"],expected)
    independently_reopened,_=_verify_receipt(
        index=index,private=private,ready=now,historical=False,
        previous=previous)
    if receipt!=independently_reopened:
        raise ValueError("BSA405_NEW_RECEIPT_INDEPENDENT_READBACK_CHANGED")
    _v6_checkpoint(frontier,_frontier_body(
        index=index,ready=now,receipt=receipt))
    return _verify(private=private,index=index)


def _verify(*,private:Path,index:int)->dict:
    cfg=_CONFIG[index]
    frontier=_read_signed(private/"long-horizon-development"/cfg["frontier"])
    checkpoint=read_long_horizon_development(private)
    origin={key:frontier.get(key) for key in ("gitHead","proposalSha256")}
    now={key:checkpoint[key] for key in ("gitHead","proposalSha256")}
    if (frontier.get("status")!=
            f"BSA405_ORIGINAL_TARGET{index}_MEANING_ACCEPTED"
            or checkpoint.get("sourceSha256")!=_SOURCE_SHA
            or checkpoint.get("candidateSha256")!=_CANDIDATE_SHA
            or not _SHA40.fullmatch(str(origin["gitHead"]))
            or not SHA.fullmatch(str(origin["proposalSha256"]))):
        raise ValueError("BSA405_ORIGINAL_SIGNED_FRONTIER_INVALID")
    previous=_previous(private=private,head=now["gitHead"],index=index)
    receipt,old=_verify_receipt(
        index=index,private=private,ready=origin,
        historical=origin!=now,previous=previous)
    v36_sha=receipt["signedV36Sha256"]
    if origin!=now:
        _,v36,_,current,registry=_canonical_source(
            private=private,ready=now,historical=False)
        if (current["tasks"]!=old[3]["tasks"]
                or current["physicsControl"]!=old[3]["physicsControl"]
                or registry.get("independentlyPreviouslyAcceptedAcademicTasks")!=2):
            raise ValueError("BSA405_CROSS_HEAD_ORIGINAL_SERWAY_SCIENCE_CHANGED")
        v36_sha=v36["integritySha256"]
    if (v36_sha!=checkpoint.get("signedV36ReceiptSha256")
            or frontier.get("integritySha256")!=
            _digest(_frontier_body(index=index,ready=origin,receipt=receipt))):
        raise ValueError("BSA405_ORIGINAL_SIGNED_FRONTIER_INVALIDATED")
    return {
        "status":f"BSA405_ORIGINAL_TARGET{index}_MEANING_REVERIFIED",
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


def admit_target1(*,private:Path)->dict:
    return _admit(private=private,index=1)


def verify_target1(*,private:Path)->dict:
    return _verify(private=private,index=1)


def admit_target2(*,private:Path)->dict:
    return _admit(private=private,index=2)


def verify_target2(*,private:Path)->dict:
    return _verify(private=private,index=2)
