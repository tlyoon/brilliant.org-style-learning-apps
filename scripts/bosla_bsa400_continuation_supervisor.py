"""BSA400: explicitly reauthorized, bounded no-Codex BOSLA continuation.

An interactive ChatGPT session supplies a previously authenticated master
revision. The native READ-ONLY controller may continue checking that pinned
revision after its 24-hour freshness window; it must never describe that
older pin as a fresh remote read. Any new source mutation still requires a
new live-Google-Drive authenticated development bootstrap.
It runs only deterministic reviewed checks; it never authors novel physics,
calls AI providers, runs Codex, signs new academic tasks, or publishes content.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from app_generator.runtime import v3_incremental_signed_science_progress as science
from app_generator.runtime.bsa449_headless_launch import (
    console_python_for_captured_child, run_captured_without_console,
)
from app_generator.runtime.v3_long_horizon_development import read_long_horizon_development
from scripts import bosla_portable_development_governor as governor
from app_generator.runtime import v3_autonomous_development_stall_recovery as stall
from scripts.bosla_bsa411_unsigned_science_preflight import independently_reopen_latest_signed_stage
from app_generator.runtime.v3_verified_unsigned_science_selector import select_original_serway_unsigned_tasks
from scripts.bosla_portable_sourcefree_v36 import _hash_file

ROOT = Path(__file__).resolve().parents[1]
TASK_NAME = "BoslaBSA400-NoCodex-Dell115"
AUTHORIZATION = Path("docs/bosla_bsa400_owner_authorization.json")
STATE_DIR = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData/Local"))) / "Microvid" / "BoslaBSA400"
PRIVATE = STATE_DIR.parent / "BoslaV3ReviewYoga6"
LEASE = Path.home() / "BoslaDevelopment" / "portable-session-state" / "BSA400_LIVE_DRIVE_LEASE.json"
MASTER = Path.home() / "BoslaDevelopment" / "private" / "7auto_cont_dev_prompt_v7.1.md"
SOURCE = Path("G:/My Drive/Serway/Serway_8_14/9/9.1/source.pdf")
CANDIDATE = Path.home() / "BoslaDevelopment" / "private" / "V20_FROZEN_CANDIDATE_LOCAL_TEST_ONLY.json"
SOURCE_SHA = "cdbea066436ace273b94aedc2eb1b22f94d0fd5b0b3f810d6bfc27469a5e7b50"
CANDIDATE_SHA = "454715ec1a3e23ce19099d4f1ed56babb1de3c8561473b9072c6e01ffbae9c38"
_STATUS = "BSA400_SIGNED_ORIGINAL_SOURCE_TASKS_REVERIFIED_NO_CREATIVE_WORKER"

class Hold(RuntimeError):
    """A scoped, accurate block; never a synthetic scientific pass."""

def _digest(body: dict) -> str:
    return sha256(json.dumps(body, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=True).encode("utf8")).hexdigest()

def _read(path: Path, maximum: int = 24000) -> dict:
    if path.is_symlink() or not path.is_file() or path.stat().st_size > maximum:
        raise Hold("BSA400_MISSING_OR_UNSAFE_SIGNED_RECORD")
    try:
        value = json.loads(path.read_text(encoding="utf8"))
    except (OSError, ValueError) as exc:
        raise Hold("BSA400_INVALID_SIGNED_RECORD") from exc
    if not isinstance(value, dict):
        raise Hold("BSA400_INVALID_SIGNED_RECORD")
    return value

def _write(path: Path, body: dict) -> None:
    if path.is_symlink() or path.parent.is_symlink():
        raise Hold("BSA400_UNSAFE_STATE_PATH")
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix=".bsa400-", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf8") as out:
            json.dump(body, out, sort_keys=True, indent=2, ensure_ascii=True)
            out.write("\n")
            out.flush()
            os.fsync(out.fileno())
        os.replace(temp, path)
    finally:
        Path(temp).unlink(missing_ok=True)

@contextmanager
def _singleflight(path: Path):
    """Kernel-released byte lock: no duplicate task on scheduler retries."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as f:
        f.seek(0, 2)
        if f.tell() == 0:
            f.write(b"0")
            f.flush()
        f.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise Hold("BSA400_ANOTHER_SUPERVISOR_RUNNING") from exc
        try:
            yield
        finally:
            f.seek(0)
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)

def _authorization(root: Path) -> dict:
    conf = _read(root / AUTHORIZATION)
    required = {
        "schemaVersion": 1,
        "taskName": TASK_NAME,
        "ownerReauthorizationDate": "2026-12-04",
        "scope": "bounded-deterministic-continuation-only",
        "schedulerAuthorizedForThisOneTask": True,
        "codexAllowed": False,
        "newAIProviderCallsAllowed": False,
        "publicCoursePublicationAuthorized": False,
        "automaticNovelCodeAuthorAvailable": False,
        "leaseMaximumHours": 24,
    }
    if any(conf.get(k) != v for k, v in required.items()):
        raise Hold("BSA400_OWNER_SCHEDULER_SCOPE_UNVERIFIED")
    return conf

def _live_lease(root: Path, path: Path, now: datetime) -> dict:
    data = _read(path)
    body = {k: v for k, v in data.items() if k != "integritySha256"}
    if data.get("integritySha256") != _digest(body):
        raise Hold("BSA400_LIVE_DRIVE_LEASE_INTEGRITY")
    if (body.get("taskName") != TASK_NAME
            or body.get("masterFileId") != governor.MASTER_ID
            or body.get("verifiedVia") != "AUTHENTICATED_GOOGLE_DRIVE_CONNECTOR"
            or body.get("masterSha256") is None):
        raise Hold("BSA400_LIVE_DRIVE_ATTESTATION_REQUIRED")
    try:
        issued = datetime.fromisoformat(body["authenticatedAtUtc"])
        expiry = datetime.fromisoformat(body["validUntilUtc"])
    except (ValueError, KeyError, TypeError) as exc:
        raise Hold("BSA400_LIVE_DRIVE_LEASE_INVALID_TIME") from exc
    if (issued.tzinfo is None or expiry.tzinfo is None
            or expiry <= issued
            or expiry - issued > timedelta(hours=24)
            or issued > now + timedelta(minutes=2)):
        raise Hold("BSA401_INVALID_ATTESTATION_WINDOW_OR_FUTURE")
    # BSA401: no artificial midnight/24h halt for strictly READ-ONLY cycles.
    # This verifies exact bytes against the separately code-reviewed master
    # source pin; it does not claim to contact the remote Drive account.
    governor.validate_master(root, MASTER,
                             live_sha=body["masterSha256"],
                             live_revision=body["masterRevision"])
    return {**body, "contractVerificationMode": (
        "WITHIN_RECENT_LIVE_ATTESTATION_WINDOW" if now < expiry else
        "OFFLINE_PINNED_MASTER_READ_ONLY_NOT_REMOTE_FRESH"
    ), "remoteFreshnessVerifiedThisCycle": False}

