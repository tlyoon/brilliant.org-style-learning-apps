"""BSA464: recover the binding no-human academic reviewer pathway, fail closed.

Decision 0024 authorizes genuinely independent AI academic reviews, and
Decisions 0038/0039 implement distinct Gemini contexts. BSA459's optional
external Ed25519 route must not become a mandatory human-review dependency.

This component is deliberately a *read-only* capability selector, not an
AI model, a reviewer, or an academic signer. It runs after BSA461 re-verifies
the original Serway PDF, frozen package, signed A106 and exact A107 subject.
It NEVER invents an AI response, performs a provider Send, adds a reviewer
key, grants a paid call, signs HMAC, or increments the academic frontier.
"""
from __future__ import annotations

import json
from pathlib import Path
import re

from app_generator.validation import bsa451_live_original_source_review_bridge as original

_HEX40 = re.compile(r"[0-9a-f]{40}\Z")
_HEX64 = re.compile(r"[0-9a-f]{64}\Z")
_POLICIES = {
    "docs/decisions/0024-autonomous-ai-academic-review.md": (
        "Without Mandatory Human Approval", "Human review is optional",
        "AI model consensus alone"),
    "docs/decisions/0038-gemini-only-v3-reviewers.md": (
        "must both be Gemini", "two separate", "ChatGPT"),
    "docs/decisions/0039-native-gemini-api-review-worker.md": (
        "two distinct", "no ChatGPT", "no PDF"),
}
_PAID_CHARTER = "docs/v3_paid_gemini_review_authorization_20261117.json"

STATUS = "BSA464_AUTOMATED_GEMINI_SOURCE_REVIEW_TRANSPORT_NOT_PROVEN"
NEXT_ACTION = "DISCOVER_AUTHORIZED_NONDISRUPTIVE_TWO_GEMINI_SOURCE_REVIEWER_WITH_REAL_ORIGINAL_PDF_EVIDENCE"


class AutonomousReviewHold(ValueError):
    """An unsafe, unproven or altered automated academic review route."""


def _review_policy(root: Path) -> dict:
    """Reopen reviewed historical policy; no generic 'model PASS' bypass."""
    if root.is_symlink() or not root.is_dir():
        raise AutonomousReviewHold("BSA464_UNTRUSTED_REPOSITORY_ROOT")
    for relative, markers in _POLICIES.items():
        path = root / relative
        if (path.is_symlink() or not path.is_file()
                or not 100 < path.stat().st_size < 20000):
            raise AutonomousReviewHold("BSA464_MISSING_HISTORICAL_AI_REVIEW_POLICY")
        try:
            value = path.read_text(encoding="utf8")
        except (OSError, UnicodeError) as exc:
            raise AutonomousReviewHold("BSA464_UNREADABLE_HISTORICAL_POLICY") from exc
        if not all(marker in value for marker in markers):
            raise AutonomousReviewHold("BSA464_HISTORICAL_AI_REVIEW_POLICY_CHANGED")
    charter_path = root / _PAID_CHARTER
    if (charter_path.is_symlink() or not charter_path.is_file()
            or not 50 < charter_path.stat().st_size < 12000):
        raise AutonomousReviewHold("BSA464_PAID_REVIEW_SCOPE_UNVERIFIED")
    try:
        charter = json.loads(charter_path.read_text(encoding="utf8"))
    except (OSError, ValueError, UnicodeError) as exc:
        raise AutonomousReviewHold("BSA464_PAID_REVIEW_SCOPE_INVALID") from exc
    if (not isinstance(charter, dict)
            or charter.get("protectedHistoricalSection") != "section-9-1"
            or charter.get("provider") != "gemini_api"
            or charter.get("authorizedHost") != "Yoga 6"
            or charter.get("allowSourcePDFUpload") is not False
            or charter.get("allowAutomatedScheduler") is not False
            or charter.get("publicationAuthorized") is not False
            or "section-9-1" in charter.get("allowedSectionsForOriginalReviews", ())):
        raise AutonomousReviewHold("BSA464_A107_PAID_PROVIDER_NOT_AUTHORIZED")
    return {
        "ownerAcceptedNoHumanReviewDecision": "0024",
        "twoGeminiRoleDecision": "0038",
        "generatedOnlyApiDecision": "0039",
        "a107PaidGeminiApiAuthorized": False,
    }


def select(*, root: Path, subject: dict, reviewer_roster: dict,
           protected_main: str) -> dict:
    """Select an automated follow-up, never claim that a reviewer ran.

    Legacy BSA459 remains an optional authenticated signed-review consumer.
    An absent external reviewer is not an instruction to solicit a human
    reviewer. A107 requires genuine original-PDF semantics (including
    English, Malay, Chinese), adversarial physics checks, two independent
    attributed Gemini *responses*, and distinct secure academic signing.
    """
    if (not isinstance(protected_main, str)
            or not _HEX40.fullmatch(protected_main)
            or not isinstance(subject, dict)
            or subject.get("schemaVersion") != 1
            or subject.get("sourceSha256") != original.SOURCE_SHA
            or subject.get("candidateSha256") != original.CANDIDATE_SHA
            or subject.get("canonicalTaskId") != original.TASK_ID
            or subject.get("sourceProofEvidenceSha256") != original.EXPECTED_SOURCE_PROOF
            or not isinstance(subject.get("originalPdfPassageSha256"), str)
            or not _HEX64.fullmatch(subject["originalPdfPassageSha256"])
            or subject.get("signedBefore") != 106
            or type(subject.get("signedBefore")) is not int
            or subject.get("signedAfterRequested") != 107
            or subject.get("reviewedCodeHead") != protected_main
            or subject.get("publicationAuthorized") is not False):
        raise AutonomousReviewHold("BSA464_UNTRUSTED_ORIGINAL_A107_SCOPE")
    if (not isinstance(reviewer_roster, dict)
            or reviewer_roster.get("ownerProvisioned") is not False
            or reviewer_roster.get("scienceReviewerPublicKeys") not in (None, {})
            or reviewer_roster.get("reviewedCodeHead") not in (None,)):
        raise AutonomousReviewHold("BSA464_NOT_AN_UNPROVISIONED_EXTERNAL_REVIEW_CASE")
    policy = _review_policy(root)
    return {
        "status": STATUS,
        "reviewRoute": "AUTOMATED_SOURCE_GROUNDED_TWO_CONTEXT_GEMINI",
        "historicOwnerDecision": policy["ownerAcceptedNoHumanReviewDecision"],
        "historicGeminiDecisions": [
            policy["twoGeminiRoleDecision"],
            policy["generatedOnlyApiDecision"],
        ],
        "subjectTaskId": subject["canonicalTaskId"],
        "sourceSha256": subject["sourceSha256"],
        "candidateSha256": subject["candidateSha256"],
        "reviewedCodeHead": protected_main,
        "manualAcademicReviewerRequired": False,
        "sourceProducerMaySelfReview": False,
        "expectedReviewerRoles": ["physics_adversary", "multilingual_semantics_adversary"],
        "actualModelReviewerSessions": 0,
        "actualIndependentReviewerReceipts": 0,
        "sourcePdfMustBeIndependentlyChecked": True,
        "generatedOnlyV3ApiNotSourceReviewForA107": True,
        "nativePaidApiAuthorizedForA107": False,
        "interactiveDesktopTakeoverAuthorized": False,
        "newModelRequests": 0,
        "newAcademicAdmissions": 0,
        "signerIsolatedFromSourceProducer": True,
        "automatedSigningGrantedByThisPlanner": False,
        "studentPublicationAuthorized": False,
        "nextAuthorizedAction": NEXT_ACTION,
    }
