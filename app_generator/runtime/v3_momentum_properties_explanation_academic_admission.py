"""Owner-only original Serway Interactive 03 properties explanation admission, A39.

An exact source, candidate, V36 partition and prior A1-A38 chain are
recomputed on admission and on historical/current-head readback.
"""
from __future__ import annotations

from pathlib import Path

from app_generator.runtime.v3_first_academic_proof_admission import _bound_inputs
from app_generator.runtime.v3_long_horizon_development import read_long_horizon_development, _write_latest, _read_signed
from app_generator.runtime.v3_native_release_adapter import _v6_checkpoint
from app_generator.runtime.v3_revised_source_proof_rebinding import _signed
from app_generator.runtime.v3_contrast_explanation_academic_admission import verify_contrast_explanation_across_git_heads
from app_generator.runtime.v3_academic_proof_registry_receipt import verify_registry_audit, _RECEIPT as _REGISTRY_RECEIPT
from app_generator.validation.section91_formal_physics import _SOURCE_SHA, _CANDIDATE_SHA
from app_generator.validation.section91_momentum_properties_explanation_proof import (
    independently_prove_momentum_properties_explanation,
    independently_check_momentum_properties_witness,
)

_RECEIPT = "BOSLA_ACADEMIC_MOMENTUM_PROPERTIES_EXPLANATION_A39_V1.json"
_FRONTIER = "BOSLA_ACADEMIC_MOMENTUM_PROPERTIES_EXPLANATION_FRONTIER_V1.json"
_STATUS = "BSA323_INDEPENDENT_INTERACTIVE_03_MOMENTUM_PROPERTIES_EXPLANATION_SCIENCE_TASK_ADMITTED"
_FRONTIER_STATUS = "BSA323_PRIVATE_MOMENTUM_PROPERTIES_EXPLANATION_SCIENCE_TASK_ACCEPTED"
_ISOLATION_REASON = "BSA324_INTERACTIVE_03_POTENTIAL_ENERGY_MISCLASSIFIED"
_ISOLATED_CANDIDATES = frozenset({"454715ec1a3e23ce19099d4f1ed56babb1de3c8561473b9072c6e01ffbae9c38"})


def _require_admissible_explanation() -> None:
    # The vector proof does not justify calling mechanical potential energy
    # non-mechanical. Keep historical files intact and require a new revision.
    if _CANDIDATE_SHA in _ISOLATED_CANDIDATES:
        raise ValueError(_ISOLATION_REASON)


def _folder(private: Path, ready: dict) -> Path:
    return private / "owner-five-stage-completion" / ready["gitHead"] / ready["proposalSha256"]


def _prior(private: Path) -> dict:
    old = verify_contrast_explanation_across_git_heads(private=private)
    if (old.get("independentlyAcceptedAcademicTasks") != 38 or
        old.get("fullAcademicTasksStillOpen") != 391 or
        len(set(old.get("acceptedAcademicTaskIds", []))) != 38 or
        old.get("completeAcademicProofGatesStillOpen") != 90 or
        old.get("fullAcademicActivityPASS") != 0 or
        old.get("publicationAuthorized") is not False):
        raise ValueError("BSA323_SIGNED_A1_A38_CHAIN_REQUIRED")
    return old


def _original_proof(*, private: Path, ready: dict, historical: bool) -> tuple[dict, dict, dict]:
    _, v36, _, source, candidate = _bound_inputs(private, ready, allow_historical=historical)
    signed = v36.get("signedPartitionHashes", [])
    if (len(signed) != 18 or v36.get("semanticTasksAutomaticallyDispatched") != 429 or
        v36.get("fullAcademicProofTasksAccepted") != 0 or
        v36.get("completeAcademicProofGatesStillOpen") != 90 or
        v36.get("sourceSha256") != _SOURCE_SHA or
        v36.get("publicationAuthorized") is not False):
        raise ValueError("BSA323_EXACT_ORIGINAL_SOURCE_V36_REQUIRED")
    part = _signed(_folder(private, ready), "V36_PARTITION_12.json", ready)
    if (signed[11].get("activityId") != "act-int-03-linear-momentum-properties-select" or
        signed[11].get("signedEvidenceSha256") != part.get("integritySha256") or
        part.get("activity", {}).get("activityId") != "act-int-03-linear-momentum-properties-select" or
        part.get("sourceSha256") != _SOURCE_SHA or
        part.get("candidateSha256") != _CANDIDATE_SHA or
        part.get("academicPASS") != 0 or
        part.get("publicationAuthorized") is not False):
        raise ValueError("BSA323_TWELFTH_SIGNED_ORIGINAL_V36_PARTITION_CHANGED")
    proof = independently_prove_momentum_properties_explanation(source_pdf=source, candidate_path=candidate)
    independently_check_momentum_properties_witness(proof)
    rows = part["activity"].get("evidenceRows", [])
    hits = [row for row in rows if row.get("taskId") == proof["taskId"]]
    if (len(hits) != 1 or hits[0].get("kind") != "COMPLETE_SCIENTIFIC_MEANING" or
        hits[0].get("status") != "BOUNDED_SUPPORT_ONLY_REVIEW_REQUIRED" or
        hits[0].get("surfaceSha256") != proof["surfaceSha256"] or
        proof.get("newProviderCalls") != 0 or proof.get("publicationAuthorized") is not False):
        raise ValueError("BSA323_EXPLANATION_SCIENCE_NOT_REPROVEN")
    return v36, part, proof


