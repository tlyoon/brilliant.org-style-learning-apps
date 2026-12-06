"""Adversarial independent original-Serway A106 science checks (unsigned)."""
from __future__ import annotations
from fractions import Fraction as F
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from app_generator.validation import section91_classification_answer_logic_full_science_proof as proof

ANSWER={
 "en":"Linear momentum is defined as the product of mass (a scalar) and velocity (a vector), giving a vector quantity aligned with velocity. Velocity is also a vector. Mass and kinetic energy are purely scalar quantities.",
 "ms":"Momentum linear ditakrifkan sebagai hasil darab jisim (skalar) dan halaju (vektor), menghasilkan kuantiti vektor yang searah dengan halaju. Halaju juga merupakan vektor. Jisim dan tenaga kinetik adalah kuantiti skalar semata-mata.",
 "zh":"线动量定义为质量（标量）与速度（矢量）的乘积，产生与速度方向相同的矢量。速度也是矢量。质量和动能则是纯标量。",
}


class OriginalAnswerLogicScience(unittest.TestCase):
 def test_original_trilingual_answer_clauses_prove_all_role_relations(self):
  results=proof.verify_answer_meaning(ANSWER)
  self.assertEqual(set(results),{"en","ms","zh"})
  for key in ("en","ms","zh"):
   result=results[key]
   self.assertEqual(result["roles"],proof.ROLE_EXPECTED)
   self.assertEqual(result["momentumDirection"],"along_velocity")
   self.assertEqual(result["linearMomentumFormula"],"p=m*v")
   self.assertEqual(result["clauses"],3)
   self.assertEqual(result["conceptCount"],5)

 def test_exact_vector_rotation_preserves_only_scalar_energy(self):
  model=proof.independent_physics_examples()
  self.assertEqual([F(x) for x in model["momentum"]],[F(9,2),F(6)])
  self.assertEqual([F(x) for x in model["rotatedMomentum"]],[F(-6),F(9,2)])
  self.assertEqual(F(model["kineticEnergy"]),F(75,4))
  self.assertEqual(model["kineticEnergy"],model["rotatedKineticEnergy"])
  self.assertNotEqual(model["momentum"],model["rotatedMomentum"])
  self.assertEqual(model["derivedPlacements"],{
   "item-p":"target-vector","item-v":"target-vector",
   "item-ke":"target-scalar","item-m":"target-scalar"})

 def test_missing_or_extra_locale_rejected(self):
  for altered in (
   {k:v for k,v in ANSWER.items() if k!="zh"},
   {**ANSWER,"fr":"vectorielle"},
   ["english only"],None,{}):
   with self.subTest(data=type(altered).__name__),self.assertRaises(ValueError):
    proof.verify_answer_meaning(altered)

 def test_negative_or_nonstring_text_rejected(self):
  for altered in ({"zh":None},{"ms":""},{"en":" "},{"zh":1}):
   with self.subTest(altered=altered),self.assertRaises(ValueError):
    proof.verify_answer_meaning({**ANSWER,**altered})

 def test_physically_inverted_roles_fail_in_each_language(self):
  variants=(
   {"en":ANSWER["en"].replace("mass (a scalar)","mass (a vector)")},
   {"en":ANSWER["en"].replace("velocity (a vector)","velocity (a scalar)")},
   {"en":ANSWER["en"].replace("giving a vector","giving a scalar")},
   {"en":ANSWER["en"].replace("kinetic energy are purely scalar","kinetic energy are purely vector")},
   {"ms":ANSWER["ms"].replace("jisim (skalar)","jisim (vektor)")},
   {"ms":ANSWER["ms"].replace("halaju (vektor)","halaju (skalar)")},
   {"ms":ANSWER["ms"].replace("kuantiti skalar semata-mata","kuantiti vektor semata-mata")},
   {"zh":ANSWER["zh"].replace("质量（标量）","质量（矢量）")},
   {"zh":ANSWER["zh"].replace("速度（矢量）","速度（标量）")},
   {"zh":ANSWER["zh"].replace("纯标量","纯矢量")},
  )
  for mutation in variants:
   with self.subTest(locale=next(iter(mutation))),self.assertRaises(ValueError):
    proof.verify_answer_meaning({**ANSWER,**mutation})

 def test_opposite_momentum_direction_rejected_all_locales(self):
  variants=(
   {"en":ANSWER["en"].replace("aligned with velocity","opposite to velocity")},
   {"ms":ANSWER["ms"].replace("searah dengan halaju","berlawanan dengan halaju")},
   {"zh":ANSWER["zh"].replace("速度方向相同","速度方向相反")},
  )
  for mutation in variants:
   with self.subTest(locale=next(iter(mutation))),self.assertRaises(ValueError):
    proof.verify_answer_meaning({**ANSWER,**mutation})

 def test_no_unsupported_extra_statement_is_admitted(self):
  variants=(
   {"en":ANSWER["en"]+" Force is a scalar."},
   {"ms":ANSWER["ms"]+" Tenaga sentiasa berubah."},
   {"zh":ANSWER["zh"]+"动量也可以是标量。"},
   {"en":ANSWER["en"].replace("Velocity is also a vector.","")},
   {"ms":ANSWER["ms"].replace("Halaju juga merupakan vektor.","")},
   {"zh":ANSWER["zh"].replace("速度也是矢量。","")},
  )
  for mutation in variants:
   with self.subTest(locale=next(iter(mutation))),self.assertRaises(ValueError):
    proof.verify_answer_meaning({**ANSWER,**mutation})

 def test_right_physics_requires_source_and_canonical_a106_not_model_self_claims(self):
  self.assertTrue(proof.SURFACE_SHA.startswith("793a4fbcb15b"))
  self.assertEqual(proof.TASK_ID,"35d9035522ab533f4159777bb684c6ace52ddc71fc7d6b61b8ddea0840b66383")
  self.assertEqual(proof.SURFACE,"answerLogic")
  self.assertEqual(proof.KIND,"COMPLETE_SCIENTIFIC_MEANING")
  self.assertEqual(set(proof.LOCALES),set(ANSWER))
  self.assertFalse(hasattr(proof,"admit_science"))
  self.assertFalse(hasattr(proof,"sign_receipt"))

 def test_modified_or_missing_original_pdf_does_not_pass(self):
  with TemporaryDirectory() as temp:
   p=Path(temp)/"fake.pdf";q=Path(temp)/"candidate.json"
   p.write_bytes(b"%PDF-1.4 counterfeit instructor source")
   q.write_bytes(b'{"activities":[]}')
   with self.assertRaisesRegex(ValueError,"ORIGINAL_INSTRUCTOR_PDF"):
    proof.independently_prove_answer_logic_full_science(
     source_pdf=p,candidate_path=q)

 def test_forged_file_paths_never_turn_into_signed_science(self):
  with TemporaryDirectory() as temp:
   p=Path(temp)/"missing-instructor.pdf";q=Path(temp)/"missing-candidate.json"
   with self.assertRaisesRegex(ValueError,"ORIGINAL_INSTRUCTOR_PDF"):
    proof.independently_prove_answer_logic_full_science(
     source_pdf=p,candidate_path=q)

 def test_genuine_private_serway_source_proof_if_authorized_source_is_present(self):
  # GitHub CI has no instructor PDF or private candidate; user-authorized
  # Dell-115 runs this genuinely against the immutable originals.
  try:
   from scripts.bosla_bsa400_continuation_supervisor import SOURCE,CANDIDATE
  except ImportError:
   self.skipTest("No local original instructor source adapter")
  if not SOURCE.is_file() or not CANDIDATE.is_file():
   self.skipTest("Original private instructor source not present on this runner")
  result=proof.independently_prove_answer_logic_full_science(
   source_pdf=SOURCE,candidate_path=CANDIDATE)
  self.assertEqual(result["taskId"],proof.TASK_ID)
  self.assertEqual(result["surfaceSha256"],proof.SURFACE_SHA)
  self.assertFalse(result["academicTaskAccepted"])
  self.assertTrue(result["independentScienceReviewStillRequired"])
  self.assertEqual(result["newAcademicAdmissions"],0)
  self.assertEqual(set(result["localeMeaningProofs"]),{"en","ms","zh"})
  self.assertEqual(result["derivedPlacements"],proof.PLACEMENTS)


if __name__=="__main__":
 unittest.main()
