"""BSA427 original Serway p212 106-signed successor: hostile scientific checks."""
import unittest
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from app_generator.validation import section91_classification_hint0_complete_science_proof as proof

HINT = {
    "en": "Recall that multiplying a positive scalar (mass) by a vector (velocity) produces another vector pointing in the same direction.",
    "ms": "Ingat bahawa mendarabkan skalar positif (jisim) dengan vektor (halaju) menghasilkan satu lagi vektor yang menunjuk ke arah yang sama.",
    "zh": "请记住，正标量（质量）与矢量（速度）相乘会产生一个指向相同方向的新矢量。",
}


class Hint0Science(unittest.TestCase):
    def test_source_hint_three_languages_same_physics(self):
        results=proof.verify_hint0_trilingual_meaning(HINT)
        self.assertEqual(len(results),3)
        self.assertEqual(results["en"],results["zh"])
        self.assertEqual(results["ms"]["physicalEquation"],"p=m*v")

    def test_missing_languages_and_forged_replacement_denied(self):
        for wrong in ({}, {"en":HINT["en"],"ms":HINT["ms"]},
                      {**HINT,"de":HINT["en"]},
                      {**HINT,"zh":HINT["en"]},
                      {**HINT,"ms":"Jisim ialah vektor."}):
            with self.subTest(wrong=wrong),self.assertRaises(ValueError):
                proof.verify_hint0_trilingual_meaning(wrong)

    def test_extra_unsupported_physics_clauses_denied(self):
        for locale,sentence in (
            ("en"," Momentum is always conserved."),
            ("ms"," Momentum sentiasa kekal."),
            ("zh","动量总是守恒。"),
        ):
            changed=dict(HINT);changed[locale]+=sentence
            with self.subTest(locale=locale),self.assertRaisesRegex(ValueError,"CLAUSES"):
                proof.verify_hint0_trilingual_meaning(changed)

    def test_opposite_direction_claims_denied(self):
        mutated=dict(HINT)
        mutated["en"]=HINT["en"].replace("same direction","opposite direction")
        with self.assertRaisesRegex(ValueError,"MISSING"):
            proof.verify_hint0_trilingual_meaning(mutated)
        mutated=dict(HINT)
        mutated["zh"]=HINT["zh"].replace("相同方向","相反方向")
        with self.assertRaises(ValueError):
            proof.verify_hint0_trilingual_meaning(mutated)

    def test_exact_rational_positive_scalar_direction(self):
        w=proof.rational_vector_direction_witness()
        self.assertEqual(w["mass"],"5/2")
        self.assertEqual(w["exactCrossProduct"],"0")
        self.assertEqual(w["momentum"],["15/2","-10"])
        self.assertEqual(w["negativeScalarCounterfactualDot"],"-125/2")

    def test_negative_zero_mass_and_zero_velocity_denied(self):
        for mass,velocity in (
            (Fraction(-1),(Fraction(1),Fraction(1))),
            (Fraction(0),(Fraction(1),Fraction(1))),
            (Fraction(2),(Fraction(0),Fraction(0))),
        ):
            with self.subTest(mass=mass,velocity=velocity),self.assertRaises(ValueError):
                proof.rational_vector_direction_witness(mass,velocity)

    def test_unverified_pdf_and_fake_candidate_denied(self):
        with TemporaryDirectory() as tmp:
            source=Path(tmp)/"source.pdf"
            cand=Path(tmp)/"candidate.json"
            source.write_bytes(b"%PDF-1.4\nfake")
            cand.write_text("{}",encoding="utf8")
            with self.assertRaisesRegex(ValueError,"PDF_CHANGED"):
                proof.independently_prove_original_hint0_science(
                    source_pdf=source,candidate_path=cand)

    def test_current_real_instructor_pdf_when_available(self):
        source=Path(r"G:\My Drive\Serway\Serway_8_14\9\9.1\source.pdf")
        candidate=Path(r"C:\Users\tlyoon\BoslaDevelopment\private\V20_FROZEN_CANDIDATE_LOCAL_TEST_ONLY.json")
        if not source.is_file() or not candidate.is_file():
            self.skipTest("owner-only original Serway source and frozen candidate")
        accepted=proof.independently_prove_original_hint0_science(
            source_pdf=source,candidate_path=candidate)
        self.assertEqual(accepted["taskId"],proof.TASK_ID)
        self.assertEqual(accepted["surfaceSha256"],proof.SURFACE_SHA)
        self.assertEqual(accepted["sourcePremise"]["printedPage"],212)
        self.assertFalse(accepted["academicTaskAccepted"])
        self.assertEqual(accepted["newAcademicAdmissions"],0)
        self.assertFalse(accepted["publicationAuthorized"])


if __name__=="__main__":
    unittest.main()
