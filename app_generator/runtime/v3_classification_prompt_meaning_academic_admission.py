"""Owner-only A68 admission and independent original/current-head readback."""
from __future__ import annotations

from collections.abc import Callable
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
from app_generator.runtime.v3_first_academic_proof_admission import _bound_inputs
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
from app_generator.runtime.v3_post_v35_semantic_task_dispatch import _PREFIX
from app_generator.runtime.v3_revised_source_proof_rebinding import _signed
from app_generator.runtime.v3_spring_buffer_prompt_meaning_academic_admission import (
    _COUNT as _PREVIOUS_COUNT,
)
from app_generator.runtime.v3_spring_buffer_prompt_meaning_academic_admission import (
    verify_spring_buffer_prompt_meaning_across_git_heads,
)
from app_generator.validation.full_semantic_proof_queue import SHA
from app_generator.validation.section91_classification_prompt_meaning_proof import (
    _ACTIVITY,
    _KIND,
    _POSITION,
    independently_prove_classification_prompt_meaning,
)
from app_generator.validation.section91_formal_physics import (
    _CANDIDATE_SHA,
    _SOURCE_SHA,
    _digest,
)

_RECEIPT = "BOSLA_ACADEMIC_CLASSIFICATION_PROMPT_MEANING_A68_V1.json"
_FRONTIER = "BOSLA_ACADEMIC_CLASSIFICATION_PROMPT_MEANING_FRONTIER_V1.json"
_STATUS = "BSA354_INTERACTIVE01_PROMPT_TRILINGUAL_MEANING_ADMITTED"
_FRONTIER_STATUS = "BSA354_PRIVATE_CLASSIFICATION_PROMPT_MEANING_ACCEPTED"
_COUNT = _PREVIOUS_COUNT + 1  # A39 remains isolated.
_OPEN = TOTAL - _COUNT


def _prior(private: Path, head: str) -> dict:
    result = verify_spring_buffer_prompt_meaning_across_git_heads(private=private)
    validate_independent_stage(result=result, head=head, expected_count=_PREVIOUS_COUNT)
    if not SHA.fullmatch(str(result.get("springBufferPromptMeaningReceiptSha256"))):
        raise ValueError("BSA354_SIGNED_A67_PREDECESSOR_RECEIPT_REQUIRED")
    return result


def _original_proof(*, private: Path, ready: dict, historical: bool) -> tuple[Path, dict, dict, dict]:
    return _proof_in_signed_tenth_partition(
        private=private, ready=ready, historical=historical,
        prove=independently_prove_classification_prompt_meaning,
        failure_code="BSA354_V36_CLASSIFICATION_PROMPT_MEANING_TASK_NOT_REPROVEN",
    )


def _proof_in_signed_tenth_partition(*, private: Path, ready: dict, historical: bool,
                                     prove: Callable[..., dict], failure_code: str) -> tuple[Path, dict, dict, dict]:
    return _proof_in_signed_meaning_partition(
        private=private, ready=ready, historical=historical, position=_POSITION, activity_id=_ACTIVITY,
        prove=prove, partition_error="BSA354_SIGNED_TENTH_V36_PARTITION_CHANGED", failure_code=failure_code,
    )


def _proof_in_signed_meaning_partition(
    *, private: Path, ready: dict, historical: bool, position: int, activity_id: str,
    prove: Callable[..., dict], partition_error: str, failure_code: str,
) -> tuple[Path, dict, dict, dict]:
    folder, v36, _, source, candidate = _bound_inputs(private, ready, allow_historical=historical)
    part = _signed(folder, f"{_PREFIX}{position:02}.json", ready)
    activity = part["activity"]
    rows = activity["evidenceRows"]
    index = v36["signedPartitionHashes"]
    if (len(index) != 18 or index[position - 1] != {
            "activityId": activity_id, "taskCount": len(rows), "signedEvidenceSha256": part["integritySha256"],
            }
            or part.get("status") != "V36_PRIVATE_BOUNDED_ACTIVITY_TASK_EVIDENCE_NOT_ACADEMIC_PASS"
            or part.get("sourceV35ReceiptSha256") != v36["sourceV35ReceiptSha256"]
            or part.get("sourceSha256") != _SOURCE_SHA or part.get("candidateSha256") != _CANDIDATE_SHA
            or part.get("academicPASS") != 0 or part.get("publicationAuthorized") is not False
            or activity.get("completeAcademicPASS") is not False
            or activity.get("activityId") != activity_id or activity.get("taskCount") != len(rows)):
        raise ValueError(partition_error)
    proof = prove(source_pdf=source, candidate_path=candidate)
    # The canonical ID in the V36 row binds the surface path and distinguishes
    # this task from the activity's other meaning rows.
    hits = [row for row in rows if row.get("taskId") == proof["taskId"]]
    if (activity.get("activitySha256") != proof["activitySha256"] or len(hits) != 1
            or hits[0].get("kind") != _KIND or hits[0].get("surfaceSha256") != proof["surfaceSha256"]
            or hits[0].get("status") != "BOUNDED_SUPPORT_ONLY_REVIEW_REQUIRED"
            or hits[0].get("evidenceClass") != "EXACT_TRILINGUAL_SURFACE_BOUND_NOT_TRANSLATION_EQUIVALENCE"):
        raise ValueError(failure_code)
    return folder, v36, part, proof


