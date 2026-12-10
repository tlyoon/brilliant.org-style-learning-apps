"""BSA439: real Dell-115 slugless project route without broad trust.

Real observation 10 Dec: https://chatgpt.com/g/g-p-6aaa9eee1a2c81918790af188ada29cf/project
was signed in with exactly one empty, non-generating, project tab. The old
full-slug-only BSA416/BSA430 checks refused it. These tests exercise the
normal BSA415 UIA adapter; no external browser or provider access.
"""
from unittest import TestCase
from unittest.mock import patch

from app_generator.runtime import v3_noncodex_existing_chrome_uia as u
from app_generator.runtime.v3_noncodex_browser_science_worker import AuthorHold
from tests.test_bsa416_existing_chrome_authenticated_profile import Window


SHORT = u.PROJECT_ID_URL
LONG = u.PROJECT_URL
OLD = LONG + "/c/original-model-reply-2026"
TASK = "a" * 64
PROMPT = "BOSLA source-bound, empty dedicated project draft, a new task."


class ExactDualProjectIdentity(TestCase):
    def browser(self, url):
        win = Window(url=url)
        browser = u.ExistingChromeUIABrowser(
            hwnd=42467930, expected_pid=14076,
            window_factory=lambda _: win, sleeper=lambda _: None,
            monotonic=lambda: 0)
        return browser, win

    def test_actual_short_project_route_is_authenticated(self):
        b, w = self.browser(SHORT + "/project")
        b.attach()
        self.assertTrue(b._auth().authenticated)
        self.assertTrue(b._project_is_current())
        self.assertTrue(b.check_ready(TASK).authenticated)
        self.assertEqual(w.send.clicks, 0)

    def test_short_route_after_authentic_new_chat_is_accepted(self):
        b, w = self.browser(OLD)
        def nav():
            w.newchat.clicks += 1
            w.url.text = SHORT + "/project"
        w.newchat.click_input = nav
        self.assertTrue(b.check_ready(TASK).authenticated)
        self.assertEqual(w.newchat.clicks, 1)
        self.assertEqual(b._url(), SHORT + "/project")
        self.assertEqual(w.send.clicks, 0)

    def test_short_old_project_chat_can_get_new_empty_short_draft(self):
        b, w = self.browser(SHORT + "/c/old-task-chat-001")
        def nav():
            w.newchat.clicks += 1
            w.url.text = SHORT + "/project"
        w.newchat.click_input = nav
        self.assertTrue(b.check_ready(TASK).authenticated)
        self.assertEqual(w.newchat.clicks, 1)

    def test_short_project_has_no_special_permission_to_send_into_old_chat(self):
        b, w = self.browser(SHORT + "/c/old-task-chat-001")
        with patch.object(b, "_new_project_chat", side_effect=AuthorHold(
                "BSA429_NEW_CHAT_TRANSITION_UNVERIFIED")):
            with self.assertRaisesRegex(AuthorHold, "TRANSITION_UNVERIFIED"):
                b.check_ready(TASK)
        self.assertEqual(w.send.clicks, 0)

    def test_short_landing_still_refuses_prior_assistant_dom(self):
        b, w = self.browser(SHORT + "/project")
        w.existing_text = ["ChatGPT said:", "Previous private reply"]
        with self.assertRaisesRegex(AuthorHold, "SOURCE_TASK_CHAT_NOT_FRESH"):
            b.prepare_send(TASK, PROMPT)
        self.assertEqual(w.send.clicks, 0)

    def test_other_project_id_is_not_a_trusted_page(self):
        foreign = "https://chatgpt.com/g/g-p-6aaa9eee1a2c81918790af188ada29ce/project"
        b, _ = self.browser(foreign)
        self.assertFalse(b._auth().authenticated)
        self.assertFalse(u._trusted_project_url(foreign))

    def test_fake_extended_project_id_is_not_a_prefix_match(self):
        for url in (SHORT + "evil/project", LONG + "evil/project",
                    SHORT + "-foreign/project",
                    SHORT + "/project/another-project"):
            with self.subTest(url=url):
                self.assertFalse(u._trusted_project_draft(url))
        self.assertFalse(u._trusted_project_url(SHORT + "evil/project"))

    def test_query_fragment_and_foreign_origin_not_accepted_as_draft(self):
        for url in (SHORT + "/project?account=foreign",
                    SHORT + "/project#stale",
                    "https://foreign.example/g/" + u.PROJECT_ID + "/project",
                    "http://chatgpt.com/g/" + u.PROJECT_ID + "/project"):
            with self.subTest(url=url):
                self.assertFalse(u._trusted_project_draft(url))

    def test_new_chat_clicked_but_different_project_chat_is_untrusted(self):
        b, w = self.browser(OLD)
        def nav():
            w.newchat.clicks += 1
            w.url.text = SHORT + "/c/another-old-or-personal-chat"
        w.newchat.click_input = nav
        with self.assertRaisesRegex(AuthorHold,
                                    "BSA430_NEW_CHAT_UNTRUSTED_DESTINATION"):
            b.check_ready(TASK)
        self.assertEqual(w.send.clicks, 0)

    def test_foreign_project_chat_cannot_be_repair_target(self):
        b, w = self.browser(SHORT + "/project")
        with self.assertRaisesRegex(AuthorHold, "REPAIR_CONVERSATION_NOT_ORIGINAL"):
            b.prepare_send(TASK, PROMPT,
                           continue_url="https://chatgpt.com/g/g-p-other/c/test")
        self.assertEqual(w.send.clicks, 0)

    def test_exact_short_conversation_repair_route_is_valid_only_if_current(self):
        target = SHORT + "/c/signed-original-repair-001"
        b, w = self.browser(target)
        # We check only the preflight, not a model Send.
        b.prepare_send(TASK, PROMPT, continue_url=target)
        self.assertEqual(w.send.clicks, 0)
        self.assertEqual(b._prepared[4], target)

    def test_prepared_new_json_can_start_on_exact_short_landing(self):
        b, w = self.browser(SHORT + "/project")
        b.prepare_send(TASK, PROMPT)
        self.assertEqual(b._prepared[4], SHORT + "/project")
        self.assertEqual(w.send.clicks, 0)

    def test_source_bound_json_send_recognizes_short_reply_conversation(self):
        b, w = self.browser(SHORT + "/project")
        b.prepare_send(TASK, PROMPT)
        def actual_one_send():
            w.send.clicks += 1
            w.sent += 1
            w.url.text = SHORT + "/c/newly-allocated-project-chat-001"
        w.send.click_input = actual_one_send
        with patch.object(b, "_candidate_reply", return_value='{"kind":"BOSLA_CODE_PROPOSAL"}'):
            text, url = b.send_once(TASK, PROMPT, journal_written=True,
                                    wait_seconds=3)
        self.assertEqual(url, SHORT + "/c/newly-allocated-project-chat-001")
        self.assertIsNotNone(text)
        self.assertEqual(w.sent, 1)

    def test_short_project_does_not_remove_draft_or_interrupt_generation(self):
        b, w = self.browser(SHORT + "/c/stale-old-chat-001")
        w.composer.text = "Unsent personal note"
        with self.assertRaisesRegex(AuthorHold, "UNSENT_USER_DRAFT"):
            b.check_ready(TASK)
        self.assertEqual(w.composer.text, "Unsent personal note")
        self.assertEqual(w.send.clicks, 0)
        w.composer.text = ""
        w.stop = True
        with self.assertRaisesRegex(AuthorHold, "STILL_GENERATING"):
            b.check_ready(TASK)
        self.assertEqual(w.send.clicks, 0)
