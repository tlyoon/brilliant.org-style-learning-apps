"""BSA470: pre-install source and release recovery WITHOUT a live BSA400.

A last-known-good protected checkout may run this finite release verifier while
the scheduled controller is broken or stopped. Its own existence does not
authorize it to install itself. It never creates owner permission, technical
reviews, academic signatures, a new scheduler or student publication.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import os
from pathlib import Path

from app_generator.runtime import v3_incremental_signed_science_progress as science
from app_generator.runtime.bsa468_recovery_graph import choose_safe_lane
from app_generator.runtime.v3_long_horizon_development import (
    read_long_horizon_development,
)
from scripts import bosla_portable_development_governor as governor
from scripts.bosla_bsa411_unsigned_science_preflight import (
    independently_reopen_latest_signed_stage,
)
from scripts.bosla_portable_sourcefree_v36 import _hash_file
from scripts.bosla_bsa470_state_io import _read, _write

REPO = "tlyoon/brilliant.org-style-learning-apps"
ROOT = Path(__file__).resolve().parents[1]
STATE_DIR = (Path(os.environ.get("LOCALAPPDATA",
                     str(Path.home() / "AppData/Local"))) /
             "Microvid" / "BoslaBSA400")
PRIVATE = STATE_DIR.parent / "BoslaV3ReviewYoga6"
LEASE = (Path.home() / "BoslaDevelopment" / "portable-session-state" /
         "BSA400_LIVE_DRIVE_LEASE.json")
MASTER = (Path.home() / "BoslaDevelopment" / "private" /
          "7auto_cont_dev_prompt_v7.1.md")
SOURCE = Path("G:/My Drive/Serway/Serway_8_14/9/9.1/source.pdf")
CANDIDATE = (Path.home() / "BoslaDevelopment" / "private" /
             "V20_FROZEN_CANDIDATE_LOCAL_TEST_ONLY.json")
SOURCE_SHA = "cdbea066436ace273b94aedc2eb1b22f94d0fd5b0b3f810d6bfc27469a5e7b50"
CANDIDATE_SHA = "454715ec1a3e23ce19099d4f1ed56babb1de3c8561473b9072c6e01ffbae9c38"
SCIENCE_STATUS = "BSA470_ORIGINAL_SIGNED_SCIENCE_INDEPENDENTLY_REVERIFIED"


class ReleaseHold(ValueError):
    """No false release, academic progress or impersonated owner consent."""


def _digest(body: dict) -> str:
    return sha256(json.dumps(body, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=True, allow_nan=False).encode(
                                 "utf8")).hexdigest()


def _verify_master_lease(root: Path, lease: Path, *,
                         execute: bool, now: datetime) -> dict:
    record = _read(lease)
    body = {k: v for k, v in record.items() if k != "integritySha256"}
    if (record.get("integritySha256") != _digest(body)
            or body.get("taskName") != "BoslaBSA400-NoCodex-Dell115"
            or body.get("masterFileId") != governor.MASTER_ID
            or body.get("verifiedVia") != "AUTHENTICATED_GOOGLE_DRIVE_CONNECTOR"):
        raise ReleaseHold("BSA470_ORIGINAL_MASTER_LEASE_NOT_VERIFIED")
    try:
        issued = datetime.fromisoformat(body["authenticatedAtUtc"])
        expiry = datetime.fromisoformat(body["validUntilUtc"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ReleaseHold("BSA470_MASTER_LEASE_TIME_INVALID") from exc
    if (issued.tzinfo is None or expiry.tzinfo is None
            or expiry <= issued or expiry - issued > timedelta(hours=24)
            or issued > now + timedelta(minutes=2)
            or (execute and now >= expiry)):
        raise ReleaseHold("BSA470_FRESH_LIVE_MASTER_REQUIRED_FOR_CODE_MUTATION")
    governor.validate_master(
        root, MASTER, live_sha=body["masterSha256"],
        live_revision=body["masterRevision"])
    return {"masterSha256": body["masterSha256"],
            "liveLeaseFresh": now < expiry,
            "independentCurrentRemoteDriveRead": False}


def _reopen_original_science(private: Path, previously: int) -> dict:
    """Reproduce an existing signed frontier; never sign a new academic task."""
    if (type(previously) is not int or not 89 <= previously <= 429
            or _hash_file(SOURCE) != SOURCE_SHA
            or _hash_file(CANDIDATE) != CANDIDATE_SHA):
        raise ReleaseHold("BSA470_ORIGINAL_SERWAY_OR_CANDIDATE_NOT_PINNED")
    owner = read_long_horizon_development(private)
    if (owner.get("sourceSha256") != SOURCE_SHA
            or owner.get("candidateSha256") != CANDIDATE_SHA
            or not governor.SHA40.fullmatch(str(owner.get("gitHead", "")))):
        raise ReleaseHold("BSA470_SIGNED_OWNER_FRONTIER_INVALID")
    state = {"scienceAcceptance": {
        "acceptedCount": previously, "lastVerifiedHead": owner["gitHead"]}}
    verified = science.reconcile_independent_science(
        private=private, state=state, head=owner["gitHead"],
        now=datetime.now(timezone.utc).isoformat(), cycle=1)
    count = verified.get("acceptedCount")
    if (verified.get("status") != "BSA303_SIGNED_SCIENTIFIC_PROGRESS_RECONCILED"
            or type(count) is not int or count < previously
            or count > 429 or verified.get("independentVerifierExecuted") is not True
            or verified.get("publicationAuthorized") is not False):
        raise ReleaseHold("BSA470_SIGNED_SCIENCE_READBACK_UNVERIFIED")
    proof_sha = state["scienceAcceptance"].get("verifiedEvidenceSha256")
    if not isinstance(proof_sha, str) or not governor.SHA64.fullmatch(proof_sha):
        raise ReleaseHold("BSA470_ORIGINAL_SCIENCE_EVIDENCE_HASH_MISSING")
    return {"status": SCIENCE_STATUS, "academicProofHead": owner["gitHead"],
            "independentlyAccepted": count,
            "verifiedEvidenceSha256": proof_sha,
            "newAcademicAdmissions": 0, "publicationAuthorized": False}


def _hold_once(state: Path, *, code: str, main: str = "",
               task: str = "BSA470-PREINSTALL") -> dict:
    """Stable content-addressed hold, not another endless recovery attempt."""
    if state.is_symlink():
        raise ReleaseHold("BSA470_UNSAFE_STATE_DIRECTORY")
    body = {"schemaVersion": 1, "project": REPO, "task": task,
            "mainSha": main, "errorCode": code,
            "newAcademicAdmissions": 0,
            "studentPublicationAuthorized": False,
            "authorizesEffect": False}
    digest = _digest(body)
    state.mkdir(parents=True, exist_ok=True)
    path = state / ("bsa470-scoped-hold-" + digest + ".json")
    raw = (json.dumps(body, sort_keys=True, indent=2) + "\n").encode("utf8")
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        if path.is_symlink() or path.read_bytes() != raw:
            raise ReleaseHold("BSA470_EXISTING_HOLD_TAMPERED")
        return {"status": "BSA470_EXISTING_SCOPED_HOLD",
                "errorCode": code, "holdSha256": digest,
                "authorizesEffect": False, "newAcademicAdmissions": 0}
    with os.fdopen(fd, "wb") as output:
        output.write(raw)
        output.flush()
        os.fsync(output.fileno())
    return {"status": "BSA470_NEW_SCOPED_HOLD", "errorCode": code,
            "holdSha256": digest, "authorizesEffect": False,
            "newAcademicAdmissions": 0}


def release_one(*, root: Path = ROOT, state: Path = STATE_DIR,
                private: Path = PRIVATE, lease: Path = LEASE,
                execute: bool = False, now: datetime | None = None,
                independent_tasks: list[dict] | None = None) -> dict:
    """Finite source-grounded release path; BSA400 need not exist or run.

    The existing BSA444 integrator remains the ONLY code effect writer. This
    function grants no authority. Exact owner records must additionally have
    independently proven origin before L0 may submit a protected merge.
    """
    next_lane = choose_safe_lane(independent_tasks or [])
    observed_main = ""
    try:
        root, state, private, lease = map(
            Path, (root, state, private, lease))
        if execute and (root.resolve() != ROOT.resolve()
                        or state.resolve() != STATE_DIR.resolve()
                        or private.resolve() != PRIVATE.resolve()
                        or lease.resolve() != LEASE.resolve()):
            raise ReleaseHold("BSA470_EXECUTION_HOST_AND_ORIGINAL_PATHS_REQUIRED")
        project = governor.validate_project_policy(root)
        if project.get("codexAllowed") is not False:
            raise ReleaseHold("BSA470_CODEX_OR_PROVIDER_NOT_DENIED")
        master = _verify_master_lease(
            root, lease, execute=execute,
            now=now or datetime.now(timezone.utc))
        git = governor.git_reconcile(root, fetch=False)
        observed_main = git["mainSha"]
        if (git["localSha"] != git["mainSha"]
                or git["branch"] not in ("", "main")):
            raise ReleaseHold("BSA470_PROTECTED_MAIN_READBACK_REQUIRED")
        # L0 must not require BSA400 ever to have run. Open the authentic
        # signed source frontier independently; the native checkpoint is an
        # optional corroboration, never a permission or bootstrap dependency.
        signed = independently_reopen_latest_signed_stage(private)
        count = signed.get("verifiedCount")
        signed_head = signed.get("sourceHead")
        if (type(count) is not int or not 89 <= count <= 429
                or not governor.SHA40.fullmatch(str(signed_head))):
            raise ReleaseHold("BSA470_INDEPENDENT_SIGNED_FRONTIER_INVALID")
        previous_file = state / "last-completed.json"
        native_status = "ABSENT_NO_CONTROLLER_REQUIRED"
        if previous_file.is_file() or previous_file.is_symlink():
            recorded = _read(previous_file, maximum=800_000)
            accepted = recorded.get("scientificAccepted")
            if (type(accepted) is not int or not 89 <= accepted <= count
                    or recorded.get("publicationAuthorized") is not False
                    or recorded.get("newAcademicAdmissions") != 0
                    or not governor.SHA40.fullmatch(
                        str(recorded.get("currentMainSha", "")))):
                raise ReleaseHold("BSA470_STALE_OR_UNVERIFIED_NATIVE_FRONTIER")
            native_status = ("CURRENT_CORROBORATING_CHECKPOINT"
                             if recorded["currentMainSha"] == git["mainSha"]
                             else "STALE_CHECKPOINT_NOT_RELEASE_AUTHORITY")
        proof = _reopen_original_science(private, count)
        if (proof["independentlyAccepted"] != count
                or proof["academicProofHead"] != signed_head):
            raise ReleaseHold("BSA470_INDEPENDENT_SIGNED_FRONTIER_MISMATCH")
        controller = {"currentMainSha": git["mainSha"],
                      "scientificAccepted": proof["independentlyAccepted"],
                      "scienceEvidence": proof,
                      "newAcademicAdmissions": 0,
                      "publicationAuthorized": False,
                      "sourceMutationAuthorizedByThisCycle": False,
                      "independentWitnessNotBsa400Cycle": True}
        # Import ONLY after authentic original preflight; BSA444/BSA443 have
        # no module-level or runtime dependency on the BSA400 implementation.
        from scripts import bosla_bsa444_general_reviewed_integration as standing
        staged = standing.reconcile(
            root=root, state=state, controller=controller, execute=False)
        if execute:
            if staged.get("status") != "BSA444_STANDING_APPROVED_CODE_ELIGIBLE":
                raise ReleaseHold("BSA470_NO_VERIFIED_RELEASABLE_PR")
            # A staged evaluation is not authority unless the exact identity
            # reappears inside the same (singleflight) irreversible merge pass.
            decision=staged.get("releaseDecision")
            if (type(decision) is not dict
                    or type(decision.get("pr")) is not int
                    or not governor.SHA40.fullmatch(str(decision.get("headSha", "")))
                    or decision.get("mainBefore")!=git["mainSha"]
                    or decision.get("authorizationMode")!=staged.get("authorizationMode")
                    or decision.get("headSha")!=staged.get("headSha")
                    or decision.get("pr")!=staged.get("pr")):
                raise ReleaseHold("BSA473_SOURCE_BOUND_RELEASE_DECISION_MISSING")
            if staged.get("authorizationMode") == (
                    "BSA456_EXPLICIT_OWNER_EXACT_HEAD_DUAL_CI"):
                # A JSON permission without an independently pinned signer is
                # not allowed even if BSA444 was improperly mocked/changed.
                signed=decision.get("ownerIssuerEvidenceSha256")
                if not isinstance(signed,str) or not governor.SHA64.fullmatch(signed):
                    raise ReleaseHold("BSA473_INDEPENDENT_OWNER_ISSUER_REQUIRED")
            # Re-run real GitHub/CI/issuer checks in BSA444 and require the
            # same PR/head/base/reviewers/route; do not switch to another PR.
            executed = standing.reconcile(
                root=root, state=state, controller=controller, execute=True,
                expected_decision=decision)
            if (executed.get("status")!=
                    "BSA444_APPROVED_CODE_MERGED_GUARDED_DEPLOYED"
                    or executed.get("pr")!=decision["pr"]
                    or executed.get("headSha")!=decision["headSha"]
                    or executed.get("authorizationMode")!=decision["authorizationMode"]
                    or executed.get("mainBefore")!=decision["mainBefore"]):
                raise ReleaseHold("BSA473_EXECUTED_RELEASE_EFFECT_UNVERIFIED")
            staged=executed
        return {"status": "BSA470_INDEPENDENT_RELEASE_EVALUATED",
                "release": staged, "protectedMainSha": observed_main,
                "masterSource": master,
                "nativeCheckpointStatus": native_status,
                "independentScienceEvidenceSha256":
                    proof["verifiedEvidenceSha256"],
                "scientificAcceptedUnchanged": proof["independentlyAccepted"],
                "independentSafeLane": next_lane,
                "authorizesEffect": False, "newAcademicAdmissions": 0,
                "studentPublicationAuthorized": False}
    except (ReleaseHold, governor.GateStop, OSError, ValueError,
            KeyError, TypeError) as exc:
        code = exc.code if isinstance(exc, governor.GateStop) else str(exc)
        hold = _hold_once(state, code=code[:180], main=observed_main)
        return {"status": "BSA470_SCOPED_RELEASE_HELD",
                "hold": hold, "independentSafeLane": next_lane,
                "newAcademicAdmissions": 0,
                "studentPublicationAuthorized": False,
                "authorizesEffect": False}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--state", type=Path, default=STATE_DIR)
    parser.add_argument("--private", type=Path, default=PRIVATE)
    parser.add_argument("--lease", type=Path, default=LEASE)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args(argv)
    result = release_one(root=args.root, state=args.state,
                         private=args.private, lease=args.lease,
                         execute=args.execute)
    print(json.dumps(result, sort_keys=True), flush=True)
    return 0 if result["status"] == "BSA470_INDEPENDENT_RELEASE_EVALUATED" else 3


if __name__ == "__main__":
    raise SystemExit(main())
