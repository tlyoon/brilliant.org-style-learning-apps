"""Owner-only A44 admission and independent cross-head readback."""
from __future__ import annotations

from pathlib import Path

from app_generator.runtime.v3_academic_proof_registry_receipt import (
    _RECEIPT as _REGISTRY_RECEIPT, _STATUS as _REGISTRY_STATUS, verify_registry_audit,
)
from app_generator.runtime.v3_conservation_selection_explanation_academic_admission import (
    verify_conservation_selection_explanation_across_git_heads,
)
from app_generator.runtime.v3_first_academic_proof_admission import _bound_inputs
from app_generator.runtime.v3_incremental_signed_science_progress import validate_independent_stage
from app_generator.runtime.v3_long_horizon_development import (
    _SHA40, _SHA64, _read_signed, read_long_horizon_development,
)
from app_generator.runtime.v3_native_release_adapter import _v6_checkpoint
from app_generator.runtime.v3_post_v35_semantic_task_dispatch import _PREFIX
from app_generator.runtime.v3_revised_source_proof_rebinding import _signed
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest
from app_generator.validation.section91_mechanics_models_explanation_proof import (
    _ACTIVITY, _KIND, _POSITION, independently_prove_mechanics_models_explanation,
)

_RECEIPT = "BOSLA_ACADEMIC_MECHANICS_MODELS_EXPLANATION_A44_V1.json"
_FRONTIER = "BOSLA_ACADEMIC_MECHANICS_MODELS_EXPLANATION_FRONTIER_V1.json"
_STATUS = "BSA330_INTERACTIVE_09_MECHANICS_MODELS_EXPLANATION_ADMITTED"
_FRONTIER_STATUS = "BSA330_PRIVATE_MECHANICS_MODELS_EXPLANATION_ACCEPTED"
_TOTAL = 43  # A39 remains isolated.
_OPEN = 429 - _TOTAL


def _prior(private: Path, head: str) -> dict:
    prior = verify_conservation_selection_explanation_across_git_heads(private=private)
    validate_independent_stage(result=prior, head=head, expected_count=_TOTAL - 1)
    if not _SHA64.fullmatch(str(prior.get("conservationSelectionExplanationReceiptSha256"))):
        raise ValueError("BSA330_SIGNED_A43_PREDECESSOR_RECEIPT_REQUIRED")
    return prior


def _original_proof(*, private: Path, ready: dict, historical: bool) -> tuple[Path, dict, dict, dict]:
    folder, v36, _, source, candidate = _bound_inputs(private, ready, allow_historical=historical)
    partition = _signed(folder, f"{_PREFIX}{_POSITION:02}.json", ready)
    index = v36.get("signedPartitionHashes", [])
    activity = partition.get("activity", {})
    rows = activity.get("evidenceRows", [])
    if (len(index) != _POSITION or index[_POSITION - 1] != {
            "activityId": _ACTIVITY, "taskCount": len(rows),
            "signedEvidenceSha256": partition.get("integritySha256"),
            }
            or partition.get("status") != "V36_PRIVATE_BOUNDED_ACTIVITY_TASK_EVIDENCE_NOT_ACADEMIC_PASS"
            or partition.get("sourceV35ReceiptSha256") != v36["sourceV35ReceiptSha256"]
            or partition.get("sourceSha256") != _SOURCE_SHA or partition.get("candidateSha256") != _CANDIDATE_SHA
            or partition.get("academicPASS") != 0 or activity.get("completeAcademicPASS") is not False
            or activity.get("activityId") != _ACTIVITY or activity.get("taskCount") != len(rows)):
        raise ValueError("BSA330_SIGNED_EIGHTEENTH_V36_PARTITION_RECEIPT_TAMPERED")

    proof = independently_prove_mechanics_models_explanation(source_pdf=source, candidate_path=candidate)
    # The producer binds the explanation path in the canonical ID. V36
    # signs the ID, kind and surface digest without serializing the path.
    hits = [row for row in rows if row.get("taskId") == proof["taskId"]]
    if (activity.get("activitySha256") != proof["activitySha256"] or len(hits) != 1
            or hits[0].get("kind") != _KIND or hits[0].get("surfaceSha256") != proof["surfaceSha256"]
            or hits[0].get("status") != "BOUNDED_SUPPORT_ONLY_REVIEW_REQUIRED"):
        raise ValueError("BSA330_V36_MECHANICS_MODELS_EXPLANATION_TASK_NOT_REPROVEN")
    return folder, v36, partition, proof


def _receipt_body(ready: dict, v36: dict, partition: dict, audit_sha: str, proof: dict, prior: dict) -> dict:
    if proof["taskId"] in prior["acceptedAcademicTaskIds"]:
        raise ValueError("BSA330_DUPLICATE_ACADEMIC_TASK")
    return {
        **ready, "status": _STATUS, "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "signedV36Sha256": v36["integritySha256"],
        "eighteenthSignedV36PartitionSha256": partition["integritySha256"],
        "signedRegistryAuditSha256": audit_sha, "previousAcademicTaskIds": prior["acceptedAcademicTaskIds"],
        "previousConservationSelectionExplanationReceiptSha256": prior["conservationSelectionExplanationReceiptSha256"],
        "newScientificProof": proof, "newIndependentlyAdmittedAcademicTasks": 1,
        "totalAcademicTaskAcceptances": _TOTAL, "fullAcademicTasksStillOpen": _OPEN,
        "completeAcademicProofGatesStillOpen": 90, "fullAcademicActivityPASS": 0,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }


