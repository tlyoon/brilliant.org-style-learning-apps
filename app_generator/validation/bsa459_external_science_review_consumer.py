"""BSA459: recurring BSA446 repair -- real signed-review *consumer*, not reviewer.

Normal BSA400 calls this deterministic, source-pinned adapter for an already
verified review backlog. It does not create reviewer identities, sign evidence,
write private academic receipts, launch a model, execute quarantined code, or
change the accepted 106/429 frontier. A real independently owner-authorized
Ed25519 science reviewer may later deposit a detached exact-scope receipt.
Its public key must first be pinned by a separately reviewed protected-main
owner authorization; an unprovisioned roster can never bootstrap itself.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.validation import bsa451_live_original_source_review_bridge as source
from app_generator.validation.bsa450_detached_review_admission import (
    ReviewAdmissionHold, verify_authority, canonical_bytes,
)
from scripts import bosla_portable_development_governor as governor

TRUST_FILE = Path("docs/bosla_bsa459_authorized_reviewer_roster.json")
TRUST_PIN = Path("docs/bosla_bsa459_authorized_reviewer_pin.json")
PRODUCER = "bsa415-noncodex-browser"
_SHA40 = re.compile(r"[0-9a-f]{40}\Z")
_SHA64 = re.compile(r"[0-9a-f]{64}\Z")
_KEY = re.compile(r"[0-9a-f]{64}\Z")
_NAME = re.compile(r"[A-Za-z0-9_.@:-]{3,128}\Z")
_STATUS_UNPROVISIONED = "BSA459_INDEPENDENT_REVIEWER_NOT_PROVISIONED"
_STATUS_WAITING = "BSA459_AUTHENTIC_REVIEWER_EVIDENCE_NOT_RECEIVED"
_STATUS_AUTHENTIC = "BSA459_AUTHENTIC_SCIENCE_REVIEW_READY_FOR_SEPARATE_SIGN_ONCE"


class ConsumerHold(ValueError):
    """Trusted reviewer or source changed: fail closed, never auto-authorize."""


def _read_small(path: Path, maximum: int = 24000) -> dict:
    if (path.is_symlink() or not path.is_file() or path.stat().st_size > maximum
            or path.stat().st_size <= 0):
        raise ConsumerHold("BSA459_UNTRUSTED_REVIEW_EVIDENCE_PATH")
    try:
        result = json.loads(path.read_text(encoding="utf8"))
    except (OSError, UnicodeError, ValueError) as exc:
        raise ConsumerHold("BSA459_MALFORMED_REVIEW_EVIDENCE") from exc
    if not isinstance(result, dict):
        raise ConsumerHold("BSA459_REVIEW_EVIDENCE_NOT_OBJECT")
    return result


def reviewed_trust(root: Path) -> dict:
    """Read a public-key roster only after protected source-pin verification."""
    pin_path, roster_path = root / TRUST_PIN, root / TRUST_FILE
    pin, roster = _read_small(pin_path), _read_small(roster_path)
    source_pin = _read_small(root / "docs/universal_master_source_pin.json")
    raw = roster_path.read_bytes()
    if (set(pin) != {"schemaVersion", "rosterPath", "sha256", "masterSha256"}
            or pin["schemaVersion"] != 1
            or pin["rosterPath"] != TRUST_FILE.as_posix()
            or pin["sha256"] != sha256(raw).hexdigest()
            or pin["masterSha256"] != source_pin.get("verifiedSourceSha256")):
        raise ConsumerHold("BSA459_UNREVIEWED_OR_MODIFIED_TRUST_ROOT")
    expected = {"schemaVersion", "ownerProvisioned", "sourceProducerId",
                "sourceSha256", "candidateSha256", "reviewedCodeHead",
                "scienceReviewerPublicKeys", "separatePrivateSignerRequired"}
    if (set(roster) != expected or roster["schemaVersion"] != 1
            or type(roster["ownerProvisioned"]) is not bool
            or roster["sourceProducerId"] != PRODUCER
            or roster["sourceSha256"] != source.SOURCE_SHA
            or roster["candidateSha256"] != source.CANDIDATE_SHA
            or roster["separatePrivateSignerRequired"] is not True
            or not isinstance(roster["scienceReviewerPublicKeys"], dict)):
        raise ConsumerHold("BSA459_TRUSTED_REVIEWER_SCOPE_OR_ROLE_INVALID")
    keys = roster["scienceReviewerPublicKeys"]
    if roster["ownerProvisioned"] is False:
        if keys or roster["reviewedCodeHead"] is not None:
            raise ConsumerHold("BSA459_INCONSISTENT_UNPROVISIONED_TRUST_ROOT")
        return roster
    if (not 1 <= len(keys) <= 5
            or not isinstance(roster["reviewedCodeHead"], str)
            or not _SHA40.fullmatch(roster["reviewedCodeHead"])):
        raise ConsumerHold("BSA459_PROVISIONED_REVIEWER_IDENTITY_MISSING")
    for actor, key in keys.items():
        if (not isinstance(actor, str) or not _NAME.fullmatch(actor)
                or actor == PRODUCER
                or not isinstance(key, str) or not _KEY.fullmatch(key)):
            raise ConsumerHold("BSA459_SELF_REVIEW_OR_INVALID_TRUSTED_KEY")
    if len(set(keys.values())) != len(keys):
        raise ConsumerHold("BSA459_REVIEWER_KEY_REUSED_ACROSS_IDENTITIES")
    return roster


def _result(status: str, *, task_id: str, previous: int,
            actor: str | None = None, evidence_sha: str | None = None) -> dict:
    return {
        "status": status,
        "canonicalTaskId": task_id,
        "verifiedScientificAcceptedBefore": previous,
        "newAcademicAdmissions": 0,
        "academicAcceptedByConsumer": False,
        "studentPublicationAuthorized": False,
        "rawModelCodeExecuted": False,
        "reviewerIdentityForged": False,
        "externalScienceReviewAuthenticated": status == _STATUS_AUTHENTIC,
        "verifiedExternalActorId": actor,
        "authenticatedReviewEvidenceSha256": evidence_sha,
        "ownerPrivateSignerStillRequired": True,
        "nextAction": (
            "PROVISION_GENUINE_INDEPENDENT_REVIEWER_WITH_PROTECTED_OWNER_KEY_PIN"
            if status == _STATUS_UNPROVISIONED else
            "OBTAIN_EXTERNAL_ORIGINAL_PDF_REVIEW_FOR_SOURCE_PINNED_A107"
            if status == _STATUS_WAITING else
            "REGISTER_DISTINCT_SOURCE_PROOF_FAMILY_WITH_SOURCE_AND_NEGATIVE_TESTS"
            if status == "BSA459_UNREGISTERED_SOURCE_REVIEW_FAMILY" else
            "VERIFY_SEPARATE_OWNER_PRIVATE_SIGN_ONCE_AND_READBACK"
        ),
    }


def inspect_review_consumer(*, root: Path, inbox: Path,
                            source_pdf: Path, candidate: Path, private: Path,
                            current_main_sha: str, review_first: dict,
                            completion_first: dict) -> dict:
    """Bounded automatic triage; consume a real detached science signature.

    Never trust a review packet's own 'approved' flag. The input controller
    must already have reopened original Serway, the frozen candidate, the
    full 429-task queue and the accepted 106 frontier.
    """
    task = completion_first.get("taskId") if isinstance(completion_first, dict) else None
    proof = (completion_first.get("sourceEvidenceSha256")
             if isinstance(completion_first, dict) else None)
    before = (completion_first.get("verifiedScientificAcceptedBefore")
              if isinstance(completion_first, dict) else None)
    if (not isinstance(review_first, dict)
            or review_first.get("status") != "BSA446_REVIEW_BACKLOG_UNADMITTED"
            or type(review_first.get("reviewPending")) is not int
            or not 1 <= review_first["reviewPending"] <= 323
            or review_first.get("newAcademicAdmissions") != 0
            or review_first.get("publicationAuthorized") is not False
            or not isinstance(completion_first, dict)
            or completion_first.get("status") != "BSA447_REVIEW_REQUIRED_SOURCE_PROOF_IS_REAL"
            or not isinstance(task, str) or not _SHA64.fullmatch(task)
            or not isinstance(proof, str) or not _SHA64.fullmatch(proof)
            or before != 106 or type(before) is not int
            or not isinstance(current_main_sha, str)
            or not _SHA40.fullmatch(current_main_sha)
            or root.is_symlink()):
        raise ConsumerHold("BSA459_CONTROLLER_OR_SOURCE_PROOF_NOT_TRUSTED")
    if task != source.TASK_ID or proof != source.EXPECTED_SOURCE_PROOF:
        return _result("BSA459_UNREGISTERED_SOURCE_REVIEW_FAMILY",
                       task_id=task, previous=before)
    trust = reviewed_trust(root)
    if trust["ownerProvisioned"] is False:
        return _result(_STATUS_UNPROVISIONED, task_id=task, previous=before)
    if (inbox.is_symlink()
            or inbox.exists() and not inbox.is_dir()):
        raise ConsumerHold("BSA459_UNSAFE_REVIEW_INBOX")
    receipt_path = inbox / ("signed-review-" + task + ".json")
    if not receipt_path.exists():
        return _result(_STATUS_WAITING, task_id=task, previous=before)
    signed = _read_small(receipt_path)
    # Original source, independently derived physics and 106 predecessor
    # are checked AGAIN, after the signed evidence is found.
    subject = source.real_a107_review_subject(
        source_pdf=source_pdf, candidate=candidate,
        private=private, reviewed_code_head=trust["reviewedCodeHead"])
    if (subject["canonicalTaskId"] != task
            or subject["sourceProofEvidenceSha256"] != proof
            or subject["signedBefore"] != before
            or subject["sourceSha256"] != trust["sourceSha256"]
            or subject["candidateSha256"] != trust["candidateSha256"]):
        raise ConsumerHold("BSA459_ORIGINAL_SOURCE_OR_SIGNED_FRONTIER_CHANGED")
    try:
        actor = verify_authority(
            signed=signed, role="science", subject=subject,
            trusted_public_keys={"science": trust["scienceReviewerPublicKeys"]},
            source_producer_id=PRODUCER)
    except ReviewAdmissionHold as exc:
        raise ConsumerHold("BSA459_EXTERNAL_REVIEW_SIGNATURE_INVALID") from exc
    # A protected-main code ancestry check may be read-only; never use a
    # reviewer-stated Git head as proof that GitHub CI or current main is safe.
    try:
        governor._call(["git", "merge-base", "--is-ancestor",
                        trust["reviewedCodeHead"], current_main_sha], cwd=root)
    except (OSError, governor.GateStop) as exc:
        raise ConsumerHold("BSA459_REVIEWED_CODE_NOT_PROVEN_IN_MAIN") from exc
    if source.real_a107_review_subject(
            source_pdf=source_pdf, candidate=candidate,
            private=private, reviewed_code_head=trust["reviewedCodeHead"]) != subject:
        raise ConsumerHold("BSA459_SOURCE_OR_STAGE_CHANGED_DURING_CONSUMPTION")
    return _result(
        _STATUS_AUTHENTIC, task_id=task, previous=before,
        actor=actor["actorId"],
        evidence_sha=sha256(canonical_bytes(signed)).hexdigest())
