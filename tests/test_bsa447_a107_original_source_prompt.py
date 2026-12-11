"""BSA447 adverse source-first A107 scientific verifier tests.

CI tests are source-free: they do not pretend a synthetic PDF is Serway.
The live original-PDF run is separately required on Dell-115 before review.
"""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import unittest

from app_generator.validation import bsa447_a107_original_source_prompt as proof


PROMPT = {
    "en": (
        "Classify each given physical quantity according to whether it is "
        "a vector quantity (having both magnitude and spatial direction) "
        "or a scalar quantity (having magnitude only)."
    ),
    "ms": (
        "Kelaskan setiap kuantiti fizik yang diberikan mengikut sama ada "
        "ia merupakan kuantiti vektor (mempunyai magnitud dan arah ruang) "
        "atau kuantiti skalar (mempunyai magnitud sahaja)."
    ),
    "zh": "将以下每个物理量分类为矢量（同时具有大小和空间方向）或标量（仅具有大小）。",
}


class A107PromptPhysicsTest(unittest.TestCase):
    def test_complete_trilingual_roles(self):
        verified = proof.prove_trilingual_prompt(PROMPT)
        self.assertEqual(set(verified["localeMeanings"]), {"en", "ms", "zh"})
        self.assertTrue(all(all(v.values())
                            for v in verified["localeMeanings"].values()))

    def test_english_vector_scalar_swap_is_rejected(self):
        altered = dict(PROMPT)
        altered["en"] = altered["en"].replace(
            "vector quantity (having both magnitude and spatial direction)",
            "vector quantity (having magnitude only)")
        with self.assertRaises(ValueError):
            proof.prove_trilingual_prompt(altered)

    def test_malay_direction_removed_is_rejected(self):
        altered = dict(PROMPT)
        altered["ms"] = altered["ms"].replace(
            "mempunyai magnitud dan arah ruang", "mempunyai magnitud sahaja")
        with self.assertRaises(ValueError):
            proof.prove_trilingual_prompt(altered)

    def test_chinese_vector_scalar_swap_is_rejected(self):
        altered = dict(PROMPT)
        altered["zh"] = altered["zh"].replace("矢量（同时具有大小和空间方向）",
                                             "矢量（仅具有大小）")
        with self.assertRaises(ValueError):
            proof.prove_trilingual_prompt(altered)

    def test_chinese_only_garbled_text_rejected(self):
        altered = dict(PROMPT)
        altered["zh"] = "????????????"
        with self.assertRaises(ValueError):
            proof.prove_trilingual_prompt(altered)

    def test_missing_language_or_extra_locale_is_rejected(self):
        for altered in (
            {"en": PROMPT["en"], "ms": PROMPT["ms"]},
            {**PROMPT, "fr": "vecteur et scalaire"},
        ):
            with self.subTest(altered=set(altered)), self.assertRaises(ValueError):
                proof.prove_trilingual_prompt(altered)

    def test_bogus_additional_sentence_is_rejected(self):
        altered = dict(PROMPT)
        altered["en"] = altered["en"] + " All quantities are scalars."
        with self.assertRaises(ValueError):
            proof.prove_trilingual_prompt(altered)

    def test_physics_rotation_reversal_and_unequal_mass(self):
        result = proof.prove_scalar_vector_physics(
            mass=F(5, 2), velocity=(F(3), F(-4)))
        self.assertEqual(result["momentumType"], "vector")
        self.assertEqual(result["velocityType"], "vector")
        self.assertEqual(result["massType"], "scalar")
        self.assertEqual(result["kineticEnergyType"], "scalar")
        self.assertTrue(result["vectorRotationCovariance"])
        self.assertTrue(result["scalarRotationInvariance"])
        self.assertTrue(result["equalMassCancellation"])
        self.assertTrue(result["unequalMassCounterexample"])
        self.assertEqual(result["kineticEnergyExact"], "125/4")

    def test_zero_vector_remains_vector_type(self):
        result = proof.prove_scalar_vector_physics()
        self.assertEqual(result["zeroVelocity"], "zero_vector_not_scalar")

    def test_negative_zero_mass_and_zero_velocity_rejected(self):
        for m, v in (
            (F(-1), (F(3), F(4))),
            (F(0), (F(3), F(4))),
            (F(1), (F(0), F(0))),
        ):
            with self.subTest(m=m, v=v), self.assertRaises(ValueError):
                proof.prove_scalar_vector_physics(m, v)

    def test_float_and_invalid_vector_components_rejected(self):
        for mass, velocity in (
            (1.5, (F(3), F(4))),
            (F(1), (3.0, F(4))),
            (F(1), (F(1),)),
        ):
            with self.subTest(mass=mass, velocity=velocity), self.assertRaises(
                    ValueError):
                proof.prove_scalar_vector_physics(mass, velocity)

    def test_real_source_rejects_synthetic_pdf_and_synthetic_candidate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source.pdf"
            candidate = root / "candidate.json"
            source.write_bytes(b"%PDF-1.4\nnot the original Serway source")
            candidate.write_text(json.dumps({"activities": []}), encoding="utf8")
            with self.assertRaisesRegex(
                    ValueError, "BSA447_ORIGINAL_INSTRUCTOR_OR_CANDIDATE_CHANGED"):
                proof.independently_prove_a107_prompt(
                    source_pdf=source, candidate_path=candidate)

    def test_original_source_symlink_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "original.pdf"
            source.write_bytes(b"not textbook")
            alias = root / "alias.pdf"
            try:
                alias.symlink_to(source)
            except (OSError, NotImplementedError):
                self.skipTest("symlink creation requires Windows privilege")
            candidate = root / "candidate.json"
            candidate.write_text("{}", encoding="utf8")
            with self.assertRaisesRegex(
                    ValueError, "BSA447_UNVERIFIED_ORIGINAL_SOURCE_PATH"):
                proof.independently_prove_a107_prompt(
                    source_pdf=alias, candidate_path=candidate)

    def test_source_hash_and_canonical_task_are_pinned(self):
        self.assertEqual(proof.TASK_ID,
            "66847a8e6236deb38f974aa73bef327868559e39affa63daac770053478de881")
        self.assertEqual(proof.SURFACE_SHA,
            "5d598b6ec7804b1d653f936298aa4c126af123ed4c834719e533314ed668c517")
        self.assertEqual(proof.KIND, "COMPLETE_SCIENTIFIC_MEANING")

    def test_live_original_only_if_sources_explicitly_supplied(self):
        pdf = os.environ.get("BOSLA_TEST_SOURCE_PDF")
        candidate = os.environ.get("BOSLA_TEST_FROZEN_JSON")
        if not (pdf and candidate):
            self.skipTest("original private source intentionally absent from CI")
        result = proof.independently_prove_a107_prompt(
            source_pdf=Path(pdf), candidate_path=Path(candidate))
        self.assertEqual(result["taskId"], proof.TASK_ID)
        self.assertFalse(result["academicTaskAccepted"])
        self.assertEqual(result["newAcademicAdmissions"], 0)
        self.assertFalse(result["publicationAuthorized"])
        self.assertTrue(result["independentTechnicalAndScientificReviewRequired"])
        self.assertEqual(len(result["sourceEvidenceSha256"]), 64)


