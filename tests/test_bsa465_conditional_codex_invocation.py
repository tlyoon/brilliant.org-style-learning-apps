"""BSA465: 15-minute local-first, no-replay conditional Codex regression."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from app_generator.runtime import bsa465_conditional_codex_invocation as m

HEAD = "d" * 40
NOW = datetime(2026, 12, 12, 16, 0, tzinfo=timezone.utc)


class ConditionalCodexTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.temp = Path(tmp.name)
        self.root = self.temp / "repo"
        self.root.mkdir()
        self.owner = self.temp / "Microvid"
        self.owner.mkdir()
        # Production stores the signed source-case registry under the
        # owner state, not beside it. BSA494 must reopen that exact path.
        self.state = self.owner / "BoslaBSA400"
        self.master = {
            "contractVerificationMode": "WITHIN_RECENT_LIVE_ATTESTATION_WINDOW",
            "remoteFreshnessVerifiedThisCycle": True,
        }
        self.project = {"codexAllowed": False}
        self.owner_scope = {"codexAllowed": False}
        self.report = {
            "currentMainSha": HEAD,
            "scientificAccepted": 106, "newAcademicAdmissions": 0,
            "publicationAuthorized": False,
            "independentCodeWorkerIdleConfirmed": True,
            "automaticStructuralRepair": {
                "engineeringTaskPrepared": False,
            },
        }
        self.previous = {}
        original = Path(__file__).resolve().parents[1] / m.POLICY_PATH
        p = self.root / m.POLICY_PATH
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(original.read_bytes())

    def run_decision(self, now=NOW, worker=None, open_prs=None):
        return m.inspect(
            root=self.root, owner_state=self.owner, state_dir=self.state,
            report=self.report, previous=self.previous,
            project_policy=self.project, owner_authorization=self.owner_scope,
            master_attestation=self.master, now=now, actual_worker=worker,
            open_prs=[] if open_prs is None else open_prs)

    def set_case(self, *, known=False, issue="NEW_ENGINEERING_DEFECT", variant="first"):
        self.state.mkdir(exist_ok=True)
        dir_ = self.state / m.PROTECTED_CASE_DIR
        dir_.mkdir(exist_ok=True)
        body = {
            "schemaVersion": 1, "currentProtectedMainSha": HEAD,
            "academicAcceptedBefore": 106,
            "newAcademicAdmissions": 0, "studentPublicationAuthorized": False,
            "rawModelCodeMayExecute": False, "newProviderCalls": 0,
            "requiresNewSourceCodePR": True,
            "dependencyClass": "ENGINEERING_REPAIR_REQUIRED",
            "observedRootCause": issue,
            "sourceBoundFailureRevision": variant,
            # New native BSA494 production cases require stable immutable
            # provenance independent of Git HEAD and case-file revision.
            "canonicalTaskId": sha256(("task:" + issue).encode()).hexdigest(),
            "originalSourceSha256": sha256(("source:" + issue).encode()).hexdigest(),
            "frozenCandidateSha256": sha256(("candidate:" + issue).encode()).hexdigest(),
            "sourceProofEvidenceSha256": sha256(("proof:" + issue).encode()).hexdigest(),
            "noIdenticalRepairReplay": True,
            "normalHandlerExecutionVerified": True,
            "historicalRegisteredRemedyIds": (
                ["BSA-20261211-449"] if known else []),
        }
        digest = m.sha(body)
        path = dir_ / ("case-" + digest + ".json")
        path.write_bytes(m.canonical(body))
        self.report["automaticStructuralRepair"] = {
            "status": "BSA460_NORMAL_REGISTERED_RECOVERY_RECONCILED",
            "engineeringTaskPrepared": True, "caseSha256": digest,
            "casePath": str(path), "dependencyClass": body["dependencyClass"],
            "newAcademicAdmissions": 0,
            "studentPublicationAuthorized": False,
        }
        return path

    def enable_synthetic_policy(self, *, day=2, issue=1):
        # Unit tests simulate a separately reviewed project reauthorization;
        # the PRODUCTION policy and protected owner master remain disabled.
        p = self.root / m.POLICY_PATH
        item = json.loads(p.read_text(encoding="utf8"))
        item["enabled"] = True
        item["maxLaunchesPerMalaysiaDay"] = day
        item["maxAttemptsPerIssuePerMalaysiaDay"] = issue
        p.write_text(json.dumps(item), encoding="utf8")
        self.project["codexAllowed"] = True
        self.owner_scope["codexAllowed"] = True

    def test_96_fifteen_minute_idle_ticks_cost_no_codex(self):
        for i in range(96):
            r = self.run_decision(now=NOW + timedelta(minutes=15 * i))
            self.assertEqual(r["status"], m.STATUS_NO_TASK)
            self.assertFalse(r["codexLaunchPerformed"])
            self.assertEqual(r["newCodexCalls"], 0)
        self.assertFalse((self.owner / m.CLAIM_DIR).exists())

    def test_existing_known_handler_preempts_codex_even_if_authorized(self):
        self.set_case(known=True)
        self.enable_synthetic_policy()
        self.assertEqual(self.run_decision()["status"], m.STATUS_KNOWN)
        self.assertFalse((self.owner / m.CLAIM_DIR).exists())

    def test_existing_review_pipeline_is_external_dependency_not_code_task(self):
        self.report["status"] = "BSA459_REVIEW_CONSUMER_READY_REVIEWER_UNPROVISIONED"
        self.report["reviewFirst"] = {"reviewPending": 91}
        self.enable_synthetic_policy()
        self.assertEqual(self.run_decision()["status"], m.STATUS_NO_TASK)

    def test_scoped_pr_integration_preempts_new_code_task(self):
        self.set_case()
        self.report["standingReviewedCodeIntegration"] = {
            "taskBoundPendingIntegration": True}
        self.enable_synthetic_policy()
        self.assertEqual(self.run_decision()["status"], m.STATUS_INTEGRATION)

    def test_actual_pr_inventory_matching_case_preempts_codex(self):
        self.set_case()
        self.enable_synthetic_policy()
        pending = [{
            "number": 2002,
            "title": "Fix " + self.report["automaticStructuralRepair"]["caseSha256"],
        }]
        d = self.run_decision(open_prs=pending)
        self.assertEqual(d["status"], m.STATUS_INTEGRATION)
        self.assertEqual(d["pendingPR"], 2002)
        self.report["independentCodeWorkerIdleConfirmed"] = False
        self.assertEqual(self.run_decision()["status"], m.STATUS_UNCERTAIN)

    def test_verified_active_worker_is_not_launched_twice(self):
        self.set_case()
        self.enable_synthetic_policy()
        worker = {
            "mainSha": HEAD, "workerProcessAlive": True,
            "ownerIsolatedWorktreeVerified": True,
            "headlessFocusInvariantVerified": True,
        }
        self.assertEqual(
            self.run_decision(worker=worker)["status"], m.STATUS_WORKER)
        worker["headlessFocusInvariantVerified"] = False
        self.assertEqual(
            self.run_decision(worker=worker)["status"], m.STATUS_UNCERTAIN)

    def test_new_engineering_task_stays_disabled_under_live_bosla_policy(self):
        self.set_case()
        d = self.run_decision()
        self.assertEqual(d["status"], m.STATUS_DISABLED)
        self.assertFalse(d["codexAuthorizationVerified"])
        self.assertEqual(d["newCodexCalls"], 0)
        self.assertFalse(d["codexLaunchPerformed"])

    def test_genuine_conditional_ready_requires_all_authorities(self):
        self.set_case()
        self.enable_synthetic_policy()
        self.assertEqual(self.run_decision()["status"], m.STATUS_READY)
        for obj, key in ((self.owner_scope, "codexAllowed"),
                         (self.project, "codexAllowed"),
                         (self.master, "remoteFreshnessVerifiedThisCycle")):
            obj[key] = False
            self.assertEqual(self.run_decision()["status"], m.STATUS_DISABLED)
            obj[key] = True

    def test_untrusted_case_head_hash_or_academic_flags_hold(self):
        case = self.set_case()
        case.write_text('{"forged":true}', encoding="utf8")
        self.assertEqual(self.run_decision()["status"], m.STATUS_UNVERIFIED)
        case.unlink()
        self.assertEqual(self.run_decision()["status"], m.STATUS_UNVERIFIED)
        self.report["publicationAuthorized"] = True
        with self.assertRaisesRegex(m.ConditionalCodexHold, "CONTROLLER"):
            self.run_decision()

    def test_duplicate_or_uncertain_prelaunch_reservation_never_replays(self):
        self.set_case()
        self.enable_synthetic_policy()
        d = self.run_decision()
        with self.assertRaisesRegex(m.ConditionalCodexHold, "PRELAUNCH"):
            m.reserve(decision=d, owner_state=self.owner,
                      global_claim_sha256="a" * 64,
                      global_claim_verified=False,
                      isolated_worktree_verified=True,
                      quiet_launcher_verified=True, now=NOW)
        out = m.reserve(
            decision=d, owner_state=self.owner,
            global_claim_sha256="a" * 64,
            global_claim_verified=True, isolated_worktree_verified=True,
            quiet_launcher_verified=True, now=NOW)
        self.assertEqual(out["status"], "BSA465_CODEX_PRE_SEND_RESERVED")
        self.assertFalse(out["mayReplay"])
        self.assertEqual(len(list((self.owner / m.CLAIM_DIR).glob("claim-*.json"))), 1)
        self.assertEqual(self.run_decision()["status"], m.STATUS_UNCERTAIN)
        with self.assertRaisesRegex(m.ConditionalCodexHold, "ALREADY_RESERVED"):
            m.reserve(decision=d, owner_state=self.owner,
                      global_claim_sha256="a"*64, global_claim_verified=True,
                      isolated_worktree_verified=True,
                      quiet_launcher_verified=True, now=NOW)

    def test_cross_git_revision_same_canonical_task_not_requeued(self):
        current_file = self.set_case()
        self.enable_synthetic_policy()
        current = json.loads(current_file.read_text("utf8"))
        previous_main = "a" * 40
        old = {**current, "currentProtectedMainSha": previous_main}
        old_sha = m.sha(old)
        (self.state / m.PROTECTED_CASE_DIR /
         ("case-" + old_sha + ".json")).write_bytes(m.canonical(old))
        claim = {
            "schemaVersion": 1,
            "status": "BSA465_RESERVED_BEFORE_POSSIBLE_SEND",
            "mainSha": previous_main,
            "caseSha256": old_sha,
            "issue": old["observedRootCause"],
            "globalClaimSha256": "b" * 64,
            "createdAtUtc": (NOW - timedelta(hours=3)).isoformat(),
            "academicAcceptanceAuthorized": False,
            "studentPublicationAuthorized": False,
        }
        claims = self.owner / m.CLAIM_DIR
        claims.mkdir(parents=True)
        digest = m.sha(claim)
        (claims / ("claim-" + digest + ".json")).write_bytes(m.canonical(claim))
        runs = self.owner / "BoslaBSA465" / "runs"
        runs.mkdir(parents=True)
        (runs / ("outcome-" + digest + ".json")).write_bytes(m.canonical({
            "status": "BSA465_CODEX_RESULT_MAY_BE_UNKNOWN",
            "claimSha256": digest, "exitCode": None,
            "newAcademicAdmissions": 0,
            "studentPublicationAuthorized": False,
        }))
        (runs / ("codex-" + digest + ".log")).write_bytes(b"")
        from scripts import bosla_bsa493_historical_uncertain_codex_recovery as historic
        # Portable CI can omit psutil; the production no-popup owner observer
        # is real. Only this isolated synthetic test injects empty liveness.
        with patch.object(historic, "_native_running_codex", return_value=False):
            result = self.run_decision()
        self.assertEqual(result["status"], m.STATUS_UNCERTAIN)
        self.assertEqual(
            result["nextAction"],
            "RECONCILE_PREVIOUS_REVISION_SAME_CANONICAL_TASK")
        self.assertEqual(result["canonicalTaskId"], current["canonicalTaskId"])
        self.assertFalse(result["codexLaunchPerformed"])
        self.assertEqual(result["newCodexCalls"], 0)
        self.assertFalse((self.owner / "BoslaBSA494").exists())

    def test_malaysia_midnight_count_not_utc_day(self):
        self.set_case()
        self.enable_synthetic_policy(day=1)
        ready = self.run_decision(now=datetime(
            2026, 12, 12, 15, 45, tzinfo=timezone.utc))
        m.reserve(decision=ready, owner_state=self.owner,
                  global_claim_sha256="b"*64,
                  global_claim_verified=True,
                  isolated_worktree_verified=True,
                  quiet_launcher_verified=True,
                  now=datetime(2026, 12, 12, 15, 45, tzinfo=timezone.utc))
        # 23:45 MYT and 00:15 MYT belong to two different quota days.
        self.assertEqual(
            m.local_day("2026-12-12T15:45:00+00:00"), "2026-12-12")
        self.assertEqual(
            m.local_day("2026-12-12T16:15:00+00:00"), "2026-12-13")
        self.assertEqual(self.run_decision(
            now=datetime(2026, 12, 12, 16, 15, tzinfo=timezone.utc))["status"],
            m.STATUS_UNCERTAIN)  # Same task already sent: no reset/retry.

    def test_quota_applies_to_different_issue_without_reusing_old_claim(self):
        self.set_case()
        self.enable_synthetic_policy(day=1, issue=1)
        first = self.run_decision()
        m.reserve(decision=first, owner_state=self.owner,
                  global_claim_sha256="c"*64, global_claim_verified=True,
                  isolated_worktree_verified=True,
                  quiet_launcher_verified=True, now=NOW)
        # A DIFFERENT task can consume remaining quota only after genuine
        # terminal evidence for the original claim. A bare reservation
        # remains uncertain and must not be treated as a completed send.
        claimed = next((self.owner / m.CLAIM_DIR).glob("claim-*.json"))
        original_claim = json.loads(claimed.read_text("utf8"))
        digest = m.sha(original_claim)
        runs = self.owner / "BoslaBSA465" / "runs"
        runs.mkdir(parents=True, exist_ok=True)
        (runs / ("outcome-" + digest + ".json")).write_bytes(m.canonical({
            "status": "BSA465_CODEX_RESULT_MAY_BE_UNKNOWN",
            "claimSha256": digest, "exitCode": None,
            "newAcademicAdmissions": 0,
            "studentPublicationAuthorized": False,
        }))
        (runs / ("completed-" + digest + ".json")).write_bytes(m.canonical({
            "status": "BSA465_CODEX_PROCESS_COMPLETED",
            "claimSha256": digest, "exitCode": 0, "errorClass": None,
            "newAcademicAdmissions": 0,
            "studentPublicationAuthorized": False,
        }))
        self.set_case(issue="OTHER_NEW_DEFECT")
        self.assertEqual(self.run_decision()["status"], m.STATUS_QUOTA)
        self.assertEqual(self.run_decision(now=NOW+timedelta(days=1))["status"],
                         m.STATUS_READY)

    def test_per_issue_attempt_cap_cannot_be_bypassed_by_new_case_hash(self):
        self.set_case()
        self.enable_synthetic_policy(day=3, issue=1)
        old = self.run_decision()
        m.reserve(decision=old, owner_state=self.owner,
                  global_claim_sha256="e"*64, global_claim_verified=True,
                  isolated_worktree_verified=True,
                  quiet_launcher_verified=True, now=NOW)
        self.set_case(variant="fresh-evidence")
        # The case SHA changes, but canonicalTaskId, source and issue do
        # not. A missing terminal receipt remains uncertain: no quota
        # reset, no new code Send, and never a new A107 task.
        self.assertEqual(self.run_decision()["status"], m.STATUS_UNCERTAIN)
        forged = {**old, "caseSha256":
                  self.report["automaticStructuralRepair"]["caseSha256"]}
        with self.assertRaisesRegex(m.ConditionalCodexHold, "PER_ISSUE_QUOTA"):
            m.reserve(decision=forged, owner_state=self.owner,
                      global_claim_sha256="f"*64, global_claim_verified=True,
                      isolated_worktree_verified=True,
                      quiet_launcher_verified=True, now=NOW)

    def test_modified_policy_or_unknown_prior_worker_claim_fails_closed(self):
        self.set_case()
        p = self.root / m.POLICY_PATH
        doc = json.loads(p.read_text())
        doc["uncertainLaunchReplayAllowed"] = True
        p.write_text(json.dumps(doc))
        with self.assertRaisesRegex(m.ConditionalCodexHold, "POLICY"):
            self.run_decision()
        self.previous["conditionalCodexInvocation"] = {"codexLaunchPerformed": True}
        # Restore valid policy, and reconcile old claimed launch.
        doc["uncertainLaunchReplayAllowed"] = False
        p.write_text(json.dumps(doc))
        self.assertEqual(self.run_decision()["status"], m.STATUS_UNCERTAIN)

    def test_no_mutation_of_source_or_student_release_by_selector(self):
        self.set_case()
        self.enable_synthetic_policy()
        before = self.report.copy()
        d = self.run_decision()
        self.assertEqual(self.report, before)
        self.assertEqual(d["newAcademicAdmissions"], 0)
        self.assertFalse(d["studentPublicationAuthorized"])
        self.assertFalse(d["userDesktopTouched"])
        self.assertFalse(d["newSchedulerCreated"])


if __name__ == "__main__":
    import unittest
    unittest.main()
