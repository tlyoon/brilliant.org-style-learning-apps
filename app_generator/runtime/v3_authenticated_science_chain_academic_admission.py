"""BSA454: owner-authenticated, source-bound science chain (verification only).

Existing BSA421 integritySha256 is an unkeyed checksum, not HMAC.
A genuine independent science-review signature and a different owner
academic-signing identity are required before accepting any new task.
No keys are generated, no credentials are read, and this module NEVER
signs or admits new science itself. A valid external signature binds
the historical 106 IDs as a signed predecessor without rewriting them.
"""
from __future__ import annotations

from hashlib import sha256
import re
from typing import Mapping, Sequence

from app_generator.validation.bsa450_detached_review_admission import (
    admission_subject, canonical_bytes, verify_authority,
    _verify_detached_signature, ReviewAdmissionHold,
)

SOURCE_SHA = "cdbea066436ace273b94aedc2eb1b22f94d0fd5b0b3f810d6bfc27469a5e7b50"
CANDIDATE_SHA = "454715ec1a3e23ce19099d4f1ed56babb1de3c8561473b9072c6e01ffbae9c38"
BASE_COUNT = 106
TOTAL = 429
_SHA = re.compile(r"[0-9a-f]{64}\Z")
_HEAD = re.compile(r"[0-9a-f]{40}\Z")
OWNER_STATUS = "BSA454_OWNER_EXTERNALLY_SIGNED_ACADEMIC_TASK"
FRONTIER_STATUS = "BSA454_CRYPTOGRAPHICALLY_AUTHENTICATED_ACADEMIC_FRONTIER"


class AcademicAuthenticationHold(ReviewAdmissionHold):
    """Blocking state; never substitute a local checksum for an authority."""


def digest(obj: object) -> str:
    return sha256(canonical_bytes(obj)).hexdigest()


def _valid_ids(ids: Sequence[str], count: int) -> bool:
    return (isinstance(ids, (tuple, list))
            and len(ids) == count
            and all(isinstance(x, str) and _SHA.fullmatch(x) for x in ids)
            and len(set(ids)) == count)


def owner_signing_payload(*, subject: dict, reviewer_envelope: dict,
                          prior_digest: str, prior_ids: list[str]) -> dict:
    """Public signable request; ONLY external owner signer can sign it."""
    if (not isinstance(prior_digest, str)
            or _SHA.fullmatch(prior_digest) is None
            or len(prior_ids) != subject["signedBefore"]
            or subject["canonicalTaskId"] in prior_ids):
        raise AcademicAuthenticationHold("BSA454_PREDECESSOR_IDENTITY_CHANGED")
    return {
        "schemaVersion": 1,
        "status": OWNER_STATUS,
        "subject": subject,
        "scienceReviewSha256": digest(reviewer_envelope),
        "priorAuthenticatedReceiptSha256": prior_digest,
        "priorAcceptedIdsSha256": digest(prior_ids),
        "newAcademicAdmissionCount": 1,
        "cumulativeAccepted": subject["signedAfterRequested"],
        "publicationAuthorized": False,
    }


