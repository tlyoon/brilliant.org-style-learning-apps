"""BSA461: autonomous A107 external-review handoff + real worker capability check.

BSA459 can consume a genuine externally signed review, but no reviewer
enrollment or ORIGINAL-PDF-bound review request was created by the ordinary
BSA400 controller. This safe bridge prepares a private write-once request,
checks *actual* existing author readiness and routes new evidence without
inventing reviewers, signer credentials or a creative AI process.

It NEVER launches a browser, switches focus, calls a model, generates keys,
claims human/AI independent approval, runs untrusted code, merges GitHub or
increments signed academic progress. A true reviewer must remain a separately
authenticated non-author with an owner-approved reviewed public key.
"""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import re
import tempfile

from app_generator.validation import bsa451_live_original_source_review_bridge as original
from app_generator.validation import bsa459_external_science_review_consumer as consumer
from scripts import bosla_bsa463_external_authority_handoff as authority
from app_generator.validation import bsa464_autonomous_science_review_route as auto_review

SHA40 = re.compile(r"[0-9a-f]{40}\Z")
SHA64 = re.compile(r"[0-9a-f]{64}\Z")
REVIEW_DIR = "BoslaBSA461"
_AWAITING = "BSA459_INDEPENDENT_REVIEWER_NOT_PROVISIONED"
_EVIDENCE = "BSA459_AUTHENTIC_REVIEWER_EVIDENCE_NOT_RECEIVED"
_SIGNER = "BSA459_AUTHENTIC_SCIENCE_REVIEW_READY_FOR_SEPARATE_SIGN_ONCE"
_AUTHOR_MODULE = "scripts.bosla_bsa415_browser_noncodex_author"


class ProvisionHold(ValueError):
    """Cannot honestly deliver a review packet from unverifiable evidence."""


