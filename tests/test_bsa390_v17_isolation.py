"""BSA390: quarantine independent C3 failure without blocking Serway science.

Synthetic private receipts only; no provider, PDFs downloaded, or release.
"""
from __future__ import annotations

import json
from unittest import TestCase

from app_generator.runtime.v3_five_stage_completion import _hash
from app_generator.runtime.v3_native_release_adapter import _v6_checkpoint
from app_generator.runtime.v3_science_c3_independent_dispatch import _TASKS
from app_generator.runtime import v3_selected_textbook_scientific_provenance as selected
from tests.test_v3_selected_textbook_scientific_provenance import SourceFixture


class IndependentC3IsolationTests(SourceFixture, TestCase):
    def make_quarantined(self, failed=None):
        if failed is None:
            failed=list(_TASKS)
        results=[]
        for task in _TASKS:
            quarantined=task in failed
            payload={
                **self.readiness,
                "sourceV16ReceiptSha256":"d"*64,
                "taskId":task,
                "state":("READONLY_TASK_QUARANTINED" if quarantined
                         else "READONLY_REAL_TASK_EXECUTED"),
                "handler":("_task_c3" if task==_TASKS[0] else "_task_academic"),
                "publicationAuthorized":False,
            }
            if quarantined:
                payload["errorClass"]="ValueError"
            else:
                payload["result"]={"publicationAuthorized":False,
                                   "taskStatus":"SYNTHETIC_INDEPENDENT_REVIEW"}
            receipt=_v6_checkpoint(self.folder/f"V17_TASK_{task}_RESULT.json",payload)
            results.append({"taskId":task,"state":payload["state"],
                            "integritySha256":receipt["integritySha256"]})
        body={
            **self.readiness,
            "contract":"BOSLA_V17_SOURCE_BOUND_INDEPENDENT_C3_AND_SCIENCE_GAP_DISPATCH",
            "status":"V17_SCIENCE_C3_READONLY_TASKS_QUARANTINED_NO_RELEASE",
            "sourceV16ReceiptSha256":"d"*64,
            "taskDispatchActuallyExecuted":True,
            "taskDispatchOrder":list(_TASKS),
            "taskResults":results,
            "quarantinedTaskIds":list(failed),
            "historicalC3":"FAILED_LIMITED_CAMPAIGN",
            "frozenOriginalCampaignReopened":False,
            "historicalAmbiguousGeminiRequestsReplayed":False,
            "independentScientificAcceptanceComplete":False,
            "academicAcceptanceGranted":False,
            "publicationAuthorized":False,
            "publicMergeExecuted":False,"publicDeployExecuted":False,
            "newPaidModelCalls":0,"newOriginalPdfReads":0,
        }
        # The standard fixture's old receipt has another identity; create
        # this synthetic signed run as its *own* immutable input.
        (self.folder/selected._V17).unlink()
        self.v17=_v6_checkpoint(self.folder/selected._V17,body)

    def test_both_genuinely_quarantined_task_receipts_allow_only_independent_v18(self):
        self.make_quarantined()
        before=(self.folder/selected._V17).read_bytes()
        result=self.run_stage()
        self.assertEqual(result["status"],selected._STATUS)
        self.assertTrue(result["realSingleTextbookPdfOpened"])
        self.assertFalse(result["independentScientificAcceptanceComplete"])
        self.assertEqual(result["newModelCalls"],0)
        self.assertFalse(result["publicationAuthorized"])
        self.assertEqual((self.folder/selected._V17).read_bytes(),before)
        for task in _TASKS:
            evidence=json.loads((self.folder/f"V17_TASK_{task}_RESULT.json").read_text())
            self.assertEqual(evidence["state"],"READONLY_TASK_QUARANTINED")
        self.assertEqual(self.run_stage(),result)

    def test_one_quarantined_one_genuine_independent_task_may_continue(self):
        self.make_quarantined(failed=[_TASKS[1]])
        result=self.run_stage()
        self.assertEqual(result["status"],selected._STATUS)
        self.assertFalse(result["publicationAuthorized"])

    def test_forged_c3_acceptance_claim_is_rejected(self):
        self.make_quarantined()
        self.v17["academicAcceptanceGranted"]=True
        self.v17["integritySha256"]=_hash({k:v for k,v in self.v17.items()
                                          if k!="integritySha256"})
        (self.folder/selected._V17).write_text(json.dumps(self.v17))
        with self.assertRaisesRegex(ValueError,"V18_GENUINE_SIGNED_V17_REQUIRED"):
            self.run_stage()

    def test_missing_signed_c3_task_receipt_fails_closed(self):
        self.make_quarantined()
        (self.folder/f"V17_TASK_{_TASKS[0]}_RESULT.json").unlink()
        with self.assertRaises((OSError,ValueError)):
            self.run_stage()
        self.assertFalse((self.folder/selected._V18).exists())

    def test_mismatched_task_receipt_identity_fails_closed(self):
        self.make_quarantined()
        target=self.folder/f"V17_TASK_{_TASKS[0]}_RESULT.json"
        body=json.loads(target.read_text())
        body["gitHead"]="f"*40
        body["integritySha256"]=_hash({k:v for k,v in body.items()
                                        if k!="integritySha256"})
        target.write_text(json.dumps(body))
        with self.assertRaisesRegex(ValueError,"V18_GENUINE_SIGNED_V17_REQUIRED"):
            self.run_stage()

    def test_false_quarantine_roster_or_untrusted_provider_flag_rejected(self):
        self.make_quarantined()
        for key,value in (("quarantinedTaskIds",[]),("newPaidModelCalls",1)):
            original=self.v17.copy()
            self.v17[key]=value
            self.v17["integritySha256"]=_hash({k:v for k,v in self.v17.items()
                                              if k!="integritySha256"})
            (self.folder/selected._V17).write_text(json.dumps(self.v17))
            with self.assertRaisesRegex(ValueError,"V18_GENUINE_SIGNED_V17_REQUIRED"):
                self.run_stage()
            self.v17=original
            (self.folder/selected._V17).write_text(json.dumps(original))


if __name__=="__main__":
    import unittest
    unittest.main()
