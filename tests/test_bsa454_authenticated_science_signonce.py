"""BSA454: crash/fault-injection for externally signed receipt adoption.

Tests ONLY use temporary directories and simulated verifier decisions. The
real reviewer and real owner signatures are NOT provided by this suite.
"""
from __future__ import annotations

import copy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from app_generator.runtime import v3_authenticated_science_signonce_academic_admission as m
from app_generator.runtime.v3_authenticated_science_chain_academic_admission import (
    AcademicAuthenticationHold,
)


class ExternalScienceReceiptAdoptionTests(unittest.TestCase):
    def setUp(self):
        self.context = tempfile.TemporaryDirectory()
        self.addCleanup(self.context.cleanup)
        self.root = Path(self.context.name)
        self.legacy = self.root / "historical"
        self.legacy.mkdir()
        self.owner = self.root / "owner-private"
        self.owner.mkdir()
        # This is a test-only object. Signature verification is mocked in
        # these filesystem crash tests, never called a genuine signature.
        self.mock_signed = {
            "subject": {"canonicalTaskId": m.A107_TASK_ID},
            "scienceReview": {"status": "TEST_ONLY"},
            "ownerSignatureHex": "0" * 128,
        }
        self.mock_proof = {
            "independentlyAcceptedAcademicTasks": 107,
            "acceptedAcademicTaskIds": ["0" * 64] * 106 + [m.A107_TASK_ID],
            "ownerAuthenticatedNewTaskCount": 1,
            "publicationAuthorized": False,
        }

    def _call(self, record=None):
        return m.adopt_previously_signed_a107_once(
            externally_signed_receipt=(record if record is not None
                                       else self.mock_signed),
            source_pdf=self.root/"test-only-source.pdf",
            frozen_candidate=self.root/"test-only-candidate.json",
            legacy_private=self.legacy, owner_private=self.owner,
            trusted_science_keys={}, trusted_owner_public_key="0"*64,
            source_producer_id="test-producer",
            real_ci_approved_code_heads=("a"*40,),
        )

    @patch.object(m, "verify_external_a107_receipt")
    def test_first_externally_verified_receipt_written_once(self, verify):
        verify.return_value = self.mock_proof
        result = self._call()
        self.assertEqual(result["academicAcceptedReadback"], 107)
        self.assertEqual(result["writeDisposition"],
                         "EXTERNAL_SIGNATURE_FIRST_ADOPTION")
        self.assertEqual(verify.call_count, 2)
        self.assertEqual(
            m._read_owner_receipt(self.owner/m._RELPATH), self.mock_signed)
        self.assertFalse(result["publicationAuthorized"])

    @patch.object(m, "verify_external_a107_receipt")
    def test_second_call_reuses_original_receipt_without_resigning(self, verify):
        verify.return_value = self.mock_proof
        first = self._call()
        second = self._call()
        self.assertEqual(first["receiptSha256"], second["receiptSha256"])
        self.assertEqual(second["writeDisposition"],
                         "EXISTING_VERIFIED_NO_REPLAY")
        self.assertEqual(verify.call_count, 4)

    @patch.object(m, "verify_external_a107_receipt")
    def test_conflicting_existing_receipt_is_not_overwritten(self, verify):
        verify.return_value = self.mock_proof
        self._call()
        changed = copy.deepcopy(self.mock_signed)
        changed["ownerSignatureHex"] = "1" * 128
        with self.assertRaisesRegex(AcademicAuthenticationHold,
                                    "CONFLICT"):
            self._call(changed)
        self.assertEqual(
            m._read_owner_receipt(self.owner/m._RELPATH), self.mock_signed)

    @patch.object(m, "verify_external_a107_receipt")
    def test_uncooperative_concurrent_receipt_cannot_be_overwritten(self, verify):
        verify.return_value = self.mock_proof
        original_link = m.os.link

        def race_create(source, destination, *args, **kwargs):
            Path(destination).write_text("forged-concurrent", encoding="utf8")
            return original_link(source, destination, *args, **kwargs)

        with patch.object(m.os, "link", side_effect=race_create):
            with self.assertRaisesRegex(AcademicAuthenticationHold,
                                        "RACE_NO_OVERWRITE"):
                self._call()
        self.assertEqual(
            (self.owner/m._RELPATH).read_text(encoding="utf8"),
            "forged-concurrent")

    @patch.object(m, "verify_external_a107_receipt")
    def test_hardlink_unsupported_fails_closed_not_replace(self, verify):
        verify.return_value = self.mock_proof
        with patch.object(m.os, "link", side_effect=OSError("unsupported")):
            with self.assertRaisesRegex(AcademicAuthenticationHold,
                                        "ATOMIC_CREATE_ONLY_UNAVAILABLE"):
                self._call()
        self.assertFalse((self.owner/m._RELPATH).exists())

    @patch.object(m, "verify_external_a107_receipt")
    def test_missing_real_review_never_creates_target(self, verify):
        verify.side_effect = AcademicAuthenticationHold(
            "BSA454_INDEPENDENT_REVIEW_INVALID")
        with self.assertRaisesRegex(AcademicAuthenticationHold,
                                    "INDEPENDENT_REVIEW_INVALID"):
            self._call()
        self.assertFalse((self.owner/m._RELPATH).exists())

    @patch.object(m, "verify_external_a107_receipt")
    def test_uncertain_corrupt_receipt_holds_without_replay(self, verify):
        verify.return_value = self.mock_proof
        path = self.owner/m._RELPATH
        path.parent.mkdir()
        path.write_text("partial", encoding="utf8")
        with self.assertRaises(AcademicAuthenticationHold):
            self._call()
        self.assertEqual(path.read_text(encoding="utf8"), "partial")

    @patch.object(m, "verify_external_a107_receipt")
    def test_private_owner_root_must_differ_from_legacy(self, verify):
        verify.return_value = self.mock_proof
        with self.assertRaisesRegex(AcademicAuthenticationHold,
                                    "AUTHORIZATION_ROOT"):
            m.adopt_previously_signed_a107_once(
                externally_signed_receipt=self.mock_signed,
                source_pdf=self.root/"x", frozen_candidate=self.root/"y",
                legacy_private=self.legacy, owner_private=self.legacy,
                trusted_science_keys={}, trusted_owner_public_key="0"*64,
                source_producer_id="x", real_ci_approved_code_heads=())

    @patch.object(m, "verify_external_a107_receipt")
    def test_concurrent_lock_contention_blocks_no_duplicate(self, verify):
        verify.return_value = self.mock_proof
        # Taking a second lock in the same process must fail on Windows.
        # Tested also by patching the lock to simulate a competing worker.
        with patch.object(m, "_singleflight", side_effect=
                          AcademicAuthenticationHold("BSA454_PARALLEL_SIGNED_ADMISSION_HELD")):
            with self.assertRaisesRegex(AcademicAuthenticationHold, "PARALLEL"):
                self._call()
        self.assertFalse((self.owner/m._RELPATH).exists())

    @patch.object(m, "verify_external_a107_receipt")
    def test_after_atomic_write_recheck_failure_preserves_receipt(self, verify):
        verify.side_effect = [self.mock_proof,
                              AcademicAuthenticationHold("BSA454_POSTWRITE_REVIEW_FAILED")]
        with self.assertRaises(AcademicAuthenticationHold):
            self._call()
        # Cannot forge success; next genuine verified call will reconcile.
        self.assertEqual(
            m._read_owner_receipt(self.owner/m._RELPATH), self.mock_signed)
        verify.side_effect = None
        verify.return_value = self.mock_proof
        result = self._call()
        self.assertEqual(result["writeDisposition"],
                         "EXISTING_VERIFIED_NO_REPLAY")

    def test_unsigned_receipt_verifier_never_accepts(self):
        with self.assertRaises(AcademicAuthenticationHold):
            self._call()


if __name__ == "__main__":
    unittest.main()