def _run_safe_check(root: Path, script: str) -> dict:
    path = root / "scripts" / script
    if path.is_symlink() or not path.is_file() or script not in (
        "check_regression_contract.py", "validate_content.py",
    ):
        raise Hold("BSA400_UNREVIEWED_DETERMINISTIC_CHECK")
    result = run_captured_without_console(
        [console_python_for_captured_child(sys.executable), str(path)],
        cwd=root, timeout=180,
    )
    return {"stage": script, "exitCode": result.returncode,
            "passed": result.returncode == 0}

def _reverify_science(private: Path, previously: int) -> dict:
    if _hash_file(SOURCE) != SOURCE_SHA or _hash_file(CANDIDATE) != CANDIDATE_SHA:
        raise Hold("BSA400_ORIGINAL_SERWAY_OR_FROZEN_CANDIDATE_CHANGED")
    owner = read_long_horizon_development(private)
    if (owner.get("sourceSha256") != SOURCE_SHA
            or owner.get("candidateSha256") != CANDIDATE_SHA
            or not governor.SHA40.fullmatch(str(owner.get("gitHead", "")))):
        raise Hold("BSA400_ORIGINAL_SCIENCE_OWNER_CHANGED")
    owner_head = owner["gitHead"]
    state = {"scienceAcceptance": {
        "acceptedCount": previously,
        "lastVerifiedHead": owner_head,
    }}
    result = science.reconcile_independent_science(
        private=private, state=state, head=owner_head,
        now=datetime.now(timezone.utc).isoformat(), cycle=1,
    )
    count = result.get("acceptedCount")
    if (result.get("status") != "BSA303_SIGNED_SCIENTIFIC_PROGRESS_RECONCILED"
            or type(count) is not int or count < 89
            or count < previously
            or result.get("independentVerifierExecuted") is not True
            or result.get("publicationAuthorized") is not False):
        raise Hold("BSA400_89_OR_MORE_SCIENTIFIC_RECEIPTS_NOT_REPROVEN")
    return {"status": "BSA400_ORIGINAL_SERWAY_SIGNED_SCIENCE_REVERIFIED",
            "academicProofHead": owner_head, "independentlyAccepted": count,
            "remaining": 429 - count,
            "verifiedEvidenceSha256": state["scienceAcceptance"]["verifiedEvidenceSha256"],
            "newAcademicAdmissions": 0, "publicationAuthorized": False}

