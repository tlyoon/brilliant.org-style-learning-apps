"""BSA424: exact Serway equal-mass prerequisite and A107 source hold.

No self-certified model approval. A flawed frozen field stays unsigned but
the independent scheduler may continue with other eligible proof tasks.
"""
from __future__ import annotations

from fractions import Fraction as F
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from app_generator.validation import section91_classification_explanation_mass_qualifier_hold as hold
from app_generator.runtime.v3_verified_unsigned_science_selector import (
    _QUARANTINE,
)

EXPLANATION={
 "en":"Because linear momentum is the product of mass and velocity, it inherently carries directional information in one, two, or three dimensions (px = m*vx, py = m*vy, pz = m*vz). Two objects moving with equal speeds in opposite directions have positive kinetic energies that add together, but their momentum vectors point in opposite directions and cancel out. This demonstrates the fundamental distinction between scalar kinetic energy and vector linear momentum.",
 "ms":"Oleh kerana momentum linear ialah hasil darab jisim dan halaju, ia secara semula jadi membawa maklumat berarah dalam satu, dua, atau tiga dimensi (px = m*vx, py = m*vy, pz = m*vz). Dua objek yang bergerak dengan laju yang sama dalam arah bertentangan mempunyai tenaga kinetik positif yang saling menambah, tetapi vektor momentumnya menunjuk ke arah bertentangan dan saling membatalkan. Ini menunjukkan perbezaan asas antara tenaga kinetik skalar dan momentum linear vektor.",
 "zh":"由于线动量是质量与速度的乘积，它在一维、二维或三维中本质上都带有方向信息（px = m*vx, py = m*vy, pz = m*vz）。两个以相同速率反向运动的物体，其正动能会相加，但它们的动量矢量方向相反并相互抵消。这体现了标量动能与矢量线动量之间的根本区别。",
}


