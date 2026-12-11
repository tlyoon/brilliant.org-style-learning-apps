"""BSA447: finite reviewed source-proof registry for the unsigned 429 queue.

Task selection and physics are separate from admission. Adding a proof-family
handler requires reviewed source + tests; a previously signed or foreign task
cannot be selected. This registry cannot execute untrusted BSA415 code.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable
import re
from app_generator.validation.section91_formal_physics import (
    _SOURCE_SHA, _CANDIDATE_SHA,
)
from app_generator.validation.full_semantic_proof_queue import (
    _digest as scientific_evidence_digest,
)
_SHA64 = re.compile(r"[0-9a-f]{64}\Z")

from app_generator.validation.bsa447_a107_original_source_prompt import (
    TASK_ID as A107_TASK_ID, KIND as A107_KIND,
    ACTIVITY as A107_ACTIVITY, SURFACE as A107_SURFACE,
    independently_prove_a107_prompt,
    FEEDBACK_TASK_ID, FEEDBACK_SURFACE_SHA, FEEDBACK_SURFACE,
    independently_prove_classification_feedback,
)
from app_generator.validation.section91_classification_hint0_complete_science_proof import (
    TASK_ID as HINT0_TASK_ID, KIND as HINT0_KIND,
    ACTIVITY as HINT0_ACTIVITY, SURFACE as HINT0_SURFACE,
    independently_prove_original_hint0_science,
)

@dataclass(frozen=True)
class SourceProofRule:
    task_id: str
    activity_id: str
    kind: str
    surface_path: str
    verifier: Callable[..., dict]


# Registered code is reviewed in Git; no dynamic import or model-selected
# function names. A107 original-prompt proof is intentionally first.
RULES = (
    SourceProofRule(
        A107_TASK_ID, A107_ACTIVITY, A107_KIND, A107_SURFACE,
        independently_prove_a107_prompt),
    SourceProofRule(
        HINT0_TASK_ID, HINT0_ACTIVITY, HINT0_KIND, HINT0_SURFACE,
        independently_prove_original_hint0_science),
    SourceProofRule(
        FEEDBACK_TASK_ID, A107_ACTIVITY, A107_KIND, FEEDBACK_SURFACE,
        independently_prove_classification_feedback),
)


class SourceProofRegistryHold(ValueError):
    pass


def run_next_source_rule(*, source_queue: dict, source_pdf: Path,
                         candidate_path: Path,
                         rules: tuple[SourceProofRule, ...] = RULES) -> dict:
    """Read original source under one registered proof; never sign science."""
    if (source_queue.get("status") !=
            "BSA411_VERIFIED_SIGNED_EXCLUSION_PENDING_SCIENCE_PROOF"
            or source_queue.get("independentScienceProofStillRequired") is not True
            or source_queue.get("newAcademicAdmissions") != 0
            or source_queue.get("academicAcceptanceAdvanced") is not False
            or not isinstance(source_queue.get("eligibleTasks"), list)
            or type(source_queue.get("signedAcademicCount")) is not int
            or len(source_queue["eligibleTasks"]) !=
                source_queue.get("eligibleNotYetIndependentlyProven")
            or source_queue.get("sourceSha256") != _SOURCE_SHA
            or source_queue.get("pendingAcademicCount") !=
                429 - source_queue["signedAcademicCount"]
            or len(source_queue["eligibleTasks"]) +
                source_queue.get("quarantinedCount", -1) !=
                source_queue.get("pendingAcademicCount")):
        raise SourceProofRegistryHold("BSA447_UNSIGNED_CANONICAL_QUEUE_REQUIRED")
    ids = []
    for row in source_queue["eligibleTasks"]:
        if not isinstance(row, dict) or not isinstance(row.get("taskId"), str):
            raise SourceProofRegistryHold("BSA447_INVALID_SOURCE_TASK_ENTRY")
        ids.append(row["taskId"])
    if len(set(ids)) != len(ids):
        raise SourceProofRegistryHold("BSA447_DUPLICATE_SOURCE_TASK")
    if not isinstance(rules, tuple) or not 1 <= len(rules) <= 32:
        raise SourceProofRegistryHold("BSA447_UNTRUSTED_RULE_REGISTRY")
    seen = set()
    # Validate the ENTIRE reviewed registry before touching any source or
    # invoking a verifier: an early matching entry must not mask a duplicate
    # or untrusted later rule.
    for rule in rules:
        if (not isinstance(rule, SourceProofRule)
                or not callable(rule.verifier)
                or not _SHA64.fullmatch(rule.task_id)
                or rule.task_id in seen):
            raise SourceProofRegistryHold("BSA447_UNREVIEWED_PROOF_RULE")
        seen.add(rule.task_id)
    for rule in rules:
        matched = [r for r in source_queue["eligibleTasks"]
                   if r["taskId"] == rule.task_id]
        if not matched:
            continue
        row, = matched
        if any(row.get(field) != expected for field, expected in (
                ("activityId", rule.activity_id),
                ("kind", rule.kind),
                ("surfacePath", rule.surface_path))):
            raise SourceProofRegistryHold("BSA447_SOURCE_QUEUE_RULE_MISMATCH")
        # This is *review-required* scientific evidence, not code approval or
        # private HMAC acceptance. The immutable original PDF and candidate
        # are reopened by the rule itself.
        result = rule.verifier(
            source_pdf=source_pdf, candidate_path=candidate_path)
        if (result.get("taskId") != rule.task_id
                or result.get("activityId") != rule.activity_id
                or result.get("kind") != rule.kind
                or result.get("surfacePath") != rule.surface_path
                or result.get("surfaceSha256") != row.get("surfaceSha256")
                or result.get("sourceSha256") != source_queue.get("sourceSha256")
                or result.get("candidateSha256") != _CANDIDATE_SHA
                or result.get("newAcademicAdmissions") != 0
                or result.get("academicTaskAccepted") is not False
                or result.get("publicationAuthorized") is not False):
            raise SourceProofRegistryHold("BSA447_PROOF_RULE_NOT_SOURCE_BOUND")
        return {
            "status": "BSA447_REGISTERED_ORIGINAL_SOURCE_PROOF_READY_FOR_REVIEW",
            "taskId": rule.task_id,
            "activityId": rule.activity_id,
            "kind": rule.kind,
            "surfacePath": rule.surface_path,
            "surfaceSha256": result["surfaceSha256"],
            "sourceSha256": result["sourceSha256"],
            "candidateSha256": result["candidateSha256"],
            "sourceProofStatus": result["status"],
            "sourceProofReceiptBodySha256": scientific_evidence_digest(result),
            "proofEvidence": result,
            "requiresIndependentAcademicReview": True,
            "newAcademicAdmissions": 0,
            "publicationAuthorized": False,
        }
    return {
        "status": "BSA447_NO_REGISTERED_SOURCE_PROOF_RULE_FOR_ELIGIBLE_TASK",
        "eligibleRemaining": len(ids),
        "registeredRules": len(rules),
        "newAcademicAdmissions": 0,
        "publicationAuthorized": False,
    }
