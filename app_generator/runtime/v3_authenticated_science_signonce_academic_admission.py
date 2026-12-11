"""BSA454: crash-safe *external* signed receipt adoption, not signing.

This gate can install only a receipt already signed by genuinely distinct
independent PDF reviewer and academic owner, whose trusted public keys and
actual exact-head CI approvals have been verified outside the proposal.
It cannot create, request or synthesize signatures or new credentials.
The first external owner signature cryptographically binds the historical
checksum-only 106 roster, without rewriting any legacy science receipt.

Host-local owner-private storage only. The existing BSA400 controller is
READ-ONLY and must not invoke adoption without an independently reviewed,
task-scoped new authorization. No student publication or model/API action.
"""
from __future__ import annotations

from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile

from app_generator.runtime.v3_authenticated_science_chain_academic_admission import (
    AcademicAuthenticationHold, SOURCE_SHA, CANDIDATE_SHA, BASE_COUNT,
    verify_science_chain, digest,
)
from app_generator.validation.bsa451_live_original_source_review_bridge import (
    real_a107_review_subject, TASK_ID as A107_TASK_ID,
    _reopen_signed_a106,
)
from app_generator.validation.full_semantic_proof_queue import (
    plan_full_semantic_proofs,
)

_RELPATH = Path("authenticated-academic-v1") / "BOSLA_A107_AUTHENTIC_OWNER_RECEIPT.json"
_STATUS = "BSA454_AUTHENTIC_EXTERNAL_107_ADOPTED_AND_REVERIFIED"
_PREPARED = "BSA454_SOURCE_BOUND_EXTERNAL_RECEIPT_PREPARED"


