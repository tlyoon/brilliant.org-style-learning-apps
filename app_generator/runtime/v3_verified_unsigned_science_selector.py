"""BSA411: reject already accepted academic task IDs before code authoring.

Read-only, source-pinned queue subtraction. A matching signed source receipt is
required; queue hashes, mock acceptance and prereq labels cannot admit science.
This selects future *review-required* tasks and NEVER signs or publishes them.
"""
from __future__ import annotations

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from app_generator.runtime.v3_incremental_signed_science_progress import (
    TOTAL, validate_independent_stage,
)
from app_generator.validation.full_semantic_proof_queue import (
    SHA, plan_full_semantic_proofs, verify_semantic_queue,
)
from app_generator.validation.section91_formal_physics import (
    _SOURCE_SHA, _CANDIDATE_SHA,
)

# Known original frozen V20 conflict: third-law prerequisite ID paired with
# an EN/MS/ZH second-law derivation. It is a source-review hold, not a fix.
_QUARANTINE = {
    ("act-int-09-mechanics-models-match", "prerequisiteRecovery/prompt"),
    # BSA424: genuine ORIGINAL instructor Serway §9.1 p.212 expressly
    # requires two EQUAL-MASS particles for cancellation at equal and
    # opposite speeds. Frozen V20 A107 explanation omits equal mass in
    # English, Malay AND Chinese, so unequal masses give net momentum.
    # Keep canonical task unsigned/review-required while other eligible
    # source-grounded tasks continue. Do NOT alter frozen input silently.
    ("act-int-01-scalar-vs-vector-class", "explanation"),
}
_ORDER = {
    "COMPLETE_SCIENTIFIC_MEANING": 0,
    "TRILINGUAL_MEANING_EQUIVALENCE": 1,
    "ORIGINAL_SOURCE_FIDELITY": 2,
    "MCQ_DISTRACTOR_SCIENCE": 3,
    "RENDERED_DIAGRAM_SCIENCE": 4,
    "VISUAL_COVERAGE_NEEDS_SOURCE": 5,
}