class ClassificationFeedbackSourceTest(unittest.TestCase):
    def setUp(self):
        self.feedback = {
            "en": ("Correct! Linear momentum and velocity are vectors possessing "
                   "both magnitude and spatial direction. Mass and kinetic "
                   "energy are scalars that possess only magnitude."),
            "ms": ("Tepat! Momentum linear dan halaju ialah vektor yang mempunyai "
                   "kedua-dua magnitud dan arah ruang. Jisim dan tenaga kinetik "
                   "ialah skalar yang hanya mempunyai magnitud."),
            "zh": "正确！线动量和速度是同时具有大小和空间方向的矢量。质量和动能则是仅具有大小的标量。",
        }

    def test_true_all_language_classification(self):
        roles = proof.prove_classification_feedback_locales(self.feedback)
        self.assertEqual(roles["en"], roles["ms"])
        self.assertEqual(roles["zh"], roles["ms"])
        self.assertEqual(roles["zh"]["kineticEnergy"], "scalar")

    def test_false_english_energy_vector_rejected(self):
        altered = dict(self.feedback)
        altered["en"] = altered["en"].replace(
            "Mass and kinetic energy are scalars",
            "Mass and kinetic energy are vectors")
        with self.assertRaises(ValueError):
            proof.prove_classification_feedback_locales(altered)

    def test_false_malay_momentum_scalar_rejected(self):
        altered = dict(self.feedback)
        altered["ms"] = altered["ms"].replace(
            "Momentum linear dan halaju ialah vektor",
            "Momentum linear dan halaju ialah skalar")
        with self.assertRaises(ValueError):
            proof.prove_classification_feedback_locales(altered)

    def test_false_chinese_momentum_scalar_rejected(self):
        altered = dict(self.feedback)
        altered["zh"] = altered["zh"].replace(
            "线动量和速度是同时具有大小和空间方向的矢量",
            "线动量和速度是仅具有大小的标量")
        with self.assertRaises(ValueError):
            proof.prove_classification_feedback_locales(altered)

    def test_missing_feedback_sentence_rejected(self):
        altered = dict(self.feedback)
        altered["zh"] = "正确！线动量和速度是同时具有大小和空间方向的矢量。"
        with self.assertRaises(ValueError):
            proof.prove_classification_feedback_locales(altered)

    def test_live_feedback_source_only_when_original_present(self):
        pdf = os.environ.get("BOSLA_TEST_SOURCE_PDF")
        candidate = os.environ.get("BOSLA_TEST_FROZEN_JSON")
        if not (pdf and candidate):
            self.skipTest("original private source intentionally absent from CI")
        result = proof.independently_prove_classification_feedback(
            source_pdf=Path(pdf), candidate_path=Path(candidate))
        self.assertEqual(result["taskId"], proof.FEEDBACK_TASK_ID)
        self.assertEqual(result["sourceGroundedRelatedPromptTaskId"], proof.TASK_ID)
        self.assertFalse(result["academicTaskAccepted"])
        self.assertEqual(result["newAcademicAdmissions"], 0)
        self.assertFalse(result["publicationAuthorized"])


if __name__ == "__main__":
    unittest.main()
