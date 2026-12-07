"""BSA417: live Chrome splits one model reply into hundreds of text fragments."""
from __future__ import annotations

from tempfile import TemporaryDirectory
from pathlib import Path
from unittest import TestCase

from app_generator.runtime import v3_noncodex_browser_science_worker as protocol
from app_generator.runtime.v3_noncodex_existing_chrome_uia import (
    ExistingChromeUIABrowser,
)
from tests.test_bsa415_noncodex_browser_author import job, response
from tests.test_bsa416_existing_chrome_authenticated_profile import Window


class FragmentedSourceBoundModelReplyTests(TestCase):
    def setUp(self):
        self.window=Window()
        self.browser=ExistingChromeUIABrowser(
            hwnd=42467930,expected_pid=14076,
            window_factory=lambda _:self.window,
            sleeper=lambda _:None,monotonic=lambda:0)
        self.j=job()

    def test_live_browser_syntax_highlight_fragments_reassemble_one_assistant_json(self):
        original=response(self.j)
        parts=[original[:11],original[11:43],original[43:101]]
        parts.extend(original[101+i:101+i+7]
                     for i in range(0,len(original)-101,7))
        self.window.existing_text=[
            "Project", "You said:",
            'Return JSON with BOSLA_CODE_PROPOSAL in user task prompt.',
            "ChatGPT said:",*parts,
            "Latest response","GPT-6","Medium","Response complete"]
        out=self.browser._candidate_reply()
        self.assertEqual(out,original)
        with TemporaryDirectory() as tmp:
            files,reply_sha=protocol.parse_untrusted_proposal(
                out,self.j,Path(tmp))
        self.assertEqual(len(files),2)
        self.assertEqual(len(reply_sha),64)

    def test_invalid_model_generated_json_is_recognized_as_completed_but_rejected(self):
        # Actual A106 model output contained unescaped quotes inside a Python
        # source string in files[].content. Do not mistake that for no reply.
        raw=('{"kind":"BOSLA_CODE_PROPOSAL",'
             '"taskId":"'+self.j.task_id+'",'
             '"files":[{"content":"return re.sub(r"\\s+", " ", text)"}]}')
        self.window.existing_text=["You said:","ChatGPT said:",
                                   raw[:120],raw[120:],"Latest response"]
        reply=self.browser._candidate_reply()
        self.assertEqual(reply,raw)
        with TemporaryDirectory() as tmp:
            with self.assertRaises(protocol.AuthorHold):
                protocol.parse_untrusted_proposal(reply,self.j,Path(tmp))

    def test_real_existing_write_ahead_reply_is_rejected_not_resent(self):
        from scripts import bosla_bsa415_browser_noncodex_author as driver
        from tests.test_bsa415_noncodex_browser_author import FakeBrowser
        with TemporaryDirectory() as tmp:
            state=Path(tmp)/"state"
            repo=Path(tmp)/"repository"
            repo.mkdir()
            protocol.record_send_intent(state,self.j,"Original A106 prompt")
            malformed=('{"kind":"BOSLA_CODE_PROPOSAL",'
                       '"taskId":"'+self.j.task_id+'",'
                       '"files":[{"content":"return r"\\s+" "]}]}')
            browser=FakeBrowser(ready=True,reply=malformed)
            outcome=driver._cycle(browser=browser,job=self.j,
                                  surface={"en":"source"},state=state,
                                  source_repo=repo,send=True)
            self.assertEqual(outcome["status"],
                             "BSA417_COMPLETED_MODEL_REPLY_REJECTED")
            self.assertTrue(outcome["replyConfirmed"])
            self.assertEqual(browser.send_count,0)
            stored=protocol._read_json(protocol.attempt_path(state,self.j))
            self.assertEqual(stored["status"],"MODEL_REPLY_REJECTED")
            again=driver._cycle(browser=browser,job=self.j,
                                surface={"en":"source"},state=state,
                                source_repo=repo,send=True)
            self.assertEqual(again["status"],
                             "BSA415_PREVIOUS_PROPOSAL_REVIEW_REQUIRED")
            self.assertEqual(browser.send_count,0)

    def test_source_prompt_marker_without_assistant_does_not_count_as_response(self):
        self.window.existing_text=["You said:","BOSLA_CODE_PROPOSAL",
                                   'A106 source task metadata']
        self.assertIsNone(self.browser._candidate_reply())

    def test_only_the_final_assistant_turn_is_evaluated(self):
        self.window.existing_text=[
            "ChatGPT said:",response(self.j),"Latest response",
            "You said:","Validate the JSON please",
            "ChatGPT said:","I cannot validate the proposed source",
            "Latest response"]
        # A fully completed later non-JSON assistant response must now be
        # recorded as an explicit untrusted rejection, NEVER mistaken for
        # the earlier valid proposal or a still-running ambiguous Send.
        reply=self.browser._candidate_reply()
        self.assertEqual(reply,"I cannot validate the proposed source")
        with TemporaryDirectory() as tmp:
            with self.assertRaises(protocol.AuthorHold):
                protocol.parse_untrusted_proposal(reply,self.j,Path(tmp))

    def test_streaming_partial_reply_is_not_replayed_or_promoted(self):
        self.window.stop=True
        self.window.existing_text=[
            "ChatGPT said:",response(self.j),"Latest response"]
        self.assertIsNone(self.browser._candidate_reply())

    def test_oversized_untrusted_assistant_output_is_quarantined_by_size(self):
        self.window.existing_text=[
            "ChatGPT said:",
            '{"kind":"BOSLA_CODE_PROPOSAL", "x":"'+("x"*125001)+'"}',
            "Latest response"]
        self.assertIsNone(self.browser._candidate_reply())

    def test_foreign_project_or_multi_tab_never_captures_model_content(self):
        self.window.existing_text=["ChatGPT said:",response(self.j)]
        self.window.url.text="https://chatgpt.com/c/unrelated-chat"
        with self.assertRaises(protocol.AuthorHold):
            self.browser._candidate_reply()
        self.window.url.text="chatgpt.com/g/g-p-6aaa9eee1a2c81918790af188ada29cf-brilliant-style-learning-app-development/project"
        self.window.tab_count=2
        with self.assertRaises(protocol.AuthorHold):
            self.browser._candidate_reply()


if __name__=="__main__":
    import unittest
    unittest.main()
