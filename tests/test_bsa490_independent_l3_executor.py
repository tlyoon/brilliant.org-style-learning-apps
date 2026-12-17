"""BSA490 adversarial first-Send consumer tests: NO real Codex call."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch
import json
import unittest

from app_generator.runtime import bsa465_conditional_codex_invocation as selector
from scripts import bosla_bsa490_independent_l3_executor as l3
from scripts import bosla_bsa490_monitored_first_send as monitor

MAIN = "a" * 40
SHA = "b" * 64
NOW = datetime(2026, 12, 16, tzinfo=timezone.utc)


class BSA490RequestTests(TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.owner = Path(self.temp.name) / "owner"
        self.state = self.owner / "BoslaBSA400"
        self.cases = self.state / selector.PROTECTED_CASE_DIR
        self.cases.mkdir(parents=True)
        self.case = {
            "schemaVersion": 1, "currentProtectedMainSha": MAIN,
            "academicAcceptedBefore": 106, "dependencyClass": "ENGINEERING_REPAIR_REQUIRED",
            "requiresNewSourceCodePR": True, "normalHandlerExecutionVerified": True,
            "newAcademicAdmissions": 0, "studentPublicationAuthorized": False,
            "rawModelCodeMayExecute": False, "newProviderCalls": 0,
            "observedRootCause": "NEW_ENGINEERING_DEFECT",
            "canonicalTaskId": "c" * 64,
            "originalSourceSha256": "d" * 64,
            "frozenCandidateSha256": "e" * 64,
            "sourceProofEvidenceSha256": "f" * 64,
            "noIdenticalRepairReplay": True,
        }
        self.case_sha = selector.sha(self.case)
        (self.cases / ("case-" + self.case_sha + ".json")).write_text(
            json.dumps(self.case), encoding="utf-8")
        self.request = {
            "schemaVersion": 1,
            "kind": "BSA489_INDEPENDENT_ENGINEERING_SOURCE_HANDOFF",
            "status": "BSA489_UNCONSUMED_SOURCE_BOUND_REPAIR_REQUEST",
            "protectedMainSha": MAIN, "caseSha256": self.case_sha,
            "issue": self.case["observedRootCause"],
            "scienceAcceptedBefore": 106,
            "requiresIndependentWorkerAuthorization": True,
            "modelAuthorizationFromThisRecord": False,
            "protectedMergeAuthorized": False, "academicSigningAuthorized": False,
            "studentPublicationAuthorized": False,
            "newAcademicAdmissions": 0, "newProviderCalls": 0,
            "newScheduledTasks": 0,
        }
        self.requests = self.owner / "BoslaBSA489" / "requests"
        self.requests.mkdir(parents=True)
        self.write_request()

    def write_request(self):
        for path in self.requests.glob("request-*.json"):
            path.unlink()
        raw = selector.canonical(self.request)
        from hashlib import sha256
        (self.requests / ("request-" + sha256(raw).hexdigest() + ".json")).write_bytes(raw)

    def test_reopen_original_case_is_not_reusing_controller_claim(self):
        req, case = l3.original_request(
            owner_state=self.owner, main_sha=MAIN, state_dir=self.state)
        self.assertEqual(req["caseSha256"], self.case_sha)
        self.assertEqual(case["academicAcceptedBefore"], 106)
        self.assertFalse(req["modelAuthorizationFromThisRecord"])

    def test_stale_request_is_not_rebranded_on_current_head(self):
        with self.assertRaisesRegex(l3.L3ConsumeHold, "COUNT_0"):
            l3.original_request(owner_state=self.owner,
                                main_sha="c" * 40, state_dir=self.state)

    def test_tampered_request_or_case_is_rejected(self):
        p = next(self.requests.glob("request-*.json"))
        p.write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(l3.L3ConsumeHold, "TAMPERED"):
            l3.original_request(owner_state=self.owner,
                                main_sha=MAIN, state_dir=self.state)
        self.write_request()
        self.case["observedRootCause"] = "CHANGED"
        (self.cases / ("case-" + self.case_sha + ".json")).write_text(
            json.dumps(self.case), encoding="utf-8")
        with self.assertRaisesRegex(l3.L3ConsumeHold, "NOT_REOPENED"):
            l3.original_request(owner_state=self.owner,
                                main_sha=MAIN, state_dir=self.state)

    def test_handoff_does_not_grant_codex_and_duplicate_current_request_holds(self):
        self.request["modelAuthorizationFromThisRecord"] = True
        self.write_request()
        with self.assertRaisesRegex(l3.L3ConsumeHold, "CANNOT_AUTHORIZE"):
            l3.original_request(owner_state=self.owner,
                                main_sha=MAIN, state_dir=self.state)
        self.request["modelAuthorizationFromThisRecord"] = False
        self.write_request()
        (self.requests / ("request-" + "0"*64 + ".json")).write_bytes(
            selector.canonical(self.request))
        with self.assertRaisesRegex(l3.L3ConsumeHold, "TAMPERED"):
            l3.original_request(owner_state=self.owner,
                                main_sha=MAIN, state_dir=self.state)

    def eligible(self, no_send=None, workers=None, master=None):
        from scripts import bosla_bsa488_native_quiet_preflight as bsa488
        proof = {
            "status": "BSA488_NO_SEND_HOST_OBSERVED",
            "sourceMainSha": MAIN,
            "noSendInputDesktopObserved": True,
            "independentWitnessVerified": False,
            "modelSendAuthorized": False, "modelRequests": 0,
            "nodeSha256": bsa488.NODE_SHA,
            "codexJsSha256": bsa488.CODEX_SHA,
            "reason": "BSA488_SEPARATE_REAL_SEND_WITNESS_REQUIRED",
        }
        if no_send is not None:
            proof.update(no_send)
        live = {"contractVerificationMode": l3.role.MASTER_STATUS,
                "remoteFreshnessVerifiedThisCycle": True}
        if master is not None:
            live.update(master)
        inv = {"activeCodeWorkerCount": 0, "otherUncertainSends": False}
        if workers is not None:
            inv.update(workers)
        with patch.object(l3.role, "verified_source_scope", return_value={
            "l3SourceDevelopmentAuthorized": True,
            "l2CodexAllowed": False, "protectedMergeAuthorized": False}):
            return l3.first_send_eligibility(
                root=Path(self.temp.name), owner_state=self.owner,
                main_sha=MAIN, master=live, original=self.request,
                no_send=proof, verified_workers=inv, now=NOW)

    def test_first_send_uses_no_send_proof_not_forged_future_witness(self):
        value = self.eligible()
        self.assertEqual(value["status"],
                         "BSA490_ONE_MONITORED_FIRST_SEND_ELIGIBLE")
        self.assertFalse(value["independentWitnessVerified"])
        self.assertTrue(value["globalGitHubClaimRequired"])
        for proof in (
            {"modelSendAuthorized": True},
            {"independentWitnessVerified": True},
            {"noSendInputDesktopObserved": False},
            {"status": "BSA488_HOST_PREFLIGHT_HELD"},
            {"sourceMainSha": "c" * 40}, {"modelRequests": 1}):
            with self.subTest(proof=proof):
                with self.assertRaisesRegex(l3.L3ConsumeHold, "PREFLIGHT"):
                    self.eligible(no_send=proof)

    def test_missing_live_master_or_uncertain_worker_holds(self):
        with self.assertRaisesRegex(l3.L3ConsumeHold, "SOURCE_AND_MASTER"):
            self.eligible(master={"remoteFreshnessVerifiedThisCycle": False})
        for inventory in (
            {"activeCodeWorkerCount": 1},
            {"otherUncertainSends": True}):
            with self.assertRaisesRegex(l3.L3ConsumeHold, "WORKER"):
                self.eligible(workers=inventory)

    def test_prior_claim_never_replays_even_after_new_day(self):
        p = self.owner / "BoslaBSA465" / "claims"
        p.mkdir(parents=True)
        claim = {"caseSha256": self.case_sha, "mainSha": MAIN,
                 "status": "BSA465_RESERVED_BEFORE_POSSIBLE_SEND"}
        digest = selector.sha(claim)
        file = p / ("claim-" + digest + ".json")
        file.write_bytes(selector.canonical(claim))
        with self.assertRaisesRegex(l3.L3ConsumeHold, "PRIOR_OWNER"):
            self.eligible()
        file.write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(l3.L3ConsumeHold, "TAMPERED"):
            self.eligible()

    def test_completed_other_issue_does_not_freeze_all_future_development(self):
        # The prior case must be a *real independently source-verified case*,
        # not an arbitrary claim with a changed hash and a forged receipt.
        claims = self.owner / "BoslaBSA465" / "claims"
        runs = self.owner / "BoslaBSA465" / "runs"
        claims.mkdir(parents=True)
        runs.mkdir()
        other_case = {
            **self.case,
            "observedRootCause": "OTHER_INDEPENDENT_TASK",
            "canonicalTaskId": "8" * 64,
            "originalSourceSha256": "9" * 64,
            "frozenCandidateSha256": "7" * 64,
            "sourceProofEvidenceSha256": "6" * 64,
        }
        other_digest = selector.sha(other_case)
        (self.cases / ("case-" + other_digest + ".json")).write_bytes(
            selector.canonical(other_case))
        other = {
            "schemaVersion": 1, "caseSha256": other_digest,
            "mainSha": MAIN, "issue": other_case["observedRootCause"],
            "status": "BSA465_RESERVED_BEFORE_POSSIBLE_SEND",
            "createdAtUtc": "2026-12-15T00:00:00+00:00",
            "globalClaimSha256": "a" * 64,
            "academicAcceptanceAuthorized": False,
            "studentPublicationAuthorized": False,
        }
        digest = selector.sha(other)
        (claims / ("claim-" + digest + ".json")).write_bytes(selector.canonical(other))
        (runs / ("outcome-" + digest + ".json")).write_bytes(selector.canonical({
            "status": "BSA465_CODEX_RESULT_MAY_BE_UNKNOWN",
            "claimSha256": digest, "exitCode": None,
            "newAcademicAdmissions": 0,
            "studentPublicationAuthorized": False,
        }))
        terminal = runs / ("completed-" + digest + ".json")
        terminal.write_bytes(selector.canonical({
            "status": "BSA465_CODEX_PROCESS_COMPLETED",
            "claimSha256": digest, "exitCode": 0, "errorClass": None,
            "newAcademicAdmissions": 0,
            "studentPublicationAuthorized": False,
        }))
        self.assertEqual(self.eligible()["status"],
                         "BSA490_ONE_MONITORED_FIRST_SEND_ELIGIBLE")
        terminal.unlink()
        with self.assertRaises(l3.L3ConsumeHold):
            self.eligible()

    def test_git_claim_is_atomic_and_tied_to_original_case(self):
        observed = []
        with patch.object(l3.shutil, "which", return_value="C:/Program Files/GitHub CLI/gh.exe"):
            def remote(args, **kwargs):
                observed.append((args, kwargs))
                return SimpleNamespace(returncode=0, stdout=json.dumps({
                    "ref": "refs/heads/bosla-l3-claim-" + SHA,
                    "object": {"sha": MAIN}}))
            digest = l3.atomic_global_claim(
                root=self.owner, case_sha=SHA, main_sha=MAIN, runner=remote)
            self.assertEqual(len(digest), 64)
            self.assertIn("--method", observed[0][0])
            self.assertIn("POST", observed[0][0])
            self.assertNotIn("--force", observed[0][0])
            def exists(*args, **kwargs):
                return SimpleNamespace(returncode=1, stdout="")
            with self.assertRaisesRegex(l3.L3ConsumeHold, "ALREADY_EXISTS"):
                l3.atomic_global_claim(root=self.owner, case_sha=SHA,
                                       main_sha=MAIN, runner=exists)

    def test_worktree_only_in_owner_private_directory(self):
        commands = []
        def fake(args, **kwargs):
            commands.append(args)
            if args[-2:] == ["rev-parse", "HEAD"]:
                return SimpleNamespace(returncode=0, stdout=MAIN+"\n")
            return SimpleNamespace(returncode=0, stdout="")
        out = l3.isolated_worktree(root=self.owner,
                                  owner_state=self.owner,
                                  main_sha=MAIN, case_sha=SHA, runner=fake)
        self.assertIn("BoslaBSA465", str(out))
        self.assertIn("worktrees", str(out))
        self.assertEqual(len(commands), 3)
        self.assertEqual(commands[0][:3], ["git", "worktree", "add"])
        out.mkdir(parents=True)
        with self.assertRaisesRegex(l3.L3ConsumeHold, "AMBIGUOUS"):
            l3.isolated_worktree(root=self.owner, owner_state=self.owner,
                                 main_sha=MAIN, case_sha=SHA, runner=fake)


class RealSendWitnessTests(TestCase):
    def good(self):
        return {
            "inputDesktopName": "Default", "actualInputDesktopObserved": True,
            "ownerSessionVerified": True, "observerReadyBeforeLaunch": True,
            "windowsCreateNoWindow": True, "launchedWithoutShell": True,
            "foregroundInitiallyPresent": True, "sampleCount": 9,
            "focusChanged": False, "ownedVisibleWindowCount": 0,
            "cliOrDescendantTookFocus": False, "childInventoryComplete": True,
            "observerJoined": True, "modelProcessStarted": True,
        }

    def test_during_send_witness_has_no_science_or_merge_authority(self):
        report = monitor.summarize_real_send(self.good())
        self.assertEqual(report["status"], "BSA490_REAL_SEND_QUIET_OBSERVED")
        self.assertTrue(report["quietHostObserved"])
        self.assertFalse(report["independentWitnessVerified"])
        self.assertFalse(report["academicScienceReviewed"])
        self.assertFalse(report["protectedMergeAuthorized"])

    def test_spoofed_or_missing_native_evidence_fails_closed(self):
        for key, value in (
            ("observerReadyBeforeLaunch", False),
            ("actualInputDesktopObserved", False),
            ("ownerSessionVerified", False),
            ("foregroundInitiallyPresent", False),
            ("inputDesktopName", "Winlogon"),
            ("sampleCount", 0), ("focusChanged", True),
            ("ownedVisibleWindowCount", 1),
            ("cliOrDescendantTookFocus", True),
            ("childInventoryComplete", False),
            ("observerJoined", False), ("modelProcessStarted", False),
        ):
            row = self.good()
            row[key] = value
            with self.subTest(key=key):
                report = monitor.summarize_real_send(row)
                self.assertEqual(report["status"],
                                 "BSA490_REAL_SEND_HOST_ACCEPTANCE_FAILED")

    def test_second_send_and_non_windows_cannot_create_model_process(self):
        runner = monitor.MonitoredFirstSend()
        # First invocation must fail before any real Send when missing the
        # required measured host and protected launcher arguments.
        with self.assertRaises(monitor.PilotHold):
            runner(["node.exe", "codex.js", "exec", "-C", "x"])
        with self.assertRaisesRegex(monitor.PilotHold, "SECOND_SEND_FORBIDDEN"):
            runner(["node.exe", "codex.js", "exec", "-C", "x"])


if __name__ == "__main__":
    unittest.main()
