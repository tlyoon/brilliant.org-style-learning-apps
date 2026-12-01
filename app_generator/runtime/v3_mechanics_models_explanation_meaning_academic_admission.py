"""Dell-115 A88 owner admission with original-source cross-head verification."""
from __future__ import annotations

from pathlib import Path

from app_generator.runtime.v3_academic_proof_registry_receipt import (
    _RECEIPT as _REGISTRY_RECEIPT,
)
from app_generator.runtime.v3_academic_proof_registry_receipt import (
    _STATUS as _REGISTRY_STATUS,
)
from app_generator.runtime.v3_academic_proof_registry_receipt import (
    verify_registry_audit,
)
from app_generator.runtime.v3_classification_prompt_meaning_academic_admission import (
    _proof_in_signed_meaning_partition,
)
from app_generator.runtime.v3_mechanics_models_prompt_meaning_academic_admission import (
    _COUNT as _PREVIOUS_COUNT,
)
from app_generator.runtime.v3_mechanics_models_prompt_meaning_academic_admission import (
    verify_mechanics_models_prompt_meaning_across_git_heads,
)
from app_generator.runtime.v3_mechanics_models_explanation_academic_admission import (
    _TOTAL as _SCIENTIFIC_COUNT,
)
from app_generator.runtime.v3_five_stage_completion import _hash
from app_generator.runtime.v3_incremental_signed_science_progress import (
    TOTAL,
    validate_independent_stage,
)
from app_generator.runtime.v3_long_horizon_development import (
    _SHA40,
    _read_signed,
    read_long_horizon_development,
)
from app_generator.runtime.v3_native_release_adapter import _v6_checkpoint
from app_generator.runtime.v3_revised_source_proof_rebinding import _signed
from app_generator.validation.full_semantic_proof_queue import SHA
from app_generator.validation.section91_mechanics_models_explanation_meaning_proof import (
    _ACTIVITY,
    _POSITION,
    independently_prove_mechanics_models_explanation_meaning,
)
from app_generator.validation.section91_formal_physics import (
    _CANDIDATE_SHA,
    _SOURCE_SHA,
    _digest,
)

_RECEIPT = "BOSLA_ACADEMIC_MECHANICS_MODELS_EXPLANATION_MEANING_A88_V1.json"
_FRONTIER = "BOSLA_ACADEMIC_MECHANICS_MODELS_EXPLANATION_MEANING_FRONTIER_V1.json"
_STATUS = "BSA381_INTERACTIVE09_MECHANICS_MODELS_EXPLANATION_TRILINGUAL_MEANING_ADMITTED"
_FRONTIER_STATUS = "BSA381_PRIVATE_MECHANICS_MODELS_EXPLANATION_MEANING_ACCEPTED"
_COUNT = _PREVIOUS_COUNT + 1  # A39 remains isolated.
_OPEN = TOTAL - _COUNT


def _prior(private: Path, head: str) -> dict:
    result = verify_mechanics_models_prompt_meaning_across_git_heads(private=private)
    validate_independent_stage(result=result, head=head, expected_count=_PREVIOUS_COUNT)
    if not SHA.fullmatch(str(result.get("mechanicsModelsPromptMeaningReceiptSha256"))):
        raise ValueError("BSA381_SIGNED_A87_RECEIPT_REQUIRED")
    return result


def _original_proof(*, private: Path, ready: dict, historical: bool) -> tuple[Path, dict, dict, dict]:
    return _proof_in_signed_meaning_partition(
        private=private, ready=ready, historical=historical, position=_POSITION, activity_id=_ACTIVITY,
        partition_error="BSA381_SIGNED_EIGHTEENTH_V36_PARTITION_CHANGED",
        prove=independently_prove_mechanics_models_explanation_meaning,
        failure_code="BSA381_V36_MECHANICS_MODELS_EXPLANATION_MEANING_TASK_NOT_REPROVEN",
    )


def _receipt_body(ready: dict, v36: dict, part: dict, audit_sha: str, proof: dict, prior: dict) -> dict:
    if proof["contextPromptMeaningTaskId"] != prior["acceptedAcademicTaskIds"][-1]:
        raise ValueError("BSA381_REPROVEN_A87_PROMPT_MEANING_ID_MISMATCH")
    if proof["sourceScienceTaskId"] != prior["acceptedAcademicTaskIds"][_SCIENTIFIC_COUNT - 1]:
        raise ValueError("BSA381_REPROVEN_A44_MECHANICS_SCIENCE_ID_MISMATCH")
    if proof["taskId"] in prior["acceptedAcademicTaskIds"]:
        raise ValueError("BSA381_DUPLICATE_ACADEMIC_TASK")
    compact_proof = {key: value for key, value in proof.items() if key != "exactModels"}
    compact_proof["exactModelsSha256"] = _digest(proof["exactModels"])
    return {
        **ready, "status": _STATUS, "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "signedV36Sha256": v36["integritySha256"], "eighteenthSignedV36PartitionSha256": part["integritySha256"],
        "signedRegistryAuditSha256": audit_sha, "previousAcademicTaskIds": prior["acceptedAcademicTaskIds"],
        "previousMechanicsModelsPromptMeaningReceiptSha256": prior["mechanicsModelsPromptMeaningReceiptSha256"],
        "newMeaningProof": compact_proof, "newIndependentlyAdmittedAcademicTasks": 1,
        "totalAcademicTaskAcceptances": _COUNT, "fullAcademicTasksStillOpen": _OPEN,
        "completeAcademicProofGatesStillOpen": 90, "fullAcademicActivityPASS": 0,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }


