"""Real BSA488 entrypoint, adversarial deterministic historical retry tests."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import bosla_bsa488_native_quiet_preflight as b
from scripts import bosla_bsa495_preflight_recovery as journal
from scripts.bosla_bsa484_actual_input_desktop_witness import QuietProbeHold

MAIN = "a" * 40
NOW = datetime(2026, 12, 18, 6, 46, tzinfo=timezone.utc)


def positive():
    return {"status": b.POSITIVE, "actualInputDesktopProbePassed": True,
            "noModelRequest": True, "codexInvoked": False,
            "independentWitnessVerified": False}


def transient():
    return {
        "status": "BSA484_ACTUAL_INPUT_DESKTOP_NOT_ACCEPTED",
        "observedInputDesktop": "Default", "foregroundInitiallyPresent": True,
        "sampleCount": 21, "foregroundChanged": True,
        "ownedVisibleWindowCount": 0, "cliOrDescendantTookFocus": False,
        "childInventoryComplete": True, "sourceBinaryHashesMatched": True,
        "onlyVersionFlagExecuted": True, "launchedWithoutShell": True,
        "windowsCreateNoWindow": True, "exitCode": 0,
        "noModelRequest": True, "codexInvoked": False,
        "independentWitnessVerified": False, "realModelSendQuietHostAccepted": False,
    }


class BSA495HistoricalPreflight(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.state = self.root / "state"
        self.calls = 0

    def tick(self, observed=None, minutes=0):
        def probe(**kwargs):
            self.calls += 1
            # Durable intent exists BEFORE the effect, exactly one active slot.
            self.assertEqual(len(list(self.state.glob("bounded-preflight-attempts/*/intent-*"))),
                             self.calls)
            if isinstance(observed, Exception):
                raise observed
            return positive() if observed is None else observed
        with patch.object(b.role, "verified_source_scope",
                          return_value={"l3SourceDevelopmentAuthorized": True}), \
             patch.object(b.governor, "git_reconcile",
                          return_value={"mainSha": MAIN, "localSha": MAIN, "branch": ""}):
            return b.run_once(root=self.root, state=self.state,
                              master={"contractVerificationMode": b.role.MASTER_STATUS,
                                      "remoteFreshnessVerifiedThisCycle": True},
                              probe_runner=probe, now=NOW + timedelta(minutes=minutes))

    def test_known_prelaunch_failure_reuses_historical_fix_next_tick(self):
        held = self.tick(QuietProbeHold("BSA484_REAL_INPUT_DESKTOP_OBSERVER_UNAVAILABLE"))
        self.assertEqual(held["failureDisposition"], "PRELAUNCH_NO_EFFECT")
        self.assertEqual(self.tick(minutes=5)["reason"],
                         "BSA495_SAFE_PREFLIGHT_RETRY_COOLDOWN")
        done = self.tick(minutes=15)
        self.assertEqual(done["status"], "BSA488_NO_SEND_HOST_OBSERVED")
        self.assertFalse(done["modelSendAuthorized"])
        self.assertFalse(done["independentWitnessVerified"])
        self.assertTrue(self.tick(minutes=30)["reusedPriorTrial"])
        self.assertEqual(self.calls, 2)

    def test_complete_unrelated_focus_change_retry_never_is_pass(self):
        held = self.tick(transient())
        self.assertEqual(held["failureDisposition"], "UNATTRIBUTED_FOREGROUND_CHANGE")
        self.assertFalse(held["noSendInputDesktopObserved"])
        self.assertEqual(self.tick(minutes=15)["status"], "BSA488_NO_SEND_HOST_OBSERVED")
        self.assertEqual(self.calls, 2)

    def test_visible_popup_never_retries(self):
        obs = transient()
        obs["ownedVisibleWindowCount"] = 1
        held = self.tick(obs)
        self.assertEqual(held["failureDisposition"], "OWNED_WINDOW_OR_FOCUS_SAFETY_HOLD")
        self.assertTrue(self.tick(minutes=30)["reusedPriorTrial"])
        self.assertEqual(self.calls, 1)

    def test_incomplete_process_inventory_never_retries(self):
        obs = transient()
        obs["childInventoryComplete"] = False
        held = self.tick(obs)
        self.assertEqual(held["failureDisposition"], "INCOMPLETE_DESCENDANT_INVENTORY_HOLD")
        self.assertTrue(self.tick(minutes=30)["reusedPriorTrial"])
        self.assertEqual(self.calls, 1)

    def test_bare_false_or_unknown_outcome_never_retries(self):
        held = self.tick({"status": "BSA484_ACTUAL_INPUT_DESKTOP_NOT_ACCEPTED"})
        self.assertEqual(held["failureDisposition"], "UNVERIFIED_OR_UNSAFE_VERSION_OBSERVATION")
        self.tick(minutes=45)
        self.assertEqual(self.calls, 1)

    def test_bounded_retry_exhaustion_is_durable(self):
        for tick in range(3):
            result = self.tick(transient(), minutes=15 * tick)
        self.assertTrue(result["retryExhausted"])
        self.assertTrue(self.tick(minutes=60)["reusedPriorTrial"])
        self.assertEqual(self.calls, 3)

    def test_crash_after_intent_never_replays_version_probe(self):
        self.state.mkdir()
        journal.begin(state=self.state, main=MAIN, node=b.NODE_SHA,
                      codex=b.CODEX_SHA, now=NOW)
        with self.assertRaisesRegex(journal.PreflightRecoveryHold, "OUTCOME_UNKNOWN_NO_RETRY"):
            self.tick(minutes=30)
        self.assertEqual(self.calls, 0)

    def test_completed_journal_can_restore_missing_canonical_without_new_effect(self):
        result = self.tick()
        target = self.state / ("no-send-" + MAIN + ".json")
        target.unlink()
        resumed = self.tick(minutes=15)
        self.assertEqual(resumed, result)
        self.assertTrue(target.is_file())
        self.assertEqual(self.calls, 1)

    def test_opaque_old_failed_receipt_kept_immutable_no_retry(self):
        self.tick({"status": "UNKNOWN"})
        path = self.state / ("no-send-" + MAIN + ".json")
        legacy = json.loads(path.read_text())
        legacy.pop("failureDisposition")
        legacy.pop("observation")
        path.write_text(json.dumps(legacy))
        original = path.read_bytes()
        self.assertTrue(self.tick(minutes=15)["reusedPriorTrial"])
        self.assertEqual(path.read_bytes(), original)
        self.assertEqual(self.calls, 1)

    def test_modified_transient_terminal_fails_closed(self):
        self.tick(transient())
        path = next(self.state.glob("bounded-preflight-attempts/*/terminal-*.json"))
        obj = json.loads(path.read_text())
        obj["result"]["observation"]["cliOrDescendantTookFocus"] = True
        path.write_text(json.dumps(obj))
        with self.assertRaisesRegex(journal.PreflightRecoveryHold, "UNPROVEN_TRANSIENT"):
            self.tick(minutes=15)
        self.assertEqual(self.calls, 1)


if __name__ == "__main__":
    unittest.main()
