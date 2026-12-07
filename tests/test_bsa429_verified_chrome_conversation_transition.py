"""BSA429 regression: a new source task must use a NEW verified Chrome chat.

The real 7 Dec 2026 A106 hint0 repair and hints1 source-task attempt
inappropriately shared one /c/ URL. No source output, model reply or
technical quarantine may be relabelled as academic acceptance.
"""
from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
import json
import os
import shutil

from app_generator.runtime import v3_noncodex_browser_science_worker as protocol
from app_generator.runtime.v3_noncodex_existing_chrome_uia import (
    ExistingChromeUIABrowser, PROJECT_URL,
)
from scripts import bosla_bsa415_browser_noncodex_author as driver
from tests.test_bsa416_existing_chrome_authenticated_profile import Window
from tests.test_bsa426_independent_lane_continuation import sample, eligible


class NewProjectChatMustBeProved(TestCase):
    def setUp(self):
        self.old=PROJECT_URL + "/c/old-source-chat"
        self.w=Window(url=self.old)
        self.b=ExistingChromeUIABrowser(
            hwnd=42467930, expected_pid=14076,
            window_factory=lambda _: self.w, sleeper=lambda _: None,
            monotonic=lambda: 0.0)

    def test_click_without_navigation_fails_before_a_send(self):
        from unittest.mock import patch
        # The BSA430 fallback may be disallowed; this is still zero Sends.
        with patch.object(self.b,"_navigate_pinned_project_draft",
                          side_effect=protocol.AuthorHold(
                              "BSA430_FALLBACK_POLICY_DENIED")) as fallback:
            with self.assertRaisesRegex(protocol.AuthorHold,
                                        "BSA430_FALLBACK_POLICY_DENIED"):
                self.b.check_ready("a" * 64)
        fallback.assert_called_once_with(self.old)
        self.assertEqual(self.w.newchat.clicks, 1)
        self.assertEqual(self.w.send.clicks, 0)
        self.assertEqual(self.b._url(), self.old)

    def test_verified_empty_project_draft_succeeds(self):
        self.w.existing_text=["ChatGPT said:", "old untrusted response"]
        def navigate():
            self.w.newchat.clicks+=1
            self.w.url.text=PROJECT_URL + "/project"
            self.w.existing_text=[]
        self.w.newchat.click_input=navigate
        ready=self.b.check_ready("a" * 64)
        self.assertTrue(ready.authenticated)
        self.assertEqual(self.b._url(), PROJECT_URL + "/project")
        self.assertEqual(self.w.send.clicks, 0)
        self.b.prepare_send("a" * 64, "New source task with verified fresh chat.")
        self.assertEqual(self.w.send.clicks, 0)

    def test_old_response_cannot_survive_url_change(self):
        self.w.existing_text=["ChatGPT said:", "prior task answer", "Latest response"]
        def navigate():
            self.w.newchat.clicks+=1
            self.w.url.text=PROJECT_URL + "/project"
            # The old assistant DOM has not unloaded: never treat as fresh.
        self.w.newchat.click_input=navigate
        with self.assertRaisesRegex(protocol.AuthorHold,
                                    "BSA430_VERIFIED_PROJECT_DRAFT_UNAVAILABLE"):
            self.b.check_ready("b" * 64)
        self.assertEqual(self.w.send.clicks, 0)

    def test_wrong_new_conversation_is_not_a_clean_draft(self):
        def navigate():
            self.w.newchat.clicks+=1
            self.w.url.text=PROJECT_URL + "/c/another-existing-chat"
        self.w.newchat.click_input=navigate
        with self.assertRaisesRegex(protocol.AuthorHold,
                                    "BSA430_NEW_CHAT_UNTRUSTED_DESTINATION"):
            self.b.check_ready("b" * 64)
        self.assertEqual(self.w.send.clicks, 0)

    def test_in_progress_generation_and_user_draft_never_abandoned(self):
        self.w.stop=True
        with self.assertRaisesRegex(protocol.AuthorHold,
                                    "BSA429_NEW_CHAT_PREVIOUS_REPLY_STILL_GENERATING"):
            self.b.check_ready("c" * 64)
        self.assertEqual(self.w.newchat.clicks, 0)
        self.w.stop=False
        self.w.composer.text="unsent user-owned draft"
        with self.assertRaisesRegex(protocol.AuthorHold,
                                    "BSA429_NEW_CHAT_UNSENT_USER_DRAFT"):
            self.b.check_ready("c" * 64)
        self.assertEqual(self.w.composer.text, "unsent user-owned draft")
        self.assertEqual(self.w.newchat.clicks, 0)

    def test_project_draft_with_leftover_assistant_is_rejected_before_send(self):
        self.w.url.text=PROJECT_URL + "/project"
        self.w.existing_text=["ChatGPT said:", "stale assistant answer",
                              "Latest response"]
        with self.assertRaisesRegex(protocol.AuthorHold,
                                    "BSA429_SOURCE_TASK_CHAT_NOT_FRESH"):
            self.b.prepare_send("a"*64,"Source-task prompt must be private.")
        self.assertEqual(self.w.send.clicks,0)

    def test_json_send_does_not_claim_old_reply_until_new_chat_url_exists(self):
        self.w.url.text=PROJECT_URL + "/project"
        tick=[0]
        def clock():
            tick[0]+=1
            return tick[0]
        b=ExistingChromeUIABrowser(
            hwnd=42467930,expected_pid=14076,
            window_factory=lambda _:self.w,sleeper=lambda _:None,
            monotonic=clock)
        prompt="Source-bound task must use a new conversation ID."
        b.prepare_send("a"*64,prompt)
        self.w.existing_text=[
            "ChatGPT said:",
            '{"kind":"BOSLA_CODE_PROPOSAL","taskId":"stale"}',
            "Latest response"]
        reply,url=b.send_once("a"*64,prompt,journal_written=True,
                              wait_seconds=4)
        self.assertIsNone(reply)
        self.assertEqual(url,PROJECT_URL+"/project")
        self.assertEqual(self.w.sent,1)
        with self.assertRaisesRegex(protocol.AuthorHold,
                                    "SEND_NOT_PREPARED_FOR_EXACT_TASK"):
            b.send_once("a"*64,prompt,journal_written=True,
                        wait_seconds=4)
        self.assertEqual(self.w.sent,1)

    def test_generating_predecessor_is_transient_in_real_worker_loop(self):
        from unittest.mock import patch
        from tests.test_bsa426_independent_lane_continuation import sample
        j=sample(608)
        class Browser:
            closed=False
            def close(self):
                self.closed=True
        browser=Browser()
        with TemporaryDirectory() as holder:
            root=Path(holder)
            bootstrap={
                "status":"BSA396_PORTABLE_FIVE_GATE_BOOTSTRAP_VERIFIED",
                "git":{"localSha":j.base_head,"mainSha":j.base_head,"branch":""}
            }
            with (patch.object(driver.g,"bootstrap",return_value=bootstrap),
                  patch.object(driver,"_verified_source_task",
                               return_value=(j,{"en":"source"})),
                  patch.object(driver,"_cycle",side_effect=[
                    protocol.AuthorHold(
                        "BSA429_NEW_CHAT_PREVIOUS_REPLY_STILL_GENERATING"),
                    {"status":"BSA429_TEST_NEXT_STAGE_EXECUTED"}]) as cycle):
                report=driver.run(
                    root=root,private=root,source=root,candidate=root,
                    master=root,live_sha=j.source_sha,live_revision="tested",
                    state=root/"state",browser=browser,
                    send=True,loop=True,sleeper=lambda _:None,
                    monotonic=lambda:0)
        self.assertEqual(cycle.call_count,2)
        self.assertEqual(report["status"],"BSA429_TEST_NEXT_STAGE_EXECUTED")
        self.assertTrue(browser.closed)



