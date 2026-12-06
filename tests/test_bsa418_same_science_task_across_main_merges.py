"""BSA418: no duplicate model Send when code main SHA changes, not science."""
from __future__ import annotations

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from app_generator.runtime import v3_noncodex_browser_science_worker as protocol
from scripts import bosla_bsa415_browser_noncodex_author as controller
from tests.test_bsa415_noncodex_browser_author import FakeBrowser,job,response


class ModelSendAcrossCodeMergeTests(TestCase):
    def setUp(self):
        temp=TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.state=Path(temp.name)/"state"
        self.root=Path(temp.name)/"repo"
        self.root.mkdir()
        self.original=job(head="e"*40)
        self.current=job(head="f"*40)
        self.payload={"en":"Serway scalar and vector classification"}
        self.prompt=protocol.build_prompt(self.original,self.payload)

    def test_real_105_a106_write_ahead_reopened_on_new_main_no_new_send(self):
        # Identical original source, canonical task, 105 HMAC predecessors,
        # but a fresh Git maintenance merge changed current main HEAD.
        protocol.record_send_intent(self.state,self.original,self.prompt)
        malformed=('{"kind":"BOSLA_CODE_PROPOSAL",'
                   '"taskId":"'+self.original.task_id+'",'
                   '"files":[{"content":"return r"\\s+" "]}]}')
        browser=FakeBrowser(ready=True,reply=malformed)
        selected=protocol.original_unfinished_attempt(self.state,self.current)
        self.assertEqual(selected.identity,self.original.identity)
        result=controller._cycle(
            browser=browser,job=self.current,surface=self.payload,
            state=self.state,source_repo=self.root,send=True)
        self.assertEqual(result["status"],"BSA417_COMPLETED_MODEL_REPLY_REJECTED")
        self.assertTrue(result["resumedAcrossCodeMerge"])
        self.assertEqual(result["originalSendBaseHead"],self.original.base_head)
        self.assertTrue(result["replyConfirmed"])
        self.assertEqual(browser.send_count,0)
        self.assertEqual(browser.reconcile_count,1)
        self.assertEqual(protocol._read_json(protocol.attempt_path(
            self.state,self.original))["status"],"MODEL_REPLY_REJECTED")
        self.assertFalse(protocol.attempt_path(self.state,self.current).exists())
        again=controller._cycle(browser=browser,job=self.current,
                                surface=self.payload,state=self.state,
                                source_repo=self.root,send=True)
        self.assertEqual(again["status"],"BSA415_PREVIOUS_PROPOSAL_REVIEW_REQUIRED")
        self.assertEqual(browser.send_count,0)

    def test_unchanged_source_no_prior_journal_can_start_first_send(self):
        self.assertIsNone(protocol.original_unfinished_attempt(self.state,self.current))
        browser=FakeBrowser(ready=True,reply=response(self.current))
        result=controller._cycle(
            browser=browser,job=self.current,surface=self.payload,
            state=self.state,source_repo=self.root,send=True)
        self.assertEqual(result["status"],"BSA415_MODEL_PROPOSAL_QUARANTINED")
        self.assertEqual(browser.send_count,1)
        self.assertTrue(protocol.attempt_path(self.state,self.current).is_file())

    def test_conflicting_same_task_different_science_source_fails_closed(self):
        protocol.record_send_intent(self.state,self.original,self.prompt)
        different=protocol.SourceBoundJob(
            task_id=self.original.task_id,base_head=self.current.base_head,
            source_sha="a"*64,candidate_sha=self.original.candidate_sha,
            signed_count=105,activity_id=self.original.activity_id,
            kind=self.original.kind,surface_path=self.original.surface_path,
            surface_sha=self.original.surface_sha)
        with self.assertRaisesRegex(protocol.AuthorHold,"SOURCE_FINGERPRINT"):
            protocol.original_unfinished_attempt(self.state,different)

    def test_tampered_prior_model_journal_identity_fails_closed(self):
        protocol.record_send_intent(self.state,self.original,self.prompt)
        path=protocol.attempt_path(self.state,self.original)
        doc=protocol._read_json(path)
        doc["jobIdentity"]="9"*64
        path.write_text(json.dumps(doc),encoding="utf8")
        with self.assertRaisesRegex(protocol.AuthorHold,"TAMPERED_MODEL_SEND"):
            protocol.original_unfinished_attempt(self.state,self.current)

    def test_same_task_conflicting_duplicate_send_history_not_ignored(self):
        protocol.record_send_intent(self.state,self.original,self.prompt)
        another=job(head="1"*40)
        protocol.record_send_intent(self.state,another,protocol.build_prompt(another,self.payload))
        with self.assertRaisesRegex(protocol.AuthorHold,"DUPLICATE_SOURCE_TASK"):
            protocol.original_unfinished_attempt(self.state,self.current)

    def test_symlinked_prior_history_is_refused(self):
        protocol.record_send_intent(self.state,self.original,self.prompt)
        path=protocol.attempt_path(self.state,self.original)
        alias=self.state/("attempt-"+("9"*64)+".json")
        try:
            alias.symlink_to(path)
        except (OSError,NotImplementedError):
            self.skipTest("Windows symlinks unavailable")
        with self.assertRaises(protocol.AuthorHold):
            protocol.original_unfinished_attempt(self.state,self.current)

    def test_next_real_academic_admission_uses_new_task_not_old_journal(self):
        protocol.record_send_intent(self.state,self.original,self.prompt)
        next_job=job(count=106,task_id="2"*64,head="2"*40)
        self.assertIsNone(protocol.original_unfinished_attempt(self.state,next_job))


if __name__=="__main__":
    import unittest
    unittest.main()
