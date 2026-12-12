"""BSA463: safe, idempotent handoff when a genuine reviewer is absent.

This prepares a precise *owner action*, not a reviewer, private key, academic
approval, sign-once, new provider call, or publication. BSA461 calls this
during the ordinary BSA400 cycle after source and A106 verification.
"""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import re
import tempfile

TRIGGER = "BSA459_INDEPENDENT_REVIEWER_NOT_PROVISIONED"

_HEX40 = re.compile(r"[0-9a-f]{40}\Z")
_HEX64 = re.compile(r"[0-9a-f]{64}\Z")


class AuthorityHandoffHold(ValueError):
    """Unverifiable input or unsafe/tampered private handoff."""


def _canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")


def _hash_file(path: Path) -> str:
    if path.is_symlink() or not path.is_file() or not 0 < path.stat().st_size <= 20000:
        raise AuthorityHandoffHold("BSA463_UNSAFE_OR_MISSING_SOURCE_REQUEST")
    return sha256(path.read_bytes()).hexdigest()


def prepare(*, state_dir: Path, request_path: Path, request_sha256: str,
            subject: dict, source_producer_id: str,
            reviewer_provisioned: bool) -> dict:
    """Prepare one immutable authority-enrollment handoff for exact A107."""
    if reviewer_provisioned is not False:
        raise AuthorityHandoffHold("BSA463_REVIEWER_IS_NOT_ABSENT")
    if (not isinstance(request_sha256, str) or not _HEX64.fullmatch(request_sha256)
            or not isinstance(source_producer_id, str)
            or source_producer_id != "bsa415-noncodex-browser"):
        raise AuthorityHandoffHold("BSA463_UNTRUSTED_REQUEST_OR_PRODUCER")
    if (not isinstance(subject, dict)
            or subject.get("schemaVersion") != 1
            or subject.get("signedBefore") != 106
            or type(subject.get("signedBefore")) is not int
            or subject.get("signedAfterRequested") != 107
            or subject.get("publicationAuthorized") is not False
            or not all(isinstance(subject.get(k), str)
                       and _HEX64.fullmatch(subject[k]) for k in (
                "sourceSha256", "candidateSha256", "canonicalTaskId",
                "sourceProofEvidenceSha256", "originalPdfPassageSha256"))
            or not isinstance(subject.get("reviewedCodeHead"), str)
            or not _HEX40.fullmatch(subject["reviewedCodeHead"])):
        raise AuthorityHandoffHold("BSA463_INVALID_SOURCE_BOUND_SUBJECT")
    if _hash_file(request_path) != request_sha256:
        raise AuthorityHandoffHold("BSA463_REVIEW_REQUEST_HASH_MISMATCH")
    try:
        packet = json.loads(request_path.read_text(encoding="ascii"))
    except (ValueError, UnicodeError, OSError) as exc:
        raise AuthorityHandoffHold("BSA463_REVIEW_REQUEST_UNREADABLE") from exc
    if (not isinstance(packet, dict)
            or packet.get("kind") != "BSA461_UNADMITTED_PRIVATE_A107_EXTERNAL_REVIEW_REQUEST"
            or packet.get("subject") != subject
            or packet.get("producer") != source_producer_id
            or packet.get("newAcademicAdmissions") != 0
            or packet.get("studentPublicationAuthorized") is not False
            or packet.get("modelOrReviewerApprovalClaimed") is not False):
        raise AuthorityHandoffHold("BSA463_REVIEW_PACKET_NOT_SOURCE_BOUND")
    action = {
        "schemaVersion": 1,
        "kind": "BSA463_OWNER_REVIEW_AUTHORITY_ACTIVATION_HANDOFF",
        "phase": "AWAIT_GENUINE_INDEPENDENT_REVIEWER_PROVISIONING",
        "canonicalTaskId": subject["canonicalTaskId"],
        "sourceSha256": subject["sourceSha256"],
        "candidateSha256": subject["candidateSha256"],
        "sourceProofEvidenceSha256": subject["sourceProofEvidenceSha256"],
        "reviewedCodeHead": subject["reviewedCodeHead"],
        "acceptedScientificBefore": 106,
        "reviewRequestSha256": request_sha256,
        "reviewerMustDifferFromSourceProducer": source_producer_id,
        "trustRosterPath": "docs/bosla_bsa459_authorized_reviewer_roster.json",
        "trustRosterPinPath": "docs/bosla_bsa459_authorized_reviewer_pin.json",
        "trustedKeyFormat": "external_ed25519_public_key_hex_64",
        "reviewerOnboardingRoute": "OWNER_APPROVED_EXACT_HEAD_PROTECTED_TRUST_PR",
        "reviewerEvidenceRoute": "AUTHENTIC_DETACHED_ORIGINAL_PDF_TRILINGUAL_REVIEW",
        "signedReviewReceiptName": "signed-review-" + subject["canonicalTaskId"] + ".json",
        "ownerPrivateSignOnceRoute": "SEPARATE_PROTECTED_OWNER_SIGNER_AFTER_AUTHENTIC_REVIEW",
        "followUp": "INDEPENDENT_CANONICAL_429_TASK_RECEIPT_READBACK",
        "externalDeliveryPerformed": False,
        "reviewerIdentityGenerated": False,
        "reviewerApprovalClaimed": False,
        "privateSignerCreatedOrUsed": False,
        "reviewerKeyIncluded": False,
        "privateCredentialsIncluded": False,
        "sourceTextIncluded": False,
        "newAcademicAdmissions": 0,
        "studentPublicationAuthorized": False,
        "nextAuthorizedAction": "ONBOARD_REAL_NON_AUTHOR_REVIEWER_AND_PROTECT_PUBLIC_KEY",
    }
    encoded = _canonical(action)
    digest = sha256(encoded).hexdigest()
    if state_dir.is_symlink() or state_dir.parent.is_symlink():
        raise AuthorityHandoffHold("BSA463_UNSAFE_PRIVATE_HANDOFF_DIRECTORY")
    state_dir.mkdir(parents=True, exist_ok=True)
    target = state_dir / ("authority-handoff-" + digest + ".json")
    if target.exists() or target.is_symlink():
        if _hash_file(target) != digest:
            raise AuthorityHandoffHold("BSA463_TAMPERED_OWNER_ACTION")
        created = False
    else:
        fd, temporary = tempfile.mkstemp(prefix=".bsa463-", dir=state_dir)
        try:
            with os.fdopen(fd, "wb") as output:
                output.write(encoded)
                output.flush()
                os.fsync(output.fileno())
            try:
                os.link(temporary, target)
                created = True
            except FileExistsError:
                if _hash_file(target) != digest:
                    raise AuthorityHandoffHold("BSA463_CONCURRENT_HANDOFF_CONFLICT")
                created = False
        finally:
            Path(temporary).unlink(missing_ok=True)
    return {
        "status": "BSA463_GENUINE_REVIEWER_OWNER_ACTION_PREPARED",
        "authorityHandoffPath": str(target),
        "authorityHandoffSha256": digest,
        "newAuthorityHandoffCreated": created,
        "sameAuthorityDependencyNotReplayed": not created,
        "nextAuthorizedAction": action["nextAuthorizedAction"],
        "externalReviewerStillRequired": True,
        "ownerPrivateSignerStillRequired": True,
        "automaticReviewerOrSignerCreation": False,
        "newAcademicAdmissions": 0,
        "studentPublicationAuthorized": False,
    }


