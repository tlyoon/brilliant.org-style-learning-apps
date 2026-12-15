"""BSA483: independent, project-only engineering Codex role boundary.

Never rewrite the BSA400 NoCodex scheduler's scope or authorize a model from
a cached selection receipt. A SOURCE-SCOPE approval and a real host/model
start are distinct stages. This module makes no model, provider, shell, Git
or academic signer calls and does not import BSA400.
"""
from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path

from scripts import bosla_portable_development_governor as governor

ROLE = Path("docs/bosla_bsa483_independent_codex_authorization.json")
ROLE_PIN = Path("docs/bosla_bsa483_independent_codex_pin.json")
PROJECT = Path("docs/bosla_portable_development_policy_v9.json")
CODEX = Path("docs/bosla_bsa465_conditional_codex_policy.json")
EXPECTED_MODEL = "gpt-6.1-sol"
MASTER_STATUS = "WITHIN_RECENT_LIVE_ATTESTATION_WINDOW"


class EngineeringRoleHold(ValueError):
    """Proven source or current runtime evidence missing; no model Send."""


def _json(root: Path, rel: Path, limit: int = 15000) -> dict:
    p = root / rel
    if (p.is_symlink() or not p.is_file() or p.stat().st_size == 0
            or p.stat().st_size > limit):
        raise EngineeringRoleHold("BSA483_MISSING_OR_UNSAFE_VERIFIED_SCOPE")
    try:
        obj = json.loads(p.read_text(encoding="utf-8"))
    except (UnicodeError, OSError, ValueError) as exc:
        raise EngineeringRoleHold("BSA483_MALFORMED_SCOPE") from exc
    if type(obj) is not dict:
        raise EngineeringRoleHold("BSA483_NONOBJECT_SCOPE")
    return obj


def verified_source_scope(root: Path) -> dict:
    """Read real SHA-pinned project policy; L2 remains no-Codex."""
    try:
        validated = governor.validate_project_policy(root)
    except (OSError, ValueError, governor.GateStop) as exc:
        raise EngineeringRoleHold("BSA483_CURRENT_PROJECT_POLICY_UNVERIFIED") from exc
    project = _json(root, PROJECT)
    scoped = _json(root, ROLE)
    pinned = _json(root, ROLE_PIN)
    codex = _json(root, CODEX)
    actual = sha256((root / ROLE).read_bytes()).hexdigest()
    required = (
        validated.get("codexAllowed") is False
        and project.get("codexAllowed") is False
        and project.get("independentEngineeringCodexAllowed") is True
        and project.get("independentEngineeringCodexRole") ==
            "source-bound-independent-L1-L3-only"
        and project.get("independentEngineeringCodexAuthorizationDate") == "2026-12-15"
        and project.get("independentEngineeringCodexMaxPerMalaysiaDay") == 2
        and project.get("independentEngineeringCodexPerIssueMaxPerMalaysiaDay") == 1
        and project.get("independentEngineeringCodexPreferredModel") == EXPECTED_MODEL
        and project.get("independentEngineeringCodexRequiresPhysicalQuietHostProof") is True
        and project.get("independentEngineeringCodexMayModifyL2Authorization") is False
        and scoped.get("kind") == "BOSLA_INDEPENDENT_ENGINEERING_L3_SCOPED_DIRECTIVE"
        and scoped.get("approvedForSourceDevelopment") is True
        and scoped.get("codexEngineeringRoleAuthorized") is True
        and scoped.get("existingBSA400NoCodexTaskRemainsUnchanged") is True
        and scoped.get("protectedCoreMergeAuthorizedByThisRecord") is False
        and scoped.get("studentPublicationAuthorized") is False
        and scoped.get("maxLaunchesPerMalaysiaDay") == 2
        and scoped.get("maxLaunchesPerIssuePerMalaysiaDay") == 1
        and scoped.get("quietHostVerified") is False
        and scoped.get("preferredModel") == EXPECTED_MODEL
        and pinned.get("authorizationPath") == str(ROLE).replace("\\", "/")
        and pinned.get("sha256") == actual
        and pinned.get("protectedCoreReleasePermission") is False
        and codex.get("enabled") is True
        and codex.get("preferredModel") == EXPECTED_MODEL
        and codex.get("maxLaunchesPerMalaysiaDay") == 2
        and codex.get("maxAttemptsPerIssuePerMalaysiaDay") == 1
        and codex.get("noPopupsAndNoFocusChangeRequired") is True
        and codex.get("newSchedulerCreated") is not True
    )
    if not required:
        raise EngineeringRoleHold("BSA483_ENGINEERING_SCOPE_OR_PIN_DISAGREES")
    return {
        "status": "BSA483_REVIEWED_L1_L3_ENGINEERING_SOURCE_SCOPE",
        "ownerScopeSha256": actual,
        "sourceRole": "INDEPENDENT_ENGINEERING_L3_ONLY",
        "l2CodexAllowed": False,
        "l3SourceDevelopmentAuthorized": True,
        "protectedMergeAuthorized": False,
        "academicAdmissionAuthorized": False,
        "studentPublicationAuthorized": False,
        "preferredModel": EXPECTED_MODEL,
        "dailyBudget": 2,
        "perIssueDailyBudget": 1,
    }


