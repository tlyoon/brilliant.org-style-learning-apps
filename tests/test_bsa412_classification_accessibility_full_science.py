"""BSA412 original Serway A105 accessibility full-science QA."""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from app_generator.runtime import (
    v3_classification_accessibility_full_science_academic_admission as owner,
    v3_incremental_signed_science_progress as stages,
)
from app_generator.validation import (
    section91_classification_accessibility_full_science_proof as science,
)


_TEXT={
 "en":"A classification activity where four quantities—linear momentum, velocity, kinetic energy, and mass—must be sorted into two categories: Vector quantity or Scalar quantity.",
 "ms":"Aktiviti pengelasan di mana empat kuantiti—momentum linear, halaju, tenaga kinetik, dan jisim—mesti disusun ke dalam dua kategori: Kuantiti vektor atau Kuantiti skalar.",
 "zh":"一个分类活动，需将线动量、速度、动能和质量这四个物理量归入两类：矢量或标量。",
}


def _previous():
    return {"acceptedAcademicTaskIds":[f"{i:064x}" for i in range(1,105)],
            owner._PREVIOUS_KEY:"c"*64}


def _source():
    proof={
        "taskId":science._TASK_ID,
        "activityId":science._ACTIVITY,
        "kind":science._KIND,
        "surfacePath":science._SURFACE,
        "academicTaskAccepted":False,
        "newAcademicAdmissions":0,
        "publicationAuthorized":False,
        "independentPhysics":{"placements":science._EXPECTED_PLACEMENTS},
    }
    v36={"integritySha256":"a"*64}
    part={"integritySha256":"b"*64}
    registry={"registryReceiptSha256":"d"*64,"status":"BSA274_REGISTRY_SIGNED_A1_A2_READBACK_PASS","signedV36Sha256":"a"*64}
    return (None,v36,part,proof,registry)


