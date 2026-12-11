"""BSA451 adversarial authentic A106 + original A107 review-consumer tests."""
from __future__ import annotations

from pathlib import Path
from unittest.mock import patch
import os
import unittest

from app_generator.validation import bsa451_live_original_source_review_bridge as bridge
from app_generator.validation.bsa450_detached_review_admission import ReviewAdmissionHold


def genuine_shaped_stage() -> dict:
    ids = [format(i + 1, "064x") for i in range(106)]
    return {
        "verifiedCount": 106, "sourceHead": "f" * 40,
        "stage": {
            "independentlyAcceptedAcademicTasks": 106,
            "acceptedAcademicTaskIds": ids,
            "fullAcademicTasksStillOpen": 323,
            "publicationAuthorized": False,
        },
    }


class SignedPredecessorGateTests(unittest.TestCase):
    def setUp(self):
        self.private = Path("unrelated-test-directory")
        self.valid = genuine_shaped_stage()

    @patch.object(Path, "is_symlink", return_value=False)
    @patch.object(Path, "is_dir", return_value=True)
    @patch.object(bridge, "independently_reopen_latest_signed_stage")
    def test_externally_verified_stage_106_read(self, read, directory, symlink):
        read.return_value = self.valid
        out = bridge._reopen_signed_a106(self.private)
        self.assertEqual(out["verifiedCount"], 106)
        self.assertEqual(len(out["acceptedIds"]), 106)
        self.assertEqual(out["ownerProofHead"], "f" * 40)

    @patch.object(Path, "is_symlink", return_value=False)
    @patch.object(Path, "is_dir", return_value=True)
    @patch.object(bridge, "independently_reopen_latest_signed_stage")
    def test_unsigned_or_regressed_predecessor_blocks(self, read, directory, symlink):
        for count in (0, 105, 107, 429):
            with self.subTest(count=count):
                altered = genuine_shaped_stage()
                altered["verifiedCount"] = count
                read.return_value = altered
                with self.assertRaisesRegex(ReviewAdmissionHold, "SIGNED_A106_REQUIRED"):
                    bridge._reopen_signed_a106(self.private)

    @patch.object(Path, "is_symlink", return_value=False)
    @patch.object(Path, "is_dir", return_value=True)
    @patch.object(bridge, "independently_reopen_latest_signed_stage")
    def test_accepted_a107_is_not_resigned(self, read, directory, symlink):
        altered = genuine_shaped_stage()
        altered["stage"]["acceptedAcademicTaskIds"][-1] = bridge.TASK_ID
        read.return_value = altered
        with self.assertRaisesRegex(ReviewAdmissionHold, "ACCEPTED_TASK_ROSTER_CHANGED"):
            bridge._reopen_signed_a106(self.private)

    @patch.object(Path, "is_symlink", return_value=False)
    @patch.object(Path, "is_dir", return_value=True)
    @patch.object(bridge, "independently_reopen_latest_signed_stage")
    def test_duplicates_in_existing_106_block(self, read, directory, symlink):
        altered = genuine_shaped_stage()
        altered["stage"]["acceptedAcademicTaskIds"][-1] = altered[
            "stage"]["acceptedAcademicTaskIds"][0]
        read.return_value = altered
        with self.assertRaises(ReviewAdmissionHold):
            bridge._reopen_signed_a106(self.private)

    def test_nonexistent_private_evidence_blocks_before_source(self):
        with self.assertRaisesRegex(ReviewAdmissionHold, "UNSAFE_PRIVATE"):
            bridge._reopen_signed_a106(Path("missing-bsa451-root"))


