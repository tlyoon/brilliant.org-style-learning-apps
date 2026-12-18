"""BSA488: adversarial zero-Send and one-attempt-per-head regressions."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import bosla_bsa488_native_quiet_preflight as b

MAIN = "a" * 40
NOW = datetime(2026, 12, 15, 14, 30, tzinfo=timezone.utc)


def master():
    return {"contractVerificationMode": b.role.MASTER_STATUS,
            "remoteFreshnessVerifiedThisCycle": True}


def positive(**kw):
    return {
        "status": b.POSITIVE, "actualInputDesktopProbePassed": True,
        "noModelRequest": True, "codexInvoked": False,
        "independentWitnessVerified": False, **kw,
    }


class NativePreflightTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "source"
        self.root.mkdir()
        self.state = Path(self.tmp.name) / "state"
        self.calls = 0

    def trial(self, observed=None, sha=MAIN, live=None):
        def probe(**kw):
            self.calls += 1
            return positive() if observed is None else observed
        with patch.object(b.role, "verified_source_scope",
                          return_value={"l3SourceDevelopmentAuthorized": True}), \
             patch.object(b.governor, "git_reconcile", return_value={
                 "mainSha": sha, "localSha": sha, "branch": ""}):
            return b.run_once(root=self.root, state=self.state,
                              master=master() if live is None else live,
                              probe_runner=probe, now=NOW)

    def test_real_version_probe_never_grants_model_permission(self):
        r = self.trial()
        self.assertEqual(r["status"], "BSA488_NO_SEND_HOST_OBSERVED")
        self.assertEqual(r["reason"], "BSA488_SEPARATE_REAL_SEND_WITNESS_REQUIRED")
        for flag in ("independentWitnessVerified", "modelSendAuthorized",
                     "newCodeWorkerStarted"):
            self.assertIs(r[flag], False)
        self.assertEqual(r["modelRequests"], 0)

    def test_identical_head_never_replays_process(self):
        first = self.trial()
        second = self.trial()
        self.assertEqual(self.calls, 1)
        self.assertTrue(second["reusedPriorTrial"])
        self.assertEqual(first["sourceMainSha"], second["sourceMainSha"])

    def test_different_head_has_distinct_bounded_trial(self):
        self.trial()
        self.trial(sha="b" * 40)
        self.assertEqual(self.calls, 2)
        self.assertEqual(len(list(self.state.glob("no-send-*.json"))), 2)

    def test_forged_independent_witness_never_accepted(self):
        forged = positive()
        forged["independentWitnessVerified"] = True
        forged["modelSendAuthorized"] = True
        r = self.trial(observed=forged)
        self.assertEqual(r["status"], "BSA488_HOST_PREFLIGHT_HELD")
        self.assertFalse(r["modelSendAuthorized"])

    def test_model_request_in_version_probe_rejected(self):
        forged = positive()
        forged["noModelRequest"] = False
        r = self.trial(observed=forged)
        self.assertFalse(r["noSendInputDesktopObserved"])

    def test_unauthenticated_master_never_runs_probe(self):
        r = self.trial(live={"remoteFreshnessVerifiedThisCycle": False})
        self.assertEqual(self.calls, 0)
        self.assertEqual(r["reason"], "BSA488_CURRENT_REMOTE_MASTER_REQUIRED")

    def test_stale_local_sha_never_runs_probe(self):
        with patch.object(b.role, "verified_source_scope",
                          return_value={"l3SourceDevelopmentAuthorized": True}), \
             patch.object(b.governor, "git_reconcile", return_value={
                 "mainSha": MAIN, "localSha": "b" * 40, "branch": ""}):
            r = b.run_once(root=self.root, state=self.state,
                           master=master(), probe_runner=lambda **kw: self.fail("send"))
        self.assertEqual(r["reason"], "BSA488_EXACT_CURRENT_MAIN_REQUIRED")

    def test_symlink_or_tampered_receipt_fails_closed(self):
        self.trial()
        p = next(self.state.glob("no-send-*.json"))
        o = json.loads(p.read_text(encoding="utf-8"))
        o["independentWitnessVerified"] = True
        p.write_text(json.dumps(o), encoding="utf-8")
        with self.assertRaisesRegex(b.NativePreflightHold, "SCOPE_MISMATCH"):
            self.trial()

    def test_contradictory_cached_observation_does_not_impersonate_progress(self):
        self.trial()
        receipt = next(self.state.glob("no-send-*.json"))
        obj = json.loads(receipt.read_text(encoding="utf-8"))
        obj["noSendInputDesktopObserved"] = False
        receipt.write_text(json.dumps(obj), encoding="utf-8")
        with self.assertRaisesRegex(b.NativePreflightHold, "OBSERVATION_INCONSISTENT"):
            self.trial()

    def test_probe_failure_never_claims_success(self):
        r = self.trial(observed={"status": b.POSITIVE})
        self.assertEqual(r["status"], "BSA488_HOST_PREFLIGHT_HELD")
        self.assertFalse(r["noSendInputDesktopObserved"])

    def test_locked_desktop_is_retryable_without_a_model_send(self):
        from scripts.bosla_bsa484_actual_input_desktop_witness import QuietProbeHold

        def unavailable(**kw):
            self.calls += 1
            raise QuietProbeHold("BSA484_REAL_INPUT_DESKTOP_OBSERVER_UNAVAILABLE")

        with patch.object(b.role, "verified_source_scope",
                          return_value={"l3SourceDevelopmentAuthorized": True}), \
             patch.object(b.governor, "git_reconcile", return_value={
                 "mainSha": MAIN, "localSha": MAIN, "branch": ""}):
            for tick in range(2):
                r = b.run_once(root=self.root, state=self.state, master=master(),
                               probe_runner=unavailable,
                               now=NOW + timedelta(minutes=15 * tick))
                self.assertEqual(r["reason"],
                                 "BSA488_INPUT_DESKTOP_UNAVAILABLE_RETRY_NEXT_EXISTING_TICK")
        self.assertEqual(self.calls, 2)
        self.assertEqual(list(self.state.glob("no-send-*.json")), [])
        self.assertFalse(r["modelSendAuthorized"])

    def test_l1_advances_from_no_send_to_independent_witness_stage(self):
        from scripts import bosla_bsa482_acyclic_engineering as l1
        with patch.object(l1.governor, "git_reconcile",
                          return_value={"mainSha": MAIN, "localSha": MAIN, "branch": ""}), \
             patch.object(l1.governor, "validate_project_policy",
                          return_value={"codexAllowed": False}), \
             patch.object(l1.governor, "audit_open_prs", return_value=[]), \
             patch.object(l1, "_read", return_value={"codexAllowed": False}), \
             patch.object(l1, "recover_without_l2", return_value={
                 "currentMainSha": MAIN, "scientificAccepted": 106,
                 "newAcademicAdmissions": 0, "publicationAuthorized": False}), \
             patch.object(l1, "select", return_value={"status": "SAFE_PLAN"}), \
             patch.object(b.role, "evaluate", return_value={
                 "status": "BSA483_L3_GUARDED_EXECUTION_HELD",
                 "reason": "BSA483_REAL_QUIET_HOST_ACCEPTANCE_REQUIRED"}), \
             patch.object(b, "_safe_prior", return_value={
                 "status": "BSA488_NO_SEND_HOST_OBSERVED"}):
            result = l1.precycle(root=self.root, state_dir=self.state)
        self.assertEqual(result["nextSafeAction"],
                         "BSA488_INDEPENDENT_REAL_SEND_WITNESS_REQUIRED")
        self.assertFalse(result["newCodeWorkerStarted"])
        self.assertTrue(result["quietHostPreflightRecorded"])

    def test_l1_no_host_receipt_uses_bounded_no_send_stage(self):
        from scripts import bosla_bsa482_acyclic_engineering as l1
        with patch.object(l1.governor, "git_reconcile",
                          return_value={"mainSha": MAIN, "localSha": MAIN, "branch": ""}), \
             patch.object(l1.governor, "validate_project_policy",
                          return_value={"codexAllowed": False}), \
             patch.object(l1.governor, "audit_open_prs", return_value=[]), \
             patch.object(l1, "_read", return_value={"codexAllowed": False}), \
             patch.object(l1, "recover_without_l2", return_value={
                 "currentMainSha": MAIN, "scientificAccepted": 106,
                 "newAcademicAdmissions": 0, "publicationAuthorized": False}), \
             patch.object(l1, "select", return_value={"status": "SAFE_PLAN"}), \
             patch.object(b.role, "evaluate", return_value={
                 "status": "BSA483_L3_GUARDED_EXECUTION_HELD",
                 "reason": "BSA483_REAL_QUIET_HOST_ACCEPTANCE_REQUIRED"}), \
             patch.object(b, "_safe_prior", return_value=None):
            result = l1.precycle(root=self.root, state_dir=self.state)
        self.assertEqual(result["nextSafeAction"],
                         "BSA488_RUN_BOUNDED_NO_SEND_PREFLIGHT")
        self.assertFalse(result["newCodeWorkerStarted"])

    def test_native_bsa449_integration_is_inside_genuine_entry_only(self):
        entry = (Path(__file__).resolve().parents[1] /
                 "scripts/bosla_bsa449_windowless_supervisor.py"
                 ).read_text(encoding="utf-8")
        start = entry.index("if controller_main is None and postmerge_precycle is None:")
        l1 = entry.index('record["independentEngineeringBootstrap"] = precycle(')
        probe = entry.index('record["independentQuietHostPreflight"] = (')
        recovery = entry.index('recovery = postmerge_precycle(')
        self.assertLess(start, l1)
        self.assertLess(l1, probe)
        self.assertLess(probe, recovery)
        self.assertIn('if "master" in l1_evidence:', entry)
        self.assertIn('"modelSendAuthorized": False', entry)
        self.assertIn('"independentWitnessVerified": False', entry)


if __name__ == "__main__":
    unittest.main()
