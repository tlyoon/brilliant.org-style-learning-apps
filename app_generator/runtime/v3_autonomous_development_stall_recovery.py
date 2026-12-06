"""BSA413: normal-path, evidence-based academic stall and author-availability guard.

A repeating successful read-only audit is NOT scientific development. Never
invent an unattended model worker, call Codex/paid providers, sign a proof, or
change user-owned scheduled tasks. This reviewed handler is consumed by BSA400.
"""
from __future__ import annotations

from hashlib import sha256
import json
from typing import Any, Callable

TOTAL = 429
SIGNATURE = "BSA413_ARCHITECTURAL_NO_CREATIVE_DEVELOPMENT_WORKER"
INCIDENT = "BSA-20261206-413"
AUTHOR_REMEDY = "IMPLEMENT_AND_VERIFY_AUTHORIZED_NON_CODEX_SOURCE_PROOF_WORKER"


def _token(count: int, head: str) -> str:
    return sha256(json.dumps([count, head], separators=(",", ":")).encode("ascii")).hexdigest()


def evaluate_continuation(*, previous: dict[str, Any], verified_count: int,
                          current_main: str, academic_evidence_verified: bool,
                          author_configured: bool = False,
                          verified_worker_start: dict | None = None,
                          verify_running_worker: Callable[[dict], bool] | None = None) -> dict[str, Any]:
    """Classify the real frontier; no external or creative side effects.

    Future author attachment must independently validate a start acknowledgment;
    a caller's claimed 'configured' boolean never counts as a worker start.
    """
    if (type(verified_count) is not int or not 0 <= verified_count <= TOTAL
            or not isinstance(current_main, str) or len(current_main) != 40
            or any(c not in "0123456789abcdef" for c in current_main)
            or not isinstance(previous, dict)
            or type(academic_evidence_verified) is not bool
            or type(author_configured) is not bool):
        raise ValueError("BSA413_INVALID_PROGRESS_OR_MAIN_EVIDENCE")
    prior = previous.get("scientificAccepted")
    if type(prior) is int and prior > verified_count:
        raise ValueError("BSA413_SIGNED_SCIENCE_ROLLBACK_DENIED")
    same = type(prior) is int and prior == verified_count
    earlier = previous.get("noScienceGainCycles", 0)
    if type(earlier) is not int or earlier < 0:
        raise ValueError("BSA413_CORRUPT_STALL_COUNTER")
    cycles = earlier + 1 if same else 0
    if not academic_evidence_verified:
        return {
            "status": "BSA413_SOURCE_RECEIPTS_NOT_INDEPENDENTLY_VERIFIED",
            "noScienceGainCycles": cycles,
            "architecturalBlocker": None,
            "newAcademicAdmissions": 0,
            "workerStarted": False,
            "academicAcceptanceAdvanced": False,
        }
    # A model flag or a fabricated job receipt cannot be a real start.
    receipt = verified_worker_start
    start_verified = bool(
        author_configured
        and isinstance(receipt, dict)
        and receipt.get("independentlyVerified") is True
        and receipt.get("workerKind") == "REVIEWED_NON_CODEX_SOURCE_PROOF_AUTHOR"
        and receipt.get("currentMainSha") == current_main
        and receipt.get("scientificPredecessorCount") == verified_count
        and isinstance(receipt.get("processId"), int)
        and receipt["processId"] > 0
        and receipt.get("liveProcessObserved") is True
        and verify_running_worker is not None
        and verify_running_worker(receipt) is True
    )
    blocked = verified_count < TOTAL and not start_verified
    return {
        "status": ("BSA413_UNRESOLVED_CREATIVE_WORKER_ABSENT" if blocked
                   else "BSA413_VERIFIED_AUTHOR_RUNNING" if start_verified
                   else "BSA413_ALL_SCIENCE_TASKS_VERIFIED"),
        "noScienceGainCycles": cycles,
        "verifiedHighWater": verified_count,
        "workFingerprint": _token(verified_count, current_main),
        "stalled": blocked and cycles >= 2,
        "architecturalEscalationRequired": blocked and cycles >= 6,
        "architecturalBlocker": ({
            "signature": SIGNATURE,
            "incidentId": INCIDENT,
            "rootCause": "BSA400_ONLY_VERIFIES_PREVIOUSLY_AUTHORED_PROOFS",
            "handlerExecuted": "app_generator.runtime.v3_autonomous_development_stall_recovery.evaluate_continuation",
            "historicalRemediesReviewed": ["BSA384", "BSA385", "BSA394", "BSA411", "BSA412"],
            "nextAction": AUTHOR_REMEDY,
            "retryDisposition": "DO_NOT_REPEAT_SOURCE_FREE_TICK_AS_A_CREATIVE_REPAIR",
        } if blocked else None),
        "workerStarted": start_verified,
        "workerStartReceiptVerified": start_verified,
        "nextSourceProofJobState": ("BLOCKED_MISSING_AUTHORIZED_CODE_AUTHOR" if blocked
                                    else "START_VERIFIED" if start_verified
                                    else "NOT_NEEDED"),
        "newAcademicAdmissions": 0,
        "academicAcceptanceAdvanced": verified_count > prior if type(prior) is int else False,
        "noCodex": True,
        "paidProviderCalls": 0,
        "publicationAuthorized": False,
        "newScheduledTaskCreated": False,
    }