class CrossTaskBrowserConversationIdentity(TestCase):
    def setUp(self):
        holder=TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.state=Path(holder.name) / "state"
        self.state.mkdir()
        self.first,self.second,self.third=sample(201),sample(202),sample(203)
        self.same_chat=PROJECT_URL + "/c/reused-chat"

    def reject(self,job,url=None):
        protocol.record_send_intent(self.state,job,"source-bound prompt")
        out=protocol.record_reply(
            self.state,job,"Untrusted malformed model reply: "+job.task_id,
            self.state,url or self.same_chat)
        self.assertEqual(out["status"],"MODEL_REPLY_REJECTED")
        self.assertTrue(out["replyConfirmed"])
        return out

    def test_proved_cross_task_chat_collision_is_durable_nonacademic_quarantine(self):
        self.reject(self.first)
        self.reject(self.second)
        second_path=protocol.attempt_path(self.state,self.second)
        original=second_path.read_bytes()
        self.assertEqual(
            driver._terminal_model_lane(self.state,self.second),
            "BSA429_CROSS_TASK_CHROME_CONVERSATION_QUARANTINED")
        self.assertIsNone(driver._terminal_model_lane(self.state,self.first))
        proof_path=self.state / ("conversation-collision-"+self.second.identity+".json")
        receipt=json.loads(proof_path.read_text(encoding="utf8"))
        self.assertEqual(receipt["previousTaskId"],self.first.task_id)
        self.assertEqual(receipt["laterTaskId"],self.second.task_id)
        self.assertTrue(receipt["noDuplicateSend"])
        self.assertFalse(receipt["academicAcceptanceAdvanced"])
        self.assertEqual(receipt["newAcademicAdmissions"],0)
        self.assertFalse(receipt["publicationAuthorized"])
        self.assertEqual(second_path.read_bytes(),original)
        self.assertEqual(driver._terminal_model_lane(self.state,self.second),
                         "BSA429_CROSS_TASK_CHROME_CONVERSATION_QUARANTINED")

    def test_selector_moves_past_collided_task_without_new_signatures(self):
        self.reject(self.first)
        self.reject(self.second)
        self.assertEqual(driver._terminal_model_lane(
            self.state,self.second),
            "BSA429_CROSS_TASK_CHROME_CONVERSATION_QUARANTINED")
        queue=eligible(self.first,self.second,self.third)
        # The first proposal remains queued until its separate repair ends.
        key=driver.format_repair.repair_id(
            self.first,
            protocol._read_json(protocol.attempt_path(self.state,self.first))[
                "modelReplySha256"])
        protocol._atomic_json(
            driver.format_repair.repair_path(self.state,key),{
                "repairIdentity":key,"originalIdentity":self.first.identity,
                "originalReplySha256":protocol._read_json(
                    protocol.attempt_path(self.state,self.first))["modelReplySha256"],
                "originalJob":self.first.as_dict(),
                "status":"REPAIR_MODEL_CODE_REJECTED"})
        selected=driver._select_independent_lane(
            queue=queue,state=self.state,head=self.first.base_head,
            source_sha=self.first.source_sha,
            candidate_sha=self.first.candidate_sha)
        self.assertEqual(selected.task_id,self.third.task_id)
        disposition=protocol._read_json(self.state/"lane-disposition.json")
        self.assertEqual(len(disposition["technicalOrReviewHolds"]),2)
        self.assertEqual(disposition["newAcademicAdmissions"],0)

    def test_distinct_conversations_do_not_create_false_collision(self):
        self.reject(self.first)
        self.reject(self.second,PROJECT_URL+"/c/genuine-second-chat")
        self.assertIsNone(driver._terminal_model_lane(self.state,self.second))
        self.assertFalse(list(self.state.glob("conversation-collision-*.json")))

    def test_tampered_source_bound_prior_attempt_blocks_quarantine(self):
        self.reject(self.first)
        self.reject(self.second)
        previous_path=protocol.attempt_path(self.state,self.first)
        corrupted=protocol._read_json(previous_path)
        corrupted["jobIdentity"]="f"*64
        protocol._atomic_json(previous_path,corrupted)
        with self.assertRaisesRegex(protocol.AuthorHold,
                                    "BSA429_COLLISION_ATTEMPT_OR_SOURCE_TAMPERED"):
            driver._terminal_model_lane(self.state,self.second)

    def test_reused_chat_uncertain_send_is_not_skipped(self):
        self.reject(self.first)
        protocol.record_send_intent(self.state,self.second,"new source task prompt")
        # This newly sent request is still ambiguous: no fabricated finish.
        current=protocol._read_json(protocol.attempt_path(self.state,self.second))
        current["conversationUrl"]=self.same_chat
        protocol._atomic_json(protocol.attempt_path(self.state,self.second),current)
        self.assertIsNone(driver._terminal_model_lane(self.state,self.second))


