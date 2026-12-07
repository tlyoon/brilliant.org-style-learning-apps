"""BSA432 adversarial controls: clear only an exact journal-owned unsent draft.

These tests never send an AI request or rewrite private source. Real Dell
replay uses COPY of immutable actual BSA419 repair evidence, no Chrome write.
"""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import json
import os
import shutil

from app_generator.runtime import v3_noncodex_browser_science_worker as protocol
from app_generator.runtime.v3_noncodex_browser_format_repair import repair_id,repair_path
from app_generator.runtime.v3_noncodex_existing_chrome_uia import (
    ExistingChromeUIABrowser,PROJECT_URL)
from scripts import bosla_bsa415_browser_noncodex_author as author
from tests.test_bsa416_existing_chrome_authenticated_profile import Window


class ExactWorkerDraftOnly(TestCase):
    def setUp(self):
        self.chat=PROJECT_URL+"/c/original-source-repair"
        self.prompt="You are REPAIRING a previously generated source-bound " + (
            "valid Python model code with exact BOSLA_FILE_BEGIN and BOSLA_FILE_END. "*5)
        self.w=Window(url=self.chat)
        self.w.composer.text=self.prompt
        self.b=ExistingChromeUIABrowser(
            hwnd=42467930,expected_pid=14076,
            window_factory=lambda _:self.w,
            sleeper=lambda _:None,monotonic=lambda :0)
        self.sha=sha256(self.prompt.encode("utf8")).hexdigest()

    def clear(self,**kwargs):
        return self.b.clear_exact_worker_owned_repair_draft(
            conversation_url=kwargs.get("conversation_url",self.chat),
            repair_prompt=kwargs.get("repair_prompt",self.prompt),
            journal_prompt_sha256=kwargs.get("journal_prompt_sha256",self.sha))

    def test_only_exact_journaled_worker_prompt_is_cleared_without_send(self):
        self.assertTrue(self.clear())
        self.assertEqual(self.w.composer.text,"")
        self.assertEqual(self.w.sent,0)
        self.assertEqual(self.w.newchat.clicks,0)
        self.assertEqual(self.w.url.text,self.chat)

    def test_completed_clear_is_idempotent(self):
        self.assertTrue(self.clear())
        self.assertFalse(self.clear())
        self.assertEqual(self.w.sent,0)

    def test_modified_user_owned_draft_not_erased(self):
        self.w.composer.text+=" I wrote this private note."
        with self.assertRaisesRegex(protocol.AuthorHold,"UNSENT_USER_DRAFT_PRESERVED"):
            self.clear()
        self.assertIn("private note",self.w.composer.text)
        self.assertEqual(self.w.sent,0)

    def test_wrong_journal_hash_not_cleared(self):
        with self.assertRaisesRegex(protocol.AuthorHold,"UNVERIFIED_WORKER_PROMPT_SHA"):
            self.clear(journal_prompt_sha256="a"*64)
        self.assertEqual(self.w.composer.text,self.prompt)

    def test_wrong_or_foreign_conversation_never_cleared(self):
        with self.assertRaisesRegex(protocol.AuthorHold,"BROWSER_IDENTITY_CHANGED"):
            self.clear(conversation_url=PROJECT_URL+"/c/some-other-chat")
        self.assertEqual(self.w.composer.text,self.prompt)
        self.w.url.text="https://chatgpt.com/c/private-chat"
        with self.assertRaisesRegex(protocol.AuthorHold,"BROWSER_IDENTITY_CHANGED"):
            self.clear()
        self.assertEqual(self.w.composer.text,self.prompt)

    def test_active_generation_not_interrupted(self):
        self.w.stop=True
        with self.assertRaisesRegex(protocol.AuthorHold,"ACTIVE_REPAIR_MUST_NOT_BE_INTERRUPTED"):
            self.clear()
        self.assertEqual(self.w.composer.text,self.prompt)
        self.assertEqual(self.w.sent,0)

    def test_not_logged_in_is_protected(self):
        self.w.account=False
        with self.assertRaisesRegex(protocol.AuthorHold,"BROWSER_IDENTITY_CHANGED"):
            self.clear()
        self.assertEqual(self.w.composer.text,self.prompt)