def select_unsigned_science_tasks(*, package: dict, source_sha: str,
                                  verified_stage: dict, current_head: str,
                                  expected_task_count: int = 429,
                                  requested_task_ids: tuple[str, ...] = ()) -> dict:
    """Pure checked pre-author filter over a fully regenerated canonical queue.

    verified_stage must be the result of an *executed independent* original-
    source and signed-receipt verifier, not a stored monitor count.
    """
    count = verified_stage.get("independentlyAcceptedAcademicTasks")
    if type(count) is not int:
        raise ValueError("BSA411_INDEPENDENT_SIGNED_COUNT_REQUIRED")
    if (not isinstance(verified_stage.get("status"), str)
            or not verified_stage["status"].startswith("BSA")
            or any(token in verified_stage["status"] for token in (
                "_NOT_", "_UNVERIFIED", "_PENDING", "_FAKE"))):
        raise ValueError("BSA411_NOT_A_COMPLETED_SIGNED_VERIFIER_RESULT")
    validate_independent_stage(
        result=verified_stage, head=current_head, expected_count=count)
    queue = plan_full_semantic_proofs(
        package=package, source_sha256=source_sha)
    verify_semantic_queue(
        package=package, source_sha256=source_sha, queue=queue)
    if (source_sha != _SOURCE_SHA
            or queue["taskCount"] != expected_task_count
            or not 0 < count <= queue["taskCount"]
            or type(expected_task_count) is not int
            or count != len(verified_stage["acceptedAcademicTaskIds"])):
        raise ValueError("BSA411_WRONG_SOURCE_OR_CANONICAL_TASK_QUEUE")
    all_ids = {t["taskId"] for t in queue["tasks"]}
    accepted = set(verified_stage["acceptedAcademicTaskIds"])
    if (not accepted.issubset(all_ids)
            or any(t["status"] != "REVIEW_REQUIRED" for t in queue["tasks"])
            or len(all_ids) != expected_task_count):
        raise ValueError("BSA411_SIGNED_IDS_OR_TASK_ROSTER_MISMATCH")
    unfinished = [t for t in queue["tasks"] if t["taskId"] not in accepted]
    quarantined = [t for t in unfinished
                   if (t["activityId"], t["surfacePath"]) in _QUARANTINE]
    eligible = [t for t in unfinished
                if (t["activityId"], t["surfacePath"]) not in _QUARANTINE]
    eligible.sort(key=lambda t: (
        _ORDER.get(t["kind"], 99), t["activityId"], t["surfacePath"]))
    allowed = {t["taskId"] for t in eligible}
    for task_id in requested_task_ids:
        if not isinstance(task_id, str) or not SHA.fullmatch(task_id):
            raise ValueError("BSA411_INVALID_REQUESTED_TASK_ID")
        if task_id in accepted:
            raise ValueError("BSA411_ALREADY_SIGNED_TASK_RESELECTED")
        if task_id not in allowed:
            raise ValueError("BSA411_QUARANTINED_OR_UNKNOWN_TASK_NOT_ELIGIBLE")
    if (len(unfinished) != expected_task_count - count
            or len(eligible) + len(quarantined) != len(unfinished)):
        raise ValueError("BSA411_SCIENTIFIC_FRONTIER_ACCOUNTING_INVALID")

    def summary(t):
        return {key: t[key] for key in (
            "taskId", "activityId", "kind", "surfacePath", "surfaceSha256")}

    return {
        "status": "BSA411_VERIFIED_SIGNED_EXCLUSION_PENDING_SCIENCE_PROOF",
        "sourceSha256": source_sha,
        "frozenPackageSha256": queue["packageSha256"],
        "signedAcademicCount": count,
        "pendingAcademicCount": len(unfinished),
        "eligibleNotYetIndependentlyProven": len(eligible),
        "quarantinedCount": len(quarantined),
        "excludedAlreadySigned": len(accepted),
        "pendingByKind": dict(Counter(t["kind"] for t in unfinished)),
        "firstEligible": [summary(t) for t in eligible[:12]],
        # BSA426: expose the complete SOURCE-VERIFIED eligible roster so an
        # exhausted model-proposal lane cannot starve task 13 onward. These
        # records are NOT accepted academic science or an approval to sign.
        "eligibleTasks": [summary(t) for t in eligible],
        "quarantined": [summary(t) for t in quarantined],
        "requestedEligibleIds": list(requested_task_ids),
        "alreadySignedTaskIdsSha256": sha256(json.dumps(
            sorted(accepted), separators=(",", ":")).encode("utf8")).hexdigest(),
        "independentScienceProofStillRequired": True,
        "academicAcceptanceAdvanced": False,
        "newAcademicAdmissions": 0,
        "newProviderCalls": 0,
        "publicationAuthorized": False,
    }


def select_original_serway_unsigned_tasks(*, source_pdf: Path,
                                         candidate_path: Path,
                                         verified_stage: dict,
                                         current_head: str,
                                         requested_task_ids: tuple[str, ...] = ()) -> dict:
    """Owner-only readback; neither external provider nor admission call."""
    if (not source_pdf.is_file() or not candidate_path.is_file()
            or source_pdf.is_symlink() or candidate_path.is_symlink()
            or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA):
        raise ValueError("BSA411_ORIGINAL_INSTRUCTOR_SOURCE_NOT_VERIFIED")
    package = json.loads(candidate_path.read_bytes())
    if not isinstance(package, dict):
        raise ValueError("BSA411_INVALID_FROZEN_PACKAGE")
    return select_unsigned_science_tasks(
        package=package, source_sha=_SOURCE_SHA,
        verified_stage=verified_stage, current_head=current_head,
        requested_task_ids=requested_task_ids)
