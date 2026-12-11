"""BSA450: verify detached, source-scoped review and admission authorities.

This is a verifier / admission-intent consumer, NEVER a scientific reviewer or
HMAC signer. It cannot produce reviewer signatures or accept a model's own
assertion as independent approval. The trusted public-key roster MUST be loaded
from a separately authenticated owner-managed location, not from an artifact.
"""
from __future__ import annotations

from hashlib import sha256
import json
import re
from typing import Mapping

from app_generator.validation.bsa447_completion_first_decision import completion_scope

SHA64 = re.compile(r"[0-9a-f]{64}\Z")
SHA40 = re.compile(r"[0-9a-f]{40}\Z")
IDENTITY = re.compile(r"[A-Za-z0-9_.@:-]{3,128}\Z")
ROLES = ("science", "code", "owner")
STATUSES = {
    "science": "BSA450_INDEPENDENT_ORIGINAL_SOURCE_REVIEW",
    "code": "BSA450_EXACT_CODE_HEAD_APPROVAL",
    "owner": "BSA450_EXACT_TASK_ACADEMIC_AUTHORIZATION",
}
SCIENCE_ASSERTIONS = {
    "originalPdfIndependentlyOpened": True,
    "frozenCandidateIndependentlyOpened": True,
    "originalPassageChecked": True,
    "negativePhysicsCasesChecked": True,
    "trilingualSemanticEquivalenceChecked": {"en": True, "ms": True, "zh": True},
    "academicProofSignedByReviewer": False,
}
CODE_ASSERTIONS = {
    "exactHeadPushCiVerified": True,
    "exactHeadPullRequestCiVerified": True,
    "protectedCoreReviewOrExactHeadOwnerExceptionVerified": True,
}
OWNER_ASSERTIONS = {
    "exactTaskAdmissionAuthorized": True,
    "externalHmacSignerRequired": True,
    "studentPublicationAuthorized": False,
    "modelWorkerMayReadSignerCredentials": False,
}


class ReviewAdmissionHold(ValueError):
    """Missing, invalid or non-independent evidence is a blocking state."""


def canonical_bytes(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")


def _sha(value: object) -> str:
    return sha256(canonical_bytes(value)).hexdigest()


def _hex64(value: object) -> bool:
    return isinstance(value, str) and SHA64.fullmatch(value) is not None


def _identity(value: object) -> bool:
    return isinstance(value, str) and IDENTITY.fullmatch(value) is not None


def admission_subject(*, source_sha: str, candidate_sha: str, task_id: str,
                      evidence_sha: str, source_passage_sha: str,
                      signed_before: int, reviewed_code_head: str) -> dict:
    """Stable academic scope, bound to separately reviewed exact Git head."""
    if (not all(_hex64(s) for s in
                (source_sha, candidate_sha, task_id, evidence_sha, source_passage_sha))
            or type(signed_before) is not int or not 0 <= signed_before < 429
            or not isinstance(reviewed_code_head, str)
            or SHA40.fullmatch(reviewed_code_head) is None):
        raise ReviewAdmissionHold("BSA450_UNTRUSTED_SUBJECT_IDENTITY")
    return {
        "schemaVersion": 1,
        "sourceSha256": source_sha,
        "candidateSha256": candidate_sha,
        "canonicalTaskId": task_id,
        "sourceProofEvidenceSha256": evidence_sha,
        "originalPdfPassageSha256": source_passage_sha,
        "signedBefore": signed_before,
        "signedAfterRequested": signed_before + 1,
        "reviewedCodeHead": reviewed_code_head,
        "completionScope": completion_scope(
            source_sha=source_sha, candidate_sha=candidate_sha,
            task_id=task_id, signed_before=signed_before),
        "publicationAuthorized": False,
    }


def _verify_detached_signature(body: dict, signature_hex: object,
                               public_key_hex: object) -> None:
    if (not isinstance(signature_hex, str)
        or not isinstance(public_key_hex, str)
        or re.fullmatch(r"[0-9a-f]{128}", signature_hex) is None
        or re.fullmatch(r"[0-9a-f]{64}", public_key_hex) is None):
        raise ReviewAdmissionHold("BSA450_INVALID_DETACHED_SIGNATURE_OR_TRUSTED_KEY")
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        from cryptography.exceptions import InvalidSignature
    except ImportError as exc:
        raise ReviewAdmissionHold("BSA450_ED25519_VERIFIER_DEPENDENCY_UNAVAILABLE") from exc
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(public_key_hex)).verify(
            bytes.fromhex(signature_hex), canonical_bytes(body))
    except (InvalidSignature, ValueError, TypeError) as exc:
        raise ReviewAdmissionHold("BSA450_DETACHED_SIGNATURE_NOT_AUTHENTIC") from exc


