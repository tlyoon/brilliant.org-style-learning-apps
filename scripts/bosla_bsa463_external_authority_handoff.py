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