def run_once(*, root: Path = ROOT, private: Path = PRIVATE,
             lease: Path = LEASE, state_dir: Path = STATE_DIR,
             now: datetime | None = None) -> dict:
    """One finite global sweep and real independent safe-lane dispatch."""
    now = now or datetime.now(timezone.utc)
    with _singleflight(state_dir / "singleflight.lock"):
        previous_file = state_dir / "last.json"
        # BSA414: an ACTIVE in-flight record can survive abrupt termination.
        # Progress history is derived only from completed prior cycles; do not
        # allow a crash to erase anti-Zeno counters or masquerade as success.
        completed_file = state_dir / "last-completed.json"
        previous = (_read(completed_file) if completed_file.is_file() else
                    _read(previous_file) if previous_file.is_file() else {})
        previously = previous.get("scientificAccepted", 89)
        if type(previously) is not int or previously < 89 or previously > 429:
            raise Hold("BSA400_PRIOR_SCIENCE_COUNT_CORRUPTED")
        author = _authorization(root)
        project = governor.validate_project_policy(root)
        if project.get("codexAllowed") is not False:
            raise Hold("BSA400_CODEX_NOT_DENIED")
        authenticated = _live_lease(root, lease, now)
        git = governor.git_reconcile(root, fetch=False)
        if git["localSha"] != git["mainSha"] or git["branch"] not in ("", "main"):
            raise Hold("BSA400_VERIFIED_MAIN_REFRESH_REQUIRED")
        active = {
            "status": "BSA400_GUARDED_CYCLE_ACTIVE",
            "startedUtc": now.isoformat(), "currentMainSha": git["localSha"],
            "scientificAccepted": previously, "newAcademicAdmissions": 0,
            "codexAllowed": False, "newProviderCalls": 0,
            "publicationAuthorized": False,
            "completedStages": ["MASTER_AND_CURRENT_MAIN_VERIFIED"],
        }
        _write(previous_file, active)
        lanes = []
        blocked = []
        try:
            proof = _reverify_science(private, previously)
            active["scientificAccepted"] = proof["independentlyAccepted"]
            active["scienceEvidence"] = proof
            active["completedStages"].append("INDEPENDENT_SIGNED_SCIENCE_REVERIFIED")
            _write(previous_file, active)
        except (OSError, ValueError, KeyError, TypeError, Hold) as exc:
            blocked.append({"lane": "originalAcademicReceipts", "errorClass": type(exc).__name__})
        # Independent source and recovery validation continues on a quarantined science lane.
        for script in ("check_regression_contract.py", "validate_content.py"):
            try:
                check = _run_safe_check(root, script)
                lanes.append(check)
                if check["passed"]:
                    active["completedStages"].append("VALIDATED_" + script)
                else:
                    blocked.append({"lane": script, "errorClass": "CHECK_FAILED"})
            except (OSError, subprocess.TimeoutExpired, Hold) as exc:
                blocked.append({"lane": script, "errorClass": type(exc).__name__})
            _write(previous_file, active)
        try:
            prs = governor.audit_open_prs(root)
            active["openPRCount"] = len(prs)
            active["completedStages"].append("INDEPENDENT_ALL_OPEN_PRS_AUDITED")
        except (OSError, ValueError, governor.GateStop) as exc:
            blocked.append({"lane": "githubPRInventory", "errorClass": type(exc).__name__})
        # BSA413: an idle audit is a *blocked development transition*, not
        # evidence that an autonomous proof-author has started. Reuse the
        # checked BSA411 canonical signed-ID subtraction in this normal path.
        progress = stall.evaluate_continuation(
            previous=previous, verified_count=active["scientificAccepted"],
            current_main=git["localSha"],
            academic_evidence_verified="scienceEvidence" in active,
            author_configured=author["automaticNovelCodeAuthorAvailable"],
        )
        selected = None
        queue = None
        if progress.get("architecturalBlocker"):
            try:
                reviewed = governor.lookup_registered_repair(root, stall.INCIDENT)
                if not any(item["handler"] ==
                           "app_generator/runtime/v3_autonomous_development_stall_recovery.py"
                           for item in reviewed["matched"]):
                    raise Hold("BSA413_NORMAL_PATH_REPAIR_REGISTRY_MISSING")
                progress["reviewedRemedyLocated"] = True
            except (governor.GateStop, Hold, OSError, ValueError) as exc:
                # A broken registry is independently quarantined, not an
                # uncaught exception that leaves ACTIVE forever and hides the
                # verified scientific frontier/other eligible development.
                progress["reviewedRemedyLocated"] = False
                blocked.append({"lane": "recoveryRegistry",
                                "errorClass": (exc.code if isinstance(exc, governor.GateStop)
                                               else str(exc)[:120])})
            blocked.append({"lane": "nextScientificProofAuthor",
                            "errorClass": stall.SIGNATURE})
            # Never trust an unauthenticated cached task ID solely because
            # the main-SHA/count fingerprint matches. Recompute against the
            # real signed 429-queue before reporting an eligible successor.
            if "scienceEvidence" in active:
                try:
                    independently = independently_reopen_latest_signed_stage(private)
                    if (independently["verifiedCount"] != active["scientificAccepted"]
                            or independently["sourceHead"] !=
                            active["scienceEvidence"]["academicProofHead"]):
                        raise ValueError("BSA413_SIGNED_SELECTION_FRONTIER_CHANGED")
                    queue = select_original_serway_unsigned_tasks(
                        source_pdf=SOURCE, candidate_path=CANDIDATE,
                        verified_stage=independently["stage"],
                        current_head=independently["sourceHead"])
                    if (queue["signedAcademicCount"] != active["scientificAccepted"]
                            or queue["sourceSha256"] != SOURCE_SHA
                            or not queue["firstEligible"]):
                        raise ValueError("BSA413_UNSIGNED_QUEUE_NOT_PROVEN")
                    selected = queue["firstEligible"][0]
                    progress["signedTaskExclusionExecuted"] = True

                except (OSError, ValueError, KeyError, TypeError) as exc:
                    blocked.append({"lane": "independentNextProofSelection",
                                    "errorClass": type(exc).__name__})
                    progress["signedTaskExclusionExecuted"] = False
        # BSA446: this is an independent source/science-review lane, not
        # a child of the legacy BSA413 missing-author classifier. Keep it
        # running even if a future repair marks the creative author present.
        # Only the real owner root may read private BSA415 journals.
        review_state = STATE_DIR.parent / "BoslaBSA415"
        if (root.resolve() == ROOT.resolve() and review_state.is_dir()
                and "scienceEvidence" in active):
            active["reviewFirst"] = {
                "status": "BSA446_REVIEW_INVENTORY_PRECHECK_UNCONFIRMED",
                "newAcademicAdmissions": 0,
                "publicationAuthorized": False,
            }
            try:
                if queue is None:
                    independent = independently_reopen_latest_signed_stage(private)
                    if (independent["verifiedCount"] != active["scientificAccepted"]
                            or independent["sourceHead"] !=
                                active["scienceEvidence"]["academicProofHead"]):
                        raise ValueError("BSA446_SIGNED_REVIEW_FRONTIER_CHANGED")
                    queue = select_original_serway_unsigned_tasks(
                        source_pdf=SOURCE, candidate_path=CANDIDATE,
                        verified_stage=independent["stage"],
                        current_head=independent["sourceHead"])
                from app_generator.validation import (
                    bsa446_review_first_queue as review_first)
                reviewed = review_first.inspect_review_backlog(
                    queue=queue, state=review_state,
                    source_pdf=SOURCE, candidate_path=CANDIDATE,
                    main_head=git["localSha"])
                if (reviewed["verifiedScientificAcceptedBefore"] !=
                        active["scientificAccepted"]):
                    raise ValueError("BSA446_SCANNED_FRONTIER_CHANGED")
                active["reviewFirst"] = reviewed
                # BSA447: consume verified tasks using finite, already
                # source-pinned deterministic proof rules, NOT another model
                # request. Evidence remains explicitly UNADMITTED. A separate
                # independently reviewed signer is mandatory.
                if reviewed["reviewPending"] > 0:
                    try:
                        from app_generator.validation import (
                            bsa447_reviewed_source_rule_registry as source_rules,
                            bsa447_completion_first_decision as completion)
                        proof = source_rules.run_next_source_rule(
                            source_queue=queue, source_pdf=SOURCE,
                            candidate_path=CANDIDATE)
                        if proof.get("status") == (
                                "BSA447_REGISTERED_ORIGINAL_SOURCE_PROOF_READY_FOR_REVIEW"):
                            plan = completion.choose_completion_action(
                                source_sha=proof["sourceSha256"],
                                candidate_sha=proof["candidateSha256"],
                                task_id=proof["taskId"],
                                signed_before=active["scientificAccepted"],
                                pending_count=queue["pendingAcademicCount"],
                                source_reverified=True,
                                source_proof_status="SOURCE_GROUNDED_UNADMITTED",
                                source_proof_task_id=proof["taskId"],
                                independently_verified_review="NOT_REVIEWED",
                                independently_verified_code="NOT_REVIEWED",
                                exact_scope_admission_permission="NOT_AUTHORIZED",
                                original_send_uncertain=(
                                    reviewed.get("ambiguousSendCount", 0) > 0),
                                review_backlog_count=reviewed["reviewPending"],
                                repeated_no_gain_cycles=progress["noScienceGainCycles"])
                            active["completionFirst"] = {
                                "status": "BSA447_REVIEW_REQUIRED_SOURCE_PROOF_IS_REAL",
                                "taskId": proof["taskId"],
                                "sourceEvidenceSha256": (
                                    proof["proofEvidence"].get("sourceEvidenceSha256")
                                    or proof["sourceProofReceiptBodySha256"]),
                                "sourceProofStatus": proof["sourceProofStatus"],
                                "verifiedScientificAcceptedBefore":
                                    active["scientificAccepted"],
                                "completionPlan": plan,
                                "newAcademicAdmissions": 0,
                                "publicationAuthorized": False,
                            }
                        else:
                            active["completionFirst"] = {
                                "status": "BSA447_SOURCE_PROOF_FAMILY_NOT_REGISTERED",
                                "newAcademicAdmissions": 0,
                                "publicationAuthorized": False,
                            }
                    except (OSError, ValueError, TypeError, KeyError) as proof_exc:
                        active["completionFirst"] = {
                            "status": "BSA447_SOURCE_PROOF_RULE_OR_SCOPE_HELD",
                            "errorClass": type(proof_exc).__name__,
                            "newAcademicAdmissions": 0,
                            "publicationAuthorized": False,
                        }
                        blocked.append({
                            "lane": "sourceBoundScientificProof",
                            "errorClass": type(proof_exc).__name__})
                    progress["primaryUnresolvedStage"] = (
                        "INDEPENDENT_ORIGINAL_PDF_REVIEW_AND_ADMISSION")
                    progress["historicalBSA413DiagnosisSuperseded"] = True
                    progress["reviewBacklogCount"] = reviewed["reviewPending"]
                    progress["nextAction"] = (
                        "REVIEW_EXISTING_SOURCE_BOUND_PROOFS_NOT_NEW_BROWSER_SEND")
                    blocked = [b for b in blocked if
                               b.get("lane") != "nextScientificProofAuthor"]
                    # BSA459: real, recurring review-consumer recovery.
                    # Verify the Git-reviewed science trust roster and consume
                    # only an authentic detached external reviewer signature.
                    # Missing identity/evidence becomes a precise isolated
                    # hold. Nothing in this branch signs or admits science.
                    try:
                        from app_generator.validation import (
                            bsa459_external_science_review_consumer as consumer)
                        result = consumer.inspect_review_consumer(
                            root=root,
                            inbox=state_dir.parent / "BoslaBSA459",
                            source_pdf=SOURCE, candidate=CANDIDATE,
                            private=private,
                            current_main_sha=git["localSha"],
                            review_first=reviewed,
                            completion_first=active.get("completionFirst", {}))
                        active["scientificReviewConsumer"] = result
                        failure = {
                            "BSA459_INDEPENDENT_REVIEWER_NOT_PROVISIONED":
                                "BSA459_GENUINE_INDEPENDENT_REVIEWER_NOT_PROVISIONED",
                            "BSA459_AUTHENTIC_REVIEWER_EVIDENCE_NOT_RECEIVED":
                                "BSA459_EXTERNAL_SIGNED_REVIEW_EVIDENCE_MISSING",
                            "BSA459_AUTHENTIC_SCIENCE_REVIEW_READY_FOR_SEPARATE_SIGN_ONCE":
                                "BSA459_SEPARATE_AUTHENTIC_ACADEMIC_SIGNER_REQUIRED",
                            "BSA459_UNREGISTERED_SOURCE_REVIEW_FAMILY":
                                "BSA459_REVIEWED_SOURCE_PROOF_FAMILY_MISSING",
                        }.get(result["status"], "BSA459_UNRECOGNIZED_REVIEW_CONSUMER_RESULT")
                    except (OSError, ValueError, TypeError, KeyError) as review_exc:
                        failure = "BSA459_REVIEW_CONSUMER_INTEGRITY_HELD"
                        active["scientificReviewConsumer"] = {
                            "status": failure,
                            "failureCode": str(review_exc)[:160],
                            "newAcademicAdmissions": 0,
                            "studentPublicationAuthorized": False,
                            "academicAcceptedByConsumer": False,
                        }
                    blocked.append({
                        "lane": "independentScientificReviewAndAdmission",
                        "errorClass": failure})
            except (OSError, ValueError, KeyError, TypeError) as exc:
                blocked.append({
                    "lane": "independentScienceReviewInventory",
                    "errorClass": type(exc).__name__})
        active.update({
            "status": (progress["status"] if progress.get("architecturalBlocker") and
                       len(blocked) == 1 else
                       _STATUS if not blocked else "BSA400_INDEPENDENT_LANES_QUARANTINED"),
            "completedUtc": datetime.now(timezone.utc).isoformat(),
            "nextTask": "AUTHOR_AND_INDEPENDENTLY_ADMIT_NEXT_SERWAY_SCIENCE_PROOF",
            "nextCreativeCodeWorkerStarted": progress["workerStarted"],
            "autonomousDevelopmentRecovery": progress,
            "noScienceGainCycles": progress["noScienceGainCycles"],
            "workFingerprint": progress.get("workFingerprint"),
            "nextVerifiedUnsignedTask": selected,
            "nextDeterministicExecution": "SCHEDULED_15_MINUTE_RECHECK",
            "newAcademicAdmissions": 0, "publicationAuthorized": False,
            "codexAllowed": False, "newProviderCalls": 0,
            "ownerTaskName": author["taskName"],
            "historicalAttestationWindowEndsUtc": authenticated["validUntilUtc"],
            "contractVerificationMode": authenticated.get(
                "contractVerificationMode", "ATTESTED_PIN_UNVERIFIED_TEST_MODE"),
            "remoteFreshnessVerifiedThisCycle": False,
            "sourceMutationAuthorizedByThisCycle": False,
            "independentLanes": lanes, "isolatedBlockers": blocked,
            "academicEvidenceHeadIsNotCurrentMain": True,
        })
        # A source-verifiable review backlog is the CURRENT structural
        # blockage, superseding the stale BSA413 no-creative-worker label.
        # Stop claiming a mere author process would finish science.
        if "reviewFirst" in active:
            review = active["reviewFirst"]
            if review.get("status") != (
                    "BSA446_REVIEW_BACKLOG_UNADMITTED"):
                active["status"] = "BSA446_REVIEW_EVIDENCE_GATE_HELD"
                active["nextTask"] = (
                    "REPAIR_SOURCE_REVIEW_JOURNAL_NO_NEW_MODEL_SEND")
            elif review.get("reviewPending", 0) > 0:
                proof_stage = active.get("completionFirst", {})
                if proof_stage.get("status") == (
                        "BSA447_REVIEW_REQUIRED_SOURCE_PROOF_IS_REAL"):
                    consumed = active.get("scientificReviewConsumer", {})
                    status = consumed.get("status")
                    if status == (
                            "BSA459_AUTHENTIC_SCIENCE_REVIEW_READY_FOR_SEPARATE_SIGN_ONCE"):
                        active["status"] = "BSA459_AUTHENTIC_REVIEW_WAITING_FOR_PRIVATE_SIGNER"
                    elif status == "BSA459_INDEPENDENT_REVIEWER_NOT_PROVISIONED":
                        active["status"] = "BSA459_REVIEW_CONSUMER_READY_REVIEWER_UNPROVISIONED"
                    elif status == "BSA459_AUTHENTIC_REVIEWER_EVIDENCE_NOT_RECEIVED":
                        active["status"] = "BSA459_REVIEW_CONSUMER_AWAITING_EXTERNAL_RECEIPT"
                    else:
                        active["status"] = "BSA459_REVIEW_CONSUMER_SOURCE_OR_TRUST_HELD"
                    active["nextTask"] = consumed.get(
                        "nextAction",
                        "REPAIR_OR_PROVISION_TRUSTED_INDEPENDENT_SOURCE_REVIEW")
                else:
                    active["status"] = (
                        "BSA447_SOURCE_PROOF_OR_REVIEW_CAPABILITY_MISSING")
                    active["nextTask"] = (
                        "REPAIR_REGISTERED_SOURCE_PROOF_OR_REVIEW_CONSUMER")
                active["autonomousDevelopmentRecovery"][
                    "primaryUnresolvedStage"] = (
                        "INDEPENDENT_ORIGINAL_PDF_REVIEW_AND_ADMISSION")
        # BSA480: a missing human-style Ed25519 reviewer is not a requirement
        # for routine AI academic review (accepted Decision 0024). Execute
        # the SOURCE-BOUND autonomous two-Gemini transport capability check
        # before BSA460 classifies the dependency. No Gemini request occurs:
        # a distinct version/role-bound reviewer adapter and genuine owner
        # authority must be supplied separately before model Sends.
        if (root.resolve() == ROOT.resolve()
                and isinstance(active.get("scienceEvidence"), dict)
                and active.get("scientificReviewConsumer", {}).get("status") ==
                    "BSA459_INDEPENDENT_REVIEWER_NOT_PROVISIONED"):
            try:
                from app_generator.validation import (
                    bsa480_autonomous_source_review as auto_review)
                from app_generator.validation import (
                    bsa451_live_original_source_review_bridge as original_review)
                routed = auto_review.reconcile(
                    root=root, journal=state_dir.parent / "BoslaBSA480",
                    head=git["localSha"],
                    predecessor_sha=active["scienceEvidence"]["verifiedEvidenceSha256"],
                    reopen_subject=lambda: original_review.real_a107_review_subject(
                        source_pdf=SOURCE, candidate=CANDIDATE, private=private,
                        reviewed_code_head=git["localSha"]))
                if (routed.get("newAcademicAdmissions") != 0
                        or routed.get("studentPublicationAuthorized") is not False
                        or routed.get("newModelRequests") != 0):
                    raise Hold("BSA480_UNEXPECTED_UNAUTHORIZED_MODEL_OR_ADMISSION")
                active["automatedScienceReview"] = routed
                active["status"] = "BSA480_AUTONOMOUS_GEMINI_TRANSPORT_NOT_AVAILABLE"
                active["nextTask"] = routed["nextAction"]
            except (OSError, ValueError, TypeError, KeyError) as auto_exc:
                active["automatedScienceReview"] = {
                    "status": "BSA480_AUTONOMOUS_SOURCE_REVIEW_INTEGRITY_HELD",
                    "errorCode": str(auto_exc)[:160],
                    "newAcademicAdmissions": 0,
                    "newModelRequests": 0,
                    "studentPublicationAuthorized": False}
                blocked.append({
                    "lane": "autonomousGeminiSourceReview",
                    "errorClass": "BSA480_AUTONOMOUS_SOURCE_REVIEW_INTEGRITY_HELD"})
                active["isolatedBlockers"] = blocked
        # BSA460: registered structural recovery must execute at the normal
        # BSA400 boundary. A future session's discovery of this case is not a
        # replacement for having actually routed or tested the handler.
        # Repeated identical external holds create ONE durable case, not
        # another model send, fake reviewer, or imaginary code-development
        # success. Other independent code/PR lanes remain eligible.
        if "scienceEvidence" not in active:
            # A failed original signed-frontier lane is already isolated.
            # Do not count it as an additional router failure, fabricate a
            # source-bound case, or interrupt independent PR/code audits.
            active["automaticStructuralRepair"] = {
                "status": "BSA460_SIGNED_ACADEMIC_PREDECESSOR_NOT_VERIFIED",
                "newRecoveryCaseCreated": False,
                "normalRegisteredHandlerExecuted": False,
                "newAcademicAdmissions": 0,
                "studentPublicationAuthorized": False,
                "otherIndependentLanesMayContinue": True,
            }
        else:
            try:
                from scripts import bosla_bsa460_automatic_registered_repair as repair460
                active["automaticStructuralRepair"] = repair460.reconcile(
                    root=root, state_dir=state_dir, report=active)
            except (OSError, ValueError, TypeError, KeyError) as repair_exc:
                blocked.append({
                    "lane": "registeredStructuralRepair",
                    "errorClass": "BSA460_REGISTERED_ROUTER_INTEGRITY_HELD"})
                active["isolatedBlockers"] = blocked
                active["automaticStructuralRepair"] = {
                    "status": "BSA460_REGISTERED_ROUTER_INTEGRITY_HELD",
                    "errorCode": str(repair_exc)[:180],
                    "newAcademicAdmissions": 0,
                    "studentPublicationAuthorized": False,
                    "otherIndependentLanesMayContinue": True,
                }
        # BSA461: A real source-bound PRIVATE external reviewer work packet
        # is the actionable missing step after BSA459/BSA460. No email,
        # external model Send, browser/focus takeover, generated key or
        # academic sign-once is permitted by this safe normal-path stage.
        # An existing BSA415 author process is only observed, never assumed
        # authenticated or silently launched onto an occupied Dell desktop.
        if (active.get("scienceEvidence") is not None and
                active.get("scientificReviewConsumer", {}).get("status") in (
                    "BSA459_INDEPENDENT_REVIEWER_NOT_PROVISIONED",
                    "BSA459_AUTHENTIC_REVIEWER_EVIDENCE_NOT_RECEIVED",
                    "BSA459_AUTHENTIC_SCIENCE_REVIEW_READY_FOR_SEPARATE_SIGN_ONCE")):
            try:
                from scripts import (
                    bosla_bsa461_independent_review_and_author_bridge as provision)
                active["independentReviewerProvisioning"] = provision.reconcile(
                    root=root, state_dir=state_dir.parent / "BoslaBSA461",
                    owner_state=state_dir.parent,
                    controller=active, source_pdf=SOURCE, candidate=CANDIDATE,
                    private=private, current_main_sha=git["localSha"])
                # BSA480: preserve the legacy optional detached-review request,
                # but do not present its optional human-style key enrollment as
                # mandatory once a real source-bound automated AI-review route
                # is selected. Nothing here authorizes a provider Send/signature.
                auto = active.get("automatedScienceReview")
                if (isinstance(auto, dict) and auto.get("status") ==
                        "BSA480_GEMINI_SOURCE_REVIEW_TRANSPORT_ABSENT"):
                    stage = active["independentReviewerProvisioning"]
                    stage["automatedGeminiSourceReview"] = auto
                    stage["manualAcademicReviewerRequired"] = False
                    stage["externalDetachedReviewerPathOptional"] = True
                    stage["nextAction"] = auto["nextAction"]
            except (OSError, ValueError, TypeError, KeyError) as provision_exc:
                active["independentReviewerProvisioning"] = {
                    "status": "BSA461_SOURCE_BOUND_REVIEW_PROVISIONING_HELD",
                    "errorCode": str(provision_exc)[:160],
                    "newAcademicAdmissions": 0,
                    "studentPublicationAuthorized": False,
                    "reviewerOrSignerFabricated": False,
                }
                blocked.append({
                    "lane": "independentReviewerProvisioning",
                    "errorClass": "BSA461_SOURCE_BOUND_REVIEW_PROVISIONING_HELD"})
                active["isolatedBlockers"] = blocked
        # BSA482: source-bound engineering selection is independent of
        # BSA446's academic review-first browser-proposer gate. No model
        # launch follows from this decision; an authorized L1 worker must
        # separately prove headless, current owner policy, claim and quota.
        try:
            from app_generator.runtime import (
                bsa465_conditional_codex_invocation as codex_decision)
            active["conditionalCodexInvocation"] = codex_decision.inspect(
                root=root, owner_state=state_dir.parent, state_dir=state_dir,
                report=active, previous=previous, project_policy=project,
                owner_authorization=author, master_attestation=authenticated,
                now=now, open_prs=prs if "prs" in locals() else None)
        except (OSError, ValueError, TypeError, KeyError) as codex_exc:
            active["conditionalCodexInvocation"] = {
                "status": "BSA482_CODEX_DECISION_EVIDENCE_HELD",
                "errorCode": str(codex_exc)[:160],
                "codexLaunchPerformed": False, "newCodexCalls": 0,
                "newAcademicAdmissions": 0,
                "studentPublicationAuthorized": False,
            }
        _write(completed_file, active)
        _write(previous_file, active)
        return active


