"""BSA451: bind external review to re-opened original Serway + signed A106.

This adapter is READ ONLY. It does not create an independent reviewer,
authenticate a GitHub event, hold any private keys or invoke an HMAC signer.
A detached external science/code/owner attestation must be separately
provisioned before a signer may consider the resulting *intent*.
"""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path

from app_generator.validation.bsa450_detached_review_admission import (
    ReviewAdmissionHold, admission_subject, verify_admission_packet,
)
from app_generator.validation.bsa450_original_a107_source_recheck import (
    recheck_original_a107, SOURCE_SHA, CANDIDATE_SHA, TASK_ID,
)
from app_generator.validation.bsa447_a107_original_source_prompt import (
    independently_prove_a107_prompt,
)
from scripts.bosla_bsa411_unsigned_science_preflight import (
    independently_reopen_latest_signed_stage,
)

EXPECTED_SOURCE_PROOF = "8ffce762c7cf333234e3ffc5ae0d47c6fbbb8249dc169bf955bf6a987bd66b53"
PREDECESSOR_COUNT = 106


def _reopen_signed_a106(private: Path) -> dict:
    """Read actual owner's HMAC-backed frontier; fail closed if not A106."""
    if private.is_symlink() or not private.is_dir():
        raise ReviewAdmissionHold("BSA451_UNSAFE_PRIVATE_PREDECESSOR_ROOT")
    original = independently_reopen_latest_signed_stage(private)
    stage = original.get("stage")
    if (original.get("verifiedCount") != PREDECESSOR_COUNT
            or not isinstance(stage, dict)
            or stage.get("independentlyAcceptedAcademicTasks") != PREDECESSOR_COUNT):
        raise ReviewAdmissionHold("BSA451_GENUINE_SIGNED_A106_REQUIRED")
    ids = stage.get("acceptedAcademicTaskIds")
    if (not isinstance(ids, list) or len(ids) != PREDECESSOR_COUNT
            or len(set(ids)) != PREDECESSOR_COUNT
            or TASK_ID in ids or
            stage.get("fullAcademicTasksStillOpen") != 323
            or stage.get("publicationAuthorized") is not False):
        raise ReviewAdmissionHold("BSA451_PREDECESSOR_ACCEPTED_TASK_ROSTER_CHANGED")
    return {
        "verifiedCount": PREDECESSOR_COUNT,
        "ownerProofHead": original["sourceHead"],
        "acceptedIds": tuple(ids),
    }


def real_a107_review_subject(*, source_pdf: Path, candidate: Path,
                             private: Path, reviewed_code_head: str) -> dict:
    """Freshly re-read signed frontier AND two source-proof implementations."""
    before = _reopen_signed_a106(private)
    second = recheck_original_a107(source_pdf=source_pdf,
                                   frozen_candidate=candidate)
    first = independently_prove_a107_prompt(
        source_pdf=source_pdf, candidate_path=candidate)
    if (second.get("canonicalTaskId") != TASK_ID
            or second.get("sourceSha256") != SOURCE_SHA
            or second.get("candidateSha256") != CANDIDATE_SHA
            or second.get("authoritativeIndependentReviewerAttestationPresent") is not False
            or second.get("academicTaskAccepted") is not False
            or first.get("taskId") != TASK_ID
            or first.get("sourceEvidenceSha256") != EXPECTED_SOURCE_PROOF
            or first.get("originalPassageSha256") !=
               second.get("originalPdfPassageSha256")
            or first.get("academicTaskAccepted") is not False
            or first.get("academicHmacReceiptPresent") is not False):
        raise ReviewAdmissionHold("BSA451_INDEPENDENT_RECHECK_OR_SOURCE_PROOF_MISMATCH")
    # Detect changed source or signed stage across the multi-file recheck.
    after = _reopen_signed_a106(private)
    if before != after:
        raise ReviewAdmissionHold("BSA451_SIGNED_PREDECESSOR_CHANGED_DURING_REVIEW")
    if (sha256(source_pdf.read_bytes()).hexdigest() != SOURCE_SHA
            or sha256(candidate.read_bytes()).hexdigest() != CANDIDATE_SHA):
        raise ReviewAdmissionHold("BSA451_SOURCE_CHANGED_DURING_REVIEW")
    return admission_subject(
        source_sha=SOURCE_SHA, candidate_sha=CANDIDATE_SHA,
        task_id=TASK_ID, evidence_sha=EXPECTED_SOURCE_PROOF,
        source_passage_sha=second["originalPdfPassageSha256"],
        signed_before=PREDECESSOR_COUNT,
        reviewed_code_head=reviewed_code_head)


def consume_a107_external_authorities(*, source_pdf: Path, candidate: Path,
                                       private: Path, reviewed_code_head: str,
                                       signed_authorities: dict,
                                       trusted_public_keys: dict,
                                       source_producer_id: str) -> dict:
    """Verify all detached approvals, then re-open private 106 stage AGAIN.

    The result is an unsigned sign-once INTENT, never an actual HMAC
    receipt. Separate trusted signer + post-sign independent HMAC roster
    verifier are mandatory prior to incrementing the 429-task frontier.
    """
    subject = real_a107_review_subject(
        source_pdf=source_pdf, candidate=candidate, private=private,
        reviewed_code_head=reviewed_code_head)
    result = verify_admission_packet(
        subject=subject, signed_authorities=signed_authorities,
        trusted_public_keys=trusted_public_keys,
        source_producer_id=source_producer_id)
    if _reopen_signed_a106(private)["verifiedCount"] != PREDECESSOR_COUNT:
        raise ReviewAdmissionHold("BSA451_SIGNED_PREDECESSOR_STALE_AFTER_REVIEW")
    return {
        **result,
        "status": "BSA451_AUTHENTIC_ORIGINAL_SOURCE_AND_EXTERNAL_AUTHORITIES_VERIFIED_UNSIGNED",
        "originalSourceReopened": True,
        "signedA106IndependentlyReopened": True,
        "newAcademicAdmissions": 0,
        "academicAcceptedByThisConsumer": False,
        "externalSignOnceHmacRequired": True,
        "independentPostSignReadbackRequired": True,
        "publicationAuthorized": False,
    }
