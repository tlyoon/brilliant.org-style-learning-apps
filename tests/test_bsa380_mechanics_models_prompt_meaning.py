"""BSA380 focused A87 semantic fault injection; synthetic source is never admitted."""
from __future__ import annotations

import json
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import patch
import os

from app_generator.runtime import (
    v3_mechanics_models_prompt_meaning_academic_admission as admission,
)
from app_generator.runtime import (
    v3_incremental_signed_science_progress as signed_progress,
)
from app_generator.validation import (
    section91_mechanics_models_prompt_meaning_proof as meaning,
    section91_mechanics_models_explanation_proof as earlier,
)
from app_generator.validation.full_semantic_proof_queue import plan_full_semantic_proofs
from app_generator.validation.section91_formal_physics import _digest
from scripts.check_regression_contract import _automatic_remedy_errors

ROOT = Path(__file__).resolve().parents[1]
SOURCE_SHA = "f" * 64
HEAD = "a" * 40


class MechanicsModelsA87Meaning(TestCase):
    def setUp(self):
        self.dir=Path(self.enterContext(TemporaryDirectory(dir=ROOT)))
        self.source=self.dir/"synthetic-pdf-identity-only.bin"
        self.source.write_bytes(b"synthetic original-source identity, never accepted")
        self.candidate=self.dir/"candidate.json"
        self.package=json.loads((ROOT/"content/chapter-9/section-9-1/package.json").read_bytes())
        self.sha=self.save(self.package)
        self.enterContext(patch.object(meaning,"_SOURCE_SHA",
                                       sha256(self.source.read_bytes()).hexdigest()))
        self.enterContext(patch.object(meaning,"_CANDIDATE_SHA",self.sha))
        self.enterContext(patch.object(meaning,"independently_prove_mechanics_models_explanation",
                                       side_effect=self.synthetic_science))
    def save(self,pkg):
        encoded=(json.dumps(pkg,ensure_ascii=False,indent=2)+"\n").encode("utf8")
        self.candidate.write_bytes(encoded)
        return sha256(encoded).hexdigest()
    def synthetic_science(self, *,source_pdf,candidate_path):
        pkg=json.loads(candidate_path.read_bytes())
        q=plan_full_semantic_proofs(package=pkg,source_sha256=meaning._SOURCE_SHA)
        activity=pkg["activities"][-1]
        rows=[t for t in q["tasks"] if t["activityId"]==activity["id"]]
        explanation,=[t for t in rows if t["surfacePath"]=="explanation" and
                      t["kind"]=="COMPLETE_SCIENTIFIC_MEANING"]
        return {
            "taskId":explanation["taskId"],
            "activitySha256":explanation["activitySha256"],
            "physics":earlier._physics(),
            "sourcePassageSha256":"e"*64,
            "sourcePhysicsPremisesSha256":"d"*64,
            "sourcePageIndex":2,
        }
    def prove(self):
        return meaning.independently_prove_mechanics_models_prompt_meaning(
            source_pdf=self.source,candidate_path=self.candidate)
    def test_frozen_english_malay_chinese_are_semantically_identical(self):
        result=self.prove()
        self.assertEqual((result["kind"],result["surfacePath"]),
                         ("TRILINGUAL_MEANING_EQUIVALENCE","prompt"))
        self.assertEqual(result["localeMeanings"],
                         dict.fromkeys(("en","ms","zh"),meaning._CANONICAL))
        self.assertNotEqual(result["taskId"],result["sourceScienceTaskId"])
        self.assertFalse(result["academicTaskAccepted"])
        self.assertEqual(result["completeAcademicProofGatesStillOpen"],90)
        self.assertFalse(result["publicationAuthorized"])
        self.assertEqual(result["newProviderCalls"],0)
        self.assertEqual(admission._COUNT,86)
        self.assertEqual(admission._OPEN,343)
        self.assertEqual(signed_progress.STAGES[0][0],86)
        self.assertIn("verify_mechanics_models_prompt_meaning",
                      signed_progress.STAGES[0][3])
        text=json.dumps(result,ensure_ascii=False)
        for localized in self.package["activities"][-1]["prompt"].values():
            self.assertNotIn(localized,text)
    def test_exact_controls_distinguish_force_momentum_and_energy(self):
        models=meaning._exact_newtonian_controls()
        self.assertEqual(models["dimensionsMLT"],{
            "netForce":[1,1,-2],"linearMomentum":[1,1,-1],
            "kineticEnergy":[1,2,-2]})
        self.assertEqual(models["states"][0]["netForce"],["6","8"])
        self.assertEqual(models["states"][1]["netForce"],["0","0"])
        self.assertNotEqual(models["states"][1]["momentumBefore"],["0","0"])
        self.assertEqual(models["derivedPlacements"],{
            "item-rate-of-change":"target-force",
            "item-vector-no-transform":"target-momentum",
            "item-scalar-transforms":"target-energy",
        })
    def test_rehashed_semantic_corruptions_rejected_in_each_locale(self):
        changes=[
            ("en","net force","balanced force"),
            ("en","linear momentum","angular momentum"),
            ("en","kinetic energy","potential energy"),
            ("en","distinct","identical"),
            ("en","Match each","Swap each"),
            ("en","corresponding","arbitrary"),
            ("ms","daya padu","daya seimbang"),
            ("ms","momentum linear","momentum sudut"),
            ("ms","tenaga kinetik","tenaga keupayaan"),
            ("ms","yang berbeza","yang sama"),
            ("ms","Padankan setiap","Tukarkan setiap"),
            ("ms","sepadan","rawak"),
            ("zh","合外力","平衡力"),
            ("zh","线动量","角动量"),
            ("zh","动能","势能"),
            ("zh","不同方面","相同方面"),
            ("zh","请将每个","请交换每个"),
            ("zh","对应","任意"),
            ("zh","匹配","替换"),
        ]
        original=deepcopy(self.package)
        for locale,old,new in changes:
            with self.subTest(locale=locale,old=old):
                package=deepcopy(original)
                sentence=package["activities"][-1]["prompt"][locale]
                self.assertIn(old,sentence)
                package["activities"][-1]["prompt"][locale]=sentence.replace(old,new,1)
                new_sha=self.save(package)
                with (patch.object(meaning,"_CANDIDATE_SHA",new_sha),
                      self.assertRaisesRegex(ValueError,"BSA380_PROMPT_MEANING_DISAGREES")):
                    self.prove()
        self.save(original)
    def test_missing_language_extra_claim_or_inverted_pair_fails(self):
        original=self.package["activities"][-1]["prompt"]
        for broken in ({k:v for k,v in original.items() if k!="ms"},
                       {**original,"en":original["en"]+" All momentum is zero."}):
            with self.subTest(broken=repr(broken)[:60]),self.assertRaises(ValueError):
                meaning.interpret_full_prompt(broken)
        inverted={**original,"zh":original["zh"].replace("每个","某些",1)}
        self.assertFalse(meaning.interpret_full_prompt(inverted)["zh"]["matchEachDescription"])
    def test_unsafe_original_or_candidate_binding_rejected(self):
        original=self.source.read_bytes()
        self.source.write_bytes(original+b"tamper")
        with self.assertRaisesRegex(ValueError,"PINNED_ORIGINAL_SERWAY"):
            self.prove()
        self.source.write_bytes(original)
        self.candidate.write_bytes(self.candidate.read_bytes()+b" ")
        with self.assertRaisesRegex(ValueError,"PINNED_ORIGINAL_SERWAY"):
            self.prove()
    def test_signed_task_and_matching_roster_not_self_attesting(self):
        altered=deepcopy(self.package)
        altered["activities"][-1]["interaction"]["placements"][0]["targetId"]="target-energy"
        new_sha=self.save(altered)
        with (patch.object(meaning,"_CANDIDATE_SHA",new_sha),
              self.assertRaisesRegex(ValueError,"MATCH_EACH_DESCRIPTION")):
            self.prove()
        self.save(self.package)
    def test_a86_predecessor_and_a44_source_identity_required(self):
        ids=[f"{i:064x}" for i in range(1,87) if i!=39]
        self.assertEqual(len(ids),85)
        prior={
            "status":"BSA378_CONSERVATION_SELECTION_EXPLANATION_MEANING_REVERIFIED",
            "currentGitHead":HEAD,
            "independentlyAcceptedAcademicTasks":85,
            "fullAcademicTasksStillOpen":344,
            "acceptedAcademicTaskIds":ids,
            "completeAcademicProofGatesStillOpen":90,
            "fullAcademicActivityPASS":0,
            "newProviderCalls":0,
            "publicationAuthorized":False,
            "conservationSelectionExplanationMeaningReceiptSha256":"e"*64,
        }
        with patch.object(admission,"verify_conservation_selection_explanation_meaning_across_git_heads",
                          return_value=prior):
            self.assertEqual(admission._prior(self.dir,HEAD)["acceptedAcademicTaskIds"],ids)
        with patch.object(admission,"verify_conservation_selection_explanation_meaning_across_git_heads",
                          return_value={**prior,"fullAcademicActivityPASS":1}),\
             self.assertRaisesRegex(ValueError,"SCIENCE_FRONTIER_NOT_INDEPENDENT"):
            admission._prior(self.dir,HEAD)
        proof={"sourceScienceTaskId":"other","taskId":"new"}
        with self.assertRaisesRegex(ValueError,"REPROVEN_MECHANICS_SCIENCE"):
            admission._receipt_body({},{"integritySha256":"v36"},{"integritySha256":"part"},
                                    "audit",proof,prior)
        proof["sourceScienceTaskId"]=ids[admission._SCIENTIFIC_COUNT-1]
        proof["taskId"]=ids[-1]
        with self.assertRaisesRegex(ValueError,"DUPLICATE_ACADEMIC_TASK"):
            admission._receipt_body({},{"integritySha256":"v36"},{"integritySha256":"part"},
                                    "audit",proof,prior)
    def test_no_owner_semantic_acceptance_from_synthetic_test(self):
        self.assertFalse(any(self.dir.glob("*A87*.json")))
        self.assertNotEqual(self.source.read_bytes(),b"original copyrighted Serway PDF")


