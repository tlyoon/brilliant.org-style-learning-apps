"""BSA385 source/semantic regressions for the two Interactive09 hint tasks."""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import os
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from app_generator.validation import section91_mechanics_models_hints_meaning_proof as proof
from app_generator.validation.section91_formal_physics import _SOURCE_SHA, _CANDIDATE_SHA


class SourceBoundHintsMeaning(unittest.TestCase):
    def setUp(self):
        candidate=Path(__file__).resolve().parents[1]/"content"/"chapter-9"
        del candidate
        self.hints=[
            {"en": "Newton's second law relates net force not to momentum itself, but to the time rate of change of linear momentum: Sigma F = dp/dt.",
             "ms": "Hukum kedua Newton mengaitkan daya padu bukan dengan momentum itu sendiri, tetapi dengan kadar perubahan momentum linear terhadap masa: Sigma F = dp/dt.",
             "zh": "牛顿第二定律不是将合外力等同于动量本身，而是等同于线动量对时间的变化率：Sigma F = dp/dt。"},
            {"en": "Consider transformation behavior: kinetic energy can transform into potential or internal energy, whereas linear momentum exists in only one physical type with no alternative forms.",
             "ms": "Pertimbangkan kelakuan transformasi: tenaga kinetik boleh bertukar menjadi tenaga keupayaan atau dalaman, manakala momentum linear wujud dalam satu jenis fizikal sahaja tanpa bentuk alternatif.",
             "zh": "考虑转化特性：动能可以转化为势能或内能，而线动量只有单一的物理类型，不存在其他替代形式。"},
        ]

    def test_both_full_hints_have_complete_identical_positive_meaning(self):
        parsed=proof.interpret_hints(self.hints)
        self.assertEqual(len(parsed),2)
        self.assertEqual(set(parsed[0]),{"en","ms","zh"})
        self.assertEqual(set(parsed[1]),{"en","ms","zh"})
        self.assertTrue(parsed[0]["en"]["netForceEqualsTimeDerivativeOfMomentum"])
        self.assertTrue(parsed[1]["ms"]["energyCanBecomeInternal"])
        self.assertEqual(parsed[0]["en"],parsed[0]["zh"])
        self.assertEqual(parsed[1]["en"],parsed[1]["ms"])

    def test_rejects_missing_extra_swapped_and_duplicate_locales(self):
        cases=[
            [],
            [self.hints[0]],
            [self.hints[0],self.hints[1],self.hints[0]],
            [dict(en=self.hints[0]["en"]),self.hints[1]],
            [{**self.hints[0],"fr":self.hints[0]["en"]},self.hints[1]],
            [self.hints[1],self.hints[0]],
        ]
        for bad in cases:
            with self.subTest(bad=repr(bad)[:50]),self.assertRaises(ValueError):
                proof.interpret_hints(bad)

    def test_negative_meaning_mutations_rejected_for_every_language(self):
        mutations=[
            (0,"en","not to momentum itself","to momentum itself"),
            (0,"en","Sigma F = dp/dt","Sigma F = p"),
            (0,"ms","bukan dengan momentum","dengan momentum"),
            (0,"ms","Sigma F = dp/dt","Sigma F = p"),
            (0,"zh","不是将合外力等同于动量本身","是将合外力等同于动量本身"),
            (0,"zh","Sigma F = dp/dt","Sigma F = p"),
            (1,"en","kinetic energy can transform","kinetic energy cannot transform"),
            (1,"en","no alternative forms","many alternative forms"),
            (1,"ms","boleh bertukar","tidak boleh bertukar"),
            (1,"ms","tanpa bentuk alternatif","dengan bentuk alternatif"),
            (1,"zh","动能可以转化","动能不可以转化"),
            (1,"zh","不存在其他替代形式","存在其他替代形式"),
        ]
        for index,locale,before,after in mutations:
            mutated=deepcopy(self.hints)
            self.assertIn(before,mutated[index][locale])
            mutated[index][locale]=mutated[index][locale].replace(before,after,1)
            with self.subTest(index=index,lang=locale,before=before),self.assertRaisesRegex(
                    ValueError,"SEMANTICS_OR_TRANSLATION_CHANGED"):
                proof.interpret_hints(mutated)

    def test_rejects_wrong_content_type_and_empty_hint(self):
        with self.assertRaises(ValueError):
            proof.interpret_hints([{"en":None,**{k:v for k,v in self.hints[0].items() if k!="en"}},self.hints[1]])
        with self.assertRaises(ValueError):
            proof.interpret_hints({"0":self.hints[0],"1":self.hints[1]})

    def test_source_bound_independent_rational_newton_and_energy_model(self):
        source={
            "physics":{
                "exactPairModels":[
                    {"kineticEnergyBefore":"10","kineticEnergyAtCommonVelocity":"7",
                     "springPotentialEnergyGain":"3","inelasticInternalEnergyGain":"3",
                     "totalMomentumBefore":["5","-2"],
                     "totalMomentumAfterSticking":["5","-2"]},
                    {"kineticEnergyBefore":"11","kineticEnergyAtCommonVelocity":"6",
                     "springPotentialEnergyGain":"5","inelasticInternalEnergyGain":"5",
                     "totalMomentumBefore":["2","3"],
                     "totalMomentumAfterSticking":["2","3"]},
                ],
            }
        }
        model=proof._independent_newton_and_conversion_controls(source)
        self.assertNotEqual(model["initialMomentum"],model["instantaneousNetForce"])
        self.assertEqual(model["separateExactPotentialAndInternalConversionModels"],2)
        bad=deepcopy(source)
        bad["physics"]["exactPairModels"][0]["inelasticInternalEnergyGain"]="4"
        with self.assertRaisesRegex(ValueError,"CONVERSION_OR_MOMENTUM"):
            proof._independent_newton_and_conversion_controls(bad)
        bad=deepcopy(source)
        bad["physics"]["exactPairModels"][0]["totalMomentumAfterSticking"]=["5","3"]
        with self.assertRaisesRegex(ValueError,"CONVERSION_OR_MOMENTUM"):
            proof._independent_newton_and_conversion_controls(bad)

    def test_wrong_or_missing_source_hash_must_block_proof(self):
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as tmp:
            source=Path(tmp)/"source.pdf"
            candidate=Path(tmp)/"candidate.json"
            source.write_bytes(b"%PDF-1.0\ninvalid substitute")
            candidate.write_bytes(b'{"activities":[]}')
            with self.assertRaisesRegex(ValueError,"ORIGINAL_SERWAY_OR_FROZEN_CANDIDATE"):
                proof.independently_prove_mechanics_models_hints_meaning(
                    source_pdf=source,candidate_path=candidate)

    @unittest.skipUnless(os.environ.get("BOSLA_BSA385_REAL_SOURCE")=="1",
                         "Original Serway/private candidate only on authorized Dell-115")
    def test_real_original_serway_hints_producer(self):
        full=proof.independently_prove_mechanics_models_hints_meaning(
            source_pdf=Path("G:/My Drive/Serway/Serway_8_14/9/9.1/source.pdf"),
            candidate_path=Path.home()/"BoslaDevelopment"/"private"/
                           "V20_FROZEN_CANDIDATE_LOCAL_TEST_ONLY.json",
        )
        self.assertEqual(full["taskCount"],2)
        self.assertEqual(full["status"],
                         "BSA385_TWO_ORIGINAL_SERWAY_TRILINGUAL_HINT_PROOFS_REPRODUCED_NOT_ADMITTED")
        self.assertEqual(full["taskIds"],[
            "13769f68f675611511ec61f68c74b8a3d798fd08618bbd7dd4c051d5b2b356bd",
            "4f4c1a4f4093b9cf91155be1c00e11878aea7954f4d717dbf0bb8300737c9575",
        ])
        self.assertFalse(full["academicAcceptanceAdvanced"])
        self.assertFalse(full["publicationAuthorized"])

    def test_exact_original_source_contract_declares_expected_ids_without_admission(self):
        self.assertEqual(len(proof._PATHS),2)
        self.assertEqual(proof._KIND,"TRILINGUAL_MEANING_EQUIVALENCE")
        self.assertRegex(_SOURCE_SHA,r"^[0-9a-f]{64}$")
        self.assertRegex(_CANDIDATE_SHA,r"^[0-9a-f]{64}$")


if __name__=="__main__":
    unittest.main()