def _frontier_body(ready: dict, receipt: dict) -> dict:
    return {
        **ready, "status": _FRONTIER_STATUS, "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "newMeaningReceiptSha256": receipt["integritySha256"],
        "newAcceptedTaskId": receipt["newMeaningProof"]["taskId"], "cumulativeAcademicTasksAccepted": _COUNT,
        "fullAcademicTasksStillOpen": _OPEN, "completeAcademicProofGatesStillOpen": 90,
        "fullAcademicActivityPASS": 0, "publicationAuthorized": False,
    }


def _verify_receipt(*, private: Path, ready: dict, historical: bool, prior: dict) -> tuple[dict, dict]:
    folder, v36, part, proof = _original_proof(private=private, ready=ready, historical=historical)
    audit = _signed(folder, _REGISTRY_RECEIPT, ready)
    if (audit.get("status") != _REGISTRY_STATUS or audit.get("independentlyPreviouslyAcceptedAcademicTasks") != 2
            or audit.get("sourceBoundRegistryAudit", {}).get("signedV36Sha256") != v36["integritySha256"]):
        raise ValueError("BSA381_SIGNED_REGISTRY_AUDIT_CHANGED")
    receipt = _signed(folder, _RECEIPT, ready)
    if receipt["integritySha256"] != _hash(_receipt_body(ready, v36, part, audit["integritySha256"], proof, prior)):
        raise ValueError("BSA381_MECHANICS_MODELS_EXPLANATION_MEANING_RECEIPT_CHANGED")
    return receipt, proof


def admit_mechanics_models_explanation_meaning(*, private: Path) -> dict:
    frontier = private / "long-horizon-development" / _FRONTIER
    if frontier.parent.is_symlink():
        raise ValueError("BSA381_UNSAFE_ACADEMIC_FRONTIER_DIRECTORY")
    if frontier.exists() or frontier.is_symlink():
        return verify_mechanics_models_explanation_meaning_across_git_heads(private=private)
    checkpoint = read_long_horizon_development(private)
    now = {key: checkpoint[key] for key in ("gitHead", "proposalSha256")}
    prior = _prior(private, now["gitHead"])
    audit = verify_registry_audit(private=private)
    folder, v36, part, proof = _original_proof(private=private, ready=now, historical=False)
    if (audit.get("gitHead") != now["gitHead"] or audit.get("signedV36Sha256") != v36["integritySha256"]
            or checkpoint.get("signedV36ReceiptSha256") != v36["integritySha256"]
            or audit.get("independentlyAcceptedAcademicTasks") != 2):
        raise ValueError("BSA381_CURRENT_REGISTRY_AUDIT_BINDING_MISMATCH")
    receipt = _v6_checkpoint(folder / _RECEIPT, _receipt_body(now, v36, part, audit["registryReceiptSha256"], proof, prior))
    checked, _ = _verify_receipt(private=private, ready=now, historical=False, prior=prior)
    if checked != receipt:
        raise ValueError("BSA381_MECHANICS_MODELS_EXPLANATION_MEANING_CHANGED_BEFORE_ADMISSION")
    _v6_checkpoint(frontier, _frontier_body(now, checked))
    return verify_mechanics_models_explanation_meaning_across_git_heads(private=private)


def verify_mechanics_models_explanation_meaning_across_git_heads(*, private: Path) -> dict:
    frontier = _read_signed(private / "long-horizon-development" / _FRONTIER)
    checkpoint = read_long_horizon_development(private)
    origin = {key: frontier.get(key) for key in ("gitHead", "proposalSha256")}
    now = {key: checkpoint[key] for key in origin}
    if (frontier.get("status") != _FRONTIER_STATUS or checkpoint.get("sourceSha256") != _SOURCE_SHA
            or checkpoint.get("candidateSha256") != _CANDIDATE_SHA
            or not _SHA40.fullmatch(str(origin["gitHead"])) or not SHA.fullmatch(str(origin["proposalSha256"]))):
        raise ValueError("BSA381_UNVERIFIED_MECHANICS_MODELS_EXPLANATION_MEANING_FRONTIER")
    prior = _prior(private, now["gitHead"])
    receipt, proof = _verify_receipt(private=private, ready=origin, historical=origin != now, prior=prior)
    v36_sha = receipt["signedV36Sha256"]
    if origin != now:
        _, current_v36, _, current_proof = _original_proof(private=private, ready=now, historical=False)
        if current_proof != proof:
            raise ValueError("BSA381_MECHANICS_MODELS_EXPLANATION_MEANING_CHANGED_ACROSS_CODE_HEADS")
        v36_sha = current_v36["integritySha256"]
    if (v36_sha != checkpoint.get("signedV36ReceiptSha256")
            or frontier["integritySha256"] != _digest(_frontier_body(origin, receipt))):
        raise ValueError("BSA381_MECHANICS_MODELS_EXPLANATION_MEANING_FRONTIER_CHANGED")
    return {
        "status": "BSA381_MECHANICS_MODELS_EXPLANATION_MEANING_REVERIFIED",
        "currentGitHead": now["gitHead"], "batchProofOriginGitHead": origin["gitHead"],
        "carriedAcrossGitHead": origin != now,
        "acceptedAcademicTaskIds": [*prior["acceptedAcademicTaskIds"], proof["taskId"]],
        "mechanicsModelsExplanationMeaningReceiptSha256": receipt["integritySha256"],
        "independentlyAcceptedAcademicTasks": _COUNT, "fullAcademicTasksStillOpen": _OPEN,
        "completeAcademicProofGatesStillOpen": 90, "fullAcademicActivityPASS": 0,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
