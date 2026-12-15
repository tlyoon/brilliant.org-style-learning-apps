"""Adversarial non-Send actual input-desktop quiet-host witness tests."""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts import bosla_bsa484_actual_input_desktop_witness as quiet


def valid():
    return {
        "inputDesktopName": "Default",
        "actualInputDesktopObserved": True,
        "foregroundInitiallyPresent": True,
        "sampleCount": 23,
        "foregroundChanged": False,
        "ownedVisibleWindowCount": 0,
        "cliOrDescendantTookFocus": False,
        "exitCode": 0,
        "childInventoryComplete": True,
        "exactSourceBinaryHashesMatched": True,
        "onlyVersionFlagExecuted": True,
        "launchedWithoutShell": True,
        "windowsCreateNoWindow": True,
    }


class BSA484InputDesktopWitnessTests(unittest.TestCase):
    def test_true_actual_desktop_probe_passes_without_send_permission(self):
        result = quiet.assess_no_send_probe(valid())
        self.assertEqual(result["status"], "BSA484_ACTUAL_INPUT_DESKTOP_VERSION_QUIET")
        self.assertTrue(result["actualInputDesktopProbePassed"])
        self.assertFalse(result["independentWitnessVerified"])
        self.assertFalse(result["realModelSendQuietHostAccepted"])
        self.assertFalse(result["codexInvoked"])

    def test_sandbox_desktop_cannot_substitute_for_input_desktop(self):
        for wrong in ("CodexSandboxDesktop-abcd", "", "WinSta0"):
            data = valid()
            data["inputDesktopName"] = wrong
            with self.subTest(wrong=wrong):
                self.assertFalse(quiet.assess_no_send_probe(data)["actualInputDesktopProbePassed"])

    def test_focus_theft_and_popup_detected(self):
        for changed in (
            {"foregroundChanged": True},
            {"cliOrDescendantTookFocus": True},
            {"ownedVisibleWindowCount": 1},
            {"foregroundInitiallyPresent": False},
        ):
            data = {**valid(), **changed}
            with self.subTest(changed=changed):
                self.assertFalse(quiet.assess_no_send_probe(data)["actualInputDesktopProbePassed"])

    def test_missing_children_and_insufficient_samples_held(self):
        for changed in (
            {"childInventoryComplete": False},
            {"sampleCount": 0},
            {"sampleCount": 3},
            {"sampleCount": "1000"},
            {"exitCode": 1},
            {"actualInputDesktopObserved": False},
        ):
            data = {**valid(), **changed}
            with self.subTest(changed=changed):
                self.assertFalse(quiet.assess_no_send_probe(data)["actualInputDesktopProbePassed"])

    def test_unreviewed_or_executable_change_held(self):
        for changed in (
            {"exactSourceBinaryHashesMatched": False},
            {"onlyVersionFlagExecuted": False},
            {"launchedWithoutShell": False},
            {"windowsCreateNoWindow": False},
        ):
            data = {**valid(), **changed}
            with self.subTest(changed=changed):
                self.assertFalse(quiet.assess_no_send_probe(data)["actualInputDesktopProbePassed"])

    def test_self_claimed_independent_witness_ignored(self):
        data = valid()
        data["independentWitnessVerified"] = True
        data["realModelSendQuietHostAccepted"] = True
        data["codexInvoked"] = True
        result = quiet.assess_no_send_probe(data)
        self.assertFalse(result["independentWitnessVerified"])
        self.assertFalse(result["codexInvoked"])

    def test_exact_sha_checked_before_launch(self):
        with TemporaryDirectory() as tmp:
            file = Path(tmp) / "node.exe"
            file.write_bytes(b"reviewed binary")
            correct = sha256(b"reviewed binary").hexdigest()
            self.assertEqual(quiet._digest(file, correct), correct)
            with self.assertRaisesRegex(quiet.QuietProbeHold, "BINARY_CHANGED"):
                quiet._digest(file, "f" * 64)
            with self.assertRaisesRegex(quiet.QuietProbeHold, "EXACT_BINARY_SHA"):
                quiet._digest(file, "")

    def test_nonobject_observation_rejected(self):
        with self.assertRaisesRegex(quiet.QuietProbeHold, "NONOBJECT"):
            quiet.assess_no_send_probe([])


if __name__ == "__main__":
    unittest.main()
