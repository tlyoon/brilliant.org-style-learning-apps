"""BSA399: missing-registry prerequisite recovers only authentic source-bound receipts."""
from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from scripts import bosla_portable_hints_admission as cli


HEAD = "a" * 40
OTHER_HEAD = "b" * 40
PROPOSAL = "c" * 64
V36 = "d" * 64
AUDIT_SHA = "e" * 64


class BSA399RegistryPrerequisite(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.private = Path(temp.name)
        self.folder = (self.private / "owner-five-stage-completion" /
                       HEAD / PROPOSAL)
        self.folder.mkdir(parents=True)
        self.target = self.folder / cli._REGISTRY_RECEIPT
        self.state = {
            "gitHead": HEAD, "proposalSha256": PROPOSAL,
            "sourceSha256": cli._SOURCE_SHA,
            "candidateSha256": cli._CANDIDATE_SHA,
            "signedV36ReceiptSha256": V36,
        }
        self.audit = {
            "gitHead": HEAD, "signedV36Sha256": V36,
            "sourceSha256": cli._SOURCE_SHA,
            "candidateSha256": cli._CANDIDATE_SHA,
            "independentlyAcceptedAcademicTasks": 2,
            "newProviderCalls": 0,
            "publicationAuthorized": False,
            "registryReceiptSha256": AUDIT_SHA,
        }

    def test_missing_current_head_registry_invokes_original_independent_signer(self):
        with patch.object(cli, "read_long_horizon_development",
                          return_value=self.state), \
             patch.object(cli, "sign_registry_audit",
                          return_value=self.audit) as sign, \
             patch.object(cli, "verify_registry_audit") as verify:
            result = cli.ensure_current_head_registry(
                private=self.private, head=HEAD)
        sign.assert_called_once_with(private=self.private)
        verify.assert_not_called()
        self.assertTrue(result["missingRegistryRebuilt"])
        self.assertEqual(result["newAcademicAdmissionsByRegistry"], 0)
        self.assertFalse(result["publicationAuthorized"])

    def test_existing_registry_verified_not_overwritten(self):
        self.target.write_text("original receipt", encoding="utf8")
        with patch.object(cli, "read_long_horizon_development",
                          return_value=self.state), \
             patch.object(cli, "sign_registry_audit") as sign, \
             patch.object(cli, "verify_registry_audit",
                          return_value=self.audit) as verify:
            result = cli.ensure_current_head_registry(
                private=self.private, head=HEAD)
        verify.assert_called_once_with(private=self.private)
        sign.assert_not_called()
        self.assertFalse(result["missingRegistryRebuilt"])
        self.assertEqual(self.target.read_text(encoding="utf8"), "original receipt")

    def test_invalid_existing_receipt_is_quarantined_not_replaced(self):
        self.target.write_bytes(b"invalid signed audit")
        with patch.object(cli, "read_long_horizon_development",
                          return_value=self.state), \
             patch.object(cli, "sign_registry_audit") as sign, \
             patch.object(cli, "verify_registry_audit",
                          side_effect=ValueError("signed audit changed")):
            with self.assertRaisesRegex(cli.GateStop,
                                        "BSA399_REGISTRY_REPROOF_OR_INTEGRITY_FAILED"):
                cli.ensure_current_head_registry(
                    private=self.private, head=HEAD)
        sign.assert_not_called()
        self.assertEqual(self.target.read_bytes(), b"invalid signed audit")

    def test_unverified_current_head_or_source_cannot_trigger_signer(self):
        for change in (
            {"gitHead": OTHER_HEAD},
            {"signedV36ReceiptSha256": None},
            {"sourceSha256": "0" * 64},
            {"candidateSha256": "1" * 64},
        ):
            with self.subTest(change=change), \
                 patch.object(cli, "read_long_horizon_development",
                              return_value={**self.state, **change}), \
                 patch.object(cli, "sign_registry_audit") as sign:
                with self.assertRaisesRegex(
                        cli.GateStop,
                        "BSA399_CURRENT_HEAD_SOURCE_BOUND_V36_REQUIRED"):
                    cli.ensure_current_head_registry(
                        private=self.private, head=HEAD)
                sign.assert_not_called()

    def test_mismatching_signer_output_cannot_admit_hints(self):
        with patch.object(cli, "read_long_horizon_development",
                          return_value=self.state), \
             patch.object(cli, "sign_registry_audit",
                          return_value={**self.audit,
                                        "independentlyAcceptedAcademicTasks": 89}):
            with self.assertRaisesRegex(cli.GateStop,
                                        "BSA399_REPROVED_REGISTRY_MISMATCH"):
                cli.ensure_current_head_registry(
                    private=self.private, head=HEAD)

    def test_recovery_failure_does_not_call_hint_admission(self):
        ready = {"currentCodeHead": HEAD,
                 "confirmedPreviousAcademicCount": 87}
        with patch.object(cli, "eligible_source_bound_hints",
                          return_value=ready), \
             patch.object(cli, "ensure_current_head_registry",
                          side_effect=cli.GateStop(
                              "BSA399_REGISTRY_REPROOF_OR_INTEGRITY_FAILED")), \
             patch.object(cli, "admit_hint_meaning") as admit:
            with self.assertRaisesRegex(cli.GateStop,
                                        "BSA399_REGISTRY_REPROOF_OR_INTEGRITY_FAILED"):
                cli.advance_hints(
                    root=self.private, private=self.private,
                    project={}, git={}, max_steps=2)
        admit.assert_not_called()