def prepare_signer(*, state_dir: Path, consumer_result: dict,
                   trust_roster: dict, source_sha: str, candidate_sha: str,
                   task_id: str, proof_sha: str, current_main_sha: str,
                   producer_id: str) -> dict:
    """Private immutable signer ACTION after an externally verified review.

    Only BSA459 can authenticate detached reviewer evidence. This stage may
    route that authenticated evidence; it NEVER imports a signer, reads a key,
    issues a signature or changes academic acceptance.
    """
    if (not isinstance(consumer_result, dict)
            or consumer_result.get("status") !=
            "BSA459_AUTHENTIC_SCIENCE_REVIEW_READY_FOR_SEPARATE_SIGN_ONCE"
            or consumer_result.get("externalScienceReviewAuthenticated") is not True
            or consumer_result.get("newAcademicAdmissions") != 0
            or consumer_result.get("studentPublicationAuthorized") is not False
            or consumer_result.get("canonicalTaskId") != task_id
            or consumer_result.get("verifiedScientificAcceptedBefore") != 106
            or not isinstance(consumer_result.get("authenticatedReviewEvidenceSha256"), str)
            or not _HEX64.fullmatch(consumer_result["authenticatedReviewEvidenceSha256"])):
        raise AuthorityHandoffHold("BSA463_INDEPENDENT_REVIEW_NOT_AUTHENTICATED")
    actor = consumer_result.get("verifiedExternalActorId")
    if (not isinstance(trust_roster, dict)
            or trust_roster.get("ownerProvisioned") is not True
            or trust_roster.get("separatePrivateSignerRequired") is not True
            or trust_roster.get("sourceProducerId") != producer_id
            or trust_roster.get("sourceSha256") != source_sha
            or trust_roster.get("candidateSha256") != candidate_sha
            or not isinstance(trust_roster.get("scienceReviewerPublicKeys"), dict)
            or not isinstance(actor, str) or actor == producer_id
            or actor not in trust_roster["scienceReviewerPublicKeys"]
            or not isinstance(trust_roster.get("reviewedCodeHead"), str)
            or not _HEX40.fullmatch(trust_roster["reviewedCodeHead"])):
        raise AuthorityHandoffHold("BSA463_EXTERNAL_REVIEW_ACTOR_OR_ROSTER_UNTRUSTED")
    if (not isinstance(current_main_sha, str)
            or not _HEX40.fullmatch(current_main_sha)
            or not all(isinstance(value, str) and _HEX64.fullmatch(value)
                       for value in (source_sha, candidate_sha, task_id, proof_sha))):
        raise AuthorityHandoffHold("BSA463_SIGNER_SOURCE_OR_MAIN_SCOPE_INVALID")
    request = {
        "schemaVersion": 1,
        "kind": "BSA463_DISTINCT_PRIVATE_ACADEMIC_SIGNER_ACTION",
        "phase": "AWAIT_SEPARATELY_TRUSTED_OWNER_PRIVATE_SIGN_ONCE",
        "canonicalTaskId": task_id,
        "sourceSha256": source_sha,
        "candidateSha256": candidate_sha,
        "sourceProofEvidenceSha256": proof_sha,
        "currentProtectedMainSha": current_main_sha,
        "reviewedCodeHead": trust_roster["reviewedCodeHead"],
        "independentReviewerActorId": actor,
        "authenticatedReviewEvidenceSha256":
            consumer_result["authenticatedReviewEvidenceSha256"],
        "signedBefore": 106,
        "signedAfterRequested": 107,
        "requiredOwnerSigner": "DISTINCT_OWNER_PRIVATE_SIGN_ONCE_AFTER_REVIEW",
        "requiredReadback": "INDEPENDENT_CANONICAL_429_TASK_ROSTER",
        "reviewerSignatureNotOwnerSigningAuthority": True,
        "signerWasUsed": False,
        "ownerSignatureCreated": False,
        "privateKeyIncluded": False,
        "newAcademicAdmissions": 0,
        "studentPublicationAuthorized": False,
    }
    encoded = _canonical(request)
    digest = sha256(encoded).hexdigest()
    if state_dir.is_symlink() or state_dir.parent.is_symlink():
        raise AuthorityHandoffHold("BSA463_UNSAFE_PRIVATE_SIGNER_DIRECTORY")
    state_dir.mkdir(parents=True, exist_ok=True)
    path = state_dir / ("signer-handoff-" + digest + ".json")
    if path.exists() or path.is_symlink():
        if _hash_file(path) != digest:
            raise AuthorityHandoffHold("BSA463_TAMPERED_SIGNER_HANDOFF")
        created = False
    else:
        fd, temporary = tempfile.mkstemp(prefix=".bsa463-signer-", dir=state_dir)
        try:
            with os.fdopen(fd, "wb") as out:
                out.write(encoded)
                out.flush()
                os.fsync(out.fileno())
            try:
                os.link(temporary, path)
                created = True
            except FileExistsError:
                if _hash_file(path) != digest:
                    raise AuthorityHandoffHold("BSA463_SIGNER_HANDOFF_RACE_CONFLICT")
                created = False
        finally:
            Path(temporary).unlink(missing_ok=True)
    return {
        "status": "BSA463_AUTHENTIC_REVIEW_PRIVATE_SIGNER_ACTION_PREPARED",
        "signerHandoffSha256": digest,
        "signerHandoffPath": str(path),
        "newSignerHandoffCreated": created,
        "sameSignerDependencyNotReplayed": not created,
        "ownerPrivateSignerStillRequired": True,
        "signerAutoUsedOrCreated": False,
        "newAcademicAdmissions": 0,
        "studentPublicationAuthorized": False,
    }
