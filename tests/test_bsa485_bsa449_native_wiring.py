"""BSA485 read-only remote master is wired into the real BSA449 normal tick.

All external side effects are mocked; no Google token, model Send, GitHub
merge, source science signature, scheduled task or desktop interaction.
"""
from __future__ import annotations

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import bosla_bsa449_windowless_supervisor as entry
from scripts import bosla_bsa482_acyclic_engineering as l1
from scripts import bosla_bsa475_postmerge_continuation as postmerge
from scripts import bosla_bsa400_continuation_supervisor as l2
from scripts import bosla_bsa485_authenticated_master_transport as drive


class BSA485BSA449NormalEntrypointTests(unittest.TestCase):
    def run_trial(self, *, live=None, error=None):
        with TemporaryDirectory() as tmp:
            directory = Path(tmp) / "BoslaBSA449"
            l1_receipt = {
                "status": "BSA482_L1_SOURCE_BOUND_TASK_SELECTED",
                "codexInvoked": False,
                "newCodeWorkerStarted": False,
                "academicAdmissions": 0,
                "studentPublicationAuthorized": False,
            }
            postmerge_receipt = {
                "status": "BSA475_CURRENT_SOURCE_READY",
                "newAcademicAdmissions": 0,
                "studentPublicationAuthorized": False,
                "newScheduledTasks": 0,
                "codexInvoked": False,
            }
            with (
                patch.object(drive, "fetch_current_authenticated_master",
                             side_effect=error, return_value=live) as fetch,
                patch.object(l1, "precycle", return_value=l1_receipt) as selector,
                patch.object(postmerge, "precycle", return_value=postmerge_receipt),
                patch.object(l2, "main", return_value=3) as controller,
            ):
                code = entry.run_once(
                    argv=["--once"], controller_main=None,
                    postmerge_precycle=None, state=directory,
                    platform="nt", executable="C:/Python/pythonw.exe",
                )
                record = json.loads((directory / "last.json").read_text("utf-8"))
                fetch.assert_called_once_with(entry.ROOT)
                selector.assert_called_once()
                controller.assert_called_once_with(["--once"])
                return code, record, selector.call_args

    def test_verified_provider_evidence_is_passed_to_independent_l1(self):
        proof = {
            "kind": "BSA485_GOOGLE_ADC_LIVE_MASTER_ATTESTATION",
            "contractVerificationMode": drive.LIVE_STATUS,
            "remoteFreshnessVerifiedThisCycle": True,
            "sourceId": drive.MASTER_ID,
            "sha256": "5fcf942631a34b466e7f00e0e8b0a9d5fc8702d9d40decc2bb75eba83b54d4fa",
            "verifiedAtUtc": "2026-12-15T08:44:00+00:00",
        }
        code, receipt, args = self.run_trial(live=proof)
        self.assertEqual(code, 3)
        self.assertTrue(receipt["actualControllerInvoked"])
        self.assertEqual(receipt["liveMasterTransport"]["status"],
                         "BSA485_CURRENT_GOOGLE_DRIVE_SOURCE_ATTESTED")
        self.assertEqual(args.kwargs["runtime_evidence"], {"master": proof})
        self.assertFalse(receipt["independentEngineeringBootstrap"]["codexInvoked"])

    def test_absent_adc_does_not_stop_existing_safe_controller(self):
        code, receipt, args = self.run_trial(
            error=drive.MasterTransportHold(
                "BSA485_NONINTERACTIVE_GOOGLE_ADC_NOT_PROVISIONED"))
        self.assertEqual(code, 3)
        self.assertTrue(receipt["actualControllerInvoked"])
        self.assertEqual(receipt["liveMasterTransport"]["status"],
                         "BSA485_NONINTERACTIVE_AUTH_TRANSPORT_HELD")
        self.assertEqual(receipt["liveMasterTransport"]["reason"],
                         "BSA485_NONINTERACTIVE_GOOGLE_ADC_NOT_PROVISIONED")
        self.assertEqual(args.kwargs["runtime_evidence"], {})
        self.assertFalse(receipt["publicationAuthorizedByLauncher"])

    def test_unexpected_provider_failure_hides_error_details(self):
        code, receipt, args = self.run_trial(
            error=ValueError("private credential information must stay hidden"))
        self.assertEqual(code, 3)
        self.assertEqual(receipt["liveMasterTransport"]["reason"], "ValueError")
        self.assertEqual(args.kwargs["runtime_evidence"], {})
        self.assertFalse(receipt["independentEngineeringBootstrap"]["newCodeWorkerStarted"])


if __name__ == "__main__":
    unittest.main()
