"""Falsification, source drift, signed partition and cross-head restart checks."""
from copy import deepcopy
from fractions import Fraction as F
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import patch
import sys
import types

try:
    import jsonschema  # noqa: F401
except ModuleNotFoundError:
    stub = types.ModuleType("jsonschema")
    stub.Draft202012Validator = type("ImportOnlyValidator", (), {})
    stub.FormatChecker = type("ImportOnlyFormatChecker", (), {})
    sys.modules["jsonschema"] = stub

from app_generator.validation import section91_dimension_match_explanation_proof as p
from app_generator.validation.full_semantic_proof_queue import plan_full_semantic_proofs
from app_generator.runtime import v3_dimension_explanation_academic_admission as a

PACKAGE = Path("content/chapter-9/section-9-1/package.json")
REAL_SOURCE_SHA = p._SOURCE_SHA


class DimensionExplanation(TestCase):
    def test_exact_force_law_and_model_falsification(self):
        rows = p._models()
        self.assertEqual(len(rows), 2)
        self.assertNotEqual(rows[0]["force"], rows[1]["force"])
        for row in rows:
            self.assertEqual(F(row["momentum1"])-F(row["momentum0"]),
                             F(row["force"])*F(row["interval"]))
            self.assertNotEqual(row["dimensions"]["momentum"],row["dimensions"]["force"])
        for args in ((F(0),F(1),F(2),F(1)),(F(1),F(1),F(0),F(1)),
                     (F(1),F(1),F(2),F(0)),(1,F(1),F(2),F(1))):
            with self.assertRaisesRegex(ValueError,"NONDEGENERATE"):
                p._model(*args)
        proof = {"taskId":"a"*64,"sourceSha256":p._SOURCE_SHA,
                 "candidateSha256":p._CANDIDATE_SHA,"promptLocaleSha256":p._PROMPT,
                 "explanationLocaleSha256":p._EXPLANATION,"models":rows,
                 "placements":p._PLACEMENTS,"sourcePageIndex":1,
                 "surfaceSha256":"b"*64,"sourcePassageSha256":"c"*64,
                 "sourcePhysicsPremisesSha256":"d"*64,"academicTaskAccepted":False,
                 "completeAcademicProofGatesStillOpen":90,"newProviderCalls":0,
                 "publicationAuthorized":False}
        proof["witnessSha256"] = p._digest(proof)
        p.independently_check_dimension_explanation_witness(proof)
        for key,value in (("force","0"),("momentum1","0")):
            forged = deepcopy(proof)
            forged["models"][0][key] = value
            forged["witnessSha256"] = p._digest({k:v for k,v in forged.items() if k!="witnessSha256"})
            with self.assertRaises(ValueError):
                p.independently_check_dimension_explanation_witness(forged)
        forged = deepcopy(proof)
        forged["academicTaskAccepted"] = True
        forged["witnessSha256"] = p._digest({k:v for k,v in forged.items() if k!="witnessSha256"})
        with self.assertRaises(ValueError):
            p.independently_check_dimension_explanation_witness(forged)

    def test_frozen_locales_and_source_mutation(self):
        activity = json.loads(PACKAGE.read_text(encoding="utf8"))["activities"][10]
        self.assertEqual(p._locales(activity["prompt"],p._PROMPT),p._PROMPT)
        self.assertEqual(p._locales(activity["explanation"],p._EXPLANATION),p._EXPLANATION)
        bad = dict(activity["explanation"])
        bad["ms"] += "!"
        with self.assertRaises(ValueError):
            p._locales(bad,p._EXPLANATION)
        with TemporaryDirectory() as folder:
            source = Path(folder)/"source.pdf"
            candidate = Path(folder)/"candidate.json"
            source.write_bytes(b"%PDF-synthetic")
            candidate.write_bytes(PACKAGE.read_bytes())
            with patch.object(p,"extract_pages",side_effect=AssertionError("must reject")):
                with self.assertRaisesRegex(ValueError,"AUTHENTIC_ONE_SERWAY"):
                    p.independently_prove_dimension_explanation(source_pdf=source,candidate_path=candidate)
            anchors = [{} for _ in range(11)]
            anchors[10] = {"activityId":p._ACTIVITY,"uniquePagePassageLocated":True,
                           "physicalPage":1,"passageSha256":"a"*64}
            axioms = {"time rate of change of the linear momentum":1,
                      "defined to be the product of the mass and velocity":1,"dimensions ml/t":1}
            with (patch.object(p,"_SOURCE_SHA",sha256(source.read_bytes()).hexdigest()),
                  patch.object(p,"_CANDIDATE_SHA",sha256(candidate.read_bytes()).hexdigest()),
                  patch.object(p,"_source_axioms",return_value=axioms),
                  patch.object(p,"extract_pages",return_value=["synthetic page"]),
                  patch.object(p,"_source_activity_anchors",return_value=anchors),
                  patch.object(p,"plan_full_semantic_proofs",side_effect=lambda **kw:
                      plan_full_semantic_proofs(package=kw["package"],source_sha256=REAL_SOURCE_SHA))):
                proof = p.independently_prove_dimension_explanation(source_pdf=source,candidate_path=candidate)
                self.assertEqual(proof,p.independently_prove_dimension_explanation(source_pdf=source,candidate_path=candidate))
                old = p.extract_pages
                def mutate(path):
                    path.write_bytes(b"%PDF-mutated")
                    return old(path)
                with patch.object(p,"extract_pages",side_effect=mutate):
                    with self.assertRaisesRegex(ValueError,"SOURCE_CHANGED_DURING_EXTRACTION"):
                        p.independently_prove_dimension_explanation(source_pdf=source,candidate_path=candidate)
                source.write_bytes(b"%PDF-synthetic")
                candidate.write_bytes(candidate.read_bytes()+b" ")
                with self.assertRaisesRegex(ValueError,"AUTHENTIC_ONE_SERWAY"):
                    p.independently_prove_dimension_explanation(source_pdf=source,candidate_path=candidate)

    def test_partition_and_restart_falsification(self):
        ready = {"gitHead":"a"*40,"proposalSha256":"b"*64}
        proof = {"taskId":"a"*64,"surfaceSha256":"b"*64,
                 "newProviderCalls":0,"publicationAuthorized":False}
        row = {"taskId":proof["taskId"],"kind":"COMPLETE_SCIENTIFIC_MEANING",
               "status":"BOUNDED_SUPPORT_ONLY_REVIEW_REQUIRED","surfaceSha256":proof["surfaceSha256"]}
        part = {"integritySha256":"signed","sourceSha256":a._SOURCE_SHA,
                "candidateSha256":a._CANDIDATE_SHA,"academicPASS":0,"publicationAuthorized":False,
                "activity":{"activityId":p._ACTIVITY,"evidenceRows":[row]}}
        v36 = {"signedPartitionHashes":[{} for _ in range(18)],
               "semanticTasksAutomaticallyDispatched":429,"fullAcademicProofTasksAccepted":0,
               "completeAcademicProofGatesStillOpen":90,"sourceSha256":a._SOURCE_SHA,
               "publicationAuthorized":False}
        v36["signedPartitionHashes"][10] = {"activityId":p._ACTIVITY,"signedEvidenceSha256":"signed"}
        def check_part(value):
            with (patch.object(a,"_bound_inputs",return_value=(None,v36,None,Path("source.pdf"),Path("candidate.json"))),
                  patch.object(a,"_signed",return_value=value),
                  patch.object(a,"independently_prove_dimension_explanation",return_value=proof),
                  patch.object(a,"independently_check_dimension_explanation_witness")):
                return a._original_proof(private=Path("."),ready=ready,historical=False)
        self.assertEqual(check_part(part)[2],proof)
        bad = deepcopy(part)
        bad["activity"]["evidenceRows"][0]["surfaceSha256"] = "forged"
        with self.assertRaisesRegex(ValueError,"SCIENCE_NOT_REPROVEN"):
            check_part(bad)
        prior = {"independentlyAcceptedAcademicTasks":36,"fullAcademicTasksStillOpen":393,
                 "acceptedAcademicTaskIds":[str(i) for i in range(36)],
                 "completeAcademicProofGatesStillOpen":90,"fullAcademicActivityPASS":0,
                 "publicationAuthorized":False,"springBufferExplanationReceiptSha256":"prior"}
        with patch.object(a,"verify_spring_buffer_explanation_across_git_heads",return_value=prior):
            self.assertEqual(a._prior(Path(".")),prior)
        with patch.object(a,"verify_spring_buffer_explanation_across_git_heads",
                          return_value={**prior,"fullAcademicTasksStillOpen":392}):
            with self.assertRaisesRegex(ValueError,"A1_A36_CHAIN"):
                a._prior(Path("."))
        frontier = {"gitHead":"a"*40,"proposalSha256":"b"*64,"status":a._FRONTIER_STATUS,
                    "sourceSha256":a._SOURCE_SHA,"candidateSha256":a._CANDIDATE_SHA,
                    "cumulativeAcademicTasksAccepted":37,"fullAcademicTasksStillOpen":392,
                    "completeAcademicProofGatesStillOpen":90,"fullAcademicActivityPASS":0,
                    "publicationAuthorized":False,"newScientificReceiptSha256":"signed",
                    "previousAcademicTaskIds":prior["acceptedAcademicTaskIds"],"newAcceptedTaskId":"a"*64}
        now = {"gitHead":"c"*40,"proposalSha256":"d"*64,
               "sourceSha256":a._SOURCE_SHA,"candidateSha256":a._CANDIDATE_SHA}
        receipt = {"integritySha256":"signed","previousSpringBufferExplanationReceiptSha256":"prior"}
        def restart(fresh):
            with (patch.object(a,"_read_signed",return_value=frontier),
                  patch.object(a,"read_long_horizon_development",return_value=now),
                  patch.object(a,"_verify_receipt",return_value=(receipt,proof)),
                  patch.object(a,"_original_proof",return_value=({}, {}, fresh)),
                  patch.object(a,"_prior",return_value=prior)):
                return a.verify_dimension_explanation_across_git_heads(private=Path("."))
        self.assertTrue(restart(proof)["carriedAcrossGitHead"])
        with self.assertRaisesRegex(ValueError,"SCIENCE_CHANGED_ACROSS_CODE_HEADS"):
            restart({**proof,"models":[]})


@skipUnless(os.name == "nt" and os.environ.get("BOSLA_OWNER_ACADEMIC_TESTS") == "1",
            "Explicit owner original-source run required")
class OwnerDimensionExplanation(TestCase):
    def test_original_serway_and_signed_eleventh_partition(self):
        from app_generator.runtime.v3_long_horizon_development import read_long_horizon_development
        private = Path(os.environ["LOCALAPPDATA"])/"Microvid"/"BoslaV3ReviewYoga6"
        state = read_long_horizon_development(private)
        ready = {"gitHead":state["gitHead"],"proposalSha256":state["proposalSha256"]}
        _,_,proof = a._original_proof(private=private,ready=ready,historical=False)
        self.assertEqual(proof["sourceSha256"],p._SOURCE_SHA)
        self.assertEqual(proof["explanationLocaleSha256"],p._EXPLANATION)
        self.assertFalse(proof["academicTaskAccepted"])