@contextmanager
def _singleflight(path: Path):
    """Kernel lock, no cross-PC Drive/sync lock or in-memory assumption."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as handle:
        handle.seek(0, os.SEEK_END)
        if handle.tell() == 0:
            handle.write(b"x")
            handle.flush()
            os.fsync(handle.fileno())
        handle.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise AcademicAuthenticationHold("BSA454_PARALLEL_SIGNED_ADMISSION_HELD") from exc
        try:
            yield
        finally:
            handle.seek(0)
            if os.name == "nt":
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def _read_owner_receipt(path: Path) -> dict:
    if (path.is_symlink() or not path.is_file()
            or not 64 <= path.stat().st_size <= 25000):
        raise AcademicAuthenticationHold("BSA454_MISSING_OR_UNSAFE_AUTHENTIC_RECEIPT")
    try:
        value = json.loads(path.read_text(encoding="utf8"))
    except (ValueError, OSError, UnicodeError) as exc:
        raise AcademicAuthenticationHold("BSA454_AUTHENTIC_RECEIPT_PARSE_FAILED") from exc
    if not isinstance(value, dict):
        raise AcademicAuthenticationHold("BSA454_AUTHENTIC_RECEIPT_NOT_OBJECT")
    return value


def _atomic_private_create(path: Path, document: dict) -> None:
    """Replace only a proven nonexistent target while exclusive lock held.

    If interrupted *before* replace, there is no accepted receipt. If
    interrupted *after* replace, the next invocation reopens and verifies the
    exact prior signature; never sign or send again.
    """
    if path.exists() or path.is_symlink() or path.parent.is_symlink():
        raise AcademicAuthenticationHold("BSA454_EXISTING_OR_UNSAFE_RECEIPT_PATH")
    body = json.dumps(document, ensure_ascii=True, indent=2, sort_keys=True) + "\n"
    fd, temp = tempfile.mkstemp(
        prefix=".bsa454-owned-review-", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf8") as out:
            out.write(body)
            out.flush()
            os.fsync(out.fileno())
        # Hard-linking on the same owner-private NTFS/local volume is an
        # atomic CREATE-ONLY operation: unlike os.replace, it must never
        # overwrite a receipt inserted by an uncooperative concurrent writer.
        # Unsupported filesystems must fail closed, not fall back to replace.
        try:
            os.link(temp, path)
        except FileExistsError as exc:
            raise AcademicAuthenticationHold("BSA454_EXTERNAL_RECEIPT_RACE_NO_OVERWRITE") from exc
        except OSError as exc:
            raise AcademicAuthenticationHold("BSA454_ATOMIC_CREATE_ONLY_UNAVAILABLE") from exc
    finally:
        Path(temp).unlink(missing_ok=True)


def _load_original_task_roster(frozen_candidate: Path) -> list[str]:
    if (frozen_candidate.is_symlink()
            or sha256(frozen_candidate.read_bytes()).hexdigest() != CANDIDATE_SHA):
        raise AcademicAuthenticationHold("BSA454_ORIGINAL_V20_BYTES_CHANGED")
    package = json.loads(frozen_candidate.read_bytes())
    queue = plan_full_semantic_proofs(
        package=package, source_sha256=SOURCE_SHA)
    tasks = queue.get("tasks")
    if (queue.get("taskCount") != 429 or not isinstance(tasks, list)
            or len(tasks) != 429):
        raise AcademicAuthenticationHold("BSA454_ORIGINAL_429_TASK_QUEUE_NOT_VERIFIED")
    return [row["taskId"] for row in tasks]


def verify_external_a107_receipt(
    *, receipt: dict, source_pdf: Path, frozen_candidate: Path,
    legacy_private: Path, trusted_science_keys: dict,
    trusted_owner_public_key: str, source_producer_id: str,
    real_ci_approved_code_heads: tuple[str, ...],
) -> dict:
    """Independently rederive original source, 429 ids and signed 106 first."""
    if not isinstance(receipt, dict) or not isinstance(receipt.get("subject"), dict):
        raise AcademicAuthenticationHold("BSA454_MISSING_EXTERNAL_SIGNED_RECEIPT")
    try:
        prior = _reopen_signed_a106(legacy_private)
        subject = real_a107_review_subject(
            source_pdf=source_pdf, candidate=frozen_candidate,
            private=legacy_private,
            reviewed_code_head=receipt["subject"].get("reviewedCodeHead", ""))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        raise AcademicAuthenticationHold("BSA454_ORIGINAL_PREDECESSOR_OR_SOURCE_UNVERIFIED") from exc
    if (subject != receipt.get("subject")
            or subject.get("canonicalTaskId") != A107_TASK_ID
            or prior.get("verifiedCount") != BASE_COUNT):
        raise AcademicAuthenticationHold("BSA454_ORIGINAL_A107_SUBJECT_DIVERGED")
    canonical = _load_original_task_roster(frozen_candidate)
    result = verify_science_chain(
        historical_106_ids=list(prior["acceptedIds"]),
        canonical_429_ids=canonical,
        externally_signed_receipts=[receipt],
        trusted_science_keys=trusted_science_keys,
        trusted_owner_public_key=trusted_owner_public_key,
        source_producer_id=source_producer_id,
        real_ci_approved_code_heads=real_ci_approved_code_heads)
    if (result.get("independentlyAcceptedAcademicTasks") != 107
            or result.get("acceptedAcademicTaskIds", [])[-1] != A107_TASK_ID
            or result.get("ownerAuthenticatedNewTaskCount") != 1
            or result.get("publicationAuthorized") is not False):
        raise AcademicAuthenticationHold("BSA454_A107_EXTERNAL_SIGNATURE_NOT_ENOUGH")
    return result


def adopt_previously_signed_a107_once(
    *, externally_signed_receipt: dict,
    source_pdf: Path, frozen_candidate: Path, legacy_private: Path,
    owner_private: Path, trusted_science_keys: dict,
    trusted_owner_public_key: str, source_producer_id: str,
    real_ci_approved_code_heads: tuple[str, ...],
) -> dict:
    """Adopt a received authentic external signature without ever signing.

    This API is NOT wired to live BSA400. The caller must independently
    attest academic owner approval, protected code review, current contract,
    host/private path and live exact-head CI BEFORE invocation.
    """
    if (owner_private.is_symlink() or not owner_private.is_dir()
            or legacy_private.is_symlink() or not legacy_private.is_dir()
            or owner_private.resolve() == legacy_private.resolve()):
        raise AcademicAuthenticationHold("BSA454_OWNER_PRIVATE_AUTHORIZATION_ROOT_REQUIRED")
    verified = verify_external_a107_receipt(
        receipt=externally_signed_receipt,
        source_pdf=source_pdf, frozen_candidate=frozen_candidate,
        legacy_private=legacy_private,
        trusted_science_keys=trusted_science_keys,
        trusted_owner_public_key=trusted_owner_public_key,
        source_producer_id=source_producer_id,
        real_ci_approved_code_heads=real_ci_approved_code_heads)
    target = owner_private / _RELPATH
    if target.parent.is_symlink():
        raise AcademicAuthenticationHold("BSA454_OWNER_PRIVATE_PATH_SYMLINK")
    lock = owner_private / ".bsa454-authentic-admission.lock"
    with _singleflight(lock):
        if not target.parent.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists() or target.is_symlink():
            saved = _read_owner_receipt(target)
            if saved != externally_signed_receipt:
                raise AcademicAuthenticationHold("BSA454_EXISTING_EXTERNAL_RECEIPT_CONFLICT")
            write_disposition = "EXISTING_VERIFIED_NO_REPLAY"
        else:
            # Under sole process lock, the provenance is already checked.
            _atomic_private_create(target, externally_signed_receipt)
            write_disposition = "EXTERNAL_SIGNATURE_FIRST_ADOPTION"
        reopened = _read_owner_receipt(target)
        if reopened != externally_signed_receipt:
            raise AcademicAuthenticationHold("BSA454_POSTWRITE_RECEIPT_CHANGED")
        final = verify_external_a107_receipt(
            receipt=reopened, source_pdf=source_pdf,
            frozen_candidate=frozen_candidate,
            legacy_private=legacy_private,
            trusted_science_keys=trusted_science_keys,
            trusted_owner_public_key=trusted_owner_public_key,
            source_producer_id=source_producer_id,
            real_ci_approved_code_heads=real_ci_approved_code_heads)
        if final != verified:
            raise AcademicAuthenticationHold("BSA454_POSTWRITE_INDEPENDENT_CHECK_MISMATCH")
        return {
            "status": _STATUS,
            "academicAcceptedReadback": 107,
            "newAuthenticatedAcademicTaskIds": [A107_TASK_ID],
            "writeDisposition": write_disposition,
            "receiptSha256": digest(reopened),
            "nextUnsignedTaskNeedsVerifiedDispatch": True,
            "publicationAuthorized": False,
        }
