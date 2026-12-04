"""BSA397: guarded, bounded original-source A89/A90 hint admission.

Use only after a source-bound current-HEAD V36 checkpoint and both hosted
push+PR checks on that exact feature commit. This entry does not rebuild V36,
silently migrate a prior receipt, call providers, or deploy student content.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from app_generator.runtime.v3_incremental_signed_science_progress import (
    validate_independent_stage,
)
from app_generator.runtime.v3_long_horizon_development import (
    read_long_horizon_development,
)
from app_generator.runtime.v3_mechanics_models_explanation_meaning_academic_admission import (
    verify_mechanics_models_explanation_meaning_across_git_heads,
)
from app_generator.runtime.v3_mechanics_models_hints_meaning_academic_admission import (
    _COUNT, _FRONTIER,
    admit_hint_meaning, verify_hint_across_git_heads,
)
from scripts.bosla_portable_development_governor import (
    ROOT, GateStop, bootstrap,
)
from scripts.bosla_portable_main_integrator import exact_hosted_ci


def eligible_source_bound_hints(*, root: Path, private: Path,
                                project: dict, git: dict) -> dict:
    """Read-only gate. No inference from old-head A88 or a preview."""
    if (private.is_symlink() or not private.is_dir()
            or project.get("codexAllowed") is not False
            or project.get("hostRestricted") is not False):
        raise GateStop("BSA397_UNSAFE_PRIVATE_OR_PORTABLE_PROJECT_POLICY")
    head = git["localSha"]
    branch = git["branch"]
    if not branch or branch == "main":
        raise GateStop("BSA397_EXACT_HEAD_TWO_HOSTED_CI_FEATURE_BRANCH_REQUIRED")
    exact_hosted_ci(root, branch, head)
    signed = read_long_horizon_development(private)
    if signed["gitHead"] != head:
        raise GateStop("BSA397_CURRENT_HEAD_SOURCE_BOUND_V36_REQUIRED")
    predecessor = verify_mechanics_models_explanation_meaning_across_git_heads(
        private=private)
    validate_independent_stage(
        result=predecessor, head=head, expected_count=_COUNT[0] - 1)
    return {
        "status": "BSA397_EXACT_HEAD_A88_PREDECESSOR_REVERIFIED",
        "currentCodeHead": head,
        "confirmedPreviousAcademicCount": predecessor["independentlyAcceptedAcademicTasks"],
        "previousSignedReceiptSha256": predecessor[
            "mechanicsModelsExplanationMeaningReceiptSha256"],
        "newSourceBoundHintAdmissions": 0,
        "publicationAuthorized": False,
    }


def advance_hints(*, root: Path, private: Path,
                  project: dict, git: dict,
                  max_steps: int = 2) -> dict:
    if type(max_steps) is not int or not 1 <= max_steps <= 2:
        raise GateStop("BSA397_INVALID_BOUNDED_ADMISSION_STEP_COUNT")
    readiness = eligible_source_bound_hints(
        root=root, private=private, project=project, git=git)
    actions = []
    accepted = readiness["confirmedPreviousAcademicCount"]
    for index in range(max_steps):
        target = private / "long-horizon-development" / _FRONTIER[index]
        prior_exists = target.exists() or target.is_symlink()
        result = admit_hint_meaning(private=private, index=index)
        validate_independent_stage(
            result=result, head=readiness["currentCodeHead"],
            expected_count=_COUNT[index],
        )
        if index == 1 and result["acceptedAcademicTaskIds"][-2] != first_task:
            raise GateStop("BSA397_HINT1_CANNOT_BYPASS_VERIFIED_HINT0")
        if index == 0:
            first_task = result["acceptedAcademicTaskIds"][-1]
        independently_reverified = verify_hint_across_git_heads(
            private=private, index=index)
        if independently_reverified != result:
            raise GateStop("BSA397_SIGNED_HINT_INDEPENDENT_READBACK_CHANGED")
        actions.append({
            "hint": index,
            "count": _COUNT[index],
            "state": ("HISTORICAL_RECEIPT_REVERIFIED"
                      if prior_exists else "NEW_SIGNED_PROOF_REVERIFIED"),
            "proofReceiptSha256": result["mechanicsModelsHintMeaningReceiptSha256"],
        })
        accepted = _COUNT[index]
    return {
        "status": "BSA397_SOURCE_BOUND_HINT_ADMISSION_AND_READBACK_COMPLETE",
        "currentGitHead": readiness["currentCodeHead"],
        "independentlyAcceptedAcademicTasks": accepted,
        "fullAcademicTasksStillOpen": 429 - accepted,
        "fullAcademicActivityPASS": 0,
        "completeAcademicProofGatesStillOpen": 90,
        "newAdmissions": sum(a["state"] == "NEW_SIGNED_PROOF_REVERIFIED"
                             for a in actions),
        "actions": actions,
        "providerCalls": 0,
        "publicationAuthorized": False,
    }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private-root", required=True, type=Path)
    p.add_argument("--master", required=True, type=Path)
    p.add_argument("--live-sha", required=True)
    p.add_argument("--live-revision", required=True)
    p.add_argument("--max-steps", type=int, default=2)
    p.add_argument("--admit", action="store_true")
    args = p.parse_args(argv)
    try:
        active = bootstrap(
            ROOT, args.master, live_sha=args.live_sha,
            live_revision=args.live_revision)
        project = active["project"]
        git = active["git"]
        if args.admit:
            result = advance_hints(
                root=ROOT, private=args.private_root, project=project,
                git=git, max_steps=args.max_steps)
        else:
            result = eligible_source_bound_hints(
                root=ROOT, private=args.private_root, project=project, git=git)
        print(json.dumps(result, sort_keys=True))
        return 0
    except (GateStop, ValueError, OSError, KeyError, TypeError) as exc:
        code = exc.code if isinstance(exc, GateStop) else (
            str(exc)[:150] if isinstance(exc, ValueError) else
            "BSA397_INDEPENDENT_SOURCE_OR_SIGNED_EVIDENCE_NOT_AVAILABLE"
        )
        print(json.dumps({
            "status": "BSA397_ACADEMIC_ADMISSION_UNVERIFIED",
            "errorCode": code, "academicAcceptanceAdvanced": False,
            "publicationAuthorized": False, "providerCalls": 0,
        }, sort_keys=True))
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