def _record_terminal_hold(state_dir: Path, report: dict) -> dict:
    """Crash-safe terminal state; do not strand dashboards on ACTIVE."""
    with _singleflight(state_dir / "singleflight.lock"):
        stable = state_dir / "last-completed.json"
        active = state_dir / "last.json"
        previous = (_read(stable) if stable.is_file() else
                    _read(active) if active.is_file() else {})
        current_count = previous.get("scientificAccepted")
        output = {
            **report,
            "completedUtc": datetime.now(timezone.utc).isoformat(),
            "nextCreativeCodeWorkerStarted": False,
            "newAcademicAdmissions": 0,
            "sourceMutationAuthorizedByThisCycle": False,
        }
        if type(current_count) is int and 0 <= current_count <= 429:
            output["scientificAccepted"] = current_count
        for key in ("currentMainSha", "noScienceGainCycles",
                    "nextVerifiedUnsignedTask"):
            if key in previous:
                output[key] = previous[key]
        _write(state_dir / "last-hold.json", output)
        _write(active, output)
        return output


def _checkpoint_verified_native_author(
        audited: dict, dispatch: dict, *, state_dir: Path = STATE_DIR) -> dict:
    """BSA433: commit the ACTUAL author outcome after BSA400's read-only sweep.

    The original BSA400 run_once checkpoint legitimately reports an absent
    creative worker BEFORE the separately authorized broker starts/checks
    one. If that pre-broker state is left as the durable last-completed
    checkpoint, subsequent scheduled cycles misleadingly claim that no
    creative author exists even though the verified native PID is present.
    Keep both truths: read-only science hold and post-broker process state.
    """
    if not isinstance(audited,dict) or not isinstance(dispatch,dict):
        raise Hold("BSA433_AUTHOR_OR_AUDIT_NOT_A_RECORD")
    status=dispatch.get("status")
    allowed={
        "BSA431_AUTHOR_PROCESS_LAUNCHED",
        "BSA431_EXISTING_AUTHOR_PROCESS_VERIFIED",
        "BSA431_EXISTING_AUTHOR_REPAIR_UNCERTAIN",
        "BSA431_EXISTING_AUTHOR_BROWSER_UNSAFE",
        "BSA431_EXISTING_TASK_AUTHOR_DISPATCH_HELD",
    }
    if status not in allowed:
        raise Hold("BSA433_UNKNOWN_BROKER_DISPATCH_STATUS")
    if (audited.get("newAcademicAdmissions") != 0
            or audited.get("publicationAuthorized") is not False
            or dispatch.get("newAcademicAdmissions") != 0
            or dispatch.get("publicationAuthorized") is not False
            or dispatch.get("automaticCodeMerge") is not False
            or dispatch.get("codexUsed") is not False):
        raise Hold("BSA433_UNVERIFIED_SCIENCE_OR_CODE_MERGE")
    actual=dict(audited)
    original_status=actual.get("status")
    actual["readOnlyScienceSweepStatus"]=original_status
    actual["existingTaskCreativeAuthorDispatch"]=dispatch
    actual["nextCreativeCodeWorkerStarted"]=(status=="BSA431_AUTHOR_PROCESS_LAUNCHED")
    actual["existingCreativeCodeWorkerActive"]=(status in (
        "BSA431_AUTHOR_PROCESS_LAUNCHED",
        "BSA431_EXISTING_AUTHOR_PROCESS_VERIFIED",
        "BSA431_EXISTING_AUTHOR_REPAIR_UNCERTAIN",
    ))
    actual["verifiedCreativeCodeProgress"]=False
    actual["newAcademicAdmissions"]=0
    actual["publicationAuthorized"]=False
    actual["codeMergedByScheduledController"]=False
    if status=="BSA431_AUTHOR_PROCESS_LAUNCHED":
        actual["status"]="BSA433_NATIVE_AUTHOR_LAUNCHED_SCIENCE_UNADMITTED"
        actual["nativeAuthorPid"]=dispatch.get("startedPid")
    elif status=="BSA431_EXISTING_AUTHOR_PROCESS_VERIFIED":
        actual["status"]="BSA433_NATIVE_AUTHOR_RUNNING_SCIENCE_UNADMITTED"
        actual["nativeAuthorPid"]=dispatch.get("existingPid")
    elif status=="BSA431_EXISTING_AUTHOR_REPAIR_UNCERTAIN":
        actual["status"]="BSA433_NATIVE_AUTHOR_RUNNING_REPAIR_UNCERTAIN"
        actual["nativeAuthorPid"]=dispatch.get("existingPid")
    elif status=="BSA431_EXISTING_AUTHOR_BROWSER_UNSAFE":
        # A PID is present, but its bound Chrome HWND has lost exclusivity
        # or authentication. Preserve this distinction across controller
        # restarts; never claim the model author is working successfully.
        actual["status"]="BSA433_NATIVE_AUTHOR_PROCESS_ALIVE_BROWSER_UNSAFE"
        actual["nativeAuthorPid"]=dispatch.get("existingPid")
        actual["nativeAuthorProcessPresent"]=True
        actual["nativeAuthorHold"]=dispatch.get("errorCode","UNVERIFIED")
        if (type(actual["nativeAuthorPid"]) is not int
                or actual["nativeAuthorPid"]<=0):
            raise Hold("BSA436_UNVERIFIED_UNSAFE_AUTHOR_PID")
    else:
        # No false creative progress when broker did not start or verify PID.
        actual["status"]=original_status
        actual["nativeAuthorHold"]=dispatch.get("errorCode","UNVERIFIED")
    pid=actual.get("nativeAuthorPid")
    if (actual["existingCreativeCodeWorkerActive"]
            and (type(pid) is not int or pid<=0)):
        raise Hold("BSA433_NATIVE_AUTHOR_PID_MISSING")
    # Leave original isolated science issues intact; signed progress and
    # independent code review are NOT implied by an author's process PID.
    completed=state_dir/"last-completed.json"
    live=state_dir/"last.json"
    with _singleflight(state_dir/"singleflight.lock"):
        previous=_read(completed) if completed.is_file() else {}
        for key in ("currentMainSha","scientificAccepted","completedUtc"):
            if (key not in previous or previous.get(key) != audited.get(key)):
                raise Hold("BSA433_CONCURRENT_SCIENCE_CHECKPOINT_CHANGED")
        if (previous.get("newAcademicAdmissions")!=0
                or previous.get("publicationAuthorized") is not False):
            raise Hold("BSA433_STALE_CHECKPOINT_NOT_VERIFIED")
        _write(completed,actual)
        _write(live,actual)
    return actual


