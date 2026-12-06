"""BSA412 protected admission CLI: no bypass of science or hosted CI."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from app_generator.runtime import v3_classification_accessibility_full_science_academic_admission as owner
from scripts import bosla_bsa412_classification_accessibility_admission as cli
from scripts import bosla_portable_development_governor as governor


def _argv():
    return ["--master","master","--live-sha","a"*64,
            "--live-revision","2026-12-04T06:47:37.971Z",
            "--private-root","private","--admit"]


class BSA412SourceGuardedCLI(TestCase):
    def test_stale_master_cannot_reach_science_signer(self):
        with (patch.object(cli.governor,"bootstrap",
                side_effect=governor.GateStop("BSA396_MASTER_NOT_LIVE")),
              patch.object(cli,"admit_classification_accessibility") as signing):
            self.assertEqual(cli.main(_argv()),3)
            signing.assert_not_called()

    def test_unreviewed_main_cannot_sign(self):
        with (patch.object(cli.governor,"bootstrap",return_value={
                "git":{"branch":"main","localSha":"a"*40,"mainSha":"a"*40}}),
              patch.object(cli,"exact_hosted_ci") as ci,
              patch.object(cli,"admit_classification_accessibility") as signing):
            self.assertEqual(cli.main(_argv()),3)
            ci.assert_not_called()
            signing.assert_not_called()

    def test_hosted_ci_failure_never_signs(self):
        with (patch.object(cli.governor,"bootstrap",return_value={
                "git":{"branch":"feature/bsa412-proof","localSha":"a"*40,
                       "mainSha":"b"*40}}),
              patch.object(cli,"exact_hosted_ci",
                   side_effect=governor.GateStop("BSA396_EXACT_HEAD_PUSH_AND_PR_CI_REQUIRED")),
              patch.object(cli,"admit_classification_accessibility") as signing):
            self.assertEqual(cli.main(_argv()),3)
            signing.assert_not_called()

    def test_without_exact_source_head_no_sign(self):
        with (patch.object(cli.governor,"bootstrap",return_value={
                "git":{"branch":"feature/bsa412-proof","localSha":"a"*40,
                       "mainSha":"b"*40}}),
              patch.object(cli,"exact_hosted_ci",return_value={}),
              patch.object(cli,"read_long_horizon_development",
                           return_value={"gitHead":"c"*40}),
              patch.object(cli,"admit_classification_accessibility") as signing):
            self.assertEqual(cli.main(_argv()),3)
            signing.assert_not_called()

    def test_exact_verified_source_receipt_reports_only_a105(self):
        valid={"currentGitHead":"a"*40,
                "independentlyAcceptedAcademicTasks":105,
                "fullAcademicTasksStillOpen":324,
                "completeAcademicProofGatesStillOpen":90,
                "fullAcademicActivityPASS":0,
                "newProviderCalls":0,
                "publicationAuthorized":False,
                owner._KEY:"c"*64}
        with (patch.object(cli.governor,"bootstrap",return_value={
                "git":{"branch":"feature/bsa412-proof","localSha":"a"*40,
                       "mainSha":"b"*40}}),
              patch.object(cli,"exact_hosted_ci",return_value={}),
              patch.object(cli,"read_long_horizon_development",
                           return_value={"gitHead":"a"*40}),
              patch.object(cli,"admit_classification_accessibility",
                           return_value=valid) as signing):
            self.assertEqual(cli.main(_argv()),0)
            signing.assert_called_once()
            with patch.object(cli,"verify_classification_accessibility",
                              return_value={**valid,"publicationAuthorized":True}):
                self.assertEqual(cli.main(_argv()[:-1]+["--verify"]),3)
