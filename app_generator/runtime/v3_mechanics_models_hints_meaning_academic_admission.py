"""BSA397: independently sign/recheck Interactive09 hint0 and hint1 (A89/A90).

The original single selected Serway source and frozen V20 18-activity
candidate MUST be re-opened. Signed V36 rows remain review-required until
their independent source, physics and EN/MS/ZH meaning proofs pass.
No model/provider call, outside PDF, invented A39 PASS, or publication.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from app_generator.runtime.v3_academic_proof_registry_receipt import (
    _RECEIPT as _REGISTRY_RECEIPT, _STATUS as _REGISTRY_STATUS,
    verify_registry_audit,
)
from app_generator.runtime.v3_first_academic_proof_admission import _bound_inputs
from app_generator.runtime.v3_five_stage_completion import _hash
from app_generator.runtime.v3_incremental_signed_science_progress import (
    TOTAL, validate_independent_stage,
)
from app_generator.runtime.v3_long_horizon_development import (
    _SHA40, _read_signed, read_long_horizon_development,
)
from app_generator.runtime.v3_mechanics_models_explanation_meaning_academic_admission import (
    _COUNT as _A88_COUNT,
    verify_mechanics_models_explanation_meaning_across_git_heads,
)
from app_generator.runtime.v3_native_release_adapter import _v6_checkpoint
from app_generator.runtime.v3_post_v35_semantic_task_dispatch import _PREFIX
from app_generator.runtime.v3_revised_source_proof_rebinding import _signed
from app_generator.validation.full_semantic_proof_queue import SHA
from app_generator.validation.section91_formal_physics import (
    _SOURCE_SHA, _CANDIDATE_SHA, _digest,
)
from app_generator.validation.section91_mechanics_models_hints_meaning_proof import (
    _ACTIVITY, _POSITION, _KIND, _PATHS,
    independently_prove_mechanics_models_hints_meaning,
)

_COUNT = (_A88_COUNT + 1, _A88_COUNT + 2)
_FRONTIER = (
    "BOSLA_ACADEMIC_MECHANICS_MODELS_HINT0_MEANING_FRONTIER_V1.json",
    "BOSLA_ACADEMIC_MECHANICS_MODELS_HINT1_MEANING_FRONTIER_V1.json",
)
# BSA400: scalar handles for the generic independent science readback stage.
_FRONTIER_HINT0, _FRONTIER_HINT1 = _FRONTIER
_RECEIPT = (
    "BOSLA_ACADEMIC_MECHANICS_MODELS_HINT0_MEANING_A89_V1.json",
    "BOSLA_ACADEMIC_MECHANICS_MODELS_HINT1_MEANING_A90_V1.json",
)
_STATUS = (
    "BSA397_INTERACTIVE09_ORIGINAL_HINT0_TRILINGUAL_MEANING_ADMITTED",
    "BSA397_INTERACTIVE09_ORIGINAL_HINT1_TRILINGUAL_MEANING_ADMITTED",
)
_FRONTIER_STATUS = (
    "BSA397_PRIVATE_HINT0_TRILINGUAL_MEANING_ACCEPTED",
    "BSA397_PRIVATE_HINT1_TRILINGUAL_MEANING_ACCEPTED",
)
_READBACK_RECEIPT_KEY = "mechanicsModelsHintMeaningReceiptSha256"
_PREDECESSOR_RECEIPT_KEY = (
    "mechanicsModelsExplanationMeaningReceiptSha256", _READBACK_RECEIPT_KEY,
)


def _valid_index(index: int) -> None:
    if type(index) is not int or index not in (0, 1):
        raise ValueError("BSA397_INVALID_OR_OUT_OF_ORDER_HINT_INDEX")


def _prior(private: Path, head: str, index: int) -> dict:
    _valid_index(index)
    previous = (verify_mechanics_models_explanation_meaning_across_git_heads(private=private)
                if index == 0 else verify_hint_across_git_heads(private=private, index=0))
    validate_independent_stage(result=previous, head=head,
                               expected_count=_COUNT[index] - 1)
    key = _PREDECESSOR_RECEIPT_KEY[index]
    if not SHA.fullmatch(str(previous.get(key))):
        raise ValueError("BSA397_SIGNED_HINT_PREDECESSOR_RECEIPT_REQUIRED")
    if len(previous.get("acceptedAcademicTaskIds", [])) != _COUNT[index] - 1:
        raise ValueError("BSA397_PREDECESSOR_ACCEPTED_ID_CHAIN_CHANGED")
    return previous


def _source_proofs(*, private: Path, ready: dict, historical: bool
                   ) -> tuple[Path, dict, dict, dict]:
    """Inspect immutable original source and both signed hint rows in V36."""
    folder, v36, _, source, candidate = _bound_inputs(
        private, ready, allow_historical=historical)
    part = _signed(folder, f"{_PREFIX}{_POSITION:02}.json", ready)
    activity = part.get("activity", {})
    rows = activity.get("evidenceRows")
    index = v36.get("signedPartitionHashes")
    if (not isinstance(rows, list) or not isinstance(index, list) or len(index) != 18
            or index[_POSITION - 1] != {
                "activityId": _ACTIVITY, "taskCount": len(rows),
                "signedEvidenceSha256": part["integritySha256"],
            }
            or part.get("status") != "V36_PRIVATE_BOUNDED_ACTIVITY_TASK_EVIDENCE_NOT_ACADEMIC_PASS"
            or part.get("sourceV35ReceiptSha256") != v36.get("sourceV35ReceiptSha256")
            or part.get("sourceSha256") != _SOURCE_SHA
            or part.get("candidateSha256") != _CANDIDATE_SHA
            or part.get("academicPASS") != 0
            or part.get("publicationAuthorized") is not False
            or activity.get("activityId") != _ACTIVITY
            or activity.get("completeAcademicPASS") is not False
            or activity.get("taskCount") != len(rows)):
        raise ValueError("BSA397_SIGNED_EIGHTEENTH_V36_SOURCE_PARTITION_CHANGED")
    full = independently_prove_mechanics_models_hints_meaning(
        source_pdf=source, candidate_path=candidate)
    if (full.get("status") !=
            "BSA385_TWO_ORIGINAL_SERWAY_TRILINGUAL_HINT_PROOFS_REPRODUCED_NOT_ADMITTED"
            or full.get("taskCount") != 2
            or full.get("sourceSha256") != _SOURCE_SHA
            or full.get("candidateSha256") != _CANDIDATE_SHA
            or full.get("academicAcceptanceAdvanced") is not False
            or full.get("publicationAuthorized") is not False):
        raise ValueError("BSA397_ORIGINAL_HINT_PRODUCER_CANNOT_SELF_ADMIT")
    ids = set()
    for i, task in enumerate(full["tasks"]):
        if (task.get("taskId") in ids or not SHA.fullmatch(str(task.get("taskId")))
                or task.get("activityId") != _ACTIVITY
                or task.get("kind") != _KIND
                or task.get("surfacePath") != _PATHS[i]
                or task.get("activitySha256") != activity.get("activitySha256")
                or task.get("academicTaskAccepted") is not False
                or task.get("publicationAuthorized") is not False):
            raise ValueError("BSA397_NONCANONICAL_OR_DUPLICATE_HINT_PROOF")
        ids.add(task["taskId"])
        matches = [r for r in rows if r.get("taskId") == task["taskId"]]
        if (len(matches) != 1 or
                matches[0].get("kind") != _KIND or
                matches[0].get("surfaceSha256") != task["surfaceSha256"] or
                matches[0].get("status") != "BOUNDED_SUPPORT_ONLY_REVIEW_REQUIRED" or
                matches[0].get("evidenceClass") !=
                    "EXACT_TRILINGUAL_SURFACE_BOUND_NOT_TRANSLATION_EQUIVALENCE"):
            raise ValueError("BSA397_ORIGINAL_SIGNED_HINT_ROW_NOT_REPROVEN")
    return folder, v36, part, full


def _receipt_body(*, ready: dict, v36: dict, part: dict, full: dict,
                  prior: dict, index: int, audit_sha: str) -> dict:
    task = full["tasks"][index]
    previous = prior["acceptedAcademicTaskIds"]
    if (len(previous) != _COUNT[index] - 1
            or task["taskId"] in previous
            or task["contextExplanationMeaningTaskId"] != previous[_A88_COUNT - 1]
            or task["contextPromptMeaningTaskId"] != previous[_A88_COUNT - 2]
            or task["sourceScienceTaskId"] not in previous):
        raise ValueError("BSA397_HINT_CONTEXT_OR_PREDECESSOR_NOT_REPROVEN")
    if index == 1 and previous[-1] != full["tasks"][0]["taskId"]:
        raise ValueError("BSA397_HINT1_CANNOT_BYPASS_SIGNED_HINT0")
    return {
        **ready,
        "status": _STATUS[index],
        "sourceSha256": _SOURCE_SHA,
        "candidateSha256": _CANDIDATE_SHA,
        "signedV36Sha256": v36["integritySha256"],
        "eighteenthSignedV36PartitionSha256": part["integritySha256"],
        "signedRegistryAuditSha256": audit_sha,
        "previousAcademicTaskIds": previous,
        "previousSignedReceiptSha256": prior[_PREDECESSOR_RECEIPT_KEY[index]],
        "newHintMeaningProof": task,
        "fullOriginalTwoHintsProofDigest": _digest(full["tasks"]),
        "sourcePhysicsControlSha256": _digest(full["sourcePhysicsControl"]),
        "newIndependentlyAdmittedAcademicTasks": 1,
        "totalAcademicTaskAcceptances": _COUNT[index],
        "fullAcademicTasksStillOpen": TOTAL - _COUNT[index],
        "completeAcademicProofGatesStillOpen": 90,
        "fullAcademicActivityPASS": 0,
        "newProviderCalls": 0,
        "publicationAuthorized": False,
    }


def _frontier_body(ready: dict, receipt: dict, index: int) -> dict:
    return {
        **ready,
        "status": _FRONTIER_STATUS[index],
        "sourceSha256": _SOURCE_SHA,
        "candidateSha256": _CANDIDATE_SHA,
        "newMeaningReceiptSha256": receipt["integritySha256"],
        "newAcceptedTaskId": receipt["newHintMeaningProof"]["taskId"],
        "cumulativeAcademicTasksAccepted": _COUNT[index],
        "fullAcademicTasksStillOpen": TOTAL - _COUNT[index],
        "completeAcademicProofGatesStillOpen": 90,
        "fullAcademicActivityPASS": 0,
        "publicationAuthorized": False,
    }


def _verify_receipt(*, private: Path, ready: dict, historical: bool,
                    prior: dict, index: int) -> tuple[dict, dict]:
    folder, v36, part, full = _source_proofs(
        private=private, ready=ready, historical=historical)
    audit = _signed(folder, _REGISTRY_RECEIPT, ready)
    if (audit.get("status") != _REGISTRY_STATUS
            or audit.get("independentlyPreviouslyAcceptedAcademicTasks") != 2
            or audit.get("sourceBoundRegistryAudit", {}).get("signedV36Sha256") !=
               v36["integritySha256"]):
        raise ValueError("BSA397_SIGNED_REGISTRY_AUDIT_CHANGED")
    receipt = _signed(folder, _RECEIPT[index], ready)
    expected = _receipt_body(ready=ready, v36=v36, part=part, full=full,
                             prior=prior, index=index, audit_sha=audit["integritySha256"])
    if receipt["integritySha256"] != _hash(expected):
        raise ValueError("BSA397_SIGNED_HINT_RECEIPT_MISMATCH")
    return receipt, full


def admit_hint_meaning(*, private: Path, index: int) -> dict:
    """Sign one hint only after independently rederiving real Serway and V36."""
    _valid_index(index)
    frontier = private / "long-horizon-development" / _FRONTIER[index]
    if frontier.parent.is_symlink() or frontier.is_symlink():
        raise ValueError("BSA397_UNSAFE_HINT_FRONTIER_PATH")
    if frontier.exists():
        return verify_hint_across_git_heads(private=private, index=index)
    checkpoint = read_long_horizon_development(private)
    now = {k: checkpoint[k] for k in ("gitHead", "proposalSha256")}
    prior = _prior(private, now["gitHead"], index)
    audit = verify_registry_audit(private=private)
    folder, v36, part, full = _source_proofs(
        private=private, ready=now, historical=False)
    if (audit.get("gitHead") != now["gitHead"]
            or audit.get("signedV36Sha256") != v36["integritySha256"]
            or checkpoint.get("signedV36ReceiptSha256") != v36["integritySha256"]
            or audit.get("independentlyAcceptedAcademicTasks") != 2):
        raise ValueError("BSA397_CURRENT_REGISTRY_OR_SIGNED_V36_CHANGED")
    body = _receipt_body(ready=now, v36=v36, part=part, full=full,
                         prior=prior, index=index,
                         audit_sha=audit["registryReceiptSha256"])
    receipt = _v6_checkpoint(folder / _RECEIPT[index], body)
    checked, _ = _verify_receipt(
        private=private, ready=now, historical=False, prior=prior, index=index)
    if checked != receipt:
        raise ValueError("BSA397_HINT_RECEIPT_CHANGED_BEFORE_ADMISSION")
    _v6_checkpoint(frontier, _frontier_body(now, checked, index))
    return verify_hint_across_git_heads(private=private, index=index)


def verify_hint_across_git_heads(*, private: Path, index: int) -> dict:
    """Recompute source and signed row for original and current code heads."""
    _valid_index(index)
    frontier = _read_signed(private / "long-horizon-development" / _FRONTIER[index])
    checkpoint = read_long_horizon_development(private)
    origin = {k: frontier.get(k) for k in ("gitHead", "proposalSha256")}
    now = {k: checkpoint[k] for k in origin}
    if (frontier.get("status") != _FRONTIER_STATUS[index]
            or checkpoint.get("sourceSha256") != _SOURCE_SHA
            or checkpoint.get("candidateSha256") != _CANDIDATE_SHA
            or not _SHA40.fullmatch(str(origin["gitHead"]))
            or not SHA.fullmatch(str(origin["proposalSha256"]))):
        raise ValueError("BSA397_UNVERIFIED_HINT_FRONTIER")
    prior = _prior(private, now["gitHead"], index)
    receipt, origin_proof = _verify_receipt(
        private=private, ready=origin, historical=origin != now,
        prior=prior, index=index)
    v36_sha = receipt["signedV36Sha256"]
    if origin != now:
        _, current_v36, _, current_proof = _source_proofs(
            private=private, ready=now, historical=False)
        if current_proof["tasks"] != origin_proof["tasks"]:
            raise ValueError("BSA397_HINT_MEANING_CHANGED_ACROSS_GIT_HEADS")
        v36_sha = current_v36["integritySha256"]
    if (v36_sha != checkpoint.get("signedV36ReceiptSha256")
            or frontier["integritySha256"] !=
               _digest(_frontier_body(origin, receipt, index))):
        raise ValueError("BSA397_HINT_SIGNED_FRONTIER_CHANGED")
    return {
        "status": "BSA397_ORIGINAL_HINT_MEANING_REVERIFIED",
        "currentGitHead": now["gitHead"],
        "batchProofOriginGitHead": origin["gitHead"],
        "carriedAcrossGitHead": origin != now,
        "hintIndex": index,
        "acceptedAcademicTaskIds": [
            *prior["acceptedAcademicTaskIds"],
            origin_proof["tasks"][index]["taskId"],
        ],
        _READBACK_RECEIPT_KEY: receipt["integritySha256"],
        "independentlyAcceptedAcademicTasks": _COUNT[index],
        "fullAcademicTasksStillOpen": TOTAL - _COUNT[index],
        "completeAcademicProofGatesStillOpen": 90,
        "fullAcademicActivityPASS": 0,
        "newProviderCalls": 0,
        "publicationAuthorized": False,
    }


def admit_hint0(*, private: Path) -> dict:
    return admit_hint_meaning(private=private, index=0)


def admit_hint1(*, private: Path) -> dict:
    return admit_hint_meaning(private=private, index=1)


def verify_hint0(*, private: Path) -> dict:
    return verify_hint_across_git_heads(private=private, index=0)


def verify_hint1(*, private: Path) -> dict:
    return verify_hint_across_git_heads(private=private, index=1)
