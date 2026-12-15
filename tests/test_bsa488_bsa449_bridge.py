"""BSA488-to-BSA449 bridge regression; all native probes are injected."""
from __future__ import annotations
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts import bosla_bsa449_windowless_supervisor as entry

MASTER = {"remoteFreshnessVerifiedThisCycle": True,
          "transportAuthenticated": True}
PROOF = {
    "attestationKind": "BSA488_SEPARATE_PROCESS_NATIVE_WINDOWS_QUIET_PROBE",
    "physicalOccupiedDesktopTestPassed": True,
    "consolePopupObserved": False, "focusChanged": False,
    "independentWitnessVerified": True,
    "sameExecutableHeadVerified": True,
    "nestedChildProcessNoConsoleVerified": True,
    "sourceMainSha": "a" * 40,
    "verifiedAtUtc": "2026-12-15T15:10:00Z",
    "newModelRequests": 0, "newAcademicAdmissions": 0,
    "studentPublicationAuthorized": False,
}


class BSA488BridgeTests(unittest.TestCase):
    def call(self, master=MASTER, proof=PROOF, *, error=None):
        evidence = {} if master is None else {"master": master}
        receipt = {}
        def producer(*, root):
            if error is not None:
                raise error
            return proof
        with TemporaryDirectory() as temp:
            entry.collect_quiet_host_preflight(
                root=Path(temp), evidence=evidence,
                record=receipt, probe=producer)
        return receipt, evidence

    def test_measured_proof_forwarded_only_in_current_authenticated_cycle(self):
        record, evidence = self.call()
        self.assertEqual(record["quietHostPreflight"]["status"],
                         "BSA488_NATIVE_QUIET_TEST_MEASURED")
        self.assertIs(evidence["quiet_host"], PROOF)
        self.assertEqual(record["quietHostPreflight"]["newModelRequests"], 0)

    def test_no_live_google_auth_does_not_even_probe_desktop(self):
        for master in (None, {}, {"remoteFreshnessVerifiedThisCycle": True},
                       {"transportAuthenticated": True},
                       {"remoteFreshnessVerifiedThisCycle": False,
                        "transportAuthenticated": True}):
            with self.subTest(master=master):
                record, evidence = self.call(master, error=AssertionError("probe called"))
                self.assertEqual(record["quietHostPreflight"]["status"],
                                 "BSA488_FRESH_REMOTE_MASTER_REQUIRED")
                self.assertNotIn("quiet_host", evidence)

    def test_forged_success_boolean_cannot_be_forwarded(self):
        for malformed in (
            {"physicalOccupiedDesktopTestPassed": True},
            {**PROOF, "independentWitnessVerified": False},
            {**PROOF, "attestationKind": "USER_ASSERTED"},
            {**PROOF, "newModelRequests": 1},
            {**PROOF, "newAcademicAdmissions": 1},
            {**PROOF, "studentPublicationAuthorized": True},
        ):
            with self.subTest(malformed=malformed):
                record, evidence = self.call(proof=malformed)
                self.assertEqual(record["quietHostPreflight"]["status"],
                                 "BSA488_NATIVE_QUIET_TEST_HELD")
                self.assertNotIn("quiet_host", evidence)

    def test_real_probe_failure_does_not_block_l2(self):
        from scripts.bosla_bsa488_quiet_host_witness import QuietHostHold
        record, evidence = self.call(error=QuietHostHold("BSA488_OCCUPIED_DESKTOP_NOT_OBSERVED"))
        self.assertEqual(record["quietHostPreflight"]["status"],
                         "BSA488_NATIVE_QUIET_TEST_HELD")
        self.assertIn("DESKTOP_NOT_OBSERVED",
                      record["quietHostPreflight"]["reason"])
        self.assertNotIn("quiet_host", evidence)

    def test_no_model_scheduler_or_science_side_effects(self):
        content = Path(entry.__file__).read_text(encoding="utf-8")
        self.assertIn("collect_quiet_host_preflight(", content)
        self.assertIn("record[\"independentEngineeringBootstrap\"] = precycle(", content)
        self.assertLess(content.index("collect_quiet_host_preflight(\n                            root=ROOT"),
                        content.index("record[\"independentEngineeringBootstrap\"] = precycle("))
        self.assertNotIn("BSA488_CREATE_NEW_SCHEDULER", content)


if __name__ == "__main__":
    unittest.main()
