"""BSA447: pure completion-first decision policy for 429 source-bound tasks.

This is *planning only*. All inputs that claim independent review, hosted CI,
owner authorization or signed readback MUST come from separate trusted
verification adapters. This module cannot grant those capabilities, sign a
private receipt, merge code, send a model prompt, or mutate Chrome.
"""
from __future__ import annotations

from hashlib import sha256
import json
import re

_SHA64 = re.compile(r"[0-9a-f]{64}\Z")
_TOTAL = 429
_PROOF_STATUS = {
    "MISSING", "SOURCE_GROUNDED_UNADMITTED",
    "SOURCE_UNVERIFIED",
}
_REVIEW_STATUS = {
    "NOT_REVIEWED", "INDEPENDENTLY_APPROVED",
    "REJECTED",
}
_CODE_STATUS = {
    "NOT_REVIEWED", "EXACT_HEAD_CI_AND_CORE_REVIEW_VERIFIED",
}
_AUTH_STATUS = {
    "NOT_AUTHORIZED", "EXPLICIT_EXACT_SCOPE_AUTHORIZED",
}


class CompletionPlanHold(ValueError):
    """Invalid/ambiguous status must never authorize a speculative action."""


def _hash(*items: object) -> str:
    return sha256(json.dumps(items, ensure_ascii=True, sort_keys=True,
                             separators=(",", ":")).encode("ascii")).hexdigest()


def completion_scope(*, source_sha: str, candidate_sha: str,
                     task_id: str, signed_before: int) -> str:
    """Stable across maintenance Git heads; source/academic identity is not."""
    if (any(not isinstance(d, str) or not _SHA64.fullmatch(d)
            for d in (source_sha, candidate_sha, task_id))
            or type(signed_before) is not int
            or not 0 <= signed_before < _TOTAL):
        raise CompletionPlanHold("BSA447_COMPLETION_SCOPE_INVALID")
    return _hash("BSA447_COMPLETION_V1", source_sha, candidate_sha,
                 task_id, signed_before)