def _verify_receipt(*, private: Path, ready: dict, historical: bool, old: dict | None = None) -> tuple[dict, dict]:
    v36, part, proof = _original_proof(private=private, ready=ready, historical=historical)
    if old is None:
        old = _prior(private)
    receipt = _signed(_folder(private, ready), _RECEIPT, ready)
    audit = _signed(_folder(private, ready), _REGISTRY_RECEIPT, ready)
    if (audit.get("sourceBoundRegistryAudit", {}).get("acceptedMcqDistractorTaskCount") != 2 or
        audit.get("independentlyPreviouslyAcceptedAcademicTasks") != 2 or
        receipt.get("signedRegistryAuditSha256") != audit["integritySha256"] or
        receipt.get("status") != _STATUS or receipt.get("sourceSha256") != _SOURCE_SHA or
        receipt.get("candidateSha256") != _CANDIDATE_SHA or
        receipt.get("signedV36Sha256") != v36["integritySha256"] or
        receipt.get("twelfthSignedV36PartitionSha256") != part["integritySha256"] or
        receipt.get("previousAcademicTaskIds") != old["acceptedAcademicTaskIds"] or
        receipt.get("previousMomentumPropertiesReceiptSha256") != old["contrastExplanationReceiptSha256"] or
        receipt.get("newScientificProof") != proof or
        receipt.get("newIndependentlyAdmittedAcademicTasks") != 1 or
        receipt.get("totalAcademicTaskAcceptances") != 39 or
        receipt.get("fullAcademicTasksStillOpen") != 390 or
        receipt.get("completeAcademicProofGatesStillOpen") != 90 or
        receipt.get("fullAcademicActivityPASS") != 0 or
        receipt.get("newProviderCalls") != 0 or
        receipt.get("publicationAuthorized") is not False):
        raise ValueError("BSA323_ORIGINAL_EXPLANATION_IMMUTABLE_RECEIPT_CHANGED")
    return receipt, proof