class A107SourceContradictionGate(TestCase):
    def test_frozen_original_all_three_languages_omit_equal_mass(self):
        found=hold.verify_missing_equal_mass(EXPLANATION)
        self.assertEqual(set(found),{"en","ms","zh"})
        for lang in found:
            self.assertTrue(found[lang]["unqualifiedCancellationClaim"])
            self.assertFalse(found[lang]["equalMassPrerequisiteIncluded"])
            self.assertTrue(found[lang]["unsafeToAdmitAsExact"])

    def test_physics_counterexample_unequal_mass_equal_opposite_speed(self):
        model=hold.numerical_counterexample()
        self.assertEqual([F(s) for s in model["massesKg"]],[F(1),F(2)])
        self.assertEqual([F(s) for s in model["momentaKgMs"]],[F(3),F(-6)])
        self.assertEqual(F(model["totalMomentumKgMs"]),F(-3))
        self.assertEqual(F(model["totalKineticEnergyJ"]),F(27,2))
        self.assertEqual(F(model["equalMassControlTotalMomentumKgMs"]),F(0))

    def test_fixing_equal_mass_in_any_language_invalidates_old_hold(self):
        for lang,phrase in (
            ("en"," Both objects have equal masses."),
            ("ms"," Kedua-duanya mempunyai jisim yang sama."),
            ("zh"," 两个物体质量相等。"),
        ):
            with self.subTest(lang=lang),self.assertRaisesRegex(
                ValueError,"QUALIFIER_ALREADY_PRESENT"):
                hold.verify_missing_equal_mass(
                    {**EXPLANATION,lang:EXPLANATION[lang]+phrase})

    def test_no_false_hold_on_unrelated_or_incomplete_text(self):
        for item in (
            {"en":"No momentum calculation."},
            {"ms":"Tiada jisim dan halaju."},
            {"zh":"动能是标量，不要随意相加。"},
        ):
            with self.subTest(item=item),self.assertRaises(ValueError):
                hold.verify_missing_equal_mass({**EXPLANATION,**item})

    def test_no_missing_language_or_extra_locale(self):
        for altered in (
            {"en":EXPLANATION["en"],"ms":EXPLANATION["ms"]},
            {**EXPLANATION,"fr":"deux objets"},
            None,["English only"],{},
        ):
            with self.subTest(altered=type(altered).__name__),\
                 self.assertRaises(ValueError):
                hold.verify_missing_equal_mass(altered)

    def test_scientific_hold_is_in_normal_selector_quarantine(self):
        self.assertIn((hold.ACTIVITY,hold.SURFACE),_QUARANTINE)
        self.assertEqual(hold.TASK_ID,
                         "d036085bb07f86eccc232514859807ee585c9e9c77a8aaadcf668fc2f0dc65b3")
        self.assertEqual(hold.SURFACE_SHA,
                         "c309c70f2f696503bdefede80a4f3bc14b518a41a40ee430ecc0087acf9de480")

    def test_fake_source_never_qualifies_as_instructor_evidence(self):
        with TemporaryDirectory() as temp:
            p=Path(temp)/"fake.pdf";q=Path(temp)/"fake.json"
            p.write_bytes(b"counterfeit Serway source")
            q.write_text("{}",encoding="utf8")
            with self.assertRaisesRegex(ValueError,
                                        "ORIGINAL_SERWAY_SOURCE_OR_CANDIDATE_CHANGED"):
                hold.original_source_a107_explanation_hold(
                    source_pdf=p,candidate_path=q)

    def test_full_original_pdf_source_evidence_if_authorized_present(self):
        try:
            from scripts.bosla_bsa400_continuation_supervisor import SOURCE,CANDIDATE
        except ImportError:
            self.skipTest("No instructor source adapter")
        if not SOURCE.is_file() or not CANDIDATE.is_file():
            self.skipTest("Private original source unavailable on public runner")
        result=hold.original_source_a107_explanation_hold(
            source_pdf=SOURCE,candidate_path=CANDIDATE)
        self.assertEqual(result["status"],
            "BSA424_A107_ORIGINAL_SOURCE_EQUAL_MASS_CONTRADICTION_HOLD")
        self.assertEqual(result["canonicalUnsignedTaskId"],hold.TASK_ID)
        self.assertTrue(result["sourceRequiredEqualMass"])
        self.assertTrue(result["sourceCorrectionRequired"])
        self.assertFalse(result["academicTaskAccepted"])
        self.assertEqual(result["newAcademicAdmissions"],0)
        self.assertTrue(result["candidateFrozenNoMutation"])

    def test_signed_106_queue_excludes_flawed_107_but_keeps_it_pending(self):
        try:
            from scripts.bosla_bsa400_continuation_supervisor import (
                PRIVATE,SOURCE,CANDIDATE,
            )
            from scripts.bosla_bsa411_unsigned_science_preflight import (
                independently_reopen_latest_signed_stage,
            )
            from app_generator.runtime.v3_verified_unsigned_science_selector import (
                select_original_serway_unsigned_tasks,
            )
        except ImportError:
            self.skipTest("No private owner source adapter")
        from app_generator.runtime.v3_classification_answer_logic_full_science_academic_admission import FRONTIER
        if not SOURCE.is_file() or not CANDIDATE.is_file() or not (
            PRIVATE/"long-horizon-development"/FRONTIER).is_file():
            self.skipTest("No genuine signed 106 on public CI")
        stage=independently_reopen_latest_signed_stage(PRIVATE)
        self.assertEqual(stage["verifiedCount"],106)
        queue=select_original_serway_unsigned_tasks(
            source_pdf=SOURCE,candidate_path=CANDIDATE,
            verified_stage=stage["stage"],current_head=stage["sourceHead"])
        self.assertEqual(queue["signedAcademicCount"],106)
        self.assertEqual(queue["pendingAcademicCount"],323)
        self.assertIn(hold.TASK_ID,{t["taskId"] for t in queue["quarantined"]})
        self.assertNotIn(hold.TASK_ID,{t["taskId"] for t in queue["firstEligible"]})
        self.assertTrue(queue["firstEligible"])
        self.assertEqual(queue["newAcademicAdmissions"],0)


if __name__=="__main__":
    import unittest
    unittest.main()
