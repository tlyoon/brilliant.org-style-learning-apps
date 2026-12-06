"""BSA421: independent original Serway A106 answerLogic academic admission.

This code is deliberately NOT an LLM answer signer. It reopens the trusted
original instructor PDF and frozen V20 candidate, verifies the real HMAC-
signed A105 predecessor, signed source V36 tenth-partition task row and
independent original source physics+EN/MS/ZH meaning proof (BSA420). A
separate reviewed GitHub CI-gated code head is required to admit A106.
"""
from __future__ import annotations
import json
from pathlib import Path
import re

from app_generator.runtime.v3_long_horizon_development import (
    _read_signed,read_long_horizon_development,
)
from app_generator.runtime.v3_five_stage_completion import _hash
from app_generator.runtime.v3_incremental_signed_science_progress import (
    TOTAL,validate_independent_stage,
)
from app_generator.runtime.v3_native_release_adapter import _v6_checkpoint
from app_generator.runtime.v3_first_academic_proof_admission import _bound_inputs
from app_generator.runtime.v3_revised_source_proof_rebinding import _signed
from app_generator.runtime.v3_classification_accessibility_full_science_academic_admission import (
    verify_classification_accessibility,
    _source as _previous_source,
    _KEY as _PREV_KEY,
)
from app_generator.validation.section91_classification_answer_logic_full_science_proof import (
    independently_prove_answer_logic_full_science,
    TASK_ID,ACTIVITY,KIND,SURFACE,SURFACE_SHA,PLACEMENTS,
)
from app_generator.validation.section91_formal_physics import (
    _SOURCE_SHA,_CANDIDATE_SHA,_digest,
)

COUNT=106
RECEIPT="BOSLA_ACADEMIC_CLASSIFICATION_ANSWER_LOGIC_A106_V1.json"
FRONTIER="BOSLA_ACADEMIC_CLASSIFICATION_ANSWER_LOGIC_A106_FRONTIER_V1.json"
KEY="classificationAnswerLogicFullScienceA106ReceiptSha256"
STATUS="BSA421_ORIGINAL_CLASSIFICATION_ANSWER_LOGIC_A106_FULL_SCIENCE_ADMITTED"
FRONTIER_STATUS="BSA421_ORIGINAL_CLASSIFICATION_ANSWER_LOGIC_A106_SIGNED_FRONTIER"


def _predecessor(*,private:Path,head:str)->dict:
    prev=verify_classification_accessibility(private=private)
    validate_independent_stage(result=prev,head=head,expected_count=105)
    ids=prev.get("acceptedAcademicTaskIds")
    if (not isinstance(ids,list) or len(ids)!=105 or len(set(ids))!=105
            or TASK_ID in ids
            or not re.fullmatch(r"[0-9a-f]{64}",str(prev.get(_PREV_KEY)))):
        raise ValueError("BSA421_GENUINE_SIGNED_105_PREDECESSOR_REQUIRED")
    return prev


def _source(*,private:Path,ready:dict,historical:bool)->tuple:
    folder,v36,part,_science_a105,audit=_previous_source(
        private=private,ready=ready,historical=historical)
    rows=part.get("activity",{}).get("evidenceRows")
    hits=[x for x in rows if isinstance(x,dict)
          and x.get("taskId")==TASK_ID] if isinstance(rows,list) else []
    other_folder,other_v36,_,pdf,candidate=_bound_inputs(
        private,ready,allow_historical=historical)
    if (other_folder!=folder
            or other_v36.get("integritySha256")!=v36.get("integritySha256")):
        raise ValueError("BSA421_PRIVATE_ORIGINAL_SOURCE_BINDING_CHANGED")
    science=independently_prove_answer_logic_full_science(
        source_pdf=pdf,candidate_path=candidate)
    if (len(hits)!=1 or
            hits[0].get("kind")!=KIND or
            hits[0].get("surfaceSha256")!=SURFACE_SHA or
            hits[0].get("evidenceClass")!=
               "SOURCE_DERIVED_FORMAL_ANSWER_MODEL_NOT_FULL_CLAUSE_TRUTH" or
            hits[0].get("status")!="BOUNDED_SUPPORT_ONLY_REVIEW_REQUIRED" or
            part.get("activity",{}).get("activityId")!=ACTIVITY or
            science.get("taskId")!=TASK_ID or
            science.get("surfacePath")!=SURFACE or
            science.get("surfaceSha256")!=SURFACE_SHA or
            science.get("sourceSha256")!=_SOURCE_SHA or
            science.get("candidateSha256")!=_CANDIDATE_SHA or
            science.get("academicTaskAccepted") is not False or
            science.get("newAcademicAdmissions")!=0 or
            science.get("derivedPlacements")!=PLACEMENTS or
            science.get("independentScienceReviewStillRequired") is not True):
        raise ValueError("BSA421_EXACT_ORIGINAL_A106_SOURCE_PROOF_REQUIRED")
    return folder,v36,part,science,audit


