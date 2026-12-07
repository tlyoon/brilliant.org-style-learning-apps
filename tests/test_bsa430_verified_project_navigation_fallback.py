"""BSA430: checked new-chat button failure recovers via exact project address.

The actual Dell-115 single-tab authenticated Chrome stayed on old /c/ after a
"New chat" UIA click, but direct navigation to the pinned Bosla /project
route succeeded. A loaded composer took longer to appear than the URL.
Never navigate or Send while generation/drafts are active.
"""
from unittest import TestCase
from unittest.mock import patch
import sys
import types

from app_generator.runtime import v3_noncodex_existing_chrome_uia as ui
from app_generator.runtime.v3_noncodex_browser_science_worker import AuthorHold
from tests.test_bsa416_existing_chrome_authenticated_profile import Window


class VerifiedOwnerProjectNavigation(TestCase):
    def setUp(self):
        self.old=ui.PROJECT_URL+"/c/genuine-prior-automation-chat"
        self.w=Window(url=self.old)
        self.w.url.set_focus=lambda :None
        self.sends=[]
        self.keyboard=types.ModuleType("pywinauto.keyboard")
        self.keyboard.send_keys=lambda key: self.sends.append(key)
        self.packed=types.ModuleType("pywinauto")
        self.packed.keyboard=self.keyboard
        self.b=ui.ExistingChromeUIABrowser(
            hwnd=42467930,expected_pid=14076,
            window_factory=lambda _:self.w,
            sleeper=lambda _:None,monotonic=lambda :0)

    def _fake_enter(self):
        return patch.dict(
            sys.modules,{"pywinauto":self.packed,
                         "pywinauto.keyboard":self.keyboard})

    def test_real_button_failure_falls_back_to_exact_signed_in_bosla_draft(self):
        with self._fake_enter():
            self.assertTrue(self.b.check_ready("a"*64).authenticated)
        self.assertEqual(self.w.newchat.clicks,1)
        self.assertEqual(self.w.url.text,ui.PROJECT_URL+"/project")
        self.assertEqual(self.sends,["{ENTER}"])
        self.assertEqual(self.w.sent,0)
        self.assertEqual(self.w.composer.text,"")
        self.assertEqual(self.w.tab_count,1)

    def test_loading_url_without_profile_or_composer_cannot_pass_early(self):
        ticks=[0]
        def click_then_load():
            self.w.newchat.clicks+=1
            self.w.url.text=ui.PROJECT_URL+"/project"
            self.w.account=False
        def sleeper(_):
            ticks[0]+=1
            if ticks[0]>=9:
                self.w.account=True
        self.w.newchat.click_input=click_then_load
        self.b._sleeper=sleeper
        self.assertTrue(self.b.check_ready("a"*64).authenticated)
        self.assertGreaterEqual(ticks[0],9)
        self.assertEqual(self.sends,[])
        self.assertEqual(self.w.sent,0)

    def test_not_loaded_project_page_stops_with_no_send(self):
        self.w.account=False
        with self.assertRaisesRegex(AuthorHold,
                                    "BSA429_NEW_CHAT_PREDECESSOR_NOT_VERIFIED|"
                                    "BSA430_FALLBACK_ORIGINAL_CHAT_CHANGED"):
            self.b._new_project_chat()
        self.assertEqual(self.sends,[])
        self.assertEqual(self.w.sent,0)

    def test_fallback_never_abandons_an_unsent_user_draft(self):
        self.w.composer.text="My unsent personal note"
        with self.assertRaisesRegex(AuthorHold,
                                    "BSA429_NEW_CHAT_UNSENT_USER_DRAFT"):
            self.b.check_ready("a"*64)
        self.assertEqual(self.w.composer.text,"My unsent personal note")
        self.assertEqual(self.w.newchat.clicks,0)
        self.assertEqual(self.sends,[])

    def test_fallback_never_replaces_generating_chat(self):
        self.w.stop=True
        with self.assertRaisesRegex(AuthorHold,
                                    "BSA429_NEW_CHAT_PREVIOUS_REPLY_STILL_GENERATING"):
            self.b.check_ready("a"*64)
        self.assertEqual(self.w.newchat.clicks,0)
        self.assertEqual(self.sends,[])

    def test_new_chat_goes_to_another_chat_fails_before_fallback(self):
        def wrong_target():
            self.w.newchat.clicks+=1
            self.w.url.text=ui.PROJECT_URL+"/c/different-chat"
        self.w.newchat.click_input=wrong_target
        with self.assertRaisesRegex(AuthorHold,
                                    "BSA430_NEW_CHAT_UNTRUSTED_DESTINATION"):
            self.b.check_ready("a"*64)
        self.assertEqual(self.sends,[])
        self.assertEqual(self.w.sent,0)

    def test_no_direct_navigation_if_browser_fingerprint_changes_after_click(self):
        def foreign():
            self.w.newchat.clicks+=1
            self.w.url.text="https://chatgpt.com/c/unrelated-private-conversation"
        self.w.newchat.click_input=foreign
        with self.assertRaisesRegex(AuthorHold,
                                    "BSA430_NEW_CHAT_UNTRUSTED_DESTINATION"):
            self.b.check_ready("a"*64)
        self.assertEqual(self.sends,[])
        self.assertEqual(self.w.sent,0)

    def test_exact_loaded_project_url_is_not_sufficient_when_assistant_remains(self):
        def stale_dom():
            self.w.newchat.clicks+=1
            self.w.url.text=ui.PROJECT_URL+"/project"
            self.w.existing_text=["ChatGPT said:","Prior task response"]
        self.w.newchat.click_input=stale_dom
        with self.assertRaisesRegex(AuthorHold,
                                    "BSA430_VERIFIED_PROJECT_DRAFT_UNAVAILABLE"):
            self.b.check_ready("a"*64)
        self.assertEqual(self.sends,[])
        self.assertEqual(self.w.sent,0)

    def test_fallback_address_bar_must_be_unique(self):
        self.w.url.element_info.class_name="NotOmnibox"
        with self.assertRaisesRegex(AuthorHold,
                                    "BSA416_CURRENT_URL_NOT_VERIFIABLE"):
            self.b.check_ready("a"*64)
        self.assertEqual(self.sends,[])
        self.assertEqual(self.w.sent,0)

    def test_fallback_keyboard_failure_must_not_send_model(self):
        def deny(_key):
            raise RuntimeError("keyboard denied")
        self.keyboard.send_keys=deny
        with self._fake_enter():
            with self.assertRaisesRegex(AuthorHold,
                                        "BSA430_FALLBACK_CHROME_NAVIGATION_FAILED"):
                self.b.check_ready("a"*64)
        self.assertEqual(self.w.sent,0)
        self.assertEqual(self.w.tab_count,1)


if __name__=="__main__":
    import unittest
    unittest.main()
