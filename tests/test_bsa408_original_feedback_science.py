"""BSA408: genuine Serway source-grounded feedback and answer logic proofs."""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from app_generator.validation import (
    section91_mechanics_models_feedback_science_proof as a,
)

_ORIGINAL=Path("G:/My Drive/Serway/Serway_8_14/9/9.1/source.pdf")
_V20=Path.home()/"BoslaDevelopment/private/V20_FROZEN_CANDIDATE_LOCAL_TEST_ONLY.json"


class BSA408OriginalSerwayFeedbackScienceTests(TestCase):
    def test_genuine_selected_pdf_frozen_v20_4_canonical_tasks_no_acceptance(self):
        if not _ORIGINAL.is_file() or not _V20.is_file():
            self.skipTest("only original owner-private selected PDF and V20")
        r=a.independently_prove_original_mechanics_feedback(
            source_pdf=_ORIGINAL,candidate_path=_V20)
        self.assertEqual(r["status"],
            "BSA408_FOUR_ORIGINAL_SERWAY_TRILINGUAL_SCIENCE_PROOFS_NOT_ADMITTED")
        self.assertEqual(r["taskIds"],[
            "43cd6356024ade0c546cab3c69968f51bdd95702e2a68e8789aa7cb8d1a82a1f",
            "24c8a4e3e860b25d0328ac1bb185484177ee3b0eb598373af9b1e3346eba8b96",
            "0c3451fd57eef20eeef78b14710269a9b66674dcde6bffe32b5557b55994566a",
            "38d73231bafc48572970c8594d56032b60198e84c69d1faba6bd9a84ac760bc5",
        ])
        self.assertEqual(r["newAcademicAdmissions"],0)
        self.assertFalse(r["academicAcceptanceAdvanced"])
        self.assertEqual(r["newProviderCalls"],0)
        self.assertFalse(r["publicationAuthorized"])
        self.assertEqual(r["sourceSha256"],a._SOURCE_SHA)
        self.assertEqual(r["candidateSha256"],a._CANDIDATE_SHA)
        self.assertEqual(r["independentPhysics"]["kineticEnergy"],
                         r["independentPhysics"]["energyAfterReversedVelocity"])

    def test_three_languages_same_correct_six_source_bound_claims(self):
        result=a.interpret_feedback_and_logic(deepcopy(a._EXACT))
        self.assertEqual(set(result),set(a._SURFACES))
        for key in a._SURFACES:
            self.assertEqual(set(result[key]),set(a._LOCALES))
            self.assertTrue(all(result[key]["en"].values()))
            self.assertEqual(result[key]["en"],result[key]["ms"])
            self.assertEqual(result[key]["en"],result[key]["zh"])

    def test_adversarial_wrong_force_momentum_energy_or_locale_fails(self):
        for field in a._SURFACES:
            for locale in a._LOCALES:
                variant=deepcopy(a._EXACT)
                variant[field][locale]=variant[field][locale].replace(
                    "dp/dt","dK/dt")
                if variant[field][locale]==a._EXACT[field][locale]:
                    variant[field][locale]+=" false vector equivalence"
                with self.subTest(field=field,locale=locale):
                    with self.assertRaisesRegex(ValueError,
                                                "MISTRANSLATED_PHYSICAL"):
                        a.interpret_feedback_and_logic(variant)
        variant=deepcopy(a._EXACT)
        variant["feedback"],variant["answerLogic"]=(
            variant["answerLogic"],variant["feedback"])
        with self.assertRaisesRegex(ValueError,"MISTRANSLATED_PHYSICAL"):
            a.interpret_feedback_and_logic(variant)
        variant=deepcopy(a._EXACT)
        variant["feedback"].pop("zh")
        with self.assertRaisesRegex(ValueError,"MISTRANSLATED_PHYSICAL"):
            a.interpret_feedback_and_logic(variant)
        variant=deepcopy(a._EXACT)
        variant["accessibilityText"]={}
        with self.assertRaisesRegex(ValueError,"TWO_FROZEN"):
            a.interpret_feedback_and_logic(variant)

    def test_reject_wrong_original_pdf_or_candidate(self):
        with TemporaryDirectory() as td:
            bad=Path(td)/"fake.pdf"
            bad.write_bytes(b"not Serway")
            with self.assertRaisesRegex(ValueError,"ORIGINAL_SERWAY"):
                a.independently_prove_original_mechanics_feedback(
                    source_pdf=bad,candidate_path=_V20)
        self.assertEqual(set(a._TASK_KINDS),{
            "TRILINGUAL_MEANING_EQUIVALENCE","COMPLETE_SCIENTIFIC_MEANING",
        })
