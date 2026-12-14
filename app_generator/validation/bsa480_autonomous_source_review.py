"""Source-bound A107 routing and a once-only two-context review boundary."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import tempfile
from typing import Callable, Literal, Protocol

from app_generator.validation import bsa451_live_original_source_review_bridge as original
from app_generator.validation.bsa450_detached_review_admission import admission_subject
from app_generator.validation.bsa459_external_science_review_consumer import PRODUCER

ABSENT = "BSA480_GEMINI_SOURCE_REVIEW_TRANSPORT_ABSENT"
HELD = "BSA480_AUTONOMOUS_SOURCE_REVIEW_INTEGRITY_HELD"
SIGNER_REQUIRED = "BSA480_AI_REVIEW_CORROBORATED_AWAITING_TRUSTED_SIGNER"
NEXT = "EXECUTE_BSA480_TRANSPORT_QA_AND_REQUIRE_SEPARATE_AUTHORIZED_ADAPTER"
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
ROLE_INSTRUCTIONS = {
    "physics-adversary": "Try to falsify the candidate's physics, including unequal masses, "
                         "opposite velocities and vector cancellation. Report counterexamples.",
    "language-and-learner-adversary": "Check English, Malay and Chinese for equivalent "
                                     "physical conditions, misleading phrasing and omitted qualifiers.",
}
POLICIES = {
    "docs/decisions/0024-autonomous-ai-academic-review.md":
        "a0ebecc36b0c9cf9d4c90d5d98558b7ba9d40e3c7208363bb7746868cdc4ddc8",
    "docs/decisions/0038-gemini-only-v3-reviewers.md":
        "e025d630bb1be6b4d0a3a7a100d24cb23d68155524f0ee51fcd7c928a04add38",
    "docs/decisions/0039-native-gemini-api-review-worker.md":
        "400c2b0e078521dc6eadd133938cd3ce4bf9d7033e442ad759e3d7bc44aaf0e7",
    "docs/v3_paid_gemini_review_authorization_20261117.json":
        "d3e9ade62c8693265b97329c5d7bd33afad4de9a1db49abb0809f5820fd7ff81",
}


class ReviewHold(ValueError):
    """A review prerequisite has not been proved."""


def canonical(body: object) -> bytes:
    return json.dumps(body, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")


def digest(body: object) -> str:
    return sha256(canonical(body)).hexdigest()


def record_once(path: Path, body: dict) -> bool:
    """Fsync then publish a complete claim or receipt without replacement."""
    directory = path.parent
    if directory.resolve() != directory.absolute() or path.is_symlink():
        raise ReviewHold("BSA480_UNSAFE_JOURNAL_PATH")
    directory.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix=".bsa480-", dir=directory)
    try:
        with os.fdopen(fd, "wb") as out:
            out.write(canonical(body))
            out.flush()
            os.fsync(out.fileno())
        try:
            os.link(temp, path)
        except FileExistsError:
            return False
        return True
    finally:
        Path(temp).unlink(missing_ok=True)


def policy_sha(root: Path) -> str:
    """Read the accepted decisions and the narrower, unchanged paid charter."""
    for relative, expected in POLICIES.items():
        path = root / relative
        if (path.resolve() != path.absolute() or not path.is_file()
                or not 0 < path.stat().st_size < 20000
                or sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != expected):
            raise ReviewHold("BSA480_REVIEW_POLICY_MISSING_OR_CHANGED")
    return digest(POLICIES)


@dataclass(frozen=True)
class ReviewVersion:
    source_sha: str
    candidate_sha: str
    task_id: str
    proof_sha: str
    passage_sha: str
    predecessor_sha: str
    code_head: str
    policy_sha: str

    @property
    def version_sha(self) -> str:
        return digest(asdict(self))


@dataclass(frozen=True)
class Session:
    provider: str
    model: str
    role: str
    actor_id: str
    session_id: str
    provenance_sha: str


@dataclass(frozen=True)
class ReviewRequest:
    version: ReviewVersion
    session: Session
    instructions: str

    @property
    def request_sha(self) -> str:
        return digest(asdict(self))


@dataclass(frozen=True)
class ReviewReply:
    request_sha: str
    provider_request_id: str
    response_sha: str
    verdict: Literal["PASS", "FAIL", "REVIEW_REQUIRED"]


@dataclass(frozen=True)
class TransportGrant:
    version_sha: str
    transport_id: str
    authorization_sha: str
    expires_utc: datetime
    physical_no_popup_and_no_focus: bool


class GeminiTransport(Protocol):
    transport_id: str

    def prepare(self, version: ReviewVersion) -> tuple[Session, Session]:
        """Reserve two fresh contexts without sending any model requests."""

    def invoke_once(self, request: ReviewRequest) -> ReviewReply:
        """Send bounded generated-only text, without original assets or retry."""


class ReviewAuthority(Protocol):
    """A separate trusted integration must verify original provider evidence.

    Implementations must verify the host, current head, exact candidate payload,
    quota, generated-text transfer scope, deadlines, and physical desktop
    acceptance from independent records. Model output is never provenance.
    """

    def authorize(self, version: ReviewVersion, transport_id: str) -> TransportGrant:
        """Verify a separate exact-version A107 grant outside the old V3 charter."""

    def verify_session(self, request: ReviewRequest, grant: TransportGrant) -> None:
        """Verify provider-issued context, reviewer ownership, and role isolation or raise."""

    def verify_reply(self, request: ReviewRequest, reply: ReviewReply,
                     grant: TransportGrant) -> None:
        """Verify provider response, exact request and parsed verdict independently or raise."""


def bind_version(subject: dict, *, head: str, predecessor_sha: str,
                 policy: str) -> ReviewVersion:
    """Validate the exact canonical subject returned by the original-source checker."""
    if not isinstance(subject, dict):
        raise ReviewHold("BSA480_ORIGINAL_A107_SUBJECT_MISSING_OR_CHANGED")
    passage = subject.get("originalPdfPassageSha256")
    if (not all(isinstance(value, str) and HEX64.fullmatch(value)
                for value in (passage, predecessor_sha, policy))
            or type(subject.get("signedBefore")) is not int
            or subject != admission_subject(
                source_sha=original.SOURCE_SHA, candidate_sha=original.CANDIDATE_SHA,
                task_id=original.TASK_ID, evidence_sha=original.EXPECTED_SOURCE_PROOF,
                source_passage_sha=passage, signed_before=106, reviewed_code_head=head)):
        raise ReviewHold("BSA480_ORIGINAL_A107_SUBJECT_MISSING_OR_CHANGED")
    return ReviewVersion(original.SOURCE_SHA, original.CANDIDATE_SHA, original.TASK_ID,
                         original.EXPECTED_SOURCE_PROOF, passage, predecessor_sha, head, policy)


def route_report(version: ReviewVersion, status: str = ABSENT, **extra) -> dict:
    return {
        "status": status, "versionSha256": version.version_sha,
        "policySha256": version.policy_sha, "originalPdfPassageSha256": version.passage_sha,
        "canonicalTaskId": version.task_id, "sourceProofEvidenceSha256": version.proof_sha,
        "currentMainSha": version.code_head, "signedPredecessorSha256": version.predecessor_sha,
        "reviewRoute": "AUTOMATED_SOURCE_GROUNDED_TWO_CONTEXT_GEMINI",
        "manualAcademicReviewerRequired": False, "externalDetachedReviewOptional": True,
        "verifiedScientificAcceptedBefore": 106, "newAcademicAdmissions": 0,
        "trustedAcademicSignerRequired": True, "independent429TaskReadbackRequired": True,
        "studentPublicationAuthorized": False, "newModelRequests": 0,
        "authenticatedAIReviews": 0, "nextAction": NEXT, **extra,
    }


def _requests(version: ReviewVersion, sessions: tuple[Session, Session]) -> tuple[ReviewRequest, ...]:
    if (not isinstance(sessions, tuple) or len(sessions) != 2
            or any(not isinstance(item, Session) for item in sessions)
            or {item.role for item in sessions} != ROLE_INSTRUCTIONS.keys()):
        raise ReviewHold("BSA480_TWO_DISTINCT_REVIEWER_ROLES_REQUIRED")
    for session in sessions:
        if (session.provider != "gemini_api" or session.actor_id.casefold() == PRODUCER.casefold()
                or any(not re.fullmatch(r"[\w./:@-]{3,160}", val, re.ASCII)
                       for val in (session.model, session.actor_id, session.session_id))
                or not HEX64.fullmatch(session.provenance_sha)):
            raise ReviewHold("BSA480_REVIEWER_PROVIDER_OR_PROVENANCE_INVALID")
    for field in ("actor_id", "session_id", "provenance_sha"):
        if len({getattr(item, field).casefold() for item in sessions}) != 2:
            raise ReviewHold("BSA480_REVIEWER_CONTEXT_REUSED")
    roles = {item.role: item for item in sessions}
    return tuple(ReviewRequest(version, roles[role], prompt)
                 for role, prompt in ROLE_INSTRUCTIONS.items())


def reconcile(*, root: Path, journal: Path, head: str, predecessor_sha: str,
              reopen_subject: Callable[[], dict], transport: GeminiTransport | None = None,
              authority: ReviewAuthority | None = None) -> dict:
    """Execute only at a separately authorized transport boundary. BSA400 supplies none."""
    policy = policy_sha(root)
    version = bind_version(reopen_subject(), head=head, predecessor_sha=predecessor_sha,
                           policy=policy)
    if transport is None:
        return route_report(version)
    if authority is None:
        return route_report(version, "BSA480_GEMINI_TRANSPORT_AUTHORIZATION_ABSENT")

    def verify_grant() -> TransportGrant:
        grant = authority.authorize(version, transport.transport_id)
        now = datetime.now(timezone.utc)
        if (not isinstance(grant, TransportGrant) or grant.version_sha != version.version_sha
                or grant.transport_id != transport.transport_id
                or not HEX64.fullmatch(grant.authorization_sha)
                or grant.physical_no_popup_and_no_focus is not True
                or grant.expires_utc.tzinfo is None
                or not now < grant.expires_utc <= now + timedelta(minutes=15)):
            raise ReviewHold("BSA480_TRANSPORT_SCOPE_OR_PHYSICAL_DESKTOP_UNVERIFIED")
        return grant

    grant = verify_grant()
    # A code refresh or adapter change must not retry this same scientific task.
    directory = journal / version.task_id
    intent = {"version": asdict(version), "transportId": grant.transport_id,
              "authorizationSha256": grant.authorization_sha}
    if not record_once(directory / "intent.json", intent):
        return route_report(version, "BSA480_PRIOR_REVIEW_ATTEMPT_NO_REPLAY",
                            nextAction="RECONCILE_ORIGINAL_PROVIDER_EVIDENCE")

    attempts = 0
    replies: list[ReviewReply] = []
    status = "BSA480_REVIEW_REQUIRES_REPAIR_OR_EVIDENCE"
    try:
        requests = _requests(version, transport.prepare(version))
        for request in requests:
            authority.verify_session(request, grant)
        for request in requests:
            if (verify_grant() != grant or policy_sha(root) != policy
                    or bind_version(reopen_subject(), head=head, predecessor_sha=predecessor_sha,
                                    policy=policy) != version):
                raise ReviewHold("BSA480_ORIGINAL_REVIEW_SCOPE_CHANGED")
            if not record_once(directory / (request.session.role + "-intent.json"), {
                "parentSha256": digest(intent), "request": asdict(request),
            }):
                raise ReviewHold("BSA480_ROLE_REQUEST_ALREADY_CLAIMED")
            attempts += 1
            reply = transport.invoke_once(request)
            if (not isinstance(reply, ReviewReply) or reply.request_sha != request.request_sha
                    or not re.fullmatch(r"[\w./:@-]{3,160}", reply.provider_request_id, re.ASCII)
                    or not HEX64.fullmatch(reply.response_sha)
                    or reply.verdict not in ("PASS", "FAIL", "REVIEW_REQUIRED")
                    or any(old.provider_request_id == reply.provider_request_id
                           or old.response_sha == reply.response_sha for old in replies)):
                raise ReviewHold("BSA480_UNBOUND_OR_REPLAYED_PROVIDER_REPLY")
            authority.verify_reply(request, reply, grant)
            if not record_once(directory / (request.session.role + "-reply.json"), asdict(reply)):
                raise ReviewHold("BSA480_ROLE_REPLY_ALREADY_RECORDED")
            replies.append(reply)
            if reply.verdict != "PASS":
                break
        if len(replies) == 2 and all(reply.verdict == "PASS" for reply in replies):
            if (verify_grant() != grant or policy_sha(root) != policy
                    or bind_version(reopen_subject(), head=head, predecessor_sha=predecessor_sha,
                                    policy=policy) != version):
                raise ReviewHold("BSA480_ORIGINAL_REVIEW_SCOPE_CHANGED")
            status = SIGNER_REQUIRED
    except Exception:
        # After the durable claim, even an unexpected adapter failure cannot
        # trigger a retry or another role. The original transport owns readback.
        status = "BSA480_REVIEW_ATTEMPT_HELD_NO_REPLAY"

    result = route_report(
        version, status, newModelRequests=attempts, authenticatedAIReviews=len(replies),
        nextAction=("VERIFY_SEPARATE_TRUSTED_SIGNER_AND_429_TASK_READBACK"
                    if status == SIGNER_REQUIRED else "RECONCILE_ORIGINAL_REVIEW_EVIDENCE"))
    if not record_once(directory / "terminal.json", {"parentSha256": digest(intent), **result}):
        raise ReviewHold("BSA480_REVIEW_TERMINAL_ALREADY_RECORDED")
    return result
