"""BSA460: source-bound registered-repair routing in NORMAL BSA400 cycles.

BSA459 repaired the missing review-consumer SOFTWARE, not the existence of an
independent reviewer or academic signer. Repeated cycles must now detect the
difference, verify registered repair execution, record a stable exact-source
continuation case exactly once and automatically follow *safe* transitions
when new authenticated evidence appears. Unknown failures generate a bounded
engineering work packet. This is neither a code author nor a trust bootstrap.

No new provider, shell, browser, reviewer identity, private key, model reply,
GitHub merge, scheduled task, academic acceptance or publication is possible.
"""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import re
import tempfile

from scripts import bosla_portable_development_governor as governor
from app_generator.validation import bsa451_live_original_source_review_bridge as source

HANDLER_ID = "BSA-20261212-459"
HANDLER = "app_generator/validation/bsa459_external_science_review_consumer.py"
NORMAL_ENTRY = "scripts/bosla_bsa400_continuation_supervisor.py"
CASE_ROOT = "bsa460-recovery-cases"
STATUS = "BSA460_NORMAL_REGISTERED_RECOVERY_RECONCILED"
HEX40 = re.compile(r"[a-f0-9]{40}\Z")
HEX64 = re.compile(r"[a-f0-9]{64}\Z")
_REVIEW_STATUS = {
    "BSA459_INDEPENDENT_REVIEWER_NOT_PROVISIONED": (
        "EXTERNAL_INDEPENDENT_REVIEWER_AUTHORITY_ABSENT",
        "EXTERNAL_AUTHORIZATION_REQUIRED",
        "PROVISION_GENUINE_REVIEWER_VIA_PROTECTED_OWNER_PIN",
    ),
    "BSA459_AUTHENTIC_REVIEWER_EVIDENCE_NOT_RECEIVED": (
        "EXTERNAL_DETACHED_SCIENCE_REVIEW_NOT_RECEIVED",
        "EXTERNAL_EVIDENCE_REQUIRED",
        "WAIT_FOR_INDEPENDENT_EXACT_TASK_SIGNED_REVIEW",
    ),
    "BSA459_AUTHENTIC_SCIENCE_REVIEW_READY_FOR_SEPARATE_SIGN_ONCE": (
        "AUTHENTIC_REVIEW_VERIFIED_ADMISSION_SIGNER_NOT_RUN",
        "EXTERNAL_SIGNER_REQUIRED",
        "ROUTE_TO_SEPARATE_OWNER_PRIVATE_SIGN_ONCE_AND_READBACK",
    ),
    "BSA459_UNREGISTERED_SOURCE_REVIEW_FAMILY": (
        "REGISTERED_SOURCE_PROOF_FAMILY_ABSENT",
        "ENGINEERING_REPAIR_REQUIRED",
        "CREATE_SOURCE_BOUND_PROOF_FAMILY_WITH_ADVERSARIAL_TESTS",
    ),
    "BSA459_REVIEW_CONSUMER_INTEGRITY_HELD": (
        "REVIEW_CONSUMER_INTEGRITY_OR_TRUST_ROOT_INVALID",
        "ENGINEERING_TRIAGE_REQUIRED",
        "INVESTIGATE_TRUST_PIN_AND_SOURCE_FAILURE_WITHOUT_REKEYING",
    ),
}
_SENSITIVE_FIELDS = frozenset((
    "reviewerPrivateKey", "hmacKey", "credential", "token", "apiKey",
))


class RecoveryHold(ValueError):
    """An untrusted prior case cannot be overwritten to simulate progress."""


def _canonical(obj: object) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")


def _read(path: Path, limit: int = 8000) -> dict:
    if (path.is_symlink() or not path.is_file()
            or not 0 < path.stat().st_size <= limit):
        raise RecoveryHold("BSA460_DURABLE_CASE_UNSAFE")
    try:
        data = json.loads(path.read_text(encoding="ascii"))
    except (OSError, UnicodeError, ValueError) as exc:
        raise RecoveryHold("BSA460_DURABLE_CASE_UNREADABLE") from exc
    if not isinstance(data, dict):
        raise RecoveryHold("BSA460_DURABLE_CASE_NOT_OBJECT")
    return data


