"""BSA446: fail-closed review-first inventory of source-bound BSA415 proposals.

This is a read-only machine triage, NOT an independent physics reviewer, code
approval, academic HMAC signer, or permission to execute quarantined files.
Original Send identities survive changes to the protected Git code head.
"""
from __future__ import annotations

import ast
from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.runtime import v3_noncodex_browser_science_worker as protocol
from app_generator.validation.full_semantic_proof_queue import _digest as package_digest
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA

MAX_ATTEMPTS = 500
MAX_TASKS = 429
MAX_FILE_BYTES = 75000
SOURCE_TEXT_REQUIRED = ("linear momentum", "kinetic energy", "velocity")
CJK_REPLACEMENT = re.compile(r"\?{4,}")
STATUS = "BSA446_REVIEW_BACKLOG_UNADMITTED"
REVIEW_STATUS = frozenset(("PROPOSAL_QUARANTINED",))
REPAIR_REVIEW_STATUS = frozenset(("REPAIR_CODE_QUARANTINED",))


class ReviewQueueHold(ValueError):
    """Do not continue generation on ambiguous or corrupted review evidence."""


def _read(path: Path, limit: int = 750000) -> dict:
    if (path.is_symlink() or not path.is_file()
            or not 0 < path.stat().st_size <= limit):
        raise ReviewQueueHold("BSA446_REVIEW_EVIDENCE_FILE_UNSAFE")
    try:
        obj = json.loads(path.read_text(encoding="utf8"))
    except (ValueError, UnicodeError, OSError) as exc:
        raise ReviewQueueHold("BSA446_REVIEW_EVIDENCE_JSON_UNREADABLE") from exc
    if not isinstance(obj, dict):
        raise ReviewQueueHold("BSA446_REVIEW_EVIDENCE_NOT_OBJECT")
    return obj


def _hash_file(path: Path, expected: str) -> None:
    if (not protocol.SHA64.fullmatch(expected) or path.is_symlink()
            or not path.is_file() or sha256(path.read_bytes()).hexdigest() != expected):
        raise ReviewQueueHold("BSA446_ORIGINAL_SOURCE_OR_CANDIDATE_HASH_MISMATCH")


def _surface(candidate: dict, job: protocol.SourceBoundJob) -> object:
    activities = candidate.get("activities")
    if not isinstance(activities, list):
        raise ReviewQueueHold("BSA446_ORIGINAL_ACTIVITY_ROSTER_MISSING")
    hits = [a for a in activities
            if isinstance(a, dict) and a.get("id") == job.activity_id]
    if len(hits) != 1:
        raise ReviewQueueHold("BSA446_ACTIVITY_ID_MISSING_OR_DUPLICATE")
    value = hits[0]
    for component in job.surface_path.split("/"):
        if isinstance(value, dict) and component in value:
            value = value[component]
        elif (isinstance(value, list) and component.isdecimal()
              and int(component) < len(value)):
            value = value[int(component)]
        else:
            raise ReviewQueueHold("BSA446_FROZEN_ACTIVITY_SURFACE_MISSING")
    if isinstance(value, dict) and set(("en", "ms", "zh")) <= set(value):
        for language in ("en", "ms", "zh"):
            if not isinstance(value[language], str) or not value[language].strip():
                raise ReviewQueueHold("BSA446_FROZEN_LANGUAGE_FIELD_INVALID")
    return value


