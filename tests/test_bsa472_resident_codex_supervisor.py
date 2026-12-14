"""BSA472 hostile tests: cost control, monitoring, isolation and recovery."""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import bosla_bsa472_resident_codex_supervisor as watch

MAIN = "a" * 40
HEAD = "b" * 40
EVIDENCE = "c" * 64
NOW = datetime(2026, 12, 13, 14, 0, tzinfo=timezone.utc)


def snapshot(*, ci="GREEN", observed=True, holds=None, **kwargs):
    body = {
        "mainSha": MAIN, "academicCount": 106,
        "controllerStatus": "BSA400_VERIFIED_NO_NEW_ADMISSION",
        "controllerCompletedUtc": "2026-12-13T13:30:00+00:00",
        "controllerCodeStatus": "BSA444_NO_REVIEWED_PR",
        "holds": holds if holds is not None else [],
        "github": {"observed": observed, "head": HEAD,
                   "prState": "open", "ci": ci},
    }
    body.update(kwargs)
    return body


class ResidentCodexMonitorTests(unittest.TestCase):
    def test_interval_is_15_minutes(self):
        self.assertEqual(watch.INTERVAL, 900)

    def test_green_unmodified_idle_never_spends_codex(self):
        a = watch.decide(snapshot())
        b = watch.decide(snapshot(), a)
        c = watch.decide(snapshot(), b)
        self.assertEqual(c["action"], "QUIET_IDLE_NO_MODEL")
        self.assertFalse(c["modelEligible"])
        self.assertEqual(c["newScheduledTasks"], 0)

    def test_heartbeat_is_not_falsely_counted_as_progress(self):
        a = watch.decide(snapshot())
        b = watch.decide(
            snapshot(controllerCompletedUtc="2026-12-13T13:45:00Z"), a)
        self.assertEqual(b["unchangedTicks"], 1)

    def test_main_change_resets_stall_counter(self):
        a = watch.decide(snapshot())
        b = watch.decide(snapshot(mainSha="d" * 40), a)
        self.assertEqual(b["unchangedTicks"], 0)

    def test_active_codex_never_starts_second_worker(self):
        a = watch.decide(snapshot(activeCodex=True))
        self.assertEqual(a["action"], "WAIT_ACTIVE_CODEX")
        self.assertFalse(a["modelEligible"])

    def test_pending_ci_waits_without_model(self):
        self.assertEqual(watch.decide(snapshot(ci="PENDING"))["action"],
                         "WAIT_HOSTED_CI")

    def test_no_git_remote_proof_does_not_infer_success(self):
        self.assertEqual(
            watch.decide(snapshot(observed=False))["action"],
            "READBACK_REMOTE")

    def test_unknown_ci_is_never_green(self):
        prior = None
        for _ in range(4):
            prior = watch.decide(snapshot(ci="UNKNOWN"), prior)
        self.assertEqual(prior["action"], "READBACK_CI")
        self.assertFalse(prior["modelEligible"])

    def test_failing_ci_triggers_local_remediation_before_codex(self):
        a = watch.decide(snapshot(ci="FAILED"))
        self.assertEqual(a["action"], "LOCAL_REPAIR_CANDIDATE")
        self.assertFalse(a["modelEligible"])

    def test_failed_local_attempt_can_escalate_to_codex(self):
        a = watch.decide(snapshot(ci="FAILED"))
        c = watch.decide(snapshot(
            ci="FAILED", localRepair={
                "status": "FAILED", "fingerprint": a["fingerprint"]}))
        self.assertEqual(c["action"], "CONDITIONAL_CODEX")
        self.assertTrue(c["modelEligible"])
        self.assertFalse(c["authorizesEffect"])

    def test_foreign_local_repair_receipt_is_not_trusted(self):
        c = watch.decide(snapshot(
            ci="FAILED", localRepair={
                "status": "FAILED", "fingerprint": "0" * 64}))
        self.assertEqual(c["action"], "LOCAL_REPAIR_CANDIDATE")

    def test_missing_science_reviewer_is_external_not_codex(self):
        c = watch.decide(snapshot(
            controllerStatus="BSA459_REVIEW_CONSUMER_READY_REVIEWER_UNPROVISIONED"))
        self.assertEqual(c["action"], "EXTERNAL_AUTH_ONCE")

    def test_missing_protected_approval_is_external_not_codex(self):
        c = watch.decide(snapshot(
            holds=["BSA444_INDEPENDENT_GITHUB_APPROVAL_REQUIRED"]))
        self.assertEqual(c["action"], "EXTERNAL_AUTH_ONCE")

    def test_bounded_nudge_is_only_proposal(self):
        c = watch.decide(snapshot(verifiedNudgeCandidate={
            "action": "RUN_OFFLINE_QA", "evidenceSha256": EVIDENCE}))
        self.assertEqual(c["action"], "PROPOSE_BOUNDED_NUDGE")
        self.assertFalse(c["authorizesEffect"])

    def test_authority_hold_does_not_shadow_independent_safe_qa(self):
        c = watch.decide(snapshot(
            holds=["BSA444_INDEPENDENT_GITHUB_APPROVAL_REQUIRED"],
            controllerStatus="BSA459_REVIEW_CONSUMER_READY_REVIEWER_UNPROVISIONED",
            verifiedNudgeCandidate={
                "action": "RUN_OFFLINE_QA", "evidenceSha256": EVIDENCE}))
        self.assertEqual(c["action"], "PROPOSE_BOUNDED_NUDGE")
        self.assertFalse(c["authorizesEffect"])
        self.assertFalse(c["modelEligible"])

    def test_pending_or_failed_ci_preempts_safe_source_proposal(self):
        candidate = {"action": "RUN_OFFLINE_QA", "evidenceSha256": EVIDENCE}
        self.assertEqual(watch.decide(snapshot(
            ci="PENDING", verifiedNudgeCandidate=candidate))["action"],
            "WAIT_HOSTED_CI")
        self.assertEqual(watch.decide(snapshot(
            ci="FAILED", verifiedNudgeCandidate=candidate))["action"],
            "LOCAL_REPAIR_CANDIDATE")

    def test_verified_source_audit_proposal_binds_pr_head_base_and_ci(self):
        github = {"observed": True, "pr": 314, "head": HEAD,
                  "baseSha": MAIN, "baseRef": "main", "changedFiles": 25,
                  "prState": "open", "merged": False,
                  "mergeable": True, "ci": "GREEN"}
        candidate = {
            "action": "SOURCE_AUDIT", "pr": 314, "head": HEAD,
            "evidenceSha256": watch._hash({
                "main": MAIN, "pr": 314, "head": HEAD,
                "changedFiles": 25, "ci": "GREEN",
                "action": "SOURCE_AUDIT"})}
        base = snapshot(
            github=github, verifiedNudgeCandidate=candidate,
            holds=["BSA444_INDEPENDENT_GITHUB_APPROVAL_REQUIRED"])
        d = watch.decide(base)
        self.assertEqual(d["action"], "PROPOSE_BOUNDED_NUDGE")
        self.assertFalse(d["authorizesEffect"])
        for override in (
                {"changedFiles": 26}, {"head": "f" * 40},
                {"baseSha": "e" * 40}, {"pr": 315},
                {"mergeable": False}, {"merged": True}):
            forged = snapshot(
                github={**github, **override},
                verifiedNudgeCandidate=candidate,
                holds=["BSA444_INDEPENDENT_GITHUB_APPROVAL_REQUIRED"])
            self.assertEqual(watch.decide(forged)["action"],
                             "EXTERNAL_AUTH_ONCE")
        altered = {**candidate, "evidenceSha256": "f" * 64}
        self.assertEqual(watch.decide(snapshot(
            github=github, verifiedNudgeCandidate=altered,
            holds=["BSA444_INDEPENDENT_GITHUB_APPROVAL_REQUIRED"]))["action"],
            "EXTERNAL_AUTH_ONCE")

    def test_original_github_observation_can_discover_safe_source_audit(self):
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as td:
            native = Path(td) / "completed.json"
            native.write_text(json.dumps({
                "currentMainSha": MAIN, "scientificAccepted": 106,
                "completedUtc": NOW.isoformat(),
                "status": "BSA459_REVIEW_CONSUMER_READY_REVIEWER_UNPROVISIONED",
                "newAcademicAdmissions": 0,
                "standingReviewedCodeIntegration": {
                    "technicalReviewHolds": [{
                        "pr": 313,
                        "reason": "BSA444_INDEPENDENT_GITHUB_APPROVAL_REQUIRED"}]}}),
                encoding="utf8")
            def original_github(endpoint):
                if endpoint == "pulls/314":
                    return {
                        "number": 314, "head": {"sha": HEAD},
                        "base": {"ref": "main", "sha": MAIN},
                        "state": "open", "merged_at": None,
                        "changed_files": 25, "mergeable": True}
                event = "push" if "event=push" in endpoint else "pull_request"
                return {"total_count": 1, "workflow_runs": [{
                    "head_sha": HEAD, "event": event,
                    "workflow_id": 1, "status": "completed",
                    "conclusion": "success",
                    "created_at": "2026-12-13T00:00:00Z",
                    "run_attempt": 1}]}
            with patch.object(watch, "_github_get",
                              side_effect=original_github):
                s = watch.observe(controller=native, pr_number=314)
            self.assertEqual(s["github"]["ci"], "GREEN")
            self.assertEqual(s["verifiedNudgeCandidate"]["action"],
                             "SOURCE_AUDIT")
            self.assertEqual(watch.decide(s)["action"],
                             "PROPOSE_BOUNDED_NUDGE")

    def test_actual_bounded_source_audit_reads_original_changed_paths(self):
        from types import SimpleNamespace
        github = {"observed": True, "pr": 314, "head": HEAD,
                  "baseSha": MAIN, "baseRef": "main", "changedFiles": 2,
                  "prState": "open", "merged": False,
                  "mergeable": True, "ci": "GREEN"}
        candidate = {"action": "SOURCE_AUDIT", "pr": 314, "head": HEAD,
                     "evidenceSha256": watch._hash({
                         "main": MAIN, "pr": 314, "head": HEAD,
                         "changedFiles": 2, "ci": "GREEN",
                         "action": "SOURCE_AUDIT"})}
        snap = snapshot(github=github, verifiedNudgeCandidate=candidate,
                        holds=["BSA444_INDEPENDENT_GITHUB_APPROVAL_REQUIRED"])
        original = {"number": 314, "head": {"sha": HEAD},
                    "base": {"sha": MAIN, "ref": "main"},
                    "state": "open", "merged_at": None, "changed_files": 2}
        changed = [{"filename": "tests/test_bsa475_example.py",
                    "status": "added"},
                   {"filename": "scripts/bosla_bsa475_example.py",
                    "status": "added"}]
        with patch.object(watch, "_github_get", return_value=original), \\
                patch.object(watch, "_quiet_run", return_value=SimpleNamespace(
                    returncode=0, stdout=json.dumps(changed))) as shell:
            audit = watch._source_scope_audit(snap)
        self.assertEqual(audit["status"],
                         "BSA475_SOURCE_SCOPE_AUDITED_NO_RELEASE_AUTHORITY")
        self.assertEqual(audit["changedFiles"], 2)
        self.assertEqual(audit["candidateDigest"],
                         candidate["evidenceSha256"])
        self.assertFalse(audit["authorizationGranted"])
        self.assertFalse(audit["independentAcademicReviewGranted"])
        self.assertEqual(audit["newAcademicAdmissions"], 0)
        self.assertIn("gh", shell.call_args.args[0][0])
        self.assertNotIn("merge", shell.call_args.args[0])

        with patch.object(watch, "_github_get", return_value={
                **original, "head": {"sha": "f" * 40}}), \\
                patch.object(watch, "_quiet_run") as shell:
            with self.assertRaisesRegex(
                    watch.MonitorHold, "ORIGINAL_PR_CHANGED"):
                watch._source_scope_audit(snap)
            shell.assert_not_called()

        for malformed in (
                [{"filename": "../escape.py", "status": "added"},
                 {"filename": "safe.py", "status": "added"}],
                [{"filename": "safe.py", "status": "added"},
                 {"filename": "safe.py", "status": "modified"}]):
            with patch.object(watch, "_github_get", return_value=original), \\
                    patch.object(watch, "_quiet_run", return_value=SimpleNamespace(
                        returncode=0, stdout=json.dumps(malformed))):
                with self.assertRaisesRegex(
                        watch.MonitorHold, "UNTRUSTED_CHANGED_PATH"):
                    watch._source_scope_audit(snap)

    def test_actual_safe_audit_receipt_is_created_once_not_a_merge(self):
        github = {"observed": True, "pr": 314, "head": HEAD,
                  "baseSha": MAIN, "baseRef": "main", "changedFiles": 2,
                  "prState": "open", "merged": False,
                  "mergeable": True, "ci": "GREEN"}
        candidate = {"action": "SOURCE_AUDIT", "pr": 314, "head": HEAD,
                     "evidenceSha256": watch._hash({
                         "main": MAIN, "pr": 314, "head": HEAD,
                         "changedFiles": 2, "ci": "GREEN",
                         "action": "SOURCE_AUDIT"})}
        snap = snapshot(github=github, verifiedNudgeCandidate=candidate,
                        holds=["BSA444_INDEPENDENT_GITHUB_APPROVAL_REQUIRED"])
        result = {
            "status": "BSA475_SOURCE_SCOPE_AUDITED_NO_RELEASE_AUTHORITY",
            "candidateDigest": candidate["evidenceSha256"],
            "authorizationGranted": False,
            "independentAcademicReviewGranted": False,
            "studentPublicationAuthorized": False,
            "newAcademicAdmissions": 0,
            "changedFiles": 2,
            "files": [{"filename": "file.py", "status": "added"}]}
        with TemporaryDirectory() as td:
            with patch.object(watch, "observe", return_value=snap), \\
                    patch.object(watch, "_source_scope_audit",
                                 return_value=result) as audit:
                a = watch.tick(state_dir=Path(td), now=NOW)
                b = watch.tick(state_dir=Path(td), now=NOW)
            audit.assert_called_once()
            self.assertEqual(a["action"], "PROPOSE_BOUNDED_NUDGE")
            self.assertTrue(a["sourceAuditExecutedThisTick"])
            self.assertFalse(b["sourceAuditExecutedThisTick"])
            self.assertEqual(len(list(Path(td).glob("source-audit-*.json"))), 1)
            self.assertEqual(len(list(Path(td).glob("request-*.json"))), 1)
            self.assertFalse(b["authorizesEffect"])
            self.assertEqual(b["newAcademicAdmissions"], 0)

    def test_untrusted_command_cannot_be_nudged(self):
        c = watch.decide(snapshot(verifiedNudgeCandidate={
            "action": "MERGE_GITHUB", "evidenceSha256": EVIDENCE}))
        self.assertNotEqual(c["action"], "PROPOSE_BOUNDED_NUDGE")

    def test_stall_without_pinned_source_never_calls_codex(self):
        prior = None
        for _ in range(4):
            prior = watch.decide(snapshot(engineeringBlocker={
                "independentlyVerified": True, "sourceSha256": "x"}), prior)
        self.assertEqual(prior["action"], "QUIET_IDLE_NO_MODEL")

    def test_pinned_novel_blocker_can_escalate_after_two_stalled_ticks(self):
        s = snapshot(engineeringBlocker={
            "independentlyVerified": True, "sourceSha256": EVIDENCE})
        a = watch.decide(s)
        b = watch.decide(s, a)
        c = watch.decide(s, b)
        self.assertEqual(c["action"], "CONDITIONAL_CODEX")

    def test_original_codex_policy_denies_model(self):
        self.assertFalse(watch.codex_permission())

    def test_wrong_policy_project_denies_model(self):
        with TemporaryDirectory() as d:
            p = Path(d) / "policy.json"
            p.write_text(json.dumps({
                "project": "attacker/project", "codexAllowed": True,
                "headlessBackgroundDevelopmentRequired": True,
                "visibleConsoleLaunchAllowedByDefault": False,
            }), encoding="utf8")
            with self.assertRaises(watch.MonitorHold):
                watch.codex_permission(p)

    def test_low_cost_model_then_strong_model(self):
        first = watch.model_route({}, now=NOW)
        self.assertEqual((first["model"], first["effort"]),
                         ("gpt-6.2-sol", "medium"))
        recent = {"codexHistory": [{
            "dateUtc": "2026-12-13",
            "epoch": NOW.timestamp() - 3700,
        }]}
        other = watch.model_route(recent, now=NOW)
        self.assertEqual((other["model"], other["effort"]),
                         ("gpt-6.3-astra", "high"))

    def test_model_cooldown_blocks_extra_cost(self):
        recent = {"codexHistory": [{
            "dateUtc": "2026-12-13",
            "epoch": NOW.timestamp() - 600,
        }]}
        self.assertEqual(
            watch.model_route(recent, now=NOW)["reason"],
            "BSA472_CODEX_COOLDOWN")

    def test_two_calls_per_day_maximum(self):
        entries = {"codexHistory": [{
            "dateUtc": "2026-12-13", "epoch": NOW.timestamp() - 7200,
        }, {
            "dateUtc": "2026-12-13", "epoch": NOW.timestamp() - 3700,
        }]}
        self.assertEqual(watch.model_route(entries, now=NOW)["reason"],
                         "BSA472_DAILY_BUDGET_EXHAUSTED")

    def test_singleflight_rejects_two_residents(self):
        with TemporaryDirectory() as d:
            f = Path(d) / "resident.lock"
            with watch._singleflight(f):
                with self.assertRaisesRegex(
                        watch.MonitorHold, "ALREADY_RUNNING"):
                    with watch._singleflight(f):
                        pass

    def test_once_creates_no_external_effect(self):
        with TemporaryDirectory() as d:
            state = Path(d) / "state"
            native = Path(d) / "native.json"
            native.write_text(json.dumps({
                "currentMainSha": MAIN, "scientificAccepted": 106,
                "completedUtc": NOW.isoformat(),
                "status": "BSA459_REVIEW_CONSUMER_READY_REVIEWER_UNPROVISIONED",
                "newAcademicAdmissions": 0,
                "standingReviewedCodeIntegration": {
                    "status": "BSA444_NO_INDEPENDENTLY_APPROVED_ELIGIBLE_CODE_PR",
                    "technicalReviewHolds": [{
                        "pr": 314,
                        "reason": "BSA444_INDEPENDENT_GITHUB_APPROVAL_REQUIRED",
                    }],
                },
            }), encoding="utf8")
            with patch.object(watch, "_github_get",
                              side_effect=watch.MonitorHold(
                                  "BSA472_GITHUB_UNAVAILABLE")):
                result = watch.tick(
                    state_dir=state, controller=native,
                    remote=True, now=NOW)
            self.assertEqual(result["action"], "READBACK_REMOTE")
            self.assertFalse(result["authorizesEffect"])
            self.assertEqual(result["newAcademicAdmissions"], 0)
            self.assertEqual(len(list(state.glob("*.json"))), 1)

    def test_repeat_external_request_is_deduplicated(self):
        with TemporaryDirectory() as d:
            state = Path(d)
            native = state / "native.json"
            native.write_text(json.dumps({
                "currentMainSha": MAIN, "scientificAccepted": 106,
                "status": "BSA459_REVIEW_CONSUMER_READY_REVIEWER_UNPROVISIONED",
                "newAcademicAdmissions": 0,
                "standingReviewedCodeIntegration": {
                    "status": "BSA444_NO_INDEPENDENTLY_APPROVED_ELIGIBLE_CODE_PR",
                    "technicalReviewHolds": [{
                        "pr": 314,
                        "reason": "INDEPENDENT_GITHUB_APPROVAL_REQUIRED",
                    }],
                },
            }), encoding="utf8")
            with patch.object(watch, "_github_get",
                              side_effect=lambda e: (
                                  {"number": 314, "head": {"sha": HEAD},
                                   "state": "open", "mergeable": True}
                                  if e.startswith("pulls/") else
                                  {"total_count": 2, "workflow_runs": [
                                      {"head_sha": HEAD,
                                       "event": "push" if "event=push" in e
                                       else "pull_request",
                                       "workflow_id": 1,
                                       "status": "completed",
                                       "conclusion": "success",
                                       "created_at": "2026-12-13T00:00:00Z",
                                       "run_attempt": 1},
                                  ]})):
                first = watch.tick(state_dir=state, controller=native,
                                   now=NOW)
                second = watch.tick(state_dir=state, controller=native,
                                    now=NOW)
            self.assertEqual(first["action"], "EXTERNAL_AUTH_ONCE")
            self.assertEqual(second["action"], "EXTERNAL_AUTH_ONCE")
            self.assertEqual(
                len(list(state.glob("request-*.json"))), 1)


if __name__ == "__main__":
    unittest.main()