def _registry_verified(root: Path) -> None:
    """Reopen the *real* registered handler; never import arbitrary registry code."""
    if root.is_symlink() or not root.is_dir():
        raise RecoveryHold("BSA460_SOURCE_REPOSITORY_INVALID")
    try:
        matched = governor.lookup_registered_repair(root, HANDLER_ID)
    except (OSError, ValueError, TypeError, governor.GateStop) as exc:
        raise RecoveryHold("BSA460_REGISTERED_REPAIR_DISCOVERY_FAILED") from exc
    available = matched.get("matched") if isinstance(matched, dict) else None
    if (not isinstance(available, list)
            or not any(isinstance(v, dict)
                       and v.get("incidentId") == HANDLER_ID
                       and v.get("handler") == HANDLER
                       for v in available)):
        raise RecoveryHold("BSA460_BSA459_REGISTERED_HANDLER_MISSING")
    for rel, marker in (
        (HANDLER, "def inspect_review_consumer("),
        (NORMAL_ENTRY, "consumer.inspect_review_consumer("),
    ):
        target = root / rel
        if (target.is_symlink() or not target.is_file()
                or target.stat().st_size > 100_000
                or marker not in target.read_text(encoding="utf8")):
            raise RecoveryHold("BSA460_REVIEW_CONSUMER_NOT_WIRED_IN_NORMAL_PATH")


def _scope(report: dict) -> tuple[dict, dict, dict | None]:
    if not isinstance(report, dict):
        raise RecoveryHold("BSA460_UNTRUSTED_CONTROLLER_REPORT")
    academic = report.get("scientificAccepted")
    main = report.get("currentMainSha")
    count = report.get("noScienceGainCycles")
    if (type(academic) is not int or not 0 <= academic <= 429
            or not isinstance(main, str) or not HEX40.fullmatch(main)
            or type(count) is not int or count < 0
            or report.get("newAcademicAdmissions") != 0
            or report.get("publicationAuthorized") is not False):
        raise RecoveryHold("BSA460_UNTRUSTED_ACADEMIC_OR_MAIN_SCOPE")
    science = report.get("scienceEvidence")
    if (not isinstance(science, dict)
            or science.get("independentlyAccepted") != academic
            or science.get("newAcademicAdmissions") != 0
            or science.get("publicationAuthorized") is not False):
        raise RecoveryHold("BSA460_SIGNED_PREDECESSOR_NOT_REVERIFIED")
    review = report.get("reviewFirst")
    consumer = report.get("scientificReviewConsumer")
    completion = report.get("completionFirst")
    if review is None:
        return {}, {}, None
    if (not isinstance(review, dict)
            or review.get("newAcademicAdmissions") != 0
            or review.get("publicationAuthorized") is not False
            or type(review.get("reviewPending")) is not int
            or not 0 <= review["reviewPending"] <= 429 - academic):
        raise RecoveryHold("BSA460_UNTRUSTED_REVIEW_BACKLOG")
    if review["reviewPending"] == 0:
        if consumer is not None:
            raise RecoveryHold("BSA460_PHANTOM_CONSUMER_WITHOUT_BACKLOG")
        return review, {}, None
    if (not isinstance(completion, dict)
            or completion.get("newAcademicAdmissions") != 0
            or completion.get("publicationAuthorized") is not False):
        raise RecoveryHold("BSA460_UNTRUSTED_SOURCE_COMPLETION_STAGE")
    if consumer is None:
        return review, completion, None
    # BSA459's REAL exception handler is deliberately narrower than its
    # successful review receipt; it cannot claim the unverified predecessor
    # count, reviewer identity or raw-code execution. This exact failure must
    # enter engineering fault recovery rather than recursively fail BSA460.
    if (isinstance(consumer, dict)
            and consumer.get("status") ==
                "BSA459_REVIEW_CONSUMER_INTEGRITY_HELD"):
        failure = consumer.get("failureCode")
        if (consumer.get("newAcademicAdmissions") != 0
                or consumer.get("academicAcceptedByConsumer") is not False
                or consumer.get("studentPublicationAuthorized") is not False
                or not isinstance(failure, str)
                or not 1 <= len(failure) <= 180
                or consumer.get("externalScienceReviewAuthenticated") is True):
            raise RecoveryHold("BSA460_UNTRUSTED_FAILED_CONSUMER_RECEIPT")
        return review, completion, consumer
    if (not isinstance(consumer, dict)
            or consumer.get("newAcademicAdmissions") != 0
            or consumer.get("academicAcceptedByConsumer") is not False
            or consumer.get("studentPublicationAuthorized") is not False
            or consumer.get("rawModelCodeExecuted") is not False
            or consumer.get("verifiedScientificAcceptedBefore") != academic
            or type(consumer.get("verifiedScientificAcceptedBefore")) is not int):
        raise RecoveryHold("BSA460_CONSUMER_ATTEMPTED_UNTRUSTED_ACADEMIC_ADMISSION")
    return review, completion, consumer