def _validate_files(files: object) -> tuple[str, list[dict]]:
    """STATIC inspection only; NEVER import, run, compile, or write model code."""
    if not isinstance(files, list) or not 2 <= len(files) <= 6:
        raise ReviewQueueHold("BSA446_QUARANTINE_FILES_MISSING")
    kinds = set()
    warnings = set()
    details = []
    seen = set()
    for row in files:
        if not isinstance(row, dict):
            raise ReviewQueueHold("BSA446_QUARANTINE_FILE_MALFORMED")
        name, content, digest = (
            row.get("path"), row.get("content"), row.get("sha256"))
        if (not isinstance(name, str) or not isinstance(content, str)
                or not isinstance(digest, str)
                or len(content.encode("utf8")) > MAX_FILE_BYTES
                or name in seen or not protocol.SHA64.fullmatch(digest)
                or sha256(content.encode("utf8")).hexdigest() != digest):
            raise ReviewQueueHold("BSA446_QUARANTINE_FILE_DIGEST_OR_SIZE")
        seen.add(name)
        # No path resolution or code execution needed for static evidence.
        if name.startswith("app_generator/validation/bsa415_") and name.endswith(".py"):
            kinds.add("proof")
        elif name.startswith("tests/test_bsa415_") and name.endswith(".py"):
            kinds.add("tests")
        else:
            raise ReviewQueueHold("BSA446_QUARANTINE_FILE_PATH_UNTRUSTED")
        if ".." in Path(name).parts or "\\" in name:
            raise ReviewQueueHold("BSA446_QUARANTINE_PATH_TRAVERSAL")
        try:
            ast.parse(content, filename=name)
        except (SyntaxError, UnicodeError) as exc:
            raise ReviewQueueHold("BSA446_QUARANTINE_SYNTAX_INVALID") from exc
        lowered = content.lower()
        if (CJK_REPLACEMENT.search(content)
                or "\\uFFFD" in content or "\ufffd" in content):
            warnings.add("MODEL_SOURCE_ENCODING_REVIEW_REQUIRED")
        if ("original instructor pdf has not been supplied" in lowered
                or "has not independently inspected the pdf" in lowered
                or "without directly reading the instructor" in lowered):
            warnings.add("MODEL_ORIGINAL_PDF_NOT_INSPECTED")
        details.append({"path": name, "sha256": digest})
    if kinds != {"proof", "tests"}:
        raise ReviewQueueHold("BSA446_REVIEW_PROOF_AND_TESTS_REQUIRED")
    return ("NEEDS_SOURCE_OR_ENCODING_REMEDIATION" if warnings
            else "READY_FOR_EXTERNAL_INDEPENDENT_REVIEW"), [
                {"code": code} for code in sorted(warnings)]