def verify_authority(*, signed: dict, role: str, subject: dict,
                     trusted_public_keys: Mapping[str, Mapping[str, str]],
                     source_producer_id: str) -> dict:
    """Trust only a pinned external Ed25519 authority, not signed JSON flags.

    A purported attestation is insufficient unless a *separate* authority
    signed the exact source/candidate/task/proof/head scope. The science
    reviewer must not be the proposal author.
    """
    if role not in ROLES or not _identity(source_producer_id):
        raise ReviewAdmissionHold("BSA450_UNRECOGNIZED_ROLE_OR_PRODUCER")
    if not isinstance(signed, dict) or set(signed) != {"body", "signatureHex"}:
        raise ReviewAdmissionHold("BSA450_MALFORMED_AUTHORITY_ENVELOPE")
    body = signed["body"]
    if (not isinstance(body, dict) or
        set(body) != {"schemaVersion", "status", "role", "actorId",
                      "sourceProducerId", "subject", "assertions"} or
        body["schemaVersion"] != 1 or
        body["status"] != STATUSES[role] or body["role"] != role or
        body["subject"] != subject or
        body["sourceProducerId"] != source_producer_id):
        raise ReviewAdmissionHold("BSA450_AUTHORITY_SCOPE_OR_SCHEMA_CHANGED")
    actor = body["actorId"]
    if not _identity(actor) or (role == "science" and actor == source_producer_id):
        raise ReviewAdmissionHold("BSA450_SELF_REVIEW_OR_UNKNOWN_ACTOR")
    required = {"science": SCIENCE_ASSERTIONS,
                "code": CODE_ASSERTIONS,
                "owner": OWNER_ASSERTIONS}[role]
    if body["assertions"] != required:
        raise ReviewAdmissionHold("BSA450_INCOMPLETE_AUTHORITY_FINDINGS")
    if not isinstance(trusted_public_keys, Mapping) or not trusted_public_keys:
        raise ReviewAdmissionHold("BSA450_NO_EXTERNAL_TRUST_ROSTER")
    keys = trusted_public_keys.get(role)
    if not isinstance(keys, Mapping) or actor not in keys:
        raise ReviewAdmissionHold("BSA450_ACTOR_NOT_PREAUTHORIZED_FOR_ROLE")
    _verify_detached_signature(body, signed["signatureHex"], keys[actor])
    return {"actorId": actor, "role": role, "signatureSha256": _sha(signed),
            "publicKeyHex": keys[actor]}


def verify_admission_packet(*, subject: dict, signed_authorities: dict,
                            trusted_public_keys: Mapping[str, Mapping[str, str]],
                            source_producer_id: str) -> dict:
    """Produce review-gated intent, not an academic signature or count gain.

    A separately authorized offline signer MUST reopen the real A106 private
    HMAC predecessor, independently verify this exact intent and Git CI, sign
    at most once, and independently re-open the new cumulative 429-task roster.
    This method has no signer API, key read, subprocess, browser or network.
    """
    if (not isinstance(signed_authorities, dict) or set(signed_authorities) != set(ROLES)
        or not isinstance(subject, dict)
        or subject.get("schemaVersion") != 1
        or subject.get("publicationAuthorized") is not False
        or set(subject) != {
            "schemaVersion", "sourceSha256", "candidateSha256", "canonicalTaskId",
            "sourceProofEvidenceSha256", "originalPdfPassageSha256",
            "signedBefore", "signedAfterRequested", "reviewedCodeHead",
            "completionScope", "publicationAuthorized"}):
        raise ReviewAdmissionHold("BSA450_UNTRUSTED_OR_INCOMPLETE_INTENT")
    expected = admission_subject(
        source_sha=subject["sourceSha256"],
        candidate_sha=subject["candidateSha256"],
        task_id=subject["canonicalTaskId"],
        evidence_sha=subject["sourceProofEvidenceSha256"],
        source_passage_sha=subject["originalPdfPassageSha256"],
        signed_before=subject["signedBefore"],
        reviewed_code_head=subject["reviewedCodeHead"])
    if subject != expected:
        raise ReviewAdmissionHold("BSA450_TAMPERED_ACADEMIC_COMPLETION_SCOPE")
    checked = {
        role: verify_authority(
            signed=signed_authorities[role], role=role, subject=subject,
            trusted_public_keys=trusted_public_keys,
            source_producer_id=source_producer_id)
        for role in ROLES
    }
    if len({v["actorId"] for v in checked.values()}) != len(ROLES):
        raise ReviewAdmissionHold("BSA450_AUTHORITY_ACTORS_NOT_SEPARATED")
    if len({v["publicKeyHex"] for v in checked.values()}) != len(ROLES):
        raise ReviewAdmissionHold("BSA450_AUTHORITY_KEYS_NOT_SEPARATED")
    return {
        "status": "BSA450_THREE_AUTHORITIES_VERIFIED_SIGNER_STILL_REQUIRED",
        "completionScope": subject["completionScope"],
        "reviewedCodeHead": subject["reviewedCodeHead"],
        "canonicalTaskId": subject["canonicalTaskId"],
        "signedBefore": subject["signedBefore"],
        "signedAfterRequested": subject["signedAfterRequested"],
        "authorityReceiptSha256": {role: checked[role]["signatureSha256"] for role in ROLES},
        "admissionIntentSha256": _sha({"subject": subject,
                                      "authorityDigests": {
                                          role: checked[role]["signatureSha256"]
                                          for role in ROLES}}),
        "independentPrivatePredecessorReadbackRequired": True,
        "externalSignOnceHmacRequired": True,
        "independentPostSignReadbackRequired": True,
        "academicAcceptedByThisVerifier": False,
        "newAcademicAdmissions": 0,
        "publicationAuthorized": False,
    }