def _receipt_body(ready: dict, v36: dict, part: dict, audit_sha: str, proof: dict, prior: dict) -> dict:
    if proof["taskId"] in prior["acceptedAcademicTaskIds"]:
        raise ValueError("BSA354_DUPLICATE_ACADEMIC_TASK")
    compact_proof = {key: value for key, value in proof.items() if key != "exactModels"}
    compact_proof["exactModelsSha256"] = _digest(proof["exactModels"])
    return {
        **ready, "status": _STATUS, "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "signedV36Sha256": v36["integritySha256"], "tenthSignedV36PartitionSha256": part["integritySha256"],
        "signedRegistryAuditSha256": audit_sha, "previousAcademicTaskIds": prior["acceptedAcademicTaskIds"],
        "previousSpringBufferPromptMeaningReceiptSha256": prior["springBufferPromptMeaningReceiptSha256"],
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
        raise ValueError("BSA354_SIGNED_REGISTRY_AUDIT_CHANGED")
    receipt = _signed(folder, _RECEIPT, ready)
    if receipt["integritySha256"] != _digest(_receipt_body(ready, v36, part, audit["integritySha256"], proof, prior)):
        raise ValueError("BSA354_SIGNED_CLASSIFICATION_PROMPT_MEANING_CHANGED")
    return receipt, proof


def admit_classification_prompt_meaning(*, private: Path) -> dict:
    frontier = private / "long-horizon-development" / _FRONTIER
    if frontier.parent.is_symlink():
        raise ValueError("BSA354_UNSAFE_ACADEMIC_FRONTIER_DIRECTORY")
    if frontier.exists() or frontier.is_symlink():
        return verify_classification_prompt_meaning_across_git_heads(private=private)
    checkpoint = read_long_horizon_development(private)
    now = {key: checkpoint[key] for key in ("gitHead", "proposalSha256")}
    prior = _prior(private, now["gitHead"])
    audit = verify_registry_audit(private=private)
    folder, v36, part, proof = _original_proof(private=private, ready=now, historical=False)
    if (audit.get("gitHead") != now["gitHead"] or audit.get("signedV36Sha256") != v36["integritySha256"]
            or checkpoint.get("signedV36ReceiptSha256") != v36["integritySha256"]
            or audit.get("independentlyAcceptedAcademicTasks") != 2):
        raise ValueError("BSA354_CURRENT_REGISTRY_AUDIT_BINDING_MISMATCH")
    receipt = _v6_checkpoint(folder / _RECEIPT, _receipt_body(now, v36, part, audit["registryReceiptSha256"], proof, prior))
    checked, _ = _verify_receipt(private=private, ready=now, historical=False, prior=prior)
    if checked != receipt:
        raise ValueError("BSA354_CLASSIFICATION_PROMPT_MEANING_CHANGED_BEFORE_ADMISSION")
    _v6_checkpoint(frontier, _frontier_body(now, checked))
    return verify_classification_prompt_meaning_across_git_heads(private=private)


def verify_classification_prompt_meaning_across_git_heads(*, private: Path) -> dict:
    frontier = _read_signed(private / "long-horizon-development" / _FRONTIER)
    checkpoint = read_long_horizon_development(private)
    origin = {key: frontier.get(key) for key in ("gitHead", "proposalSha256")}
    now = {key: checkpoint[key] for key in origin}
    if (frontier.get("status") != _FRONTIER_STATUS or checkpoint.get("sourceSha256") != _SOURCE_SHA
            or checkpoint.get("candidateSha256") != _CANDIDATE_SHA
            or not _SHA40.fullmatch(str(origin["gitHead"])) or not SHA.fullmatch(str(origin["proposalSha256"]))):
        raise ValueError("BSA354_UNVERIFIED_CLASSIFICATION_PROMPT_MEANING_FRONTIER")
    prior = _prior(private, now["gitHead"])
    receipt, proof = _verify_receipt(private=private, ready=origin, historical=origin != now, prior=prior)
    v36_sha = receipt["signedV36Sha256"]
    if origin != now:
        _, current_v36, _, current_proof = _original_proof(private=private, ready=now, historical=False)
        if current_proof != proof:
            raise ValueError("BSA354_CLASSIFICATION_PROMPT_MEANING_CHANGED_ACROSS_CODE_HEADS")
        v36_sha = current_v36["integritySha256"]
    if (v36_sha != checkpoint.get("signedV36ReceiptSha256")
            or frontier["integritySha256"] != _digest(_frontier_body(origin, receipt))):
        raise ValueError("BSA354_CLASSIFICATION_PROMPT_MEANING_FRONTIER_CHANGED")
    return {
        "status": "BSA354_CLASSIFICATION_PROMPT_MEANING_REVERIFIED",
        "currentGitHead": now["gitHead"], "batchProofOriginGitHead": origin["gitHead"],
        "carriedAcrossGitHead": origin != now,
        "acceptedAcademicTaskIds": [*prior["acceptedAcademicTaskIds"], proof["taskId"]],
        "classificationPromptMeaningReceiptSha256": receipt["integritySha256"],
        "independentlyAcceptedAcademicTasks": _COUNT, "fullAcademicTasksStillOpen": _OPEN,
        "completeAcademicProofGatesStillOpen": 90, "fullAcademicActivityPASS": 0,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