class BSA412GenuineA105SourceMeaning(TestCase):
    def test_trilingual_four_quantities_two_classes_exact_lexical_roles(self):
        roles=science.parse_accessibility_classification(_TEXT)
        self.assertEqual(set(roles),{"en","ms","zh"})
        self.assertEqual(set(roles["en"]),{"number","momentum","velocity",
            "energy","mass","categoryCount","vector","scalar"})
        self.assertEqual(science._independent_models()["placements"],
                         science._EXPECTED_PLACEMENTS)

    def test_wrong_translated_number_quantity_or_class_is_denied(self):
        for lang,old,new in (
           ("en","four quantities","three quantities"),
           ("en","mass","force"),
           ("en","Scalar quantity","Vector quantity"),
           ("ms","empat kuantiti","lima kuantiti"),
           ("ms","tenaga kinetik","tenaga potensi"),
           ("ms","Kuantiti skalar","Kuantiti vektor"),
           ("zh","四个物理量","三个物理量"),
           ("zh","质量","力"),
           ("zh","标量","矢量"),
        ):
            wrong=dict(_TEXT)
            wrong[lang]=wrong[lang].replace(old,new)
            with self.subTest(lang=lang,old=old):
                with self.assertRaisesRegex(ValueError,"UNSUPPORTED_ACCESSIBILITY"):
                    science.parse_accessibility_classification(wrong)

    def test_physics_misclassification_breaks_independent_proof(self):
        original=science._classify
        def bad(m,v):
            placements,states=original(m,v)
            return {**placements,"item-ke":"target-vector"},states
        with patch.object(science,"_classify",bad):
            with self.assertRaisesRegex(ValueError,"NEWTONIAN_SCALAR_VECTOR"):
                science._independent_models()

    def test_104_signed_predecessors_and_exact_a105_derived_body(self):
        body=owner._body(ready={"gitHead":"a"*40,
              "proposalSha256":"b"*64},previous=_previous(),source=_source())
        self.assertEqual(body["totalAcademicTaskAcceptances"],105)
        self.assertEqual(body["fullAcademicTasksStillOpen"],324)
        self.assertEqual(body["newOriginalClassificationAccessibilityFullScience"]
                         ["taskId"],science._TASK_ID)
        self.assertEqual(body["newProviderCalls"],0)
        self.assertFalse(body["publicationAuthorized"])

    def test_signed_duplicates_and_poisoned_source_never_admit(self):
        for mutation in (
           {"acceptedAcademicTaskIds":[*_previous()["acceptedAcademicTaskIds"],
                 science._TASK_ID]},
           {"acceptedAcademicTaskIds":[f"{i:064x}" for i in range(1,104)]+[
                 science._TASK_ID]},
           {"acceptedAcademicTaskIds":[f"{i:064x}" for i in range(1,104)]},
        ):
            with self.subTest(mutation=mutation):
                with self.assertRaisesRegex(ValueError,"REAL_UNSIGNED_A105"):
                    owner._body(ready={"gitHead":"a"*40,
                        "proposalSha256":"b"*64},
                        previous={**_previous(),**mutation},source=_source())
        for field,value in (
           ("taskId","e"*64),("kind","TRILINGUAL_MEANING_EQUIVALENCE"),
           ("activityId","not-original"),("surfacePath","prompt"),
           ("academicTaskAccepted",True),
           ("newAcademicAdmissions",1),("publicationAuthorized",True),
        ):
            bad=list(_source())
            bad[3]={**bad[3],field:value}
            with self.subTest(field=field):
                with self.assertRaisesRegex(ValueError,"REAL_UNSIGNED_A105"):
                    owner._body(ready={"gitHead":"a"*40,
                        "proposalSha256":"b"*64},
                        previous=_previous(),source=tuple(bad))

    def test_private_signer_does_not_write_if_authentic_predecessor_missing(self):
        with TemporaryDirectory() as tmp:
            p=Path(tmp)
            with self.assertRaises((OSError,ValueError,KeyError)):
                owner.admit_classification_accessibility(private=p)
            self.assertFalse((p/"long-horizon-development"/owner._FRONTIER).exists())

    def test_integrated_stage_reconciler_only_advances_signed_receipt(self):
        historic = [entry for entry in stages.STAGES if entry[0] <= 105]
        self.assertEqual(historic[0],(
            105,
            "app_generator.runtime.v3_classification_accessibility_full_science_academic_admission",
            "_FRONTIER","verify_classification_accessibility"))
        self.assertEqual(historic[1][0],104)

    def test_normalized_registry_readback_not_sealed_private_receipt_shape(self):
        v36={"integritySha256":"a"*64,
             "sourceV35ReceiptSha256":"9"*64,
             "signedPartitionHashes":[{} for _ in range(18)]}
        row={"taskId":science._TASK_ID,"kind":science._KIND,
             "status":"BOUNDED_SUPPORT_ONLY_REVIEW_REQUIRED",
             "evidenceClass":"SOURCE_DERIVED_FORMAL_ANSWER_MODEL_NOT_FULL_CLAUSE_TRUTH",
             "surfaceSha256":"d"*64}
        part={
          "status":"V36_PRIVATE_BOUNDED_ACTIVITY_TASK_EVIDENCE_NOT_ACADEMIC_PASS",
          "sourceV35ReceiptSha256":"9"*64,
          "sourceSha256":science._SOURCE_SHA,
          "candidateSha256":science._CANDIDATE_SHA,
          "academicPASS":0,"publicationAuthorized":False,
          "integritySha256":"b"*64,
          "activity":{"completeAcademicPASS":False,
            "activityId":science._ACTIVITY,"activitySha256":"c"*64,
            "taskCount":1,"evidenceRows":[row]}}
        v36["signedPartitionHashes"][science._POSITION-1]={
           "activityId":science._ACTIVITY,"taskCount":1,
           "signedEvidenceSha256":"b"*64}
        physical={"taskId":science._TASK_ID,"kind":science._KIND,
                  "activityId":science._ACTIVITY,
                  "surfacePath":science._SURFACE,
                  "activitySha256":"c"*64,
                  "surfaceSha256":"d"*64,
                  "academicTaskAccepted":False,
                  "newAcademicAdmissions":0,
                  "newProviderCalls":0,
                  "publicationAuthorized":False}
        registry={
          "status":"BSA274_REGISTRY_SIGNED_A1_A2_READBACK_PASS",
          "signedV36Sha256":"a"*64,
          "registryReceiptSha256":"e"*64,
          "independentlyAcceptedAcademicTasks":2,
          "publicationAuthorized":False}
        with TemporaryDirectory() as tmp:
            private=Path(tmp)
            mock_inputs=(private,v36,None,private/"pdf",private/"candidate")
            with (patch.object(owner,"_bound_inputs",return_value=mock_inputs),
                  patch.object(owner,"_signed",return_value=part),
                  patch.object(owner,
                    "independently_prove_classification_accessibility_full_science",
                    return_value=physical),
                  patch.object(owner,"verify_registry_audit",
                    return_value=registry)):
                result=owner._source(private=private,ready={
                    "gitHead":"a"*40,"proposalSha256":"a"*64},
                    historical=False)
                self.assertEqual(result[4]["registryReceiptSha256"],"e"*64)
                old_sealed_shape={"status":"BSA274_PRIVATE_SIGNED_REGISTRY_TWO_REAL_PROOFS_25_PENDING",
                    "sourceBoundRegistryAudit":{"signedV36Sha256":"a"*64}}
                with patch.object(owner,"verify_registry_audit",
                                  return_value=old_sealed_shape):
                    with self.assertRaisesRegex(ValueError,
                            "SOURCE_BOUND_REGISTRY_AUDIT_REQUIRED"):
                        owner._source(private=private,ready={
                            "gitHead":"a"*40,"proposalSha256":"a"*64},
                            historical=False)

    def test_real_original_pdf_source_proof_when_private_owner_available(self):
        pdf=Path("G:/My Drive/Serway/Serway_8_14/9/9.1/source.pdf")
        v20=Path.home()/"BoslaDevelopment/private/V20_FROZEN_CANDIDATE_LOCAL_TEST_ONLY.json"
        if not pdf.is_file() or not v20.is_file():
            self.skipTest("owner-private original instructor Serway evidence unavailable in public CI")
        result=science.independently_prove_classification_accessibility_full_science(
            source_pdf=pdf,candidate_path=v20)
        self.assertEqual(result["taskId"],science._TASK_ID)
        self.assertEqual(result["derivedPlacements"],science._EXPECTED_PLACEMENTS)
        self.assertEqual(result["newAcademicAdmissions"],0)
        self.assertFalse(result["academicTaskAccepted"])
        self.assertFalse(result["publicationAuthorized"])