def _triage(report: dict, review: dict, completion: dict,
            consumer: dict | None) -> tuple[str, str, str, bool]:
    """One finite cause and next dependency, no peer or model speculation."""
    if not review:
        # An absent review queue does not prove all other work is unblocked.
        # Ground a bounded generic engineering handoff in real lane evidence.
        blockers = report.get("isolatedBlockers", [])
        if not isinstance(blockers, list) or len(blockers) > 32:
            raise RecoveryHold("BSA460_INVALID_OTHER_LANE_BLOCKER_ROSTER")
        for item in blockers:
            if (not isinstance(item, dict)
                    or not isinstance(item.get("lane"), str)
                    or not isinstance(item.get("errorClass"), str)
                    or not 1 <= len(item["lane"]) <= 128
                    or not 1 <= len(item["errorClass"]) <= 180):
                raise RecoveryHold("BSA460_OTHER_LANE_BLOCKER_NOT_GROUNDED")
        if blockers:
            return ("OTHER_REGISTERED_OR_NEW_ENGINEERING_BLOCKER",
                    "ENGINEERING_TRIAGE_REQUIRED",
                    "REUSE_HISTORICAL_REMEDY_OR_PREPARE_REGISTERED_PR_AND_TESTS",
                    False)
        return ("NO_REGISTERED_SCIENCE_BACKLOG", "NO_ACTION",
                "CONTINUE_OTHER_AUTHORIZED_LANES", False)
    if review["reviewPending"] == 0:
        return ("NO_PENDING_SOURCE_BOUND_REVIEW", "NO_ACTION",
                "CONTINUE_OTHER_AUTHORIZED_LANES", False)
    if consumer is not None and consumer.get("status") in _REVIEW_STATUS:
        cause, dependency, action = _REVIEW_STATUS[consumer["status"]]
        if consumer["status"] == "BSA459_REVIEW_CONSUMER_INTEGRITY_HELD":
            return cause, dependency, action, False
        authentic = cause == "AUTHENTIC_REVIEW_VERIFIED_ADMISSION_SIGNER_NOT_RUN"
        if (consumer.get("externalScienceReviewAuthenticated") is not authentic
                or (authentic and (not isinstance(
                        consumer.get("verifiedExternalActorId"), str)
                        or not HEX64.fullmatch(str(
                            consumer.get("authenticatedReviewEvidenceSha256", "")))))):
            raise RecoveryHold("BSA460_CONSUMER_REVIEW_AUTHENTICITY_CONTRADICTED")
        # BSA480 restores the binding no-human reviewer policy. Only an
        # actual source-/head-/task-/policy-bound normal-path capability result
        # may supersede the older optional Ed25519-roster diagnosis. Missing
        # authenticated A107 Gemini transport is an ENGINEERING task; it is
        # not a successful scientific review, a human credential demand, or
        # permission to send to an unauthorized provider.
        auto = report.get("automatedScienceReview")
        if (consumer["status"] == "BSA459_INDEPENDENT_REVIEWER_NOT_PROVISIONED"
                and isinstance(auto, dict)
                and auto.get("status") == "BSA480_GEMINI_SOURCE_REVIEW_TRANSPORT_ABSENT"):
            if (auto.get("manualAcademicReviewerRequired") is not False
                    or auto.get("reviewRoute") !=
                        "AUTOMATED_SOURCE_GROUNDED_TWO_CONTEXT_GEMINI"
                    or auto.get("canonicalTaskId") != completion.get("taskId")
                    or auto.get("currentMainSha") != report.get("currentMainSha")
                    or auto.get("sourceProofEvidenceSha256") !=
                        completion.get("sourceEvidenceSha256")
                    or type(auto.get("verifiedScientificAcceptedBefore")) is not int
                    or auto.get("verifiedScientificAcceptedBefore") !=
                        report.get("scientificAccepted")
                    or auto.get("newAcademicAdmissions") != 0
                    or auto.get("newModelRequests") != 0
                    or auto.get("studentPublicationAuthorized") is not False):
                raise RecoveryHold("BSA480_UNTRUSTED_AUTOMATED_REVIEW_RESULT")
            return ("AUTHORIZED_A107_GEMINI_SOURCE_REVIEW_TRANSPORT_MISSING",
                    "ENGINEERING_REPAIR_REQUIRED",
                    "IMPLEMENT_SOURCE_BOUND_TWO_GEMINI_REVIEW_TRANSPORT_AND_RUN_BSA480_QA",
                    True)
        return (cause, dependency, action,
                consumer["status"] != "BSA459_REVIEW_CONSUMER_INTEGRITY_HELD")
    if consumer is not None:
        raise RecoveryHold("BSA460_UNKNOWN_CONSUMER_CANNOT_BE_AUTO_APPROVED")
    if (completion.get("status") ==
            "BSA447_REVIEW_REQUIRED_SOURCE_PROOF_IS_REAL"):
        return ("BSA446_REVIEW_CONSUMER_NOT_EXECUTED",
                "ENGINEERING_REPAIR_REQUIRED",
                "REPAIR_NORMAL_BSA400_REVIEW_CONSUMER_WIRING", False)
    return ("SOURCE_PROOF_OR_REVIEW_INVENTORY_NEEDS_REPAIR",
            "ENGINEERING_REPAIR_REQUIRED",
            "REGISTER_SOURCE_PROOF_FAMILY_AND_FIX_JOURNAL", False)