def evaluate(*, root: Path, master: dict | None = None,
             quiet_host: dict | None = None,
             model_access: dict | None = None,
             verified_worker_inventory: dict | None = None,
             now: datetime | None = None) -> dict:
    """Finite, independently callable source/host/model guard.

    Nothing in this function invokes Codex. A READY status is only eligibility
    to pass to BSA465's independent Send-boundary worktree/claim rechecks.
    """
    scope = verified_source_scope(root)
    result = {
        **scope, "codeWorkerStarted": False, "codexInvoked": False,
        "newAcademicAdmissions": 0,
        "codeIntegrated": False,
        "studentPublicationAuthorized": False,
    }

    def held(reason: str) -> dict:
        return {**result, "status": "BSA483_L3_GUARDED_EXECUTION_HELD",
                "reason": reason}

    if (not isinstance(master, dict)
            or master.get("contractVerificationMode") != MASTER_STATUS
            or master.get("remoteFreshnessVerifiedThisCycle") is not True):
        return held("BSA483_FRESH_AUTHENTICATED_LIVE_MASTER_REQUIRED")
    if (not isinstance(now, datetime) or now.tzinfo is None
            or now.utcoffset() is None):
        return held("BSA483_CURRENT_UTC_TIME_REQUIRED")
    if (not isinstance(quiet_host, dict)
            or quiet_host.get("physicalOccupiedDesktopTestPassed") is not True
            or quiet_host.get("consolePopupObserved") is not False
            or quiet_host.get("focusChanged") is not False
            or quiet_host.get("sameExecutableHeadVerified") is not True
            or quiet_host.get("nestedChildProcessNoConsoleVerified") is not True
            or quiet_host.get("independentWitnessVerified") is not True):
        return held("BSA483_REAL_QUIET_HOST_ACCEPTANCE_REQUIRED")
    if (not isinstance(model_access, dict)
            or model_access.get("realCodexModelAvailabilityVerified") is not True
            or model_access.get("modelName") != EXPECTED_MODEL
            or model_access.get("modelAccessCurrent") is not True):
        return held("BSA483_REAL_CODEX_MODEL_AVAILABILITY_REQUIRED")
    if (not isinstance(verified_worker_inventory, dict)
            or verified_worker_inventory.get("verifiedAtUtc") is None
            or verified_worker_inventory.get("activeCodeWorkerCount") != 0
            or verified_worker_inventory.get("otherUncertainSends") is not False):
        return held("BSA483_GLOBAL_WORKER_AND_SEND_RECONCILIATION_REQUIRED")
    return {
        **result,
        "status": "BSA483_SCOPED_L3_EVIDENCE_READY_FOR_BSA465_CLAIM",
        "claimRequired": True,
        "exactMainAndTaskRequired": True,
        "cleanIsolatedWorktreeRequired": True,
        "noSelfMerge": True,
        "newCodexCalls": 0,
    }
