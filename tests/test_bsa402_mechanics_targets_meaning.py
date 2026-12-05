"""BSA402 independent trilingual source-bound target meaning regression.

Ordinary CI tests are source-free and cannot sign academic admissions.
A bounded optional Dell-only test reopens the real instructor-selected source.
"""
from __future__ import annotations

from copy import deepcopy
from fractions import Fraction as F
from pathlib import Path
from unittest import TestCase, skipUnless
import os
import json

from app_generator.validation import section91_mechanics_models_targets_meaning_proof as p


class TargetMeaningSemantics(TestCase):
    def original_targets(self):
        return [
            {"id": name, "label": dict(surface)}
            for name, surface in zip(p._IDS,p._NAMES,strict=True)
        ]

    def source_control(self):
        return {
            "mass": str(F(3,2)),
            "initialMomentum": ["6","-9/2"],
            "instantaneousNetForce": ["-3","1/2"],
            "separateExactPotentialAndInternalConversionModels": 2,
        }

    def test_all_three_trilingual_labels_refer_to_distinct_si_quantities(self):
        interpretations=p.interpret_target_labels(self.original_targets())
        self.assertEqual(len(interpretations),3)
        self.assertEqual(
            {tuple(m["en"]["dimensionMLT"]) for m in interpretations},
            {(1,1,-2),(1,1,-1),(1,2,-2)})
        self.assertEqual(
            [x["en"]["physicalQuantity"] for x in interpretations],
            ["net force","linear momentum","kinetic energy"])
        for interpreted in interpretations:
            self.assertEqual(interpreted["en"],interpreted["ms"])
            self.assertEqual(interpreted["ms"],interpreted["zh"])
        self.assertTrue(interpretations[0]["en"]["isVector"])
        self.assertFalse(interpretations[2]["en"]["isVector"])

    def test_mistranslated_force_momentum_or_energy_label_fails(self):
        for index in range(3):
            for language in p._LOCALES:
                wrong=deepcopy(self.original_targets())
                wrong[index]["label"][language]=wrong[(index+1)%3]["label"][language]
                with self.subTest(index=index,language=language):
                    with self.assertRaisesRegex(ValueError,
                            "CHANGED_OR_SEMANTICALLY_WRONG"):
                        p.interpret_target_labels(wrong)

    def test_missing_extra_nonsensical_or_reversed_language_is_rejected(self):
        tests=[]
        wrong=deepcopy(self.original_targets())
        wrong[0]["label"].pop("zh")
        tests.append(wrong)
        wrong=deepcopy(self.original_targets())
        wrong[1]["label"]["zh"]="线动量不是矢量"
        tests.append(wrong)
        wrong=deepcopy(self.original_targets())
        wrong[0]["label"]["ms"]+=" bukan daya"
        tests.append(wrong)
        wrong=deepcopy(self.original_targets())
        wrong[2]["label"]["en"]="Kinetic energy and force"
        tests.append(wrong)
        wrong=deepcopy(self.original_targets())
        wrong[0]["label"]["de"]="Netz Kraft"
        tests.append(wrong)
        for candidate in tests:
            with self.subTest(candidate=candidate):
                with self.assertRaises(ValueError):
                    p.interpret_target_labels(candidate)

    def test_target_identity_order_and_duplicate_attack_rejected(self):
        baseline=self.original_targets()
        for bad in (
            baseline[:2], list(reversed(baseline)),
            [{**baseline[0],"id":"target-energy"}, *baseline[1:]],
            [{**baseline[0],"id":"target-momentum"}, *baseline[1:]],
            [*baseline,{**baseline[0]}],
        ):
            with self.subTest(bad=bad):
                with self.assertRaisesRegex(ValueError,"THREE_DIFFERENT"):
                    p.interpret_target_labels(bad)

    def test_exact_rational_newtonian_countermodel_and_energy_parity(self):
        result=p.independently_test_quantity_distinctions(self.source_control())
        self.assertEqual(result["mass"],"3/2")
        self.assertEqual(result["momentum"],["6","-9/2"])
        self.assertEqual(result["netForce"],["-3","1/2"])
        self.assertEqual(result["kineticEnergy"],"75/4")
        self.assertEqual(result["reversedMomentum"],["-6","9/2"])
        self.assertEqual(result["kineticEnergyAfterVelocityReversal"],"75/4")
        self.assertEqual(result["sourceBoundEnergyConversionModels"],2)

    def test_fake_physics_models_rejected_without_treating_hashes_as_truth(self):
        bad=(
            {"initialMomentum":["-3","1/2"]},
            {"instantaneousNetForce":["6","-9/2"]},
            {"separateExactPotentialAndInternalConversionModels":0},
            {"initialMomentum":["0","0"]},
            {"instantaneousNetForce":["0","0"]},
        )
        for changed in bad:
            with self.subTest(changed=changed):
                with self.assertRaises(ValueError):
                    p.independently_test_quantity_distinctions(
                        {**self.source_control(),**changed})
        with self.assertRaises(ValueError):
            p.independently_test_quantity_distinctions({})

    def test_source_filepath_and_v20_cannot_be_guessed_or_substituted(self):
        with self.assertRaisesRegex(ValueError,"ORIGINAL_SELECTED_SERWAY"):
            p.independently_prove_mechanics_models_targets_meaning(
                source_pdf=Path("unapproved-new-textbook.pdf"),
                candidate_path=Path("unapproved-new-candidate.json"),
            )

    @skipUnless(
        os.name=="nt" and os.environ.get("COMPUTERNAME","").upper()=="DELL-115"
        and Path("G:/My Drive/Serway/Serway_8_14/9/9.1/source.pdf").is_file(),
        "Pinned original selected Serway PDF available only on authorized owner host",
    )
    def test_real_selected_serway_produces_canonical_three_tasks_not_admission(self):
        r=p.independently_prove_mechanics_models_targets_meaning(
            source_pdf=Path("G:/My Drive/Serway/Serway_8_14/9/9.1/source.pdf"),
            candidate_path=Path.home()/"BoslaDevelopment/private/V20_FROZEN_CANDIDATE_LOCAL_TEST_ONLY.json",
        )
        self.assertEqual(r["taskCount"],3)
        self.assertEqual(len(set(r["taskIds"])),3)
        self.assertEqual([t["surfacePath"] for t in r["tasks"]],list(p._PATHS))
        self.assertTrue(all(t["academicTaskAccepted"] is False for t in r["tasks"]))
        self.assertEqual(r["newAcademicAdmissions"],0)
        self.assertFalse(r["publicationAuthorized"])
        self.assertEqual(r["newProviderCalls"],0)
        self.assertTrue(all(len(t["sourcePassageSha256"])==64 for t in r["tasks"]))