def _historical_matches(root: Path, report: dict, review: dict) -> list[str]:
    """Search registered history for the actual blocker, never execute code by name.

    Only already-explicitly allowlisted normal entrypoints can execute a
    repair. A registered unknown executable is an engineering candidate, not
    an authorization to import arbitrary historic Python on user machines.
    """
    if review:
        return [HANDLER_ID]
    found: set[str] = set()
    for row in report.get("isolatedBlockers", [])[:6]:
        try:
            previous = governor.lookup_registered_repair(root, row["errorClass"])
        except (OSError, ValueError, TypeError, governor.GateStop) as exc:
            raise RecoveryHold("BSA460_HISTORICAL_REMEDY_LOOKUP_FAILED") from exc
        matches = previous.get("matched") if isinstance(previous, dict) else None
        if not isinstance(matches, list) or len(matches) > 10:
            raise RecoveryHold("BSA460_HISTORICAL_LOOKUP_UNTRUSTED")
        for item in matches:
            if (not isinstance(item, dict)
                    or not isinstance(item.get("incidentId"), str)
                    or not isinstance(item.get("handler"), str)
                    or not item["handler"].startswith(
                        ("scripts/", "app_generator/", "app/"))
                    or ".." in Path(item["handler"]).parts
                    or (root / item["handler"]).is_symlink()
                    or not (root / item["handler"]).is_file()):
                raise RecoveryHold("BSA460_HISTORICAL_HANDLER_UNSAFE")
            found.add(item["incidentId"])
    return sorted(found)