class RealDellIncidentEvidence(TestCase):
    def test_replay_original_a106_hint0_and_hint1_colliding_journals(self):
        home=Path(os.environ.get("LOCALAPPDATA",""))/"Microvid"/"BoslaBSA415"
        names=[
            "attempt-057c663c587881eef253ac6fbb18069e9c77383bd29131c4c1f8fa21f5cb84e0.json",
            "attempt-d1a08c501fca31277ce2420d5fe6ad7cbf6c0b8e757bbce9a6b7475661b93fac.json",
        ]
        if not all((home/name).is_file() for name in names):
            self.skipTest("Original private Dell UI incident evidence not on hosted CI")
        with TemporaryDirectory() as holder:
            stage=Path(holder)
            for name in names:
                shutil.copyfile(home/name,stage/name)
            later=protocol._read_json(stage/names[1])["job"]
            job=protocol.SourceBoundJob(
                task_id=later["taskId"],base_head=later["baseHead"],
                source_sha=later["originalSourceSha256"],
                candidate_sha=later["frozenCandidateSha256"],
                signed_count=later["independentlySignedCount"],
                activity_id=later["activityId"],kind=later["kind"],
                surface_path=later["surfacePath"],
                surface_sha=later["surfaceSha256"])
            self.assertEqual(
                driver._terminal_model_lane(stage,job),
                "BSA429_CROSS_TASK_CHROME_CONVERSATION_QUARANTINED")
            result=protocol._read_json(
                stage/("conversation-collision-"+job.identity+".json"))
            self.assertEqual(result["independentlySignedBefore"],106)
            self.assertTrue(result["noDuplicateSend"])


if __name__=="__main__":
    import unittest
    unittest.main()
