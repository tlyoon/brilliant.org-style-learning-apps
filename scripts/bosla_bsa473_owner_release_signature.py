"""BSA473: fail-closed, independently pinned owner release signature verification.

The development process never creates an owner key, signature, trust pin, or
approval. Issuer public-key trust MUST originate from a separately authorized
owner action, outside this repository and this model-controlled checkout.

Only detached Ed25519 signatures over canonical exact PR/head/base/file scope
can satisfy this narrow technical release gate. No academic authority.
"""
from __future__ import annotations

import base64
import binascii
from hashlib import sha256
import json
from pathlib import Path
import re

KEY_ID = re.compile(r"owner-ed25519:[0-9a-f]{64}\Z")
SHA64 = re.compile(r"[0-9a-f]{64}\Z")
SHA40 = re.compile(r"[0-9a-f]{40}\Z")


class OwnerIssuerHold(ValueError):
    """Missing or unauthenticated owner authority."""


def canonical(body: dict) -> bytes:
    if type(body) is not dict:
        raise OwnerIssuerHold("BSA473_RELEASE_PAYLOAD_NOT_OBJECT")
    return (json.dumps(body, sort_keys=True, separators=(",", ":"),
                       ensure_ascii=True, allow_nan=False) + "\n").encode("utf8")


def strict_base64(raw: object, expected: int, error: str) -> bytes:
    if type(raw) is not str or len(raw) > 140:
        raise OwnerIssuerHold(error)
    try:
        data = base64.b64decode(raw, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise OwnerIssuerHold(error) from exc
    if len(data) != expected:
        raise OwnerIssuerHold(error)
    return data


def signature_payload(claim: dict) -> dict:
    """Canonicalize the exact legacy owner scope excluding detached signature."""
    if type(claim) is not dict:
        raise OwnerIssuerHold("BSA473_OWNER_CLAIM_INVALID")
    required = {
        "schemaVersion", "project", "ownerLogin", "authorizationMode",
        "pr", "headSha", "mainSha", "allowedPaths", "masterSha256",
        "ownerDirective", "technicalOnly", "academicReviewSigned",
        "publicationAuthorized",
    }
    accepted = required | {"signatureEd25519", "issuerKeyId"}
    if set(claim) != accepted:
        raise OwnerIssuerHold("BSA473_RELEASE_FIELDS_NOT_EXACT")
    if (type(claim.get("pr")) is not int or claim["pr"] <= 0
            or type(claim.get("allowedPaths")) is not list
            or not claim["allowedPaths"]
            or any(type(p) is not str or not p or len(p) > 250
                   for p in claim["allowedPaths"])
            or claim["allowedPaths"] != sorted(set(claim["allowedPaths"]))
            or not SHA40.fullmatch(str(claim.get("headSha", "")))
            or not SHA40.fullmatch(str(claim.get("mainSha", "")))
            or not SHA64.fullmatch(str(claim.get("masterSha256", "")))
            or claim.get("academicReviewSigned") is not False
            or claim.get("publicationAuthorized") is not False
            or claim.get("technicalOnly") is not True):
        raise OwnerIssuerHold("BSA473_RELEASE_SCOPE_INVALID")
    return {key: claim[key] for key in sorted(required)}


def verify_detached_owner_release(
    claim: dict, *, independently_pinned_public_key: bytes | None,
    independently_pinned_key_id: str | None,
) -> dict:
    """Return verified issuer evidence; never trust an issuer key inside claim.

    A caller MUST inject its previously trusted owner key from an independent
    owner-controlled trust store, never one constructed from the claim/PR.
    No default, environment-variable or model-controlled key fallback.
    """
    payload = signature_payload(claim)
    if (type(independently_pinned_public_key) is not bytes
            or len(independently_pinned_public_key) != 32
            or type(independently_pinned_key_id) is not str
            or not KEY_ID.fullmatch(independently_pinned_key_id)
            or independently_pinned_key_id != "owner-ed25519:" +
               sha256(independently_pinned_public_key).hexdigest()):
        raise OwnerIssuerHold("BSA473_INDEPENDENT_OWNER_ISSUER_NOT_PINNED")
    if claim.get("issuerKeyId") != independently_pinned_key_id:
        raise OwnerIssuerHold("BSA473_OWNER_ISSUER_KEY_MISMATCH")
    signature = strict_base64(
        claim.get("signatureEd25519"), 64, "BSA473_OWNER_SIGNATURE_INVALID")
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import (
            Ed25519PublicKey,
        )
        from cryptography.exceptions import InvalidSignature
    except ImportError as exc:
        raise OwnerIssuerHold("BSA473_CRYPTO_VERIFIER_UNAVAILABLE") from exc
    try:
        Ed25519PublicKey.from_public_bytes(
            independently_pinned_public_key).verify(
                signature, canonical(payload))
    except (InvalidSignature, ValueError) as exc:
        raise OwnerIssuerHold("BSA473_OWNER_SIGNATURE_UNAUTHENTICATED") from exc
    return {
        "status": "BSA473_INDEPENDENT_PINNED_OWNER_SIGNATURE_VERIFIED",
        "issuerKeyId": independently_pinned_key_id,
        "exactReleasePayloadSha256": sha256(canonical(payload)).hexdigest(),
        "pr": payload["pr"], "headSha": payload["headSha"],
        "mainSha": payload["mainSha"],
        "allowedPaths": payload["allowedPaths"],
        "academicReviewAuthorized": False,
        "studentPublicationAuthorized": False,
        "authorizesOtherRelease": False,
    }


def verify_against_owner_key_file(
    claim: dict, *, independent_key_path: Path,
    independently_attested_key_sha256: str | None,
) -> dict:
    """Trust root must be anchored OUTSIDE the candidate source checkout.

    The file path by itself is NOT trusted. A separate, authenticated owner
    attestation must first supply the exact SHA-256 of its 32-byte key;
    an absent attestation always fails rather than bootstrapping itself.
    """
    if (type(independently_attested_key_sha256) is not str
            or not SHA64.fullmatch(independently_attested_key_sha256)):
        raise OwnerIssuerHold("BSA473_OWNER_KEY_ATTESTATION_MISSING")
    p = Path(independent_key_path)
    if p.is_symlink() or not p.is_file() or p.stat().st_size > 160:
        raise OwnerIssuerHold("BSA473_OWNER_PUBLIC_KEY_FILE_UNTRUSTED")
    public_key = strict_base64(
        p.read_text(encoding="ascii").strip(), 32,
        "BSA473_OWNER_PUBLIC_KEY_INVALID")
    key_sha = sha256(public_key).hexdigest()
    if key_sha != independently_attested_key_sha256:
        raise OwnerIssuerHold("BSA473_OWNER_KEY_PIN_MISMATCH")
    return verify_detached_owner_release(
        claim, independently_pinned_public_key=public_key,
        independently_pinned_key_id="owner-ed25519:" + key_sha)