def _frontier_body(ready: dict, receipt: dict) -> dict:
    return {
        **ready, "status": _FRONTIER_STATUS, "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "newScientificReceiptSha256": receipt["integritySha256"],
        "previousAcademicTaskIds": receipt["previousAcademicTaskIds"],
        "newAcceptedTaskId": receipt["newScientificProof"]["taskId"],
        "cumulativeAcademicTasksAccepted": _TOTAL, "fullAcademicTasksStillOpen": _OPEN,
        "completeAcademicProofGatesStillOpen": 90, "fullAcademicActivityPASS": 0, "publicationAuthorized": False,
    }


def _verify_receipt(*, private: Path, ready: dict, historical: bool, prior: dict) -> tuple[dict, dict]:
    folder, v36, partition, proof = _original_proof(private=private, ready=ready, historical=historical)
    audit = _signed(folder, _REGISTRY_RECEIPT, ready)
    if (audit.get("status") != _REGISTRY_STATUS or audit.get("independentlyPreviouslyAcceptedAcademicTasks") != 2
            or audit.get("sourceBoundRegistryAudit", {}).get("signedV36Sha256") != v36["integritySha256"]):
        raise ValueError("BSA330_ORIGINAL_REGISTRY_AUDIT_RECEIPT_TAMPERED")
    receipt = _signed(folder, _RECEIPT, ready)
    if receipt["integritySha256"] != _digest(_receipt_body(ready, v36, partition, audit["integritySha256"], proof, prior)):
        raise ValueError("BSA330_MECHANICS_MODELS_RECEIPT_TAMPERED")
    return receipt, proof


def admit_mechanics_models_explanation(*, private: Path) -> dict:
    frontier = private / "long-horizon-development" / _FRONTIER
    if frontier.parent.is_symlink():
        raise ValueError("BSA330_UNSAFE_ACADEMIC_FRONTIER_DIRECTORY")
    if frontier.exists() or frontier.is_symlink():
        return verify_mechanics_models_explanation_across_git_heads(private=private)
    checkpoint = read_long_horizon_development(private)
    now = {key: checkpoint[key] for key in ("gitHead", "proposalSha256")}
    prior = _prior(private, now["gitHead"])
    audit = verify_registry_audit(private=private)
    folder, v36, partition, proof = _original_proof(private=private, ready=now, historical=False)
    if (audit.get("gitHead") != now["gitHead"] or audit.get("signedV36Sha256") != v36["integritySha256"]
            or checkpoint.get("signedV36ReceiptSha256") != v36["integritySha256"]
            or audit.get("independentlyAcceptedAcademicTasks") != 2):
        raise ValueError("BSA330_CURRENT_REGISTRY_AUDIT_BINDING_MISMATCH")
    receipt = _v6_checkpoint(folder / _RECEIPT, _receipt_body(
        now, v36, partition, audit["registryReceiptSha256"], proof, prior,
    ))
    checked, _ = _verify_receipt(private=private, ready=now, historical=False, prior=prior)
    if checked != receipt:
        raise ValueError("BSA330_MECHANICS_MODELS_CHANGED_BEFORE_ADMISSION")
    _v6_checkpoint(frontier, _frontier_body(now, checked))
    return verify_mechanics_models_explanation_across_git_heads(private=private)


def verify_mechanics_models_explanation_across_git_heads(*, private: Path) -> dict:
    frontier = _read_signed(private / "long-horizon-development" / _FRONTIER)
    checkpoint = read_long_horizon_development(private)
    origin = {key: frontier.get(key) for key in ("gitHead", "proposalSha256")}
    now = {key: checkpoint[key] for key in origin}
    if (not _SHA40.fullmatch(str(origin["gitHead"])) or not _SHA64.fullmatch(str(origin["proposalSha256"]))
            or frontier.get("status") != _FRONTIER_STATUS or checkpoint.get("sourceSha256") != _SOURCE_SHA
            or checkpoint.get("candidateSha256") != _CANDIDATE_SHA):
        raise ValueError("BSA330_HISTORICAL_MECHANICS_MODELS_FRONTIER_UNVERIFIED")
    prior = _prior(private, now["gitHead"])
    receipt, proof = _verify_receipt(private=private, ready=origin, historical=origin != now, prior=prior)
    current_v36_sha, current_proof = receipt["signedV36Sha256"], proof
    if origin != now:
        _, current_v36, _, current_proof = _original_proof(private=private, ready=now, historical=False)
        current_v36_sha = current_v36["integritySha256"]
    if current_v36_sha != checkpoint.get("signedV36ReceiptSha256") or current_proof != proof:
        raise ValueError("BSA330_MECHANICS_MODELS_CHANGED_ACROSS_CODE_HEADS")
    if frontier["integritySha256"] != _digest(_frontier_body(origin, receipt)):
        raise ValueError("BSA330_MECHANICS_MODELS_FRONTIER_RECEIPT_TAMPERED")
    return {
        "status": "BSA330_MECHANICS_MODELS_EXPLANATION_REVERIFIED",
        "currentGitHead": now["gitHead"], "batchProofOriginGitHead": origin["gitHead"],
        "carriedAcrossGitHead": origin != now,
        "acceptedAcademicTaskIds": [*prior["acceptedAcademicTaskIds"], proof["taskId"]],
        "mechanicsModelsExplanationReceiptSha256": receipt["integritySha256"],
        "independentlyAcceptedAcademicTasks": _TOTAL, "fullAcademicTasksStillOpen": _OPEN,
        "completeAcademicProofGatesStillOpen": 90, "fullAcademicActivityPASS": 0,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