@skipUnless(os.name=="nt" and os.environ.get("BOSLA_OWNER_ACADEMIC_TESTS")=="1",
            "Real original Serway owner-only: no synthetic admission")
class OwnerOriginalSourceA87(TestCase):
    def test_owner_signed_v36_and_serway_reprove(self):
        private=Path(os.environ["LOCALAPPDATA"])/"Microvid"/"BoslaV3ReviewYoga6"
        checkpoint=admission.read_long_horizon_development(private)
        ready={key:checkpoint[key] for key in ("gitHead","proposalSha256")}
        _,v36,part,proof=admission._original_proof(private=private,ready=ready,historical=False)
        self.assertEqual(v36["integritySha256"],checkpoint["signedV36ReceiptSha256"])
        self.assertEqual((proof["kind"],proof["surfacePath"]),
                         ("TRILINGUAL_MEANING_EQUIVALENCE","prompt"))
        self.assertEqual(proof["localeMeanings"],dict.fromkeys(("en","ms","zh"),meaning._CANONICAL))
        row,=(r for r in part["activity"]["evidenceRows"] if r["taskId"]==proof["taskId"])
        self.assertEqual(row["surfaceSha256"],proof["surfaceSha256"])
        self.assertFalse(proof["academicTaskAccepted"])


if __name__=="__main__":
    import unittest
    unittest.main()
