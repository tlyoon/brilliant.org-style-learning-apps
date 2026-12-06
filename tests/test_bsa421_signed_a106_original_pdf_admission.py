"""BSA421: no A106 HMAC admission without signed A105 + original source."""
from __future__ import annotations
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import copy

from app_generator.runtime import v3_classification_answer_logic_full_science_academic_admission as a
from app_generator.validation import section91_classification_answer_logic_full_science_proof as proof


class A106AcademicAdmissionGuards(TestCase):
    def setUp(self):
        self.head="a"*40
        self.ready={"gitHead":self.head,"proposalSha256":"e"*64}
        self.science={
            "taskId":proof.TASK_ID,
            "surfacePath":proof.SURFACE,
            "surfaceSha256":proof.SURFACE_SHA,
            "sourceSha256":a._SOURCE_SHA,
            "candidateSha256":a._CANDIDATE_SHA,
            "academicTaskAccepted":False,
            "newAcademicAdmissions":0,
            "derivedPlacements":proof.PLACEMENTS.copy(),
            "independentScienceReviewStillRequired":True,
            "independentPhysics":proof.independent_physics_examples(),
            "localeMeaningProofs":{
                "en":{"roles":proof.ROLE_EXPECTED.copy()},
                "ms":{"roles":proof.ROLE_EXPECTED.copy()},
                "zh":{"roles":proof.ROLE_EXPECTED.copy()},
            }
        }
        self.prev={
            "acceptedAcademicTaskIds":[f"{i:064x}" for i in range(105)],
            a._PREV_KEY:"9"*64,
        }
        self.row={
            "taskId":proof.TASK_ID,
            "kind":proof.KIND,
            "surfaceSha256":proof.SURFACE_SHA,
            "evidenceClass":"SOURCE_DERIVED_FORMAL_ANSWER_MODEL_NOT_FULL_CLAUSE_TRUTH",
            "status":"BOUNDED_SUPPORT_ONLY_REVIEW_REQUIRED",
        }
        self.part={
            "integritySha256":"1"*64,
            "activity":{"activityId":proof.ACTIVITY,
                        "evidenceRows":[self.row]}}
        self.v36={"integritySha256":"2"*64}
        self.audit={"registryReceiptSha256":"3"*64}
        self.tuple=(Path("original"),self.v36,self.part,self.science,self.audit)

    def test_previous_105_signature_must_be_independently_verifiable(self):
        with patch.object(a,"verify_classification_accessibility",
                          return_value=self.prev),\
             patch.object(a,"validate_independent_stage") as check:
            self.assertEqual(a._predecessor(
                private=Path("private"),head=self.head),self.prev)
            check.assert_called_once()
        with patch.object(a,"verify_classification_accessibility",
                          return_value={"acceptedAcademicTaskIds":
                                        self.prev["acceptedAcademicTaskIds"][:-1]}),\
             patch.object(a,"validate_independent_stage"):
            with self.assertRaisesRegex(ValueError,"SIGNED_105"):
                a._predecessor(private=Path("private"),head=self.head)

    def test_signed_105_duplicate_a106_id_prohibited(self):
        bad=copy.deepcopy(self.prev)
        bad["acceptedAcademicTaskIds"][-1]=proof.TASK_ID
        with patch.object(a,"verify_classification_accessibility",
                          return_value=bad),\
             patch.object(a,"validate_independent_stage"):
            with self.assertRaisesRegex(ValueError,"SIGNED_105"):
                a._predecessor(private=Path("private"),head=self.head)

    def test_source_crosschecks_signed_v36_row_and_original_candidate(self):
        bound=(Path("original"),self.v36,None,Path("original/source.pdf"),
               Path("original/candidate.json"))
        with patch.object(a,"_previous_source",return_value=self.tuple),\
             patch.object(a,"_bound_inputs",return_value=bound),\
             patch.object(a,"independently_prove_answer_logic_full_science",
                          return_value=self.science):
            self.assertEqual(a._source(
                private=Path("private"),ready=self.ready,historical=False),
                self.tuple)

    def test_wrong_source_row_or_unverified_model_alone_cannot_sign(self):
        errors=[
            ("surfaceSha256","4"*64),
            ("evidenceClass","MODEL_SAYS_CORRECT"),
            ("status","ACADEMIC_PASS"),
            ("kind","PARTIAL"),
        ]
        bound=(Path("original"),self.v36,None,
               Path("original/source.pdf"),Path("original/candidate.json"))
        for field,bad_value in errors:
            with self.subTest(field=field):
                part=copy.deepcopy(self.part)
                part["activity"]["evidenceRows"][0][field]=bad_value
                with patch.object(a,"_previous_source",
                                  return_value=(self.tuple[0],self.v36,
                                                part,self.science,self.audit)),\
                     patch.object(a,"_bound_inputs",return_value=bound),\
                     patch.object(a,"independently_prove_answer_logic_full_science",
                                  return_value=self.science):
                    with self.assertRaisesRegex(ValueError,"EXACT_ORIGINAL_A106"):
                        a._source(private=Path("p"),ready=self.ready,
                                  historical=False)

    def test_wrong_or_self_signed_science_proof_is_refused(self):
        bound=(Path("original"),self.v36,None,
               Path("original/source.pdf"),Path("original/candidate.json"))
        for field,bad_value in (
            ("academicTaskAccepted",True),
            ("newAcademicAdmissions",1),
            ("independentScienceReviewStillRequired",False),
            ("taskId","6"*64),
        ):
            with self.subTest(field=field):
                fake={**self.science,field:bad_value}
                with patch.object(a,"_previous_source",return_value=self.tuple),\
                     patch.object(a,"_bound_inputs",return_value=bound),\
                     patch.object(a,"independently_prove_answer_logic_full_science",
                                  return_value=fake):
                    with self.assertRaisesRegex(ValueError,"EXACT_ORIGINAL_A106"):
                        a._source(private=Path("p"),ready=self.ready,
                                  historical=False)

    def test_receipt_has_exact_105_plus_one_science_not_full_activity_pass(self):
        body=a._body(ready=self.ready,previous=self.prev,
                     source=self.tuple,reviewed_head=self.head)
        self.assertEqual(body["totalAcademicTaskAcceptances"],106)
        self.assertEqual(body["newIndependentlyAdmittedAcademicTasks"],1)
        self.assertEqual(body["fullAcademicTasksStillOpen"],323)
        self.assertEqual(body["completeAcademicProofGatesStillOpen"],90)
        self.assertEqual(body["fullAcademicActivityPASS"],0)
        self.assertFalse(body["publicationAuthorized"])
        self.assertEqual(body["reviewedScienceCodeHead"],self.head)
        self.assertEqual(body["originalSerwayA106AnswerLogicFullScience"],
                         self.science)

    def test_unsigned_or_unreviewed_head_is_rejected(self):
        for bad in ("abc","z"*40,""):
            with self.subTest(head=bad),self.assertRaises(ValueError):
                a._body(ready=self.ready,previous=self.prev,
                        source=self.tuple,reviewed_head=bad)

    def test_frontier_binds_one_genuine_new_task_and_no_publication(self):
        receipt={"integritySha256":"a"*64}
        front=a._frontier_body(self.ready,receipt,self.head)
        self.assertEqual(front["newAcceptedTaskId"],proof.TASK_ID)
        self.assertEqual(front["newSourceReceiptSha256"],"a"*64)
        self.assertEqual(front["cumulativeAcademicTasksAccepted"],106)
        self.assertFalse(front["publicationAuthorized"])

    def test_empty_owner_directory_refuses_sign_without_writing_receipt(self):
        with TemporaryDirectory() as tmp:
            target=Path(tmp)
            with self.assertRaises((ValueError,OSError)):
                a.admit_answer_logic_academic_science(
                    private=target,reviewed_head=self.head)
            self.assertFalse((target/"long-horizon-development"/a.FRONTIER).exists())
            self.assertEqual(list(target.glob("**/*A106*")),[])

    def test_no_private_hmac_frontier_cannot_claim_106(self):
        with TemporaryDirectory() as tmp:
            with self.assertRaises((ValueError,OSError)):
                a.verify_answer_logic_academic_admission(
                    private=Path(tmp))

    def test_exact_code_review_head_anchored_to_source_proof(self):
        old=copy.deepcopy(self.prev)
        old[a._PREV_KEY]="not_sha256"
        with self.assertRaisesRegex(ValueError,"UNVERIFIED_REVIEW"):
            a._body(ready=self.ready,previous=old,source=self.tuple,
                    reviewed_head=self.head)


if __name__=="__main__":
    import unittest
    unittest.main()
