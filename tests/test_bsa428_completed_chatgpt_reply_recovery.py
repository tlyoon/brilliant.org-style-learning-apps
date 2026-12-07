"""BSA428 fault injection: Chrome UI labels vs model's actual completed output."""
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from app_generator.runtime import v3_noncodex_browser_science_worker as protocol
from app_generator.runtime import v3_noncodex_browser_format_repair as repair
from app_generator.runtime.v3_noncodex_existing_chrome_uia import (
    ExistingChromeUIABrowser,
)
from scripts import bosla_bsa415_browser_noncodex_author as driver
from tests.test_bsa415_noncodex_browser_author import job,response
from tests.test_bsa416_existing_chrome_authenticated_profile import Window


class CompletedUntrustedAssistantResponse(unittest.TestCase):
    def setUp(self):
        self.win=Window()
        self.browser=ExistingChromeUIABrowser(
            hwnd=42467930,expected_pid=14076,
            window_factory=lambda _:self.win,
            sleeper=lambda _:None,monotonic=lambda:0)
        self.j=job()

    def _reply_nodes(self,body,*,language="JSON",disclaimer=True):
        values=["You said:","Sourced task instructions","ChatGPT said:"]
        if language is not None:values.append(language)
        values.extend([body[:37],body[37:]])
        if disclaimer:values.append("ChatGPT can make mistakes. Check important info.")
        values.extend(["Latest response","Response complete"])
        self.win.existing_text=values

    def test_real_chrome_json_language_label_and_disclaimer_are_not_model_bytes(self):
        expected=response(self.j)
        self._reply_nodes(expected)
        actual=self.browser._candidate_reply()
        self.assertEqual(actual,expected)
        with TemporaryDirectory() as temp:
            files,reply_hash=protocol.parse_untrusted_proposal(
                actual,self.j,Path(temp))
        self.assertEqual(len(files),2)
        self.assertEqual(len(reply_hash),64)

    def test_restarted_uncertain_send_is_promoted_only_to_quarantined_proposal(self):
        expected=response(self.j)
        self._reply_nodes(expected)
        with TemporaryDirectory() as temp:
            state=Path(temp)/"state"
            repo=Path(temp)/"repo";repo.mkdir()
            protocol.record_send_intent(state,self.j,"source-bound draft")
            result=driver._cycle(browser=self.browser,job=self.j,
                                 surface={"en":"source"},state=state,
                                 source_repo=repo,send=True)
            self.assertEqual(result["status"],"BSA415_MODEL_PROPOSAL_QUARANTINED")
            self.assertTrue(result["replyConfirmed"])
            self.assertEqual(self.win.sent,0)
            journal=protocol._read_json(protocol.attempt_path(state,self.j))
            self.assertEqual(journal["status"],"PROPOSAL_QUARANTINED")
            self.assertFalse(journal["academicAcceptanceAdvanced"])
            repeat=driver._cycle(browser=self.browser,job=self.j,
                                  surface={"en":"source"},state=state,
                                  source_repo=repo,send=True)
            self.assertEqual(repeat["status"],
                             "BSA415_PREVIOUS_PROPOSAL_REVIEW_REQUIRED")
            self.assertEqual(self.win.sent,0)

    def test_completed_model_prose_is_rejected_not_an_ambiguous_send(self):
        reply="I cannot produce the requested JSON with Python and tests, and this is a completed answer."
        self._reply_nodes(reply,language=None)
        actual=self.browser._candidate_reply()
        self.assertEqual(actual,reply)
        with TemporaryDirectory() as temp:
            state=Path(temp)/"state"
            repo=Path(temp)/"repo";repo.mkdir()
            protocol.record_send_intent(state,self.j,"source-bound draft")
            outcome=driver._cycle(browser=self.browser,job=self.j,
                                  surface={"en":"source"},state=state,
                                  source_repo=repo,send=True)
            self.assertEqual(outcome["status"],"BSA417_COMPLETED_MODEL_REPLY_REJECTED")
            record=protocol._read_json(protocol.attempt_path(state,self.j))
            self.assertEqual(record["status"],"MODEL_REPLY_REJECTED")
            self.assertTrue(record["replyConfirmed"])
            self.assertFalse(record["academicAcceptanceAdvanced"])
            self.assertEqual(self.win.sent,0)

    def test_only_last_completed_assistant_is_considered(self):
        self.win.existing_text=[
            "ChatGPT said:",response(self.j),"Latest response",
            "You said:","Check your previous code",
            "ChatGPT said:","Wrong prose response, not a model proposal",
            "Latest response"]
        out=self.browser._candidate_reply()
        self.assertEqual(out,"Wrong prose response, not a model proposal")
        with TemporaryDirectory() as temp:
            with self.assertRaises(protocol.AuthorHold):
                protocol.parse_untrusted_proposal(out,self.j,Path(temp))

    def test_incomplete_stream_and_untrusted_source_are_not_promoted(self):
        self.win.existing_text=["ChatGPT said:","JSON","{\\\"kind\\\":","partial"]
        self.assertIsNone(self.browser._candidate_reply())
        self.win.existing_text=["ChatGPT said:",response(self.j),"Latest response"]
        self.win.stop=True
        self.assertIsNone(self.browser._candidate_reply())
        self.win.stop=False
        self.win.url.text="https://chatgpt.com/c/untrusted"
        with self.assertRaises(protocol.AuthorHold):
            self.browser._candidate_reply()
        self.win.url.text="chatgpt.com/g/g-p-6aaa9eee1a2c81918790af188ada29cf-brilliant-style-learning-app-development/project"
        self.win.tab_count=2
        with self.assertRaises(protocol.AuthorHold):
            self.browser._candidate_reply()

    def test_repair_in_original_chat_requires_new_second_assistant(self):
        self.browser.set_repair_mode("original_chat")
        old="Old malformed original proposal without required file delimiter"
        self.win.existing_text=["ChatGPT said:",old,"Latest response"]
        self.assertIsNone(self.browser.candidate_format_repair())
        bad="This is an unsuccessful completed repair response without the required BOSLA file blocks."
        self.win.existing_text=[
            "ChatGPT said:",old,"Latest response",
            "You said:","One-time source-bound repair request",
            "ChatGPT said:","Python",bad,
            "ChatGPT can make mistakes. Check important info.","Latest response"]
        self.assertEqual(self.browser.candidate_format_repair(),bad)

    def test_fresh_project_repair_uses_one_new_completed_assistant(self):
        bad="Fresh ChatGPT project repair reply is completed but missing required source blocks entirely."
        self.win.existing_text=[
            "You said:","One-time fresh project repair prompt",
            "ChatGPT said:","Python",bad,
            "ChatGPT can make mistakes. Check important info.","Latest response"]
        self.assertIsNone(self.browser.candidate_format_repair())
        self.browser.set_repair_mode("fresh_project")
        self.assertEqual(self.browser.candidate_format_repair(),bad)

    def test_invalid_repair_mode_and_streaming_repair_fail_closed(self):
        with self.assertRaisesRegex(protocol.AuthorHold,"REPAIR_MODE"):
            self.browser.set_repair_mode("just_any_old_chat")
        self.browser.set_repair_mode("original_chat")
        self.win.existing_text=[
            "ChatGPT said:","old malformed","Latest response",
            "ChatGPT said:","partial follow-up not complete"]
        self.assertIsNone(self.browser.candidate_format_repair())
        self.win.existing_text=[
            "ChatGPT said:","old malformed","Latest response",
            "ChatGPT said:","Python","x"*125002,"Latest response"]
        self.assertIsNone(self.browser.candidate_format_repair())

    def test_repair_mode_reset_on_worker_close(self):
        self.browser.set_repair_mode("fresh_project")
        self.browser.close()
        self.assertIsNone(self.browser._repair_mode)


if __name__=="__main__":
    unittest.main()
