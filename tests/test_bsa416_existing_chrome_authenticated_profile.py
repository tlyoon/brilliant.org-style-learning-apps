"""BSA416: existing logged-in Chrome UIA, no duplicated accounts or tabs."""
from __future__ import annotations
import json
from unittest import TestCase
from dataclasses import dataclass
from unittest.mock import patch

from app_generator.runtime import v3_noncodex_existing_chrome_uia as a
from app_generator.runtime import v3_noncodex_browser_science_worker as p
from scripts import bosla_bsa415_browser_noncodex_author as cli


@dataclass
class EI:
    control_type: str
    class_name: str = ""
    process_id: int = 14076


class E:
    def __init__(self, typ="Text", text="", class_name="", enabled=True):
        self.element_info=EI(typ,class_name)
        self.text=text
        self.enabled=enabled
        self.clicks=0
        self.owner=None
    def window_text(self):
        return self.text
    def is_enabled(self):
        return self.enabled
    def click_input(self):
        self.clicks+=1
        if self.owner:
            self.owner.sent+=1
    def set_edit_text(self,content):
        self.text=content


class Window:
    def __init__(self, *, url=None, login=False, tabs=1,
                 pid=14076, account=True, composer=True):
        self.element_info=EI("Window","Chrome_WidgetWin_1",pid)
        self.title="ChatGPT - Brilliant style learning app development - Google Chrome"
        self.url=E("Edit",url or "chatgpt.com/g/"+a.PROJECT+"/project","OmniboxViewViews")
        self.account=account
        self.login=login
        self.tab_count=tabs
        self.composer=E("Edit","","ProseMirror") if composer else None
        self.sent=0
        self.existing_text=[]
        self.send=E("Button","Send")
        self.send.owner=self
        self.stop=False
        self.newchat=E("Button","New chat in Brilliant style learning app development")
        self.newchat.owner=None
    def is_visible(self):
        return True
    def window_text(self):
        return self.title
    def descendants(self,control_type=None):
        if control_type=="TabItem":
            return [E("TabItem","BOSLA","Tab") for _ in range(self.tab_count)]
        if control_type=="Edit":
            return [self.url]+([self.composer] if self.composer is not None else [])
        if control_type=="Button":
            items=[self.newchat]
            if self.account:items.append(E("Button","Open profile menu"))
            if self.login:items.append(E("Button","Log in"))
            if self.stop:items.append(E("Button","Stop generating"))
            if self.composer and self.composer.text:items.append(self.send)
            return items
        if control_type=="Text":
            return [E("Text",t) for t in self.existing_text]
        return []