def inspect_review_backlog(
        *, queue: dict, state: Path, source_pdf: Path, candidate_path: Path,
        main_head: str, max_packets: int = 3,
        expected_candidate_sha: str = _CANDIDATE_SHA) -> dict:
    """Inspect only AUTHENTIC source-hash-bound candidate/receipt/quarantine data.

    The caller must obtain queue from a separately reopened real signed stage
    and original Serway selector. We recheck that roster and all model receipts.
    Missing journal/uncertain Send remains held; it is never marked rejected.
    """
    if (not protocol.SHA40.fullmatch(main_head)
            or not isinstance(max_packets, int)
            or type(max_packets) is not int
            or not 1 <= max_packets <= 10
            or not state.is_dir() or state.is_symlink()):
        raise ReviewQueueHold("BSA446_INVALID_REVIEW_FIRST_SCOPE")
    source_sha, candidate_sha = queue.get("sourceSha256"), expected_candidate_sha
    if not isinstance(source_sha, str) or not isinstance(candidate_sha, str):
        raise ReviewQueueHold("BSA446_QUEUE_SOURCE_DIGEST_MISSING")
    _hash_file(source_pdf, source_sha)
    _hash_file(candidate_path, candidate_sha)
    candidate = _read(candidate_path, limit=500000)
    if package_digest(candidate) != queue.get("frozenPackageSha256"):
        raise ReviewQueueHold("BSA446_CANONICAL_SOURCE_PACKAGE_HASH_MISMATCH")
    roster = queue.get("eligibleTasks")
    if (not isinstance(roster, list) or len(roster) > MAX_TASKS
            or len(roster) != queue.get("eligibleNotYetIndependentlyProven")
            or type(queue.get("signedAcademicCount")) is not int
            or queue["signedAcademicCount"] + queue.get("pendingAcademicCount", -1) != 429):
        raise ReviewQueueHold("BSA446_SIGNED_ORIGINAL_ROSTER_UNVERIFIED")
    source_jobs = {}
    for row in roster:
        if not isinstance(row, dict):
            raise ReviewQueueHold("BSA446_SOURCE_ROSTER_ENTRY_NOT_OBJECT")
        job = protocol.select_job(
            queue, head=main_head, source_sha=source_sha,
            candidate_sha=candidate_sha, requested_task_id=row.get("taskId"))
        if job.task_id in source_jobs:
            raise ReviewQueueHold("BSA446_DUPLICATE_UNSIGNED_TASK")
        source_jobs[job.task_id] = job
    attempt_files = sorted(state.glob("attempt-*.json"))
    if len(attempt_files) > MAX_ATTEMPTS:
        raise ReviewQueueHold("BSA446_UNBOUNDED_PRIOR_MODEL_ATTEMPTS")
    matched = {}
    for path in attempt_files:
        attempt = _read(path)
        body = attempt.get("job")
        if not isinstance(body, dict):
            raise ReviewQueueHold("BSA446_MODEL_JOURNAL_MISSING_JOB")
        try:
            old = protocol.SourceBoundJob(
                task_id=body["taskId"], base_head=body["baseHead"],
                source_sha=body["originalSourceSha256"],
                candidate_sha=body["frozenCandidateSha256"],
                signed_count=body["independentlySignedCount"],
                activity_id=body["activityId"], kind=body["kind"],
                surface_path=body["surfacePath"],
                surface_sha=body["surfaceSha256"])
        except (KeyError, ValueError, TypeError) as exc:
            raise ReviewQueueHold("BSA446_MODEL_JOURNAL_BAD_ORIGINAL_JOB") from exc
        if (path.name != "attempt-" + old.identity + ".json"
                or attempt.get("jobIdentity") != old.identity):
            raise ReviewQueueHold("BSA446_MODEL_JOURNAL_TAMPERED_IDENTITY")
        expected = source_jobs.get(old.task_id)
        if expected is None:
            continue  # Historical already-signed or separately quarantined work.
        immutable = (
            "taskId", "originalSourceSha256", "frozenCandidateSha256",
            "independentlySignedCount", "activityId", "kind", "surfacePath",
            "surfaceSha256")
        canonical = expected.as_dict()
        if any(body.get(key) != canonical[key] for key in immutable):
            raise ReviewQueueHold("BSA446_SAME_TASK_ORIGINAL_SCIENCE_CHANGED")
        if old.task_id in matched:
            raise ReviewQueueHold("BSA446_DUPLICATE_SCIENCE_SEND_FOR_ONE_TASK")
        matched[old.task_id] = (old, attempt)
    packets = []
    review_count = 0
    uncertain_count = 0
    quarantined_count = 0
    for row in roster:
        job = source_jobs[row["taskId"]]
        pair = matched.get(job.task_id)
        if pair is None:
            continue
        old, attempt = pair
        if attempt.get("status") in (
                "SEND_INTENT_DURABLY_RECORDED", "SEND_OUTCOME_UNCERTAIN"):
            uncertain_count += 1
            continue
        if attempt.get("status") != "PROPOSAL_QUARANTINED":
            quarantined_count += 1
            continue
        if (attempt.get("replyConfirmed") is not True
                or not isinstance(attempt.get("modelReplySha256"), str)
                or not protocol.SHA64.fullmatch(attempt["modelReplySha256"])):
            raise ReviewQueueHold("BSA446_COMPLETED_MODEL_REPLY_NOT_CONFIRMED")
        quarantine = _read(state / ("quarantine-" + old.identity + ".json"))
        if (quarantine.get("status") != "QUARANTINED_UNTRUSTED_CODE"
                or quarantine.get("jobIdentity") != old.identity
                or quarantine.get("job") != old.as_dict()
                or quarantine.get("modelReplySha256")
                    != attempt["modelReplySha256"]
                or quarantine.get("scientificAcceptanceAdvanced") is not False
                or quarantine.get("publicationAuthorized") is not False):
            raise ReviewQueueHold("BSA446_QUARANTINE_ORIGINAL_RECEIPT_MISMATCH")
        disposition, warnings = _validate_files(quarantine.get("files"))
        frozen_surface = _surface(candidate, job)
        frozen_encoded = json.dumps(frozen_surface, ensure_ascii=False)
        if len(frozen_encoded.encode("utf8")) > 10_000:
            raise ReviewQueueHold("BSA446_ORIGINAL_REVIEW_FIELD_OVERSIZED")
        review_count += 1
        if len(packets) < max_packets:
            packets.append({
                "taskId": job.task_id,
                "activityId": job.activity_id,
                "surfacePath": job.surface_path,
                "surfaceSha256": job.surface_sha,
                "originalSendHead": old.base_head,
                "originalSendIdentity": old.identity,
                "originalModelReplySha256": attempt["modelReplySha256"],
                "sourceSha256": job.source_sha,
                "candidateSha256": job.candidate_sha,
                "scientificReviewDisposition": disposition,
                "originalPdfPath": str(source_pdf),
                "originalPdfHashVerified": True,
                "originalPdfSemanticReadingByThisModule": False,
                "frozenTrilingualSurface": frozen_surface,
                "warnings": warnings,
                "independentOriginalPdfReviewComplete": False,
                "independentScientificAcceptanceAuthorizedByThisCode": False,
            })
    return {
        "status": STATUS,
        "reviewPending": review_count,
        "ambiguousSendCount": uncertain_count,
        "otherAttemptHoldCount": quarantined_count,
        "reviewPackets": packets,
        "reviewRequiredBeforeAnyScienceAdmission": True,
        "independentReviewWorkerDiscovered": False,
        "newAcademicAdmissions": 0,
        "verifiedScientificAcceptedBefore": queue["signedAcademicCount"],
        "publicationAuthorized": False,
        "rawModelCodeExecuted": False,
        "automaticGithubMerge": False,
    }