def admit_momentum_properties_explanation(*, private: Path) -> dict:
    _require_admissible_explanation()
    frontier = private / "long-horizon-development" / _FRONTIER
    if frontier.exists() or frontier.is_symlink():
        return verify_momentum_properties_explanation_across_git_heads(private=private)
    prev = _prior(private)
    latest = read_long_horizon_development(private)
    now = {"gitHead": latest["gitHead"], "proposalSha256": latest["proposalSha256"]}
    audit = verify_registry_audit(private=private)
    v36, part, proof = _original_proof(private=private, ready=now, historical=False)
    if (audit.get("gitHead") != now["gitHead"] or
        audit.get("signedV36Sha256") != v36["integritySha256"] or
        audit.get("independentlyAcceptedAcademicTasks") != 2 or
        proof["taskId"] in prev["acceptedAcademicTaskIds"]):
        raise ValueError("BSA323_A1_A38_CHAIN_OR_TASK_DUPLICATE")
    receipt = _v6_checkpoint(_folder(private, now) / _RECEIPT, {
        **now, "status": _STATUS, "sourceSha256": _SOURCE_SHA,
        "candidateSha256": _CANDIDATE_SHA,
        "signedV36Sha256": v36["integritySha256"],
        "twelfthSignedV36PartitionSha256": part["integritySha256"],
        "signedRegistryAuditSha256": audit["registryReceiptSha256"],
        "previousAcademicTaskIds": prev["acceptedAcademicTaskIds"],
        "previousMomentumPropertiesReceiptSha256": prev["contrastExplanationReceiptSha256"],
        "newScientificProof": proof, "newIndependentlyAdmittedAcademicTasks": 1,
        "totalAcademicTaskAcceptances": 39, "fullAcademicTasksStillOpen": 390,
        "completeAcademicProofGatesStillOpen": 90, "fullAcademicActivityPASS": 0,
        "newProviderCalls": 0, "publicationAuthorized": False,
    })
    checked, checked_proof = _verify_receipt(private=private, ready=now, historical=False)
    if checked != receipt or checked_proof != proof:
        raise ValueError("BSA323_EXPLANATION_CHANGED_BEFORE_ADMISSION")
    _write_latest(frontier, {
        **now, "status": _FRONTIER_STATUS, "sourceSha256": _SOURCE_SHA,
        "candidateSha256": _CANDIDATE_SHA,
        "newScientificReceiptSha256": receipt["integritySha256"],
        "previousAcademicTaskIds": prev["acceptedAcademicTaskIds"],
        "newAcceptedTaskId": proof["taskId"], "cumulativeAcademicTasksAccepted": 39,
        "fullAcademicTasksStillOpen": 390, "completeAcademicProofGatesStillOpen": 90,
        "fullAcademicActivityPASS": 0, "publicationAuthorized": False,
    })
    return verify_momentum_properties_explanation_across_git_heads(private=private)


def verify_momentum_properties_explanation_across_git_heads(*, private: Path) -> dict:
    _require_admissible_explanation()
    frontier = _read_signed(private / "long-horizon-development" / _FRONTIER)
    now_ck = read_long_horizon_development(private)
    origin = {"gitHead": frontier.get("gitHead"), "proposalSha256": frontier.get("proposalSha256")}
    now = {"gitHead": now_ck["gitHead"], "proposalSha256": now_ck["proposalSha256"]}
    if (frontier.get("status") != _FRONTIER_STATUS or
        frontier.get("sourceSha256") != _SOURCE_SHA or
        frontier.get("candidateSha256") != _CANDIDATE_SHA or
        now_ck.get("sourceSha256") != _SOURCE_SHA or
        now_ck.get("candidateSha256") != _CANDIDATE_SHA or
        frontier.get("cumulativeAcademicTasksAccepted") != 39 or
        frontier.get("fullAcademicTasksStillOpen") != 390 or
        frontier.get("completeAcademicProofGatesStillOpen") != 90 or
        frontier.get("fullAcademicActivityPASS") != 0 or
        frontier.get("publicationAuthorized") is not False):
        raise ValueError("BSA323_HISTORICAL_EXPLANATION_FRONTIER_UNVERIFIED")
    prior = _prior(private)
    receipt, proof = _verify_receipt(private=private, ready=origin, historical=origin != now, old=prior)
    _, _, recomputed = _original_proof(private=private, ready=now, historical=False)
    if (proof != recomputed or
        receipt["integritySha256"] != frontier.get("newScientificReceiptSha256") or
        receipt["previousMomentumPropertiesReceiptSha256"] != prior["contrastExplanationReceiptSha256"] or
        frontier.get("previousAcademicTaskIds") != prior["acceptedAcademicTaskIds"] or
        frontier.get("newAcceptedTaskId") != proof["taskId"] or
        proof["taskId"] in prior["acceptedAcademicTaskIds"]):
        raise ValueError("BSA323_EXPLANATION_SCIENCE_CHANGED_ACROSS_CODE_HEADS")
    return {"status": "BSA323_MOMENTUM_PROPERTIES_EXPLANATION_SCIENCE_TASK_GENUINELY_REVERIFIED",
            "currentGitHead": now["gitHead"], "batchProofOriginGitHead": origin["gitHead"],
            "carriedAcrossGitHead": origin != now,
            "acceptedAcademicTaskIds": [*prior["acceptedAcademicTaskIds"], proof["taskId"]],
            "momentumPropertiesReceiptSha256": receipt["integritySha256"],
            "independentlyAcceptedAcademicTasks": 39,
            "fullAcademicTasksStillOpen": 390,
            "completeAcademicProofGatesStillOpen": 90,
            "fullAcademicActivityPASS": 0, "newProviderCalls": 0,
            "publicationAuthorized": False}