def canonical(data: object) -> bytes:
    return json.dumps(data, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")


def file_sha(path: Path) -> str:
    if path.is_symlink() or not path.is_file():
        raise ProvisionHold("BSA461_SOURCE_OR_PACKET_PATH_UNSAFE")
    return sha256(path.read_bytes()).hexdigest()


def read_json(path: Path, limit: int = 20000) -> dict:
    if (path.is_symlink() or not path.is_file()
            or not 0 < path.stat().st_size <= limit):
        raise ProvisionHold("BSA461_UNSAFE_OR_MISSING_EVIDENCE")
    try:
        item = json.loads(path.read_text(encoding="utf8"))
    except (OSError, ValueError, UnicodeError) as exc:
        raise ProvisionHold("BSA461_CORRUPT_EVIDENCE") from exc
    if not isinstance(item, dict):
        raise ProvisionHold("BSA461_EXPECTED_JSON_OBJECT")
    return item


def creative_worker_capability(*, controller_main: str, owner_state: Path,
                               observed_processes: list[dict] | None = None) -> dict:
    """Observe, never spawn. An old PID/model receipt is NOT a live author."""
    if not isinstance(controller_main, str) or not SHA40.fullmatch(controller_main):
        raise ProvisionHold("BSA461_INVALID_MAIN_FOR_WORKER")
    receipt = owner_state / "BoslaBSA431" / "last.json"
    if not receipt.is_file():
        return {"status": "BSA461_NO_AUTHENTICATED_CREATIVE_AUTHOR_BINDING",
                "workerStartVerified": False, "nonDisruptiveCreativeSendAllowed": False,
                "safeNextStep": "AUTHENTICATE_DEDICATED_NONDISRUPTIVE_AUTHOR"}
    observed = read_json(receipt)
    if (observed.get("currentMain") != controller_main
            or observed.get("masterAttestationExpiresUtc") is None):
        return {"status": "BSA461_STALE_CODE_AUTHOR_MAIN_OR_LEASE",
                "workerStartVerified": False, "nonDisruptiveCreativeSendAllowed": False,
                "safeNextStep": "REBOOTSTRAP_AUTHOR_WITH_LIVE_DRIVE_AND_CURRENT_MAIN"}
    if observed.get("status") not in (
            "BSA431_EXISTING_AUTHOR_PROCESS_VERIFIED",
            "BSA431_AUTHOR_PROCESS_LAUNCHED"):
        return {"status": "BSA461_NO_CURRENT_AUTHOR_START_RECEIPT",
                "workerStartVerified": False, "nonDisruptiveCreativeSendAllowed": False,
                "safeNextStep": "CHECK_REVIEWED_AUTHOR_BINDING_AND_FOCUS_SAFETY"}
    # On an occupied desktop, no browser UI automation is silently authorized.
    # Even a live process would not prove isolated Chrome ownership/login.
    matches = observed_processes or []
    actual = [p for p in matches if (
        isinstance(p, dict) and type(p.get("pid")) is int
        and p["pid"] == observed.get("existingPid")
        and p.get("module") == _AUTHOR_MODULE
        and p.get("live") is True)]
    return {
        "status": ("BSA461_CREATIVE_PROCESS_OBSERVED_BROWSER_AUTH_UNVERIFIED"
                   if len(actual) == 1 else
                   "BSA461_CREATIVE_AUTHOR_NOT_RUNNING"),
        "workerStartVerified": False, "nonDisruptiveCreativeSendAllowed": False,
        "safeNextStep": "VERIFY_OWNER_ASSIGNED_ISOLATED_NO_FOCUS_BROWSER_AND_LIVE_LEASE",
    }


def _validate_controller(controller: dict, main: str) -> dict:
    if (not isinstance(controller, dict)
            or controller.get("currentMainSha") != main
            or type(controller.get("scientificAccepted")) is not int
            or controller["scientificAccepted"] != 106
            or controller.get("newAcademicAdmissions") != 0
            or controller.get("publicationAuthorized") is not False
            or not isinstance(controller.get("scienceEvidence"), dict)
            or controller["scienceEvidence"].get("independentlyAccepted") != 106
            or controller["scienceEvidence"].get("publicationAuthorized") is not False):
        raise ProvisionHold("BSA461_SIGNED_PREDECESSOR_OR_CONTROLLER_NOT_VERIFIED")
    stage, review = controller.get("completionFirst"), controller.get("reviewFirst")
    result = controller.get("scientificReviewConsumer")
    if (not isinstance(stage, dict)
            or stage.get("status") != "BSA447_REVIEW_REQUIRED_SOURCE_PROOF_IS_REAL"
            or stage.get("taskId") != original.TASK_ID
            or stage.get("sourceEvidenceSha256") != original.EXPECTED_SOURCE_PROOF
            or not isinstance(review, dict)
            or review.get("reviewPending", 0) < 1
            or not isinstance(result, dict)
            or result.get("canonicalTaskId") != original.TASK_ID
            or result.get("newAcademicAdmissions") != 0
            or result.get("studentPublicationAuthorized") is not False
            or result.get("status") not in (_AWAITING, _EVIDENCE, _SIGNER)):
        raise ProvisionHold("BSA461_UNTRUSTED_REVIEW_QUEUE_OR_CONSUMER")
    return result


def _make_packet(subject: dict) -> dict:
    return {
        "schemaVersion": 1,
        "kind": "BSA461_UNADMITTED_PRIVATE_A107_EXTERNAL_REVIEW_REQUEST",
        "subject": subject,
        "producer": consumer.PRODUCER,
        "requiredScienceAssertions": [
            "originalPdfIndependentlyOpened",
            "frozenCandidateIndependentlyOpened",
            "originalPassageChecked",
            "negativePhysicsCasesChecked",
            "trilingualSemanticEquivalenceChecked:en,ms,zh",
            "independentNonAuthorReviewerSignature",
        ],
        "externalReviewerPublicKeyOwnerApproved": False,
        "requiresIndependentScientificReviewer": True,
        "requiresSeparatelyTrustedOwnerPrivateSigner": True,
        "requiresIndependent429TaskRosterReadback": True,
        "sourceTextOrPdfIncluded": False,
        "privateKeyOrAccessTokenIncluded": False,
        "modelOrReviewerApprovalClaimed": False,
        "modelCodeAutoExecuted": False,
        "studentPublicationAuthorized": False,
        "newAcademicAdmissions": 0,
        "nextAction": "INDEPENDENT_REVIEWER_ONBOARD_OUTSIDE_PRODUCER_THEN_OWNER_EXACT_TRUST_PIN",
    }


def _write_once(directory: Path, packet: dict) -> tuple[Path, bool, str]:
    if directory.is_symlink():
        raise ProvisionHold("BSA461_PRIVATE_REVIEW_DIRECTORY_SYMLINK")
    directory.mkdir(parents=True, exist_ok=True)
    raw = canonical(packet)
    digest = sha256(raw).hexdigest()
    path = directory / ("review-request-" + digest + ".json")
    if path.exists() or path.is_symlink():
        if file_sha(path) != digest:
            raise ProvisionHold("BSA461_EXISTING_PRIVATE_REQUEST_TAMPERED")
        return path, False, digest
    fd, temp_name = tempfile.mkstemp(prefix=".bsa461-", dir=directory)
    try:
        with os.fdopen(fd, "wb") as output:
            output.write(raw)
            output.flush()
            os.fsync(output.fileno())
        try:
            os.link(temp_name, path)
            created = True
        except FileExistsError:
            if file_sha(path) != digest:
                raise ProvisionHold("BSA461_CONCURRENT_PRIVATE_REQUEST_CONFLICT")
            created = False
    finally:
        Path(temp_name).unlink(missing_ok=True)
    return path, created, digest


def reconcile(*, root: Path, state_dir: Path, owner_state: Path,
              controller: dict, source_pdf: Path, candidate: Path,
              private: Path, current_main_sha: str,
              subject_provider=None, observed_processes=None) -> dict:
    """Normal-path source-pinned preparatory work; no actor self-provision."""
    if not SHA40.fullmatch(current_main_sha):
        raise ProvisionHold("BSA461_INVALID_CODE_HEAD")
    live = _validate_controller(controller, current_main_sha)
    roster = consumer.reviewed_trust(root)
    status = live["status"]
    if status == _AWAITING and roster["ownerProvisioned"] is not False:
        raise ProvisionHold("BSA461_CONSUMER_AND_TRUST_ROSTER_CONTRADICT")
    worker = creative_worker_capability(
        controller_main=current_main_sha, owner_state=owner_state,
        observed_processes=observed_processes)
    result = {
        "status": "BSA461_EXTERNAL_REVIEW_PREPARATION_VERIFIED",
        "academicAccepted": 106,
        "newAcademicAdmissions": 0,
        "studentPublicationAuthorized": False,
        "sourceBoundReviewerProducerSeparate": True,
        "genuineReviewerProvisioned": roster["ownerProvisioned"],
        "creativeAuthorCapability": worker,
        "newCodeDevelopmentWorkerStarted": False,
        "externalReviewerAutoCreated": False,
        "ownerSignerAutoCreated": False,
    }
    if status == _SIGNER:
        # BSA463: only the BSA459-authenticated external signed review is
        # eligible for a signer handoff. This produces NO private signature.
        signer_action = authority.prepare_signer(
            state_dir=owner_state / "BoslaBSA463", consumer_result=live,
            trust_roster=roster,
            source_sha=original.SOURCE_SHA,
            candidate_sha=original.CANDIDATE_SHA,
            task_id=original.TASK_ID,
            proof_sha=original.EXPECTED_SOURCE_PROOF,
            current_main_sha=current_main_sha,
            producer_id=consumer.PRODUCER)
        return {**result,
                "status": "BSA461_AUTHENTIC_REVIEW_READY_FOR_DISTINCT_PRIVATE_SIGNER",
                "automaticAuthorityRecovery": signer_action,
                "nextAction": "SEPARATE_OWNER_PRIVATE_SIGN_ONCE_AND_INDEPENDENT_READBACK"}
    # An external reviewer already exists: BSA459 is the authentic signed
    # receipt consumer. Do not regenerate packet or bypass missing evidence.
    if status == _EVIDENCE:
        if roster["ownerProvisioned"] is not True:
            raise ProvisionHold("BSA461_AWAITING_REVIEW_WITHOUT_TRUSTED_ACTOR")
        return {**result, "status": "BSA461_AWAITING_INDEPENDENT_SIGNED_REVIEW",
                "nextAction": "EXTERNAL_REVIEWER_SEND_EXACT_TASK_SIGNED_RECEIPT"}
    if file_sha(source_pdf) != original.SOURCE_SHA or file_sha(candidate) != original.CANDIDATE_SHA:
        raise ProvisionHold("BSA461_ORIGINAL_SOURCE_OR_FROZEN_CANDIDATE_CHANGED")
    if state_dir.is_symlink():
        raise ProvisionHold("BSA461_UNSAFE_PRIVATE_STATE")
    # Trust ONLY the actual BSA451 original-PDF + independently signed
    # predecessor recheck. A test-supplied fake subject is never accepted
    # unless explicitly injected into unit tests; the ordinary controller
    # does not allow injection at its call site.
    existing = sorted(state_dir.glob("review-request-*.json")) if state_dir.is_dir() else []
    if len(existing) > 32:
        raise ProvisionHold("BSA461_UNBOUNDED_PRIVATE_REVIEW_REQUEST_HISTORY")
    subject = None
    for target in existing:
        previous = read_json(target)
        maybe = previous.get("subject")
        if (isinstance(maybe, dict)
                and maybe.get("reviewedCodeHead") == current_main_sha
                and maybe.get("sourceSha256") == original.SOURCE_SHA
                and maybe.get("candidateSha256") == original.CANDIDATE_SHA
                and maybe.get("canonicalTaskId") == original.TASK_ID
                and maybe.get("signedBefore") == 106):
            if _make_packet(maybe) != previous or file_sha(target) != target.stem.removeprefix("review-request-"):
                raise ProvisionHold("BSA461_STALE_OR_TAMPERED_REVIEW_REQUEST")
            subject = maybe
            break
    if subject is None:
        provider = subject_provider or original.real_a107_review_subject
        subject = provider(source_pdf=source_pdf, candidate=candidate,
                           private=private, reviewed_code_head=current_main_sha)
    if (not isinstance(subject, dict)
            or subject.get("sourceSha256") != original.SOURCE_SHA
            or subject.get("candidateSha256") != original.CANDIDATE_SHA
            or subject.get("canonicalTaskId") != original.TASK_ID
            or subject.get("sourceProofEvidenceSha256") != original.EXPECTED_SOURCE_PROOF
            or subject.get("signedBefore") != 106
            or subject.get("signedAfterRequested") != 107
            or subject.get("reviewedCodeHead") != current_main_sha
            or not isinstance(subject.get("originalPdfPassageSha256"), str)
            or not SHA64.fullmatch(subject["originalPdfPassageSha256"])
            or subject.get("publicationAuthorized") is not False):
        raise ProvisionHold("BSA461_ORIGINAL_SOURCE_SUBJECT_NOT_VERIFIED")
    packet = _make_packet(subject)
    target, created, digest = _write_once(state_dir, packet)
    # BSA463: the missing genuine authority is a stable external dependency.
    # Prepare a new private owner-action receipt only when the underlying
    # source-bound request changes; never treat it as review or a signature.
    handoff = authority.prepare(
        state_dir=owner_state / "BoslaBSA463",
        request_path=target, request_sha256=digest,
        subject=subject, source_producer_id=consumer.PRODUCER,
        reviewer_provisioned=roster["ownerProvisioned"])
    # BSA464: Decisions 0024/0038/0039 explicitly prohibit treating a
    # mandatory HUMAN science reviewer as the sole continuation path.
    # This selector checks the original signed A107 and old paid-call scope
    # without launching any browser, reviewer, signer or new model Send.
    # BSA463 is preserved as an OPTIONAL external Ed25519 handoff, not the
    # automatically chosen next scientific task for an unprovisioned roster.
    automated = auto_review.select(
        root=root, subject=subject, reviewer_roster=roster,
        protected_main=current_main_sha)
    return {**result,
            "status": "BSA461_EXACT_SOURCE_EXTERNAL_REVIEW_REQUEST_READY",
            "privateRequestPath": str(target),
            "privateRequestSha256": digest,
            "automaticAuthorityRecovery": handoff,
            "automaticScienceReview": automated,
            "manualAcademicReviewerRequired": False,
            "externalKeyRouteOptional": True,
            "newRequestCreated": created,
            "sameRequestNotReplayed": not created,
            "nextAction": automated["nextAuthorizedAction"],
            "externalReviewerStillRequired": False,
            "externalIndependentReviewEvidenceStillRequired": True}
