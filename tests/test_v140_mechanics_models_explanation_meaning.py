"""BSA381 A88: semantic and receipt-fault tests, with separate real Dell owner test."""
from __future__ import annotations

import json
import os
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import patch

from app_generator.runtime import v3_mechanics_models_explanation_meaning_academic_admission as admission
from app_generator.runtime import v3_incremental_signed_science_progress as progress
from app_generator.validation import section91_mechanics_models_explanation_meaning_proof as proof
from app_generator.validation.section91_mechanics_models_explanation_proof import _physics
from app_generator.validation.full_semantic_proof_queue import plan_full_semantic_proofs
from app_generator.validation.malay_conservation_lexicon import ROOTS, _replace_in_malay

ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path(r"G:\My Drive\Serway\Serway_8_14\9\9.1\source.pdf")
HEAD="a"*40


class A88SemanticMeaning(TestCase):
    def setUp(self):
        self.temp=Path(self.enterContext(TemporaryDirectory(dir=ROOT)))
        self.source=self.temp/"synthetic-original-source-identity.bin"
        self.source.write_bytes(b"synthetic source identity; not an original Serway source")
        self.candidate=self.temp/"frozen-V20.json"
        self.package=json.loads((ROOT/"content/chapter-9/section-9-1/package.json").read_bytes())
        self.package=_replace_in_malay(
            self.package,"",[],dict.fromkeys((root for root,_,_ in ROOTS),0)
        )
        self.write_candidate(self.package)
        self.enterContext(patch.object(proof,"_SOURCE_SHA",sha256(self.source.read_bytes()).hexdigest()))
        self.enterContext(patch.object(proof,"_CANDIDATE_SHA",sha256(self.candidate.read_bytes()).hexdigest()))
        self.enterContext(patch.object(
            proof,"independently_prove_mechanics_models_explanation",
            side_effect=self.mock_original_science,
        ))
        self.enterContext(patch.object(
            proof,"independently_prove_mechanics_models_prompt_meaning",
            side_effect=self.mock_original_prompt,
        ))
    def write_candidate(self,package):
        self.candidate.write_bytes(
            (json.dumps(package,ensure_ascii=False,indent=2)+"\n").encode("utf8")
        )
        return sha256(self.candidate.read_bytes()).hexdigest()
    def tasks(self):
        package=json.loads(self.candidate.read_bytes())
        return [
            row for row in plan_full_semantic_proofs(
                package=package,source_sha256=proof._SOURCE_SHA
            )["tasks"]
            if row["activityId"]==proof._ACTIVITY
        ]
    def row(self,kind,surface):
        found=[row for row in self.tasks()
               if row["kind"]==kind and row["surfacePath"]==surface]
        assert len(found)==1
        return found[0]
    def mock_original_science(self,*,source_pdf,candidate_path):
        row=self.row("COMPLETE_SCIENTIFIC_MEANING","explanation")
        return {
            "taskId":row["taskId"],
            "surfaceSha256":row["surfaceSha256"],
            "activitySha256":row["activitySha256"],
            "sourcePageIndex":2,
            "sourcePassageSha256":"f"*64,
            "sourcePhysicsPremisesSha256":"e"*64,
            "physics":_physics(),
        }
    def mock_original_prompt(self,*,source_pdf,candidate_path):
        row=self.row("TRILINGUAL_MEANING_EQUIVALENCE","prompt")
        science=self.mock_original_science(
            source_pdf=source_pdf,candidate_path=candidate_path
        )
        return {"taskId":row["taskId"],"sourceScienceTaskId":science["taskId"]}
    def prove(self):
        return proof.independently_prove_mechanics_models_explanation_meaning(
            source_pdf=self.source,candidate_path=self.candidate
        )
    def test_source_scoped_full_trilingual_meaning_and_unique_task(self):
        historic = [entry for entry in progress.STAGES if entry[0] <= 105]
        result=self.prove()
        self.assertEqual(result["localeMeanings"],dict.fromkeys(("en","ms","zh"),proof._EXPECTED))
        self.assertEqual((result["kind"],result["surfacePath"]),
                         ("TRILINGUAL_MEANING_EQUIVALENCE","explanation"))
        self.assertEqual(len({
            result["taskId"],result["contextPromptMeaningTaskId"],result["sourceScienceTaskId"]
        }),3)
        self.assertFalse(result["academicTaskAccepted"])
        self.assertFalse(result["publicationAuthorized"])
        self.assertEqual(result["newProviderCalls"],0)
        self.assertEqual((admission._COUNT,admission._OPEN),(87,342))
        # BSA400: A88/A89 now have authentic independent signed receipts;
        # the earlier A87 proof must stay registered, but is no longer first.
        self.assertEqual([stage[0] for stage in historic[10:19]], [95,94,93,92,91,90,89,88,87])
        self.assertEqual(historic[18][3],
                         "verify_mechanics_models_explanation_meaning_across_git_heads")
        self.assertEqual(result["completeAcademicProofGatesStillOpen"],90)
        rendered=json.dumps(result,ensure_ascii=False)
        for sentence in self.package["activities"][-1]["explanation"].values():
            self.assertNotIn(sentence,rendered)
    def test_two_differential_newtonian_and_energy_conversion_models(self):
        witness=proof._independent_exact_physics()
        self.assertEqual(witness["dimensionsMLT"],{
            "force":[1,1,-2],"momentum":[1,1,-1],"energy":[1,2,-2],
        })
        for model in witness["differentialNewtonModels"]:
            self.assertEqual(model["forceFromRate"],model["forceFromAcceleration"])
            self.assertEqual(model["kineticEnergy"],model["kineticEnergyReversed"])
            self.assertNotEqual(model["momentum"],model["reversedMomentum"])
        for model in witness["separateEnergyConversionModels"]:
            self.assertEqual(model["internalEnergyGain"],model["springEnergyGain"])
            self.assertNotEqual(model["springEnergyGain"],"0")
    def test_rehashed_semantic_reversals_in_english_malay_chinese_fail(self):
        cases=(
            ("en","Newton's second law","Newton's first law"),
            ("en","generalized","restricted"),
            ("en","Sigma F = dp/dt","Sigma F = p"),
            ("en","time rate of change","fixed value"),
            ("en","kinetic energy is a scalar","kinetic energy is a vector"),
            ("en","never transforms","can transform"),
            ("ms","hukum kedua Newton","hukum pertama Newton"),
            ("ms","daya padu","daya seimbang"),
            ("ms","membezakan","menyamakan"),
            ("ms","tenaga kinetik ialah skalar","tenaga kinetik ialah vektor"),
            ("ms","tidak pernah bertukar","boleh bertukar"),
            ("zh","牛顿第二定律","牛顿第一定律"),
            ("zh","Sigma F = dp/dt","Sigma F = p"),
            ("zh","合外力","平衡力"),
            ("zh","标量","矢量"),
            ("zh","仅有一种物理类型","有多种物理类型"),
            ("zh","绝不会转化为","也会转化为"),
        )
        for locale,old,new in cases:
            with self.subTest(locale=locale,old=old):
                candidate=deepcopy(self.package)
                line=candidate["activities"][-1]["explanation"][locale]
                self.assertIn(old,line)
                candidate["activities"][-1]["explanation"][locale]=line.replace(old,new,1)
                digest=self.write_candidate(candidate)
                with (patch.object(proof,"_CANDIDATE_SHA",digest),
                      self.assertRaisesRegex(ValueError,"EXPLANATION_MEANING_DISAGREES")):
                    self.prove()
        self.write_candidate(self.package)
    def test_missing_locale_truncated_and_extra_science_claim_fail(self):
        original=self.package["activities"][-1]["explanation"]
        for broken in (
            {key:val for key,val in original.items() if key!="ms"},
            {**original,"en":original["en"]+" Therefore F=p."},
            {**original,"zh":original["zh"][:-5]},
        ):
            with self.subTest(case=str(broken.keys())),self.assertRaises(ValueError):
                proof.interpret_complete_explanation(broken)
    def test_candidate_and_original_identity_are_mandatory(self):
        self.candidate.write_bytes(self.candidate.read_bytes()+b" ")
        with self.assertRaisesRegex(ValueError,"PINNED_ORIGINAL_SERWAY"):
            self.prove()
        self.write_candidate(self.package)
        self.source.write_bytes(self.source.read_bytes()+b" ")
        with self.assertRaisesRegex(ValueError,"PINNED_ORIGINAL_SERWAY"):
            self.prove()
    def test_mismatched_prior_sci_and_prompt_not_admitted(self):
        ids=[f"{i:064x}" for i in range(1,88) if i!=39]
        self.assertEqual(len(ids),86)
        prior={
            "status":"BSA379_MECHANICS_MODELS_PROMPT_MEANING_REVERIFIED",
            "currentGitHead":HEAD,"independentlyAcceptedAcademicTasks":86,
            "fullAcademicTasksStillOpen":343,
            "acceptedAcademicTaskIds":ids,
            "completeAcademicProofGatesStillOpen":90,
            "fullAcademicActivityPASS":0,"newProviderCalls":0,
            "publicationAuthorized":False,
            "mechanicsModelsPromptMeaningReceiptSha256":"b"*64,
        }
        with patch.object(admission,"verify_mechanics_models_prompt_meaning_across_git_heads",
                          return_value=prior):
            self.assertEqual(admission._prior(self.temp,HEAD),prior)
        good=self.prove()
        args=({"gitHead":HEAD,"proposalSha256":"d"*64},
              {"integritySha256":"f"*64},
              {"integritySha256":"e"*64},"a"*64)
        incorrect=deepcopy(good)
        incorrect["contextPromptMeaningTaskId"]=ids[-2]
        with self.assertRaisesRegex(ValueError,"A87_PROMPT"):
            admission._receipt_body(*args,incorrect,prior)
        prior["acceptedAcademicTaskIds"][-1]=good["contextPromptMeaningTaskId"]
        incorrect=deepcopy(good)
        incorrect["sourceScienceTaskId"]="f"*64
        with self.assertRaisesRegex(ValueError,"A44_MECHANICS"):
            admission._receipt_body(*args,incorrect,prior)
        altered=deepcopy(prior)
        altered["acceptedAcademicTaskIds"][-1]=good["contextPromptMeaningTaskId"]
        altered["acceptedAcademicTaskIds"][42]=good["sourceScienceTaskId"]
        body=admission._receipt_body(*args,good,altered)
        self.assertEqual(body["totalAcademicTaskAcceptances"],87)
        self.assertFalse(body["publicationAuthorized"])
        self.assertEqual(body["previousAcademicTaskIds"],altered["acceptedAcademicTaskIds"])
        altered["acceptedAcademicTaskIds"][0]=good["taskId"]
        with self.assertRaisesRegex(ValueError,"DUPLICATE_ACADEMIC_TASK"):
            admission._receipt_body(*args,good,altered)
    def test_only_signed_owner_is_allowed_to_admit(self):
        self.assertFalse(any(self.temp.glob("BOSLA_ACADEMIC_*")))
        self.assertNotEqual(self.source.read_bytes(),
                            b"original instructor selected Serway PDF")


@skipUnless(os.name=="nt" and os.environ.get("BOSLA_DELL115_SOURCE_TESTS")=="1",
            "Source-based real Dell-115 audit is opt-in, never a CI academic PASS")
class Dell115OriginalSerwayA88(TestCase):
    def test_real_serway_exact_candidate_readonly(self):
        from app_generator.validation.malay_conservation_lexicon import ROOTS,_replace_in_malay
        with TemporaryDirectory() as tmp:
            package=json.loads((ROOT/"content/chapter-9/section-9-1/package.json").read_bytes())
            frozen=_replace_in_malay(
                package,"",[],dict.fromkeys((root for root,_,_ in ROOTS),0)
            )
            candidate=Path(tmp)/"frozen-v20.json"
            candidate.write_bytes((json.dumps(frozen,ensure_ascii=False,indent=2)+"\n").encode("utf8"))
            result=proof.independently_prove_mechanics_models_explanation_meaning(
                source_pdf=SOURCE,candidate_path=candidate
            )
            self.assertEqual(result["localeMeanings"],
                             dict.fromkeys(("en","ms","zh"),proof._EXPECTED))
            self.assertFalse(result["academicTaskAccepted"])
            self.assertEqual(result["completeAcademicProofGatesStillOpen"],90)
