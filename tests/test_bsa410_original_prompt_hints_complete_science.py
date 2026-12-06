"""BSA410: independent full original Serway prompt/hints source-science preview."""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from app_generator.validation import (
    section91_mechanics_models_prompt_hints_full_science_proof as proof,
)

_ORIGINAL=Path("G:/My Drive/Serway/Serway_8_14/9/9.1/source.pdf")
_V20=Path.home()/"BoslaDevelopment/private/V20_FROZEN_CANDIDATE_LOCAL_TEST_ONLY.json"
_IDS=[
    "25f813927ab17f3d2907bed37346322bc33447eadac6682031ad5c1309c9d043",
    "f1ae307f1283f125300487f8f64e3a468010f88eff6726e03963f02430873eec",
    "75e98dd9a3d04bd7b79dc5dbb3d21fbe959ea33e3047ae8db48c6377787db543",
]


class BSA410PromptHintsSourceScience(TestCase):
    def test_original_pdf_three_full_science_tasks_are_distinct_unadmitted(self):
        if not _ORIGINAL.is_file() or not _V20.is_file():
            self.skipTest("original owner-private selected Serway/V20 unavailable")
        r=proof.independently_prove_prompt_and_hints_science(
            source_pdf=_ORIGINAL,candidate_path=_V20)
        self.assertEqual(r["taskIds"],_IDS)
        self.assertEqual(r["sourceSha256"],proof._SOURCE_SHA)
        self.assertEqual(r["candidateSha256"],proof._CANDIDATE_SHA)
        self.assertEqual(r["taskCount"],3)
        self.assertFalse(r["academicAcceptanceAdvanced"])
        self.assertEqual(r["newAcademicAdmissions"],0)
        self.assertEqual(r["newProviderCalls"],0)
        self.assertFalse(r["publicationAuthorized"])
        physics=r["independentPhysics"]
        self.assertEqual(physics["netForce"],["-3","1/2"])
        self.assertEqual(physics["momentum"],["6","-9/2"])
        self.assertEqual(physics["kineticEnergy"],physics[
            "kineticEnergyReversed"])
        self.assertNotEqual(physics["momentum"],physics["momentumReversed"])
        self.assertEqual(physics["sourceBoundEnergyConversionModels"],2)

    def test_original_three_language_meaning_uses_distinct_physics(self):
        meanings=proof.independently_interpret_prompt_hints(
            deepcopy(proof._EXACT))
        self.assertEqual(len(meanings),3)
        self.assertEqual(set(proof._EXACT),set(proof._PATHS))
        for row in meanings:
            self.assertEqual(set(row),set(proof._LOCALES))
            self.assertEqual(row["en"],row["ms"])
            self.assertEqual(row["en"],row["zh"])
            self.assertTrue(all(row["en"].values()))
        self.assertNotEqual(meanings[0]["en"],meanings[1]["en"])
        self.assertNotEqual(meanings[1]["en"],meanings[2]["en"])

    def test_wrong_en_ms_zh_law_or_energy_translation_is_rejected(self):
        for surface in proof._PATHS:
            for lang in proof._LOCALES:
                changed=deepcopy(proof._EXACT)
                changed[surface][lang]+=" falsely means force equals momentum"
                with self.subTest(surface=surface,lang=lang):
                    with self.assertRaisesRegex(
                            ValueError,"MISTRANSLATED_ORIGINAL_SOURCE_CLAIM"):
                        proof.independently_interpret_prompt_hints(changed)
        changed=deepcopy(proof._EXACT)
        changed["hints/1"],changed["hints/0"]=(
            changed["hints/0"],changed["hints/1"])
        with self.assertRaisesRegex(ValueError,"MISTRANSLATED"):
            proof.independently_interpret_prompt_hints(changed)
        changed=deepcopy(proof._EXACT)
        changed["prompt"].pop("zh")
        with self.assertRaisesRegex(ValueError,"MISTRANSLATED"):
            proof.independently_interpret_prompt_hints(changed)

    def test_unknown_fake_textbook_or_missing_original_rejected(self):
        with TemporaryDirectory() as td:
            fake=Path(td)/"source.pdf"
            fake.write_bytes(b"incorrect third-party physics text")
            with self.assertRaisesRegex(ValueError,"ORIGINAL_SELECTED_SERWAY"):
                proof.independently_prove_prompt_and_hints_science(
                    source_pdf=fake,candidate_path=_V20)

    def test_signed_contract_not_spoofed_by_candidate_producer(self):
        # No source-specific signed admission is even callable in this
        # preview branch; academic proof remains separate and gated.
        self.assertEqual(proof._KIND,"COMPLETE_SCIENTIFIC_MEANING")
        self.assertEqual(proof._PATHS,("prompt","hints/0","hints/1"))
        self.assertEqual(len(_IDS),len(set(_IDS)))