def _review_first_requires_external_completion(controller: dict) -> bool:
    """Decide only whether NEW browser-proposer launches must be withheld.

    Existing model processes, in-flight Sends, and reviewer admission are
    outside this gate. Malformed evidence must never allow a new Send.
    """
    if not isinstance(controller, dict):
        raise Hold("BSA446_REVIEW_CONTROLLER_RECORD_INVALID")
    review = controller.get("reviewFirst")
    if review is None:
        return False  # Legacy/test runner with no audited source inventory.
    if not isinstance(review, dict):
        raise Hold("BSA446_REVIEW_QUEUE_RECORD_NOT_OBJECT")
    if (review.get("newAcademicAdmissions") != 0
            or review.get("publicationAuthorized") is not False):
        raise Hold("BSA446_REVIEW_QUEUE_CANNOT_ADMIT_ACADEMIC_SCIENCE")
    if review.get("status") != "BSA446_REVIEW_BACKLOG_UNADMITTED":
        return True  # A failed/unfinished inventory is NOT clear-to-generate.
    count = review.get("reviewPending")
    if type(count) is not int or not 0 <= count <= 429:
        raise Hold("BSA446_REVIEW_QUEUE_COUNT_NOT_VERIFIED")
    return count > 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--once", action="store_true", required=True)
    p.add_argument("--lease", type=Path, default=LEASE)
    a = p.parse_args(argv)
    try:
        # BSA444: reconcile an independently approved future code PR that
        # GitHub merged before a host crash, without repeating a mutation.
        # This never promotes raw browser output or changes science evidence.
        from scripts import bosla_bsa444_general_reviewed_integration as standing
        inherited = standing.recover_pending(root=ROOT,state=STATE_DIR)
        if inherited.get("status") == (
                "BSA444_RECONCILED_PROTECTED_CODE_MERGE_NO_REPLAY"):
            print(json.dumps(inherited,sort_keys=True),flush=True)
            return 0
        if inherited.get("status") == "BSA444_MERGE_RECONCILIATION_HELD":
            print(json.dumps(inherited,sort_keys=True),flush=True)
            return 3
        # BSA443: if GitHub merged the exact reviewed PR but this host
        # crashed before the guarded checkout, reconcile that prior mutation
        # BEFORE BSA400's ordinary current-main preflight. Never resubmit
        # the possibly consumed PR merge or launch a stale-source author.
        from scripts import bosla_bsa443_reviewed_integration_broker as integration
        recovery = integration.recover_prior_merge(root=ROOT,state=STATE_DIR)
        if recovery.get("status") == (
                "BSA443_CRASH_RECOVERED_GUARDED_PROTECTED_MAIN"):
            print(json.dumps(recovery,sort_keys=True),flush=True)
            return 0
        if recovery.get("status") == (
                "BSA443_INFLIGHT_MERGE_RECONCILIATION_HELD"):
            print(json.dumps(recovery,sort_keys=True),flush=True)
            return 3
        # BSA468: source policy check during the actual scheduled entrypoint.
        # L1 can admit this source independently before L2 is operational.
        from scripts.bosla_bsa468_policy_admission import verify_source_policy
        verify_source_policy(ROOT)
        result = run_once(lease=a.lease)
        # BSA468: session-close resilience is part of the normal native cycle.
        # A handoff is provenance only, NEVER owner/reviewer/science authority.
        try:
            from scripts.bosla_bsa468_handoff_writer import record_native_event
            result["sessionHandoff"] = record_native_event(
                root=ROOT,
                handoff_dir=(Path.home() / "BoslaDevelopment" /
                             "BOSLA_Three_Layer_Contract_20261212" / "handoffs"),
                report=result, event="CYCLE_COMPLETED",
                original_receipt=STATE_DIR / "last-completed.json")
        except (OSError, ValueError, TypeError, KeyError) as handoff_exc:
            # Independent academic/PR lanes must not be globally stopped by
            # an unavailable handoff mirror. Preserve the exact scoped hold.
            result["sessionHandoff"] = {
                "status": "BSA468_HANDOFF_INTEGRITY_OR_STORAGE_HELD",
                "errorCode": str(handoff_exc)[:160],
                "newAcademicAdmissions": 0, "authorizationGranted": False}
        # BSA443: owner's 10 Dec SCOPED exception to the old blanket
        # no-auto-merge rule. This separately pinned sidecar may integrate
        # only two named, exact-SHA reviewed technical recovery PRs after
        # independently successful hosted CI, registered fault tests and
        # strict source/worker/main gates. It never promotes raw BSA415 code,
        # changes a science HMAC or creates another scheduled task.
        # Old synthetic dispatch tests do not fake a signed BSA400 frontier.
        if (type(result.get("scientificAccepted")) is int
                and isinstance(result.get("scienceEvidence"),dict)):
            from scripts import bosla_bsa443_reviewed_integration_broker as integration
            code = integration.reconcile(root=ROOT, state=STATE_DIR,
                                         controller=result, execute=True)
            result["scopedReviewedCodeIntegration"]=code
            if code.get("status") == (
                    "BSA443_REVIEWED_PR_MERGED_AND_GUARDED_DEPLOYED"):
                # Main changed during this already-running Python process.
                # Do NOT now dispatch BSA415 from the stale pre-merge audit.
                # The existing (not newly created) scheduled task will
                # restart against the exact guarded main checkout.
                result["status"]="BSA443_PROTECTED_REVIEWED_MAIN_ADVANCED"
                result["readOnlySweepMainBefore"]=result["currentMainSha"]
                result["currentMainSha"]=code["mainAfter"]
                result["nextDeterministicExecution"]="EXISTING_SCHEDULE_ONLY"
                print(json.dumps(result,sort_keys=True),flush=True)
                return 0
            if code.get("status") == "BSA443_ALL_EXACT_REPAIRS_ALREADY_INTEGRATED":
                # The owner's exact initial repairs are now merged. A standing
                # separate, independently-GitHub-reviewed technical code lane
                # can continue future PRs without an extra approval prompt.
                from scripts import bosla_bsa444_general_reviewed_integration as standing
                approved = standing.reconcile(
                    root=ROOT,state=STATE_DIR,controller=result,execute=True)
                result["standingReviewedCodeIntegration"] = approved
                if approved.get("status") == (
                        "BSA444_APPROVED_CODE_MERGED_GUARDED_DEPLOYED"):
                    result["status"]="BSA444_STANDING_REVIEWED_MAIN_ADVANCED"
                    result["readOnlySweepMainBefore"]=result["currentMainSha"]
                    result["currentMainSha"]=approved["mainAfter"]
                    result["nextDeterministicExecution"]="EXISTING_SCHEDULE_ONLY"
                    print(json.dumps(result,sort_keys=True),flush=True)
                    return 0
        # BSA446 completion-first policy: reviewed backlog or corrupt
        # quarantine inventory blocks only NEW source-proposal launches.
        # Already-running BSA415 processes and uncertain Sends are untouched.
        # This is not an independent science review, code merge, or signing.
        review = result.get("reviewFirst")
        if _review_first_requires_external_completion(result):
            result["reviewFirst"]["newCreativeWorkerLaunchDeferred"] = True
            result["nextCreativeCodeWorkerStarted"] = False
            result["newAcademicAdmissions"] = 0
            result["publicationAuthorized"] = False
            with _singleflight(STATE_DIR / "singleflight.lock"):
                previous = _read(STATE_DIR / "last-completed.json")
                if (previous.get("currentMainSha") != result.get("currentMainSha")
                        or previous.get("completedUtc") != result.get("completedUtc")
                        or previous.get("scientificAccepted") !=
                           result.get("scientificAccepted")):
                    raise Hold("BSA446_CONCURRENT_SIGNED_SCIENCE_CHECKPOINT_CHANGED")
                _write(STATE_DIR / "last-completed.json", result)
                _write(STATE_DIR / "last.json", result)
            print(json.dumps(result, sort_keys=True), flush=True)
            return 3
        # BSA431 scoped extension of the *existing* interactive Windows task.
        # BSA400.run_once remains read-only; this separately authorized
        # sidecar has its own live-master/Chrome/process/science checks.
        # It cannot sign academic evidence, execute untrusted model source,
        # merge code or create a new scheduled task.
        from scripts import bosla_bsa431_existing_task_author_broker as broker
        dispatch = broker.reconcile(root=ROOT, lease=a.lease,
                                    controller=result)
        result = _checkpoint_verified_native_author(result, dispatch)
        print(json.dumps(result, sort_keys=True), flush=True)
        return 0 if (not result["isolatedBlockers"]
                     and dispatch.get("status") !=
                         "BSA431_EXISTING_TASK_AUTHOR_DISPATCH_HELD") else 3
    except (Hold, governor.GateStop, OSError, ValueError, TypeError, KeyError) as exc:
        code = str(exc) if isinstance(exc, Hold) else (
            exc.code if isinstance(exc, governor.GateStop)
            else "BSA400_UNVERIFIED_EXTERNAL_OR_SOURCE_GATE")
        report = {
            "status": "BSA400_EXECUTION_HELD_NO_SCIENCE_CLAIM",
            "errorCode": code, "newAcademicAdmissions": 0,
            "publicationAuthorized": False, "codexAllowed": False,
        }
        try:
            report = _record_terminal_hold(STATE_DIR, report)
        except (OSError, Hold, governor.GateStop, ValueError, TypeError, KeyError):
            # The recovery record must not mask the actual failed operation.
            # Keep the exception visible even if private storage is unsafe.
            pass
        print(json.dumps(report, sort_keys=True), flush=True)
        return 3

if __name__ == "__main__":
    raise SystemExit(main())