class SourceBoundIntentTests(unittest.TestCase):
    @patch.object(bridge, "_reopen_signed_a106")
    @patch.object(bridge, "independently_prove_a107_prompt")
    @patch.object(bridge, "recheck_original_a107")
    def test_false_proof_evidence_sha_blocks(self, second, first, predecessor):
        predecessor.return_value = {"verifiedCount": 106, "ownerProofHead": "f"*40,
                                    "acceptedIds": ("x",)}
        second.return_value = {
            "canonicalTaskId": bridge.TASK_ID, "sourceSha256": bridge.SOURCE_SHA,
            "candidateSha256": bridge.CANDIDATE_SHA,
            "authoritativeIndependentReviewerAttestationPresent": False,
            "academicTaskAccepted": False,
            "originalPdfPassageSha256": "d" * 64,
        }
        first.return_value = {
            "taskId": bridge.TASK_ID, "sourceEvidenceSha256": "a" * 64,
            "originalPassageSha256": "d" * 64,
            "academicTaskAccepted": False, "academicHmacReceiptPresent": False,
        }
        with self.assertRaisesRegex(ReviewAdmissionHold, "PROOF_MISMATCH"):
            bridge.real_a107_review_subject(
                source_pdf=Path("missing.pdf"), candidate=Path("missing.json"),
                private=Path("private"), reviewed_code_head="b" * 40)

    @patch.object(bridge, "real_a107_review_subject")
    @patch.object(bridge, "verify_admission_packet")
    @patch.object(bridge, "_reopen_signed_a106")
    def test_authenticated_intent_still_not_admission(self, read, verify, subject):
        subject.return_value = {"completionScope": "f" * 64}
        verify.return_value = {
            "status": "BSA450_THREE_AUTHORITIES_VERIFIED_SIGNER_STILL_REQUIRED",
            "academicAcceptedByThisVerifier": False, "newAcademicAdmissions": 0,
        }
        read.return_value = {"verifiedCount": 106}
        result = bridge.consume_a107_external_authorities(
            source_pdf=Path("pdf"), candidate=Path("json"),
            private=Path("private"), reviewed_code_head="b"*40,
            signed_authorities={}, trusted_public_keys={},
            source_producer_id="author")
        self.assertIs(result["academicAcceptedByThisConsumer"], False)
        self.assertEqual(result["newAcademicAdmissions"], 0)
        self.assertIs(result["externalSignOnceHmacRequired"], True)
        self.assertIs(result["publicationAuthorized"], False)

    @patch.object(bridge, "real_a107_review_subject")
    @patch.object(bridge, "verify_admission_packet")
    @patch.object(bridge, "_reopen_signed_a106")
    def test_changed_predecessor_after_review_blocks(self, read, verify, subject):
        subject.return_value = {}
        verify.return_value = {}
        read.return_value = {"verifiedCount": 107}
        with self.assertRaisesRegex(ReviewAdmissionHold, "STALE"):
            bridge.consume_a107_external_authorities(
                source_pdf=Path("pdf"), candidate=Path("json"),
                private=Path("private"), reviewed_code_head="b"*40,
                signed_authorities={}, trusted_public_keys={},
                source_producer_id="author")


SOURCE = os.environ.get("BOSLA_BSA451_TEST_SOURCE_PDF", "")
CANDIDATE = os.environ.get("BOSLA_BSA451_TEST_CANDIDATE", "")
PRIVATE = os.environ.get("BOSLA_BSA451_TEST_OWNER_PRIVATE", "")


@unittest.skipUnless(SOURCE and CANDIDATE and PRIVATE and
                     Path(SOURCE).is_file() and Path(CANDIDATE).is_file()
                     and Path(PRIVATE).is_dir(),
                     "requires private original instructor and signed A106 inputs")
class RealSignedOriginalSourceTest(unittest.TestCase):
    def test_original_a106_and_original_a107_readback_without_signing(self):
        result = bridge.real_a107_review_subject(
            source_pdf=Path(SOURCE), candidate=Path(CANDIDATE),
            private=Path(PRIVATE),
            reviewed_code_head="a" * 40)
        self.assertEqual(result["signedBefore"], 106)
        self.assertEqual(result["signedAfterRequested"], 107)
        self.assertEqual(result["canonicalTaskId"], bridge.TASK_ID)
        self.assertFalse(result["publicationAuthorized"])


if __name__ == "__main__":
    unittest.main()