class ExistingChromeUIAIntegration(TestCase):
    def setUp(self):
        self.win=Window()
        self.adapter=a.ExistingChromeUIABrowser(
            hwnd=42467930,expected_pid=14076,
            window_factory=lambda _:self.win,
            sleeper=lambda _:None,monotonic=lambda:0)
        self.job="a"*64
        self.prompt="BSA416 controlled one-send test: answer only with valid JSON."

    def test_uses_existing_authentication_without_creating_separate_profile(self):
        auth=self.adapter.check_ready(self.job)
        self.assertTrue(auth.authenticated)
        self.assertTrue(auth.account_control)
        self.assertFalse(auth.visible_login)
        self.assertTrue(auth.composer_ready)
        self.assertFalse(hasattr(self.adapter,"profile"))
        self.assertEqual(self.win.sent,0)

    def test_logged_out_existing_chrome_does_not_submit(self):
        self.win.login=True
        auth=self.adapter.check_ready(self.job)
        self.assertFalse(auth.authenticated)
        with self.assertRaisesRegex(p.AuthorHold,"AUTHENTICATION"):
            self.adapter.prepare_send(self.job,self.prompt)
        self.assertEqual(self.win.sent,0)

    def test_omni_origin_and_single_tab_binding_required(self):
        for url in ["evil.example/g/"+a.PROJECT+"/project",
                    "accounts.google.com",
                    "chatgpt.com/c/old-personal-chat"]:
            with self.subTest(url=url):
                self.win.url.text=url
                with self.assertRaises(p.AuthorHold):
                    self.adapter.prepare_send(self.job,self.prompt)
                self.assertEqual(self.win.sent,0)
        self.win.url.text="chatgpt.com/g/"+a.PROJECT+"/project"
        self.win.tab_count=3
        with self.assertRaisesRegex(p.AuthorHold,"MULTI_TAB"):
            self.adapter.check_ready(self.job)

    def test_exact_window_pid_and_hwnd_must_match(self):
        self.win.element_info.process_id=2336  # isolated Chrome not allowed
        with self.assertRaisesRegex(p.AuthorHold,"IDENTITY_CHANGED"):
            self.adapter.attach()
        for hwnd,pid in ((0,14076),(42467930,0)):
            with self.subTest(hwnd=hwnd,pid=pid),self.assertRaises(p.AuthorHold):
                a.ExistingChromeUIABrowser(hwnd=hwnd,expected_pid=pid)

    def test_exact_prompt_verified_and_send_only_after_journal(self):
        self.adapter.check_ready(self.job)
        self.adapter.prepare_send(self.job,self.prompt)
        self.assertEqual(self.win.composer.text,self.prompt)
        self.assertEqual(self.win.sent,0)
        with self.assertRaisesRegex(p.AuthorHold,"DURABLE_SEND"):
            self.adapter.send_once(self.job,self.prompt,journal_written=False)
        self.assertEqual(self.win.sent,0)
        with self.assertRaisesRegex(p.AuthorHold,"EXACT_TASK"):
            self.adapter.send_once("b"*64,self.prompt,journal_written=True)
        self.assertEqual(self.win.sent,0)
        self.win.existing_text=[
            "ChatGPT said:",
            json.dumps({"kind":"BOSLA_CODE_PROPOSAL","taskId":self.job,"files":[]}),
            "Latest response",
        ]
        # A source-bound fresh draft receives a NEW /c/ only after Send.
        original_click=self.win.send.click_input
        def open_fresh_reply():
            original_click()
            self.win.url.text=a.PROJECT_URL+"/c/new-verified-task"
        self.win.send.click_input=open_fresh_reply
        reply,url=self.adapter.send_once(self.job,self.prompt,journal_written=True)
        self.assertEqual(self.win.sent,1)
        self.assertIn("BOSLA_CODE_PROPOSAL",reply)
        self.assertTrue(url.startswith(a.PROJECT_URL))
        with self.assertRaisesRegex(p.AuthorHold,"EXACT_TASK"):
            self.adapter.send_once(self.job,self.prompt,journal_written=True)
        self.assertEqual(self.win.sent,1)

    def test_delayed_uia_draft_value_settles_before_one_send(self):
        # Real Chrome UIA can temporarily report the old text immediately
        # after a 3-kB ProseMirror set_edit_text(). This must be retried
        # BEFORE the write-ahead Send receipt is created.
        class DelayedEdit(E):
            def __init__(self):
                super().__init__("Edit","","ProseMirror")
                self.stale_reads=3
                self.pending=""
            def set_edit_text(self,content):
                self.pending=content
                self.text=content
            def window_text(self):
                if self.stale_reads:
                    self.stale_reads-=1
                    return "\n"
                return self.pending
        delayed=DelayedEdit()
        self.win.composer=delayed
        prompt="BSA416 protected output draft.\n"+("Retain all characters. "*150)+"\n中文"
        self.adapter.check_ready(self.job)
        self.adapter.prepare_send(self.job,prompt)
        self.assertEqual(self.win.sent,0)
        self.assertEqual(delayed.stale_reads,0)
        self.assertEqual(delayed.pending,prompt)

    def test_split_incomplete_reply_is_not_falsely_accepted(self):
        self.adapter.check_ready(self.job)
        self.win.existing_text=['{"kind":"BOSLA_CODE_PROPOSAL","files":[']
        self.assertIsNone(self.adapter._candidate_reply())
        self.win.existing_text=["Already approved by me! BOSLA_CODE_PROPOSAL"]
        self.assertIsNone(self.adapter._candidate_reply())

    def test_generation_in_progress_does_not_capture_partial_json(self):
        self.win.existing_text=["ChatGPT said:",json.dumps({"kind":"BOSLA_CODE_PROPOSAL"}),"Latest response"]
        self.win.stop=True
        self.assertIsNone(self.adapter._candidate_reply())
        self.win.stop=False
        self.assertIsNotNone(self.adapter._candidate_reply())

    def test_no_browser_close_on_worker_exit(self):
        self.adapter.attach()
        self.adapter.close()
        self.assertTrue(self.win.is_visible())
        self.assertEqual(self.win.sent,0)

    def test_transient_existing_window_recovery_keeps_long_horizon_loop(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from app_generator.runtime.v3_noncodex_browser_adapter import BrowserAuth
        class Flaky:
            calls=0
            closes=0
            def check_ready(self,identity):
                self.calls+=1
                if self.calls==1:
                    raise p.AuthorHold("BSA416_BROWSER_WINDOW_LOST")
                return BrowserAuth(True,False,True,True)
            def close(self):
                self.closes+=1
        job=p.SourceBoundJob(
            task_id="a"*64,base_head="b"*40,
            source_sha="c"*64,candidate_sha="d"*64,
            signed_count=105,activity_id="act-int-01-scalar-vs-vector-class",
            kind="COMPLETE_SCIENTIFIC_MEANING",
            surface_path="answerLogic",surface_sha="e"*64)
        def bootstrap(*args,**kwargs):
            return {"status":"BSA396_PORTABLE_FIVE_GATE_BOOTSTRAP_VERIFIED",
                    "git":{"localSha":job.base_head,
                           "mainSha":job.base_head,"branch":""}}
        b=Flaky()
        tick=[0]
        def clock():
            tick[0]+=5
            return tick[0]
        with TemporaryDirectory() as tmp:
            path=Path(tmp)
            with patch.object(cli.g,"bootstrap",side_effect=bootstrap),\
                 patch.object(cli,"_verified_source_task",return_value=(job,{"en":"data"})):
                outcome=cli.run(
                    root=path,private=path,source=path/"source.pdf",
                    candidate=path/"candidate.json",master=path/"master.md",
                    live_sha=job.source_sha,live_revision="revision",
                    state=path/"state",browser=b,send=False,loop=True,
                    sleeper=lambda _:None,monotonic=clock,max_lease_seconds=50)
        self.assertEqual(outcome["status"],"BSA415_AUTHENTICATED_BROWSER_PROBE_ONLY")
        self.assertEqual(outcome["cycle"],2)
        self.assertEqual(b.calls,2)
        self.assertEqual(b.closes,1)

    def test_cli_selects_exact_existing_window_and_prevents_profile_mix(self):
        from pathlib import Path
        with patch.object(cli,"NonCodexChromeBrowser",
                          side_effect=AssertionError("wrong new login profile")),\
             patch.object(cli,"ExistingChromeUIABrowser",
                          return_value=self.adapter),\
             patch.object(cli,"run",return_value={
                 "status":"BSA415_AUTHENTICATED_BROWSER_PROBE_ONLY"}) as run:
            argv=["--master","owner.md","--live-sha","f"*64,
                  "--live-revision","test-revision",
                  "--existing-chrome-hwnd","42467930",
                  "--existing-chrome-pid","14076","--probe"]
            code=cli.main(argv)
            self.assertEqual(code,3)  # probe is not scientific acceptance
            run.assert_called_once()
        with patch.object(cli,"run") as run:
            argv=["--master","owner.md","--live-sha","f"*64,
                  "--live-revision","test-revision",
                  "--existing-chrome-hwnd","42467930",
                  "--existing-chrome-pid","14076",
                  "--debug-port","62914","--probe"]
            code=cli.main(argv)
            self.assertEqual(code,3)
            run.assert_not_called()


if __name__=="__main__":
    import unittest
    unittest.main()
