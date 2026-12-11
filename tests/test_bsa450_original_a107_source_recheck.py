"""Adversarial and real original-source tests for the second BSA450 recheck."""
from __future__ import annotations

from fractions import Fraction
from pathlib import Path
import inspect
import os
import tempfile
import unittest

from app_generator.validation import bsa450_original_a107_source_recheck as review


class OriginalPdfRecheckTests(unittest.TestCase):
    def test_distinct_exact_countermodel(self):
        result = review.independent_vector_countermodel()
        self.assertEqual(result["kineticEnergy"], "74/3")
        self.assertEqual(result["unequalMassOpposingMomentum"], ["-7", "5"])
        self.assertTrue(result["equalMassOpposingMomentumCancels"])
        self.assertTrue(result["unequalMassOpposingMomentumDoesNotCancel"])
        self.assertTrue(result["rotationPreservesKineticEnergy"])

    def test_exact_all_three_locale_phrases_present(self):
        self.assertEqual(set(review.EXACT_PROMPT), {"en", "ms", "zh"})
        self.assertEqual(len(review.PLACEMENTS), 4)
        self.assertIn("arah ruang", review.EXACT_PROMPT["ms"])
        self.assertIn("空间方向", review.EXACT_PROMPT["zh"])
        self.assertIn("magnitude only", review.EXACT_PROMPT["en"])

    def test_source_review_cannot_write_or_sign(self):
        source = inspect.getsource(review)
        for blocked in ("subprocess.", "private_key.sign(", "requests.",
                        "_v6_checkpoint(", "os.system(", "eval(", "exec("):
            self.assertNotIn(blocked, source)

    def test_missing_original_files_block(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            with self.assertRaisesRegex(review.SourceRecheckHold,
                                        "NOT_AUTHENTIC"):
                review.recheck_original_a107(
                    source_pdf=folder/"missing.pdf",
                    frozen_candidate=folder/"missing.json")


SOURCE = os.environ.get("BOSLA_BSA450_TEST_SOURCE_PDF", "")
CANDIDATE = os.environ.get("BOSLA_BSA450_TEST_CANDIDATE", "")
REAL = bool(SOURCE and CANDIDATE and Path(SOURCE).is_file()
            and Path(CANDIDATE).is_file())


@unittest.skipUnless(REAL, "original private instructor artifacts absent")
class RealInstructorSourceChecks(unittest.TestCase):
    def test_reopen_actual_page212_and_exact_languages(self):
        out = review.recheck_original_a107(
            source_pdf=Path(SOURCE), frozen_candidate=Path(CANDIDATE))
        self.assertEqual(out["status"],
                         "BSA450_SECOND_SOURCE_PATH_RECHECKED_UNADMITTED")
        self.assertEqual(out["canonicalTaskId"], review.TASK_ID)
        self.assertEqual(out["originalPdfPrintedPage"], 212)
        self.assertEqual(out["languagesExactlyMatched"], ["en", "ms", "zh"])
        self.assertFalse(out["academicTaskAccepted"])
        self.assertFalse(out["authoritativeIndependentReviewerAttestationPresent"])

    def test_pdf_byte_change_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            copy = Path(temp)/"tampered.pdf"
            raw = Path(SOURCE).read_bytes()
            copy.write_bytes(raw + b"\nnot-original")
            with self.assertRaisesRegex(review.SourceRecheckHold,
                                        "NOT_AUTHENTIC"):
                review.recheck_original_a107(
                    source_pdf=copy, frozen_candidate=Path(CANDIDATE))

    def test_candidate_byte_change_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            copy = Path(temp)/"changed-candidate.json"
            raw = Path(CANDIDATE).read_bytes()
            copy.write_bytes(raw.replace(b"activities", b"activitieS", 1))
            with self.assertRaisesRegex(review.SourceRecheckHold,
                                        "NOT_AUTHENTIC"):
                review.recheck_original_a107(
                    source_pdf=Path(SOURCE), frozen_candidate=copy)


if __name__ == "__main__":
    unittest.main()