def verify_science_chain(
    *, historical_106_ids: Sequence[str],
    canonical_429_ids: Sequence[str],
    externally_signed_receipts: Sequence[dict],
    trusted_science_keys: Mapping[str, str],
    trusted_owner_public_key: str,
    source_producer_id: str,
    real_ci_approved_code_heads: Sequence[str],
    source_sha256: str = SOURCE_SHA,
    candidate_sha256: str = CANDIDATE_SHA,
) -> dict:
    """Verify detached reviewer and owner signatures for contiguous 107+.

    Trusted public keys and independently observed CI heads MUST be read
    from a trusted owner/protected Git source, NEVER from receipt payload.
    This read-only method has no signing credentials or network/browser.
    """
    if (source_sha256 != SOURCE_SHA or candidate_sha256 != CANDIDATE_SHA
            or not _valid_ids(historical_106_ids, BASE_COUNT)
            or not _valid_ids(canonical_429_ids, TOTAL)
            or not set(historical_106_ids).issubset(set(canonical_429_ids))):
        raise AcademicAuthenticationHold("BSA454_ORIGINAL_429_AND_106_IDS_REQUIRED")
    if (not isinstance(externally_signed_receipts, (list, tuple))
            or len(externally_signed_receipts) > TOTAL - BASE_COUNT
            or not isinstance(trusted_science_keys, Mapping)
            or not isinstance(trusted_owner_public_key, str)
            or _SHA.fullmatch(trusted_owner_public_key) is None
            or not isinstance(real_ci_approved_code_heads, (list, tuple, set))
            or any(not isinstance(h, str) or _HEAD.fullmatch(h) is None
                   for h in real_ci_approved_code_heads)):
        raise AcademicAuthenticationHold("BSA454_EXTERNAL_TRUST_NOT_PROVISIONED")
    approved_heads = set(real_ci_approved_code_heads)
    accepted = list(historical_106_ids)
    known = set(canonical_429_ids)
    prior = digest({
        "historicalTaskIds": accepted,
        "historicalCount": BASE_COUNT,
        "sourceSha256": SOURCE_SHA,
        "candidateSha256": CANDIDATE_SHA,
    })
    reviewers = set()
    for count, record in enumerate(externally_signed_receipts, BASE_COUNT + 1):
        if (not isinstance(record, dict)
                or set(record) != {"subject", "scienceReview", "ownerSignatureHex"}
                or not isinstance(record["subject"], dict)):
            raise AcademicAuthenticationHold("BSA454_MALFORMED_EXTERNAL_RECEIPT")
        subject = record["subject"]
        try:
            expected = admission_subject(
                source_sha=subject["sourceSha256"],
                candidate_sha=subject["candidateSha256"],
                task_id=subject["canonicalTaskId"],
                evidence_sha=subject["sourceProofEvidenceSha256"],
                source_passage_sha=subject["originalPdfPassageSha256"],
                signed_before=subject["signedBefore"],
                reviewed_code_head=subject["reviewedCodeHead"])
        except (KeyError, TypeError, ReviewAdmissionHold) as exc:
            raise AcademicAuthenticationHold("BSA454_BAD_SOURCE_SUBJECT") from exc
        task = subject["canonicalTaskId"]
        if (subject != expected
                or subject["sourceSha256"] != SOURCE_SHA
                or subject["candidateSha256"] != CANDIDATE_SHA
                or subject["signedBefore"] != count - 1
                or subject["signedAfterRequested"] != count
                or subject["reviewedCodeHead"] not in approved_heads
                or task not in known or task in accepted):
            raise AcademicAuthenticationHold("BSA454_WRONG_TASK_COUNT_OR_CODE_HEAD")
        try:
            reviewer = verify_authority(
                signed=record["scienceReview"], role="science",
                subject=subject,
                trusted_public_keys={"science": trusted_science_keys},
                source_producer_id=source_producer_id)
        except ReviewAdmissionHold as exc:
            raise AcademicAuthenticationHold("BSA454_INDEPENDENT_REVIEW_INVALID") from exc
        if reviewer["publicKeyHex"] == trusted_owner_public_key:
            raise AcademicAuthenticationHold("BSA454_OWNER_AND_REVIEWER_IDENTICAL_KEY")
        payload = owner_signing_payload(
            subject=subject, reviewer_envelope=record["scienceReview"],
            prior_digest=prior, prior_ids=accepted)
        try:
            _verify_detached_signature(payload, record["ownerSignatureHex"],
                                       trusted_owner_public_key)
        except ReviewAdmissionHold as exc:
            raise AcademicAuthenticationHold("BSA454_OWNER_SIGNATURE_INVALID") from exc
        accepted.append(task)
        prior = digest(record)
        reviewers.add(reviewer["actorId"])
    return {
        "status": (FRONTIER_STATUS if externally_signed_receipts else
                   "BSA454_NO_EXTERNAL_SIGNATURE_HISTORICAL_106_ONLY"),
        "independentlyAcceptedAcademicTasks": len(accepted),
        "fullAcademicTasksStillOpen": TOTAL - len(accepted),
        "acceptedAcademicTaskIds": accepted,
        "ownerAuthenticatedNewTaskCount": len(externally_signed_receipts),
        "historical106PreviouslyChecksumOnly": True,
        "independentReviewerCount": len(reviewers),
        "lastAuthenticatedReceiptSha256": prior if externally_signed_receipts else None,
        "newAcademicAdmissionsByThisVerifier": 0,
        "publicationAuthorized": False,
    }