def choose_completion_action(
        *, source_sha: str, candidate_sha: str,
        task_id: str, signed_before: int, pending_count: int,
        source_reverified: bool,
        source_proof_status: str,
        source_proof_task_id: str | None,
        independently_verified_review: str,
        independently_verified_code: str,
        exact_scope_admission_permission: str,
        signed_after: int | None = None,
        new_signed_task_id: str | None = None,
        receipt_independently_reverified: bool = False,
        original_send_uncertain: bool = False,
        review_backlog_count: int = 0,
        repeated_no_gain_cycles: int = 0) -> dict:
    """Return one bounded next action; no side effects or implicit retry.

    Review/approval booleans in caller input are NOT signatures. This
    function is not an authorization decision: its result always denies
    direct signing, merging, model Sends and academic count modification.
    """
    scope = completion_scope(
        source_sha=source_sha, candidate_sha=candidate_sha,
        task_id=task_id, signed_before=signed_before)
    if (type(pending_count) is not int
            or pending_count != _TOTAL - signed_before
            or type(review_backlog_count) is not int
            or not 0 <= review_backlog_count <= pending_count
            or type(repeated_no_gain_cycles) is not int
            or repeated_no_gain_cycles < 0
            or type(source_reverified) is not bool
            or type(receipt_independently_reverified) is not bool
            or type(original_send_uncertain) is not bool
            or source_proof_status not in _PROOF_STATUS
            or independently_verified_review not in _REVIEW_STATUS
            or independently_verified_code not in _CODE_STATUS
            or exact_scope_admission_permission not in _AUTH_STATUS):
        raise CompletionPlanHold("BSA447_UNTRUSTED_COMPLETION_GATE_RECORD")
    if (signed_after is not None
            and (type(signed_after) is not int
                 or signed_after not in (signed_before, signed_before + 1))):
        raise CompletionPlanHold("BSA447_SIGNED_FRONTIER_JUMP_OR_ROLLBACK")
    if (new_signed_task_id is not None
            and (not isinstance(new_signed_task_id, str)
                 or not _SHA64.fullmatch(new_signed_task_id))):
        raise CompletionPlanHold("BSA447_UNSIGNED_OR_MALFORMED_READBACK_ID")
    if signed_after == signed_before + 1:
        if (not source_reverified or
                not receipt_independently_reverified or
                new_signed_task_id != task_id):
            raise CompletionPlanHold("BSA447_UNVERIFIED_SCIENCE_GAIN_CANNOT_COUNT")
        action = "ADVANCE_SIGNED_FRONTIER_AND_SELECT_DISTINCT_NEXT_TASK"
        stage = "SIGNED_READBACK_SUCCEEDED"
    elif (receipt_independently_reverified
          or new_signed_task_id is not None):
        raise CompletionPlanHold("BSA447_FORGED_OR_STALE_SIGNED_READBACK")
    elif not source_reverified:
        stage, action = (
            "SOURCE_INTEGRITY_HELD", "REOPEN_ORIGINAL_SOURCE_AND_SIGNED_ROSTER")
    elif source_proof_status == "SOURCE_UNVERIFIED":
        stage, action = (
            "SOURCE_PROOF_INVALID",
            "REPAIR_SOURCE_PROOF_WITH_EXACT_PDF_AND_NEGATIVE_TESTS")
    elif source_proof_status == "MISSING":
        stage, action = (
            "PROOF_FAMILY_MISSING",
            "RUN_REVIEWED_DETERMINISTIC_SOURCE_PROOF_FAMILY_OR_ENGINEER_ONE")
    elif source_proof_task_id != task_id:
        raise CompletionPlanHold("BSA447_OTHER_TASK_PROOF_CANNOT_RELABEL_TARGET")
    elif independently_verified_review == "REJECTED":
        stage, action = (
            "INDEPENDENT_SCIENCE_REVIEW_REJECTED",
            "REPAIR_SPECIFIC_REVIEW_FINDINGS_NO_NEW_MODEL_SEND")
    elif independently_verified_review != "INDEPENDENTLY_APPROVED":
        stage, action = (
            "INDEPENDENT_SCIENCE_REVIEW_UNAVAILABLE",
            "OBTAIN_GENUINELY_INDEPENDENT_SOURCE_REVIEW")
    elif independently_verified_code != "EXACT_HEAD_CI_AND_CORE_REVIEW_VERIFIED":
        stage, action = (
            "PROTECTED_CODE_REVIEW_UNAVAILABLE",
            "OBTAIN_EXACT_SHA_PROTECTED_CODE_REVIEW")
    elif exact_scope_admission_permission != "EXPLICIT_EXACT_SCOPE_AUTHORIZED":
        stage, action = (
            "ADMISSION_PERMISSION_UNAVAILABLE",
            "OBTAIN_EXACT_SOURCE_AND_TASK_OWNER_ADMISSION_AUTHORIZATION")
    else:
        stage, action = (
            "SIGNED_ACADEMIC_ADMISSION_PENDING",
            "INVOKE_SEPARATE_AUTHORIZED_SIGN_ONCE_AND_INDEPENDENT_READBACK")
    return {
        "status": "BSA447_COMPLETION_FIRST_NEXT_ACTION",
        "completionScope": scope,
        "stage": stage,
        "nextAction": action,
        "verifiedAcademicTasksBefore": signed_before,
        "verifiedAcademicTasksAfter": (
            signed_after if stage == "SIGNED_READBACK_SUCCEEDED"
            else signed_before),
        "reviewBacklogCount": review_backlog_count,
        "noGainCycles": repeated_no_gain_cycles,
        "noGainEscalation": repeated_no_gain_cycles >= 3
            and stage != "SIGNED_READBACK_SUCCEEDED",
        "nonProgressReasonSpecific": stage,
        "existingModelSendUncertain": original_send_uncertain,
        "mayReplayUncertainSend": False,
        "mayLaunchNewModelProposal": False,
        "mayPromoteRawModelSource": False,
        "maySignScienceDirectly": False,
        "mayMergeProtectedCodeDirectly": False,
        "newAcademicAdmissionsByPlanner": 0,
        "studentPublicationAuthorized": False,
        "requiresSeparateTrustedAdapters": True,
    }
