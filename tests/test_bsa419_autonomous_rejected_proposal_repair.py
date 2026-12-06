"""BSA419: real prior A106 rejected answer triggers next bounded code repair."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
import json

from app_generator.runtime import v3_noncodex_browser_format_repair as f
from app_generator.runtime import v3_noncodex_browser_science_worker as p
from app_generator.runtime.v3_noncodex_existing_chrome_uia import ExistingChromeUIABrowser
from tests.test_bsa415_noncodex_browser_author import job
from tests.test_bsa416_existing_chrome_authenticated_profile import Window


class RepairBrowser:
    def __init__(self,url,reply=None):
        self.url=url;self.reply=reply;self.calls=0;self.sends=0
        self.prepared=False
        self.authenticated=True
    def attach(self):pass
    def _url(self):return self.url
    def _auth(self):
        class Auth:
            authenticated=True
        return Auth()
    def prepare_send(self,key,prompt,*,continue_url=None):
        assert continue_url is None or continue_url==self.url
        self.prepared=True
        self.prompt=prompt
    def send_once(self,key,prompt,*,journal_written,wait_seconds,reply_kind):
        assert self.prepared and journal_written and reply_kind=="format_repair"
        self.sends+=1
        if self.url.endswith("/project"):
            self.url=f.PROJECT+"repaired-chat-123"
        return self.reply,self.url
    def candidate_format_repair(self):
        self.calls+=1
        return self.reply


class AutonomousRejectionRecovery(TestCase):
    def setUp(self):
        temp=TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir=Path(temp.name)
        self.state=self.dir/"private"
        self.repo=self.dir/"repo";self.repo.mkdir()
        self.j=job(head="e"*40)
        self.next=job(head="f"*40)
        self.url=f.PROJECT+"6b157c7c-37d0-83ec-a69c-b5d21d38ce36"
        self.paths=(
          "app_generator/validation/bsa415_semantic_proof.py",
          "tests/test_bsa415_semantic_proof.py")
        self.original=(
          '{"kind":"BOSLA_CODE_PROPOSAL","files":['
          '{"path":"'+self.paths[0]+'","content":"def x():\\n return re.sub(r"\\s+", text)"},'
          '{"path":"'+self.paths[1]+'","content":"import unittest\\n"}]}'
        )
        p.record_send_intent(self.state,self.j,"original source-bound prompt")
        record=p.record_reply(
          self.state,self.j,self.original,self.repo,self.url)
        self.assertEqual(record["status"],"MODEL_REPLY_REJECTED")
        self.sha=record["modelReplySha256"]
        self.original_path=p.attempt_path(self.state,self.j)
        self.original_bytes=self.original_path.read_bytes()

    def _good_reply(self):
        return (
          "BOSLA_FILE_BEGIN "+self.paths[0]+"\n"
          "from fractions import Fraction\n"
          "def is_vector(name):\n"
          "    return name in ('momentum', 'velocity')\n"
          "BOSLA_FILE_END\n"
          "BOSLA_FILE_BEGIN "+self.paths[1]+"\n"
          "import unittest\n"
          "class TestScience(unittest.TestCase):\n"
          "    def test_scalar_vector(self):\n"
          "        self.assertNotEqual('mass', 'velocity')\n"
          "BOSLA_FILE_END\n"
        )

    def test_browser_format_repair_is_distinct_one_send_and_original_immutable(self):
        browser=RepairBrowser(self.url,self._good_reply())
        self.assertEqual(f.drive_repair_cycle(
            state=self.state,current=self.next,browser=browser,
            source_repo=self.repo,send=False)["status"],
            "BSA419_AUTHENTICATED_FORMAT_REPAIR_READY")
        report=f.drive_repair_cycle(
            state=self.state,current=self.next,browser=browser,
            source_repo=self.repo,send=True)
        self.assertEqual(report["status"],"BSA419_REPAIR_CODE_QUARANTINED")
        self.assertEqual(browser.sends,1)
        key=f.repair_id(self.j,self.sha)
        receipt=p._read_json(f.repair_path(self.state,key))
        self.assertEqual(receipt["status"],"REPAIR_CODE_QUARANTINED")
        quarantine=p._read_json(self.state/("quarantine-repair-"+key+".json"))
        self.assertFalse(quarantine["independentSourceVerified"])
        self.assertFalse(quarantine["scientificAcceptanceAdvanced"])
        self.assertEqual(len(quarantine["files"]),2)
        self.assertEqual(self.original_path.read_bytes(),self.original_bytes)
        after=f.drive_repair_cycle(
            state=self.state,current=self.next,browser=browser,
            source_repo=self.repo,send=True)
        self.assertEqual(after["status"],"BSA419_REPAIR_CODE_QUARANTINED")
        self.assertEqual(browser.sends,1)

    def test_unavailable_original_chat_uses_existing_signed_in_project(self):
        # ChatGPT can redirect the old conversation deep link back home.
        # The repair must start a fresh project chat and include the exact
        # original untrusted bytes; the old once-only journal is unchanged.
        project=f.PROJECT.rsplit("/c/",1)[0]+"/project"
        browser=RepairBrowser(project,self._good_reply())
        ready=f.drive_repair_cycle(
            state=self.state,current=self.next,browser=browser,
            source_repo=self.repo,send=False)
        self.assertEqual(ready["status"],"BSA419_AUTHENTICATED_FORMAT_REPAIR_READY")
        self.assertEqual(ready["repairMode"],"fresh_project")
        repaired=f.drive_repair_cycle(
            state=self.state,current=self.next,browser=browser,
            source_repo=self.repo,send=True)
        self.assertEqual(repaired["status"],"BSA419_REPAIR_CODE_QUARANTINED")
        self.assertEqual(browser.sends,1)
        self.assertIn("UNTRUSTED_PREVIOUS_MODEL_OUTPUT_START",browser.prompt)
        self.assertIn(self.original,browser.prompt)
        self.assertLess(len(browser.prompt.encode("utf8")),12_000)
        receipt=p._read_json(f.repair_path(self.state,repaired["repairIdentity"]))
        self.assertEqual(receipt["repairMode"],"fresh_project")
        self.assertEqual(self.original_path.read_bytes(),self.original_bytes)

    def test_uncertain_send_reconciles_same_reply_without_resend(self):
        browser=RepairBrowser(self.url,None)
        first=f.drive_repair_cycle(
            state=self.state,current=self.next,browser=browser,
            source_repo=self.repo,send=True)
        self.assertEqual(first["status"],"BSA419_REPAIR_OUTCOME_UNCERTAIN")
        self.assertEqual(browser.sends,1)
        browser.reply=self._good_reply()
        second=f.drive_repair_cycle(
            state=self.state,current=self.next,browser=browser,
            source_repo=self.repo,send=True)
        self.assertEqual(second["status"],"BSA419_REPAIR_CODE_QUARANTINED")
        self.assertEqual(browser.sends,1)

    def test_model_invalid_source_code_holds_and_never_auto_signs(self):
        bad=self._good_reply().replace(
            "return name in ('momentum', 'velocity')",
            "return r\"this is broken")
        browser=RepairBrowser(self.url,bad)
        r=f.drive_repair_cycle(state=self.state,current=self.next,
                               browser=browser,source_repo=self.repo,send=True)
        self.assertEqual(r["status"],"BSA419_REPAIR_MODEL_CODE_REJECTED")
        self.assertEqual(browser.sends,1)
        self.assertFalse(r["academicAcceptanceAdvanced"])

    def test_no_signed_task_source_change_can_repair_with_old_journal(self):
        changed=p.SourceBoundJob(
            task_id=self.next.task_id,base_head=self.next.base_head,
            source_sha="1"*64,candidate_sha=self.next.candidate_sha,
            signed_count=self.next.signed_count,activity_id=self.next.activity_id,
            kind=self.next.kind,surface_path=self.next.surface_path,
            surface_sha=self.next.surface_sha)
        browser=RepairBrowser(self.url,self._good_reply())
        with self.assertRaisesRegex(p.AuthorHold,"SOURCE_FINGERPRINT"):
            f.drive_repair_cycle(state=self.state,current=changed,
                                 browser=browser,source_repo=self.repo,send=True)
        self.assertEqual(browser.sends,0)

    def test_no_foreign_chat_or_account_without_model_send(self):
        browser=RepairBrowser(self.url.replace("/c/","/project/"),self._good_reply())
        r=f.drive_repair_cycle(state=self.state,current=self.next,
                               browser=browser,source_repo=self.repo,send=True)
        self.assertEqual(r["status"],"BSA419_AUTHENTICATED_ORIGINAL_CHAT_REQUIRED")
        self.assertEqual(browser.sends,0)

    def test_no_replay_if_raw_response_missing(self):
        f.original_reply_path(self.state,self.sha).unlink()
        browser=RepairBrowser(self.url,self._good_reply())
        with self.assertRaisesRegex(p.AuthorHold,"ORIGINAL_MODEL_RESPONSE_NOT_UNIQUE"):
            f.drive_repair_cycle(state=self.state,current=self.next,
                                 browser=browser,source_repo=self.repo,send=True)
        self.assertEqual(browser.sends,0)

    def test_malicious_filename_in_rejected_answer_is_not_followed(self):
        x=self.original.replace(
            self.paths[0],"app_generator/validation/../../steal.py")
        with self.assertRaisesRegex(p.AuthorHold,"UNSAFE_MODEL_PATH"):
            f.source_paths(x)

    def test_file_delimiter_and_syntax_fault_injection(self):
        for bad in (
            self._good_reply().replace("BOSLA_FILE_END","",1),
            self._good_reply().replace(self.paths[1],"tests/other.py"),
            "Some commentary\n"+self._good_reply(),
            self._good_reply().replace("def is_vector(name):","def ("),
        ):
            with self.subTest(code=bad[:80]),self.assertRaises(p.AuthorHold):
                f.extract_repaired_files(
                    bad,original=self.j,expected_paths=self.paths,repo=self.repo)

    def test_existing_chrome_last_assistant_only_format_repair(self):
        w=Window()
        b=ExistingChromeUIABrowser(
            hwnd=42467930,expected_pid=14076,
            window_factory=lambda _:w,sleeper=lambda _:None,monotonic=lambda:0)
        w.existing_text=["You said:","BOSLA_FILE_BEGIN wrong",
                         "ChatGPT said:",self._good_reply(),
                         "Latest response","Response complete"]
        self.assertEqual(b.candidate_format_repair(),self._good_reply().strip())
        w.stop=True
        self.assertIsNone(b.candidate_format_repair())
        w.stop=False
        w.existing_text=["ChatGPT said:","old malformed JSON","Latest response"]
        self.assertIsNone(b.candidate_format_repair())

    def test_normal_bsa415_loop_dispatches_format_repair_after_actual_rejection(self):
        from unittest.mock import patch
        from scripts import bosla_bsa415_browser_noncodex_author as driver
        from tests.test_bsa415_noncodex_browser_author import FakeBrowser
        model_reply="Malformed model output, not valid JSON"
        prior=p.SourceBoundJob(
            task_id=self.j.task_id,base_head=self.j.base_head,
            source_sha=self.j.source_sha,candidate_sha=self.j.candidate_sha,
            signed_count=self.j.signed_count,activity_id=self.j.activity_id,
            kind=self.j.kind,surface_path=self.j.surface_path,
            surface_sha=self.j.surface_sha)
        state=self.dir/"integration"
        browser=FakeBrowser(ready=True,reply=model_reply)
        def boot(*args,**kwargs):
            return {"status":"BSA396_PORTABLE_FIVE_GATE_BOOTSTRAP_VERIFIED",
                    "git":{"localSha":prior.base_head,
                           "mainSha":prior.base_head,"branch":""}}
        dispatched=[]
        def repair_dispatch(**kwargs):
            dispatched.append(kwargs["current"].task_id)
            return {"status":"BSA419_REPAIR_CODE_QUARANTINED",
                    "independentlySignedBefore":105,
                    "academicAcceptanceAdvanced":False}
        with patch.object(driver.g,"bootstrap",side_effect=boot),\
             patch.object(driver,"_verified_source_task",
                          return_value=(prior,{"en":"source"})),\
             patch.object(driver.format_repair,"drive_repair_cycle",
                          side_effect=repair_dispatch):
            out=driver.run(
                root=self.repo,private=self.dir,source=self.dir/"s.pdf",
                candidate=self.dir/"f.json",master=self.dir/"master.md",
                live_sha=prior.source_sha,live_revision="revision",
                state=state,browser=browser,
                send=True,loop=True,sleeper=lambda _:None)
        self.assertEqual(out["status"],"BSA419_REPAIR_CODE_QUARANTINED")
        self.assertEqual(dispatched,[prior.task_id])
        self.assertEqual(browser.send_count,1)  # original once only
        self.assertEqual(p._read_json(p.attempt_path(state,prior))["status"],
                         "MODEL_REPLY_REJECTED")

    def test_unrelated_chrome_conversation_never_auto_replaced(self):
        from app_generator.runtime.v3_noncodex_browser_science_worker import AuthorHold
        w=Window(url="chatgpt.com/c/another-private-chat")
        b=ExistingChromeUIABrowser(
            hwnd=42467930,expected_pid=14076,
            window_factory=lambda _:w,sleeper=lambda _:None,monotonic=lambda:0)
        with self.assertRaisesRegex(AuthorHold,"NO_NAVIGATION_FROM_UNRELATED_CHAT"):
            b.ensure_original_repair_conversation(self.url)
        self.assertEqual(w.url.text,"chatgpt.com/c/another-private-chat")

    def test_unsent_draft_on_home_page_must_be_preserved(self):
        w=Window(url="chatgpt.com")
        w.composer.text="User has an unsent unrelated message"
        b=ExistingChromeUIABrowser(
            hwnd=42467930,expected_pid=14076,
            window_factory=lambda _:w,sleeper=lambda _:None,monotonic=lambda:0)
        with self.assertRaisesRegex(p.AuthorHold,"UNSENT_USER_DRAFT"):
            b.ensure_original_repair_conversation(self.url)
        self.assertEqual(w.composer.text,"User has an unsent unrelated message")

    def test_repair_request_does_not_create_new_chrome_tab(self):
        w=Window(url=self.url)
        b=ExistingChromeUIABrowser(
            hwnd=42467930,expected_pid=14076,
            window_factory=lambda _:w,sleeper=lambda _:None,monotonic=lambda:0)
        b.prepare_send("a"*64,"repaired original code request",continue_url=self.url)
        self.assertEqual(w.tab_count,1)
        self.assertEqual(w.send.clicks,0)
        with self.assertRaisesRegex(p.AuthorHold,"CONVERSATION_NOT_ORIGINAL"):
            b.prepare_send("b"*64,"repaired original code request",
                           continue_url=self.url+"/foreign")

if __name__=="__main__":
    import unittest
    unittest.main()