def reconcile(*, root: Path, state_dir: Path, report: dict) -> dict:
    """Execute already-reviewed software routing and persist one case per state.

    Known handler is REOPENED (not just guessed from a marker); BSA459's
    recorded execution is checked. An engineering case is created once on
    new evidence; a repeated 15-minute tick cannot count as another repair.
    """
    _registry_verified(root)
    review, completion, consumer = _scope(report)
    cause, dependency, action, consumer_executed = _triage(
        report, review, completion, consumer)
    if dependency == "NO_ACTION":
        return {
            "status": "BSA460_NO_REGISTERED_REPAIR_ACTION_NEEDED",
            "newRecoveryCaseCreated": False,
            "runtimeHandlerExecuted": False,
            "newAcademicAdmissions": 0,
            "studentPublicationAuthorized": False,
        }
    historical = _historical_matches(root, report, review)
    current_head = report["currentMainSha"]
    academic = report["scientificAccepted"]
    task = completion.get("taskId") if completion else None
    evidence = completion.get("sourceEvidenceSha256") if completion else None
    for value in (task, evidence):
        if value is not None and (
                not isinstance(value, str) or HEX64.fullmatch(value) is None):
            raise RecoveryHold("BSA460_UNTRUSTED_TASK_OR_PROOF_ID")
    if (consumer_executed and
            (task is None or evidence is None or
             consumer["canonicalTaskId"] != task)):
        raise RecoveryHold("BSA460_ACTUAL_CONSUMER_TASK_SCOPE_NOT_MATCHED")
    # The case is a safe development/context handoff, not independent
    # scientific or owner approval. No private secrets or model code copied.
    case = {
        "schemaVersion": 1, "registeredIncidentId": HANDLER_ID if review else None,
        "registeredHandler": HANDLER if review else None,
        "normalEntrypoint": NORMAL_ENTRY,
        "originalSourceSha256": source.SOURCE_SHA,
        "frozenCandidateSha256": source.CANDIDATE_SHA,
        "academicAcceptedBefore": academic,
        "currentProtectedMainSha": current_head,
        "canonicalTaskId": task,
        "sourceProofEvidenceSha256": evidence,
        "observedRootCause": cause, "dependencyClass": dependency,
        "nextAuthorizedAction": action,
        "normalHandlerExecutionVerified": consumer_executed,
        "historicalRegisteredRemedyIds": historical,
        "historicalHandlerDiscoveryIsNotExecution": True,
        "reviewPending": review.get("reviewPending", 0),
        "otherLaneBlockers": (report.get("isolatedBlockers", [])
                              if not review else []),
        "reviewConsumerFailureCode": (consumer.get("failureCode") if consumer
                                       and consumer.get("status") ==
                                       "BSA459_REVIEW_CONSUMER_INTEGRITY_HELD"
                                       else None),
        "externalAcademicSignerAuthorizedByThisMechanism": False,
        "externalReviewerProvisionedByThisMechanism": False,
        "independentAcademicApprovalByThisMechanism": False,
        "rawModelCodeMayExecute": False,
        "newProviderCalls": 0,
        "newScheduledTasks": 0,
        "newAcademicAdmissions": 0,
        "studentPublicationAuthorized": False,
        "requiresNewSourceCodePR": dependency in (
            "ENGINEERING_REPAIR_REQUIRED", "ENGINEERING_TRIAGE_REQUIRED"),
        "noIdenticalRepairReplay": True,
    }
    encoded = _canonical(case)
    identity = sha256(encoded).hexdigest()
    case_dir = state_dir / CASE_ROOT
    if state_dir.is_symlink() or case_dir.is_symlink():
        raise RecoveryHold("BSA460_UNSAFE_RECOVERY_CASE_DIRECTORY")
    case_dir.mkdir(parents=True, exist_ok=True)
    target = case_dir / ("case-" + identity + ".json")
    if target.exists() or target.is_symlink():
        previous = _read(target)
        if _canonical(previous) != encoded:
            raise RecoveryHold("BSA460_SAME_ID_RECOVERY_CASE_TAMPERED")
        created = False
    else:
        # Use atomic create-only hardlink from a local fsynced temporary file;
        # if a second controller wins, it must match identical case bytes.
        fd, temp = tempfile.mkstemp(prefix=".bsa460-", dir=case_dir)
        try:
            with os.fdopen(fd, "wb") as out:
                out.write(encoded)
                out.flush()
                os.fsync(out.fileno())
            try:
                os.link(temp, target)
                created = True
            except FileExistsError:
                if _canonical(_read(target)) != encoded:
                    raise RecoveryHold("BSA460_CONCURRENT_CASE_ID_CONTENT_CONFLICT")
                created = False
        finally:
            Path(temp).unlink(missing_ok=True)
    return {
        "status": STATUS,
        "registeredIncidentId": HANDLER_ID if review else None,
        "cause": cause,
        "dependencyClass": dependency,
        "nextAuthorizedAction": action,
        "caseSha256": identity,
        "casePath": str(target),
        "newRecoveryCaseCreated": created,
        "sameBlockerNotReplayed": not created,
        "normalRegisteredHandlerExecuted": consumer_executed,
        "historicalRegisteredRemedyIds": historical,
        "newCodeAuthorStarted": False,
        "externalReviewOrSignerAutoForged": False,
        "engineeringTaskPrepared": case["requiresNewSourceCodePR"],
        "noScienceGainCycles": report["noScienceGainCycles"],
        "architecturalEscalationRequired": (
            report["noScienceGainCycles"] >= 6
            and dependency in ("ENGINEERING_REPAIR_REQUIRED",
                               "ENGINEERING_TRIAGE_REQUIRED")),
        "automaticContinueOtherEligibleLanes": True,
        "newAcademicAdmissions": 0,
        "studentPublicationAuthorized": False,
    }