def _body(*,ready:dict,previous:dict,source:tuple,
          reviewed_head:str)->dict:
    _,v36,part,science,audit=source
    ids=previous["acceptedAcademicTaskIds"]
    if (not re.fullmatch(r"[0-9a-f]{40}",reviewed_head) or
            len(ids)!=105 or TASK_ID in ids or
            not re.fullmatch(r"[0-9a-f]{64}",previous.get(_PREV_KEY,""))):
        raise ValueError("BSA421_UNVERIFIED_REVIEW_OR_105_PREDECESSOR")
    return {
        **ready,
        "status":STATUS,
        "reviewedScienceCodeHead":reviewed_head,
        "sourceSha256":_SOURCE_SHA,
        "candidateSha256":_CANDIDATE_SHA,
        "signedV36Sha256":v36["integritySha256"],
        "signedTenthSourcePartitionSha256":part["integritySha256"],
        "sourceRegistryAuditSha256":audit["registryReceiptSha256"],
        "priorAcceptedAcademicTaskIds":ids,
        "priorA105SignedReceiptSha256":previous[_PREV_KEY],
        "originalSerwayA106AnswerLogicFullScience":
             json.loads(json.dumps(science,ensure_ascii=False)),
        "independentlyDerivedPhysicsSha256":_digest(science["independentPhysics"]),
        "independentlyDerivedLocaleMeaningSha256":_digest(science["localeMeaningProofs"]),
        "newIndependentlyAdmittedAcademicTasks":1,
        "totalAcademicTaskAcceptances":COUNT,
        "fullAcademicTasksStillOpen":TOTAL-COUNT,
        "completeAcademicProofGatesStillOpen":90,
        "fullAcademicActivityPASS":0,
        "newProviderCalls":0,
        "publicationAuthorized":False,
    }


def _frontier_body(ready:dict,receipt:dict,reviewed_head:str)->dict:
    return {
        **ready,"status":FRONTIER_STATUS,
        "reviewedScienceCodeHead":reviewed_head,
        "sourceSha256":_SOURCE_SHA,
        "candidateSha256":_CANDIDATE_SHA,
        "newSourceReceiptSha256":receipt["integritySha256"],
        "newAcceptedTaskId":TASK_ID,
        "cumulativeAcademicTasksAccepted":COUNT,
        "fullAcademicTasksStillOpen":TOTAL-COUNT,
        "completeAcademicProofGatesStillOpen":90,
        "fullAcademicActivityPASS":0,
        "publicationAuthorized":False,
    }


def verify_answer_logic_academic_admission(*,private:Path)->dict:
    frontier=_read_signed(private/"long-horizon-development"/FRONTIER)
    checkpoint=read_long_horizon_development(private)
    ready={key:checkpoint[key] for key in ("gitHead","proposalSha256")}
    reviewed_head=frontier.get("reviewedScienceCodeHead")
    if (frontier.get("status")!=FRONTIER_STATUS or
        not re.fullmatch(r"[0-9a-f]{40}",str(reviewed_head)) or
        frontier.get("sourceSha256")!=_SOURCE_SHA or
        frontier.get("candidateSha256")!=_CANDIDATE_SHA or
        {key:frontier.get(key) for key in ready}!=ready):
        raise ValueError("BSA421_SIGNED_A106_FRONTIER_OR_SOURCE_CHANGED")
    previous=_predecessor(private=private,head=ready["gitHead"])
    source=_source(private=private,ready=ready,historical=False)
    receipt=_signed(source[0],RECEIPT,ready)
    expected=_body(ready=ready,previous=previous,source=source,
                   reviewed_head=reviewed_head)
    if (receipt.get("integritySha256")!=_hash(expected) or
        receipt.get("originalSerwayA106AnswerLogicFullScience")!=
          expected["originalSerwayA106AnswerLogicFullScience"] or
        frontier.get("integritySha256")!=
          _digest(_frontier_body(ready,receipt,reviewed_head))):
        raise ValueError("BSA421_A106_INDEPENDENT_HMAC_PROOF_NOT_VERIFIED")
    return {
        "status":"BSA421_ORIGINAL_SERWAY_A106_SIGNED_AND_REVERIFIED",
        "currentGitHead":ready["gitHead"],
        "currentSignedSourceHead":ready["gitHead"],
        "reviewedScienceCodeHead":reviewed_head,
        "acceptedAcademicTaskIds":[
            *previous["acceptedAcademicTaskIds"],TASK_ID],
        KEY:receipt["integritySha256"],
        "independentlyAcceptedAcademicTasks":COUNT,
        "fullAcademicTasksStillOpen":TOTAL-COUNT,
        "completeAcademicProofGatesStillOpen":90,
        "fullAcademicActivityPASS":0,
        "newProviderCalls":0,
        "publicationAuthorized":False,
    }


def admit_answer_logic_academic_science(*,private:Path,
                                        reviewed_head:str)->dict:
    frontier=private/"long-horizon-development"/FRONTIER
    if frontier.is_symlink() or frontier.parent.is_symlink():
        raise ValueError("BSA421_UNSAFE_FRONTIER_FILE")
    if frontier.exists():
        result=verify_answer_logic_academic_admission(private=private)
        if result.get("reviewedScienceCodeHead")!=reviewed_head:
            raise ValueError("BSA421_EXISTING_SIGNED_REVIEW_HEAD_DIFFERS")
        return result
    checkpoint=read_long_horizon_development(private)
    ready={key:checkpoint[key] for key in ("gitHead","proposalSha256")}
    previous=_predecessor(private=private,head=ready["gitHead"])
    source=_source(private=private,ready=ready,historical=False)
    receipt=_v6_checkpoint(source[0]/RECEIPT,
        _body(ready=ready,previous=previous,source=source,
              reviewed_head=reviewed_head))
    reopened=_signed(source[0],RECEIPT,ready)
    if reopened!=receipt:
        raise ValueError("BSA421_A106_IMMEDIATE_SIGNED_RECEIPT_READBACK_CHANGED")
    _v6_checkpoint(frontier,_frontier_body(ready,receipt,reviewed_head))
    result=verify_answer_logic_academic_admission(private=private)
    if (result.get("reviewedScienceCodeHead")!=reviewed_head or
        result.get("independentlyAcceptedAcademicTasks")!=106 or
        result.get("acceptedAcademicTaskIds",[])[-1]!=TASK_ID):
        raise ValueError("BSA421_GENUINE_NEW_A106_RECEIPT_VERIFICATION_FAILED")
    return result