class StartupRecoveryBeforeSourceQueue(TestCase):
    def test_worker_clears_old_own_draft_before_it_selects_new_source_task(self):
        order=[]
        class Browser:
            closed=False
            def close(self):
                self.closed=True
        b=Browser()
        from tests.test_bsa426_independent_lane_continuation import sample
        job=sample(999)
        bootstrap={
            "status":"BSA396_PORTABLE_FIVE_GATE_BOOTSTRAP_VERIFIED",
            "git":{"localSha":job.base_head,"mainSha":job.base_head,
                   "branch":""},
        }
        with TemporaryDirectory() as tmp:
            state=Path(tmp)
            with (patch.object(author.g,"bootstrap",return_value=bootstrap),
                  patch.object(author,"_reconcile_exact_old_worker_draft_on_launch",
                               side_effect=lambda *_:order.append("startup_reconcile")) as cleanup,
                  patch.object(author,"_verified_source_task",
                               side_effect=lambda **_:(
                                   order.append("source_selection") or
                                   (job,{"en":"verified data"}))) as select,
                  patch.object(author,"_cycle",return_value={
                      "status":"BSA432_TEST_WORKER_AFTER_SOURCE_SELECTION"}) as cycle):
                result=author.run(
                    root=state,private=state,source=state,candidate=state,
                    master=state,live_sha="c"*64,live_revision="tested",
                    state=state,browser=b,send=True,loop=True,
                    continue_independent_lanes=True,
                    monotonic=lambda :0.0,sleeper=lambda _:None)
        self.assertEqual(order,["startup_reconcile","source_selection"])
        self.assertEqual(result["status"],
                         "BSA432_TEST_WORKER_AFTER_SOURCE_SELECTION")
        self.assertEqual(cleanup.call_count,1)
        self.assertEqual(select.call_count,1)
        self.assertEqual(cycle.call_count,1)
        self.assertTrue(b.closed)

    def test_read_only_probe_never_clears_composer(self):
        from tests.test_bsa426_independent_lane_continuation import sample
        job=sample(998)
        bootstrap={
            "status":"BSA396_PORTABLE_FIVE_GATE_BOOTSTRAP_VERIFIED",
            "git":{"localSha":job.base_head,"mainSha":job.base_head,
                   "branch":""},
        }
        class Browser:
            def close(self):
                pass
        with TemporaryDirectory() as tmp:
            state=Path(tmp)
            with (patch.object(author.g,"bootstrap",return_value=bootstrap),
                  patch.object(author,"_reconcile_exact_old_worker_draft_on_launch") as cleanup,
                  patch.object(author,"_verified_source_task",
                               return_value=(job,{"en":"verified data"})),
                  patch.object(author,"_cycle",return_value={
                      "status":"BSA415_AUTHENTICATED_BROWSER_PROBE_ONLY"})):
                result=author.run(
                    root=state,private=state,source=state,candidate=state,
                    master=state,live_sha="c"*64,live_revision="tested",
                    state=state,browser=Browser(),send=False,loop=False,
                    continue_independent_lanes=True,
                    monotonic=lambda :0.0,sleeper=lambda _:None)
        cleanup.assert_not_called()
        self.assertEqual(result["status"],
                         "BSA415_AUTHENTICATED_BROWSER_PROBE_ONLY")


class LiveOwnerIncidentReplayOnly(TestCase):
    def test_actual_pending_bsa419_receipt_can_reconstruct_exact_draft(self):
        home=Path(os.environ.get("LOCALAPPDATA",""))/"Microvid"/"BoslaBSA415"
        original=home/"attempt-b91dbb2b533dc508d14f1c0fe90ed82d0892bd3cdbd5b68731160ffd644e11ec.json"
        repair_receipt=home/"format-repair-73dd732fb305743e899764d7994a2dce9c169c34efdac8142836f15546871698.json"
        if not all(p.is_file() for p in (original,repair_receipt)):
            self.skipTest("Real Dell immutable browser incident not in hosted CI")
        old=json.loads(original.read_text(encoding="utf8"))
        repair=json.loads(repair_receipt.read_text(encoding="utf8"))
        raw=home/("raw-unreviewed-"+old["modelReplySha256"][:16]+".txt")
        if not raw.is_file():
            # Historical filename prefix varies; find exact SHA archive once.
            candidates=[p for p in home.glob("raw-unreviewed-*.txt")
                        if sha256(p.read_bytes()).hexdigest()==old["modelReplySha256"]]
            if len(candidates)!=1:
                self.skipTest("Historic matching original untrusted archive unavailable")
            raw=candidates[0]
        fields=old["job"]
        job=protocol.SourceBoundJob(
            task_id=fields["taskId"],base_head=fields["baseHead"],
            source_sha=fields["originalSourceSha256"],
            candidate_sha=fields["frozenCandidateSha256"],
            signed_count=fields["independentlySignedCount"],
            activity_id=fields["activityId"],kind=fields["kind"],
            surface_path=fields["surfacePath"],
            surface_sha=fields["surfaceSha256"])
        with TemporaryDirectory() as holder:
            state=Path(holder)
            shutil.copyfile(original,protocol.attempt_path(state,job))
            shutil.copyfile(repair_receipt,repair_path(
                state,repair_id(job,old["modelReplySha256"])))
            shutil.copyfile(raw,state/raw.name)
            class Recorder:
                called=0
                def attach(self):
                    pass
                def _url(self):
                    return old["conversationUrl"]
                def clear_exact_worker_owned_repair_draft(
                        self,*,conversation_url,repair_prompt,
                        journal_prompt_sha256):
                    self.called+=1
                    assert conversation_url==old["conversationUrl"]
                    assert sha256(repair_prompt.encode()).hexdigest()==journal_prompt_sha256
                    assert journal_prompt_sha256==repair["promptSha256"]
                    return True
            fake=Recorder()
            evidence=author._reconcile_exact_old_worker_draft_on_launch(
                state,fake)
            self.assertEqual(fake.called,1)
            self.assertEqual(evidence["status"],
                             "BSA432_EXACT_WORKER_DRAFT_CLEARED_NO_REPLAY")
            self.assertTrue(evidence["originalRepairStillUncertain"])
            self.assertEqual(evidence["newModelSends"],0)
            self.assertEqual(evidence["newAcademicAdmissions"],0)
            self.assertEqual(protocol._read_json(repair_path(
                state,repair_id(job,old["modelReplySha256"])))["status"],
                             "REPAIR_OUTCOME_UNCERTAIN")


if __name__=="__main__":
    import unittest
    unittest.main()
