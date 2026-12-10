"""BSA441: source-grounded regression for overlong unsent BSA419 repairs.

A real 10 December 2026 Dell-115 model reply exceeded the max 12-kB
new-chat repair prompt. No truncated evidence, second Send, fabricated
science signature, browser/tab mutation, or infinite same-task retry.
"""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from app_generator.runtime import v3_noncodex_browser_format_repair as repair
from app_generator.runtime import v3_noncodex_browser_science_worker as protocol
from scripts import bosla_bsa415_browser_noncodex_author as author
from tests.test_bsa426_independent_lane_continuation import eligible, sample


class FakeBrowser:
    def __init__(self, url):
        self.url = url
        self.prepared = 0
        self.sent = 0
        self.closed = 0
    def attach(self):
        return self
    def _url(self):
        return self.url
    def _auth(self):
        return SimpleNamespace(authenticated=True)
    def candidate_format_repair(self):
        return None
    def prepare_send(self, *args, **kwargs):
        self.prepared += 1
        raise AssertionError("oversized repair must never be composed")
    def send_once(self, *args, **kwargs):
        self.sent += 1
        raise AssertionError("oversized repair must never be sent")
    def close(self):
        self.closed += 1


class OversizedOriginalRepairTests(TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.state = Path(temporary.name) / "state"
        self.state.mkdir()
        self.first, self.second = sample(441), sample(442)
        self.original_url = repair.PROJECT + "original-a107-response"
        self.short_draft = repair.PROJECT.rsplit("/c/", 1)[0] + "/project"
        self.raw = (
            '{"files":[{"path":"app_generator/validation/bsa415_long.py"},'
            '{"path":"tests/test_bsa415_long.py"}],'
            '"excess":"' + "A" * 17000 + '"}'
        )
        self.raw_sha = sha256(self.raw.encode("utf8")).hexdigest()
        assert 12000 < len(self.raw) < repair.MAX_BYTES
        (self.state / ("raw-unreviewed-" + self.raw_sha[:16] + ".txt")
         ).write_bytes(self.raw.encode("utf8"))
        self.prior = {
            "job": self.first.as_dict(),
            "jobIdentity": self.first.identity,
            "status": "MODEL_REPLY_REJECTED",
            "replyConfirmed": True,
            "modelReplySha256": self.raw_sha,
            "conversationUrl": self.original_url,
        }
        protocol._atomic_json(protocol.attempt_path(self.state, self.first),
                              self.prior)

    def test_actual_size_failure_is_pre_send_and_explicitly_deferred(self):
        browser = FakeBrowser(self.short_draft)
        with patch.object(protocol, "original_unfinished_attempt",
                          return_value=self.first):
            result = repair.drive_repair_cycle(
                state=self.state, current=self.first, browser=browser,
                source_repo=self.state, send=True)
        self.assertEqual(result["status"],
                         "BSA441_OVERSIZED_FRESH_REPAIR_DEFERRED_NO_SEND")
        self.assertEqual(result["technicalHold"],
                         "BSA419_REPAIR_PROMPT_TOO_LONG")
        self.assertFalse(result["sendAttempted"])
        self.assertFalse(result["replyConfirmed"])
        self.assertTrue(result["originalReplyPreserved"])
        self.assertTrue(result["noDuplicateSend"])
        self.assertEqual(result["originalReplySha256"], self.raw_sha)
        self.assertEqual(browser.sent, 0)
        self.assertEqual(browser.prepared, 0)
        self.assertFalse(repair.repair_path(
            self.state, repair.repair_id(self.first, self.raw_sha)).exists())
        self.assertEqual(protocol._read_json(protocol.attempt_path(
            self.state, self.first)), self.prior)

    def test_original_chat_does_not_need_full_raw_context(self):
        paths = repair.source_paths(self.raw)
        prompt = repair.repair_prompt(self.first, self.raw_sha, paths)
        self.assertLess(len(prompt.encode("utf8")), 12000)
        with self.assertRaisesRegex(protocol.AuthorHold,
                                    "BSA419_REPAIR_PROMPT_TOO_LONG"):
            repair.repair_prompt(self.first, self.raw_sha, paths,
                                 raw_context=self.raw)

    def test_new_chat_not_authenticated_does_not_defer_or_touch_model(self):
        browser = FakeBrowser(self.short_draft)
        browser._auth = lambda: SimpleNamespace(authenticated=False)
        with patch.object(protocol, "original_unfinished_attempt",
                          return_value=self.first):
            result = repair.drive_repair_cycle(
                state=self.state, current=self.first, browser=browser,
                source_repo=self.state, send=True)
        self.assertEqual(result["status"],
                         "BSA419_AUTHENTICATED_ORIGINAL_CHAT_REQUIRED")
        self.assertEqual(browser.sent, 0)

    def test_original_chat_can_still_use_existing_repair_path(self):
        browser = FakeBrowser(self.original_url)
        with patch.object(protocol, "original_unfinished_attempt",
                          return_value=self.first):
            result = repair.drive_repair_cycle(
                state=self.state, current=self.first, browser=browser,
                source_repo=self.state, send=False)
        self.assertEqual(result["status"],
                         "BSA419_AUTHENTICATED_FORMAT_REPAIR_READY")

    def test_excluded_task_has_explicit_no_admission_disposition(self):
        selected = author._select_independent_lane(
            queue=eligible(self.first, self.second), state=self.state,
            head=self.first.base_head, source_sha=self.first.source_sha,
            candidate_sha=self.first.candidate_sha,
            exclude_task_id=self.first.task_id)
        self.assertEqual(selected.task_id, self.second.task_id)
        receipt = protocol._read_json(self.state / "lane-disposition.json")
        self.assertEqual(receipt["technicalOrReviewHolds"][0]["reason"],
                         "BSA441_OVERSIZED_FRESH_REPAIR_DEFERRED_NO_SEND")
        self.assertEqual(receipt["newAcademicAdmissions"], 0)
        self.assertFalse(receipt["publicationAuthorized"])

    def test_no_exclusion_preserves_original_unresolved_task(self):
        # The missing historical receipt date is unrelated to this selector
        # optional-argument invariant; isolate the trusted lane decision.
        with patch.object(author, "_terminal_model_lane", return_value=None):
            selected = author._select_independent_lane(
                queue=eligible(self.first, self.second), state=self.state,
                head=self.first.base_head, source_sha=self.first.source_sha,
                candidate_sha=self.first.candidate_sha)
        self.assertEqual(selected.task_id, self.first.task_id)

    def test_normal_worker_runs_next_task_same_session_not_just_status(self):
        head = self.first.base_head
        boot = {"status": "BSA396_PORTABLE_FIVE_GATE_BOOTSTRAP_VERIFIED",
                "git": {"localSha": head, "mainSha": head, "branch": ""}}
        browser = FakeBrowser(self.short_draft)
        with (patch.object(author.g, "bootstrap", return_value=boot),
              patch.object(author, "_verified_source_task",
                           return_value=(self.first, {"en": "old"})),
              patch.object(author, "_cycle", side_effect=[
                  {"status": "BSA415_PREVIOUS_PROPOSAL_REVIEW_REQUIRED"},
                  {"status": "BSA441_TEST_DISTINCT_SOURCE_TASK_EXECUTED"},
              ]) as cycle,
              patch.object(author.deferrals, "record", return_value=None),
              patch.object(author.protocol, "original_unfinished_attempt",
                           return_value=self.first),
              patch.object(author.protocol, "_read_json",
                           return_value={"status": "MODEL_REPLY_REJECTED"}),
              patch.object(author.format_repair, "drive_repair_cycle",
                           return_value={
                               "status":
                               "BSA441_OVERSIZED_FRESH_REPAIR_DEFERRED_NO_SEND",
                               "sendAttempted": False,
                               "replyConfirmed": False,
                           }) as repair_call,
              patch.object(author, "_dispatch_same_frontier_independent_lane",
                           return_value=(self.second, {"en": "next"})) as dispatch):
            out = author.run(
                root=self.state, private=self.state, source=self.state,
                candidate=self.state, master=self.state,
                live_sha="c"*64, live_revision="verified",
                state=self.state, browser=browser, send=True,
                loop=True, continue_independent_lanes=True,
                max_independent_lanes=2,
                monotonic=lambda: 0., sleeper=lambda _: None)
        self.assertEqual(out["status"],
                         "BSA441_TEST_DISTINCT_SOURCE_TASK_EXECUTED")
        self.assertEqual(cycle.call_count, 2)
        self.assertEqual(cycle.call_args_list[1].kwargs["job"].task_id,
                         self.second.task_id)
        self.assertEqual(dispatch.call_args.kwargs["exclude_task_id"],
                         self.first.task_id)
        self.assertEqual(repair_call.call_count, 1)
        self.assertEqual(browser.closed, 1)
        self.assertEqual(browser.sent, 0)

    def test_one_lane_budget_has_no_second_send_or_dispatch(self):
        boot = {"status": "BSA396_PORTABLE_FIVE_GATE_BOOTSTRAP_VERIFIED",
                "git": {"localSha": self.first.base_head,
                        "mainSha": self.first.base_head, "branch": ""}}
        with (patch.object(author.g, "bootstrap", return_value=boot),
              patch.object(author, "_verified_source_task",
                           return_value=(self.first, "surface")),
              patch.object(author, "_cycle", return_value={
                  "status": "BSA415_PREVIOUS_PROPOSAL_REVIEW_REQUIRED"}),
              patch.object(author.deferrals, "record", return_value=None),
              patch.object(author.protocol, "original_unfinished_attempt",
                           return_value=self.first),
              patch.object(author.protocol, "_read_json",
                           return_value={"status": "MODEL_REPLY_REJECTED"}),
              patch.object(author.format_repair, "drive_repair_cycle",
                           return_value={"status":
                               "BSA441_OVERSIZED_FRESH_REPAIR_DEFERRED_NO_SEND"}),
              patch.object(author, "_dispatch_same_frontier_independent_lane")
              as dispatch):
            result = author.run(
                root=self.state, private=self.state, source=self.state,
                candidate=self.state, master=self.state,
                live_sha="c"*64, live_revision="verified", state=self.state,
                browser=FakeBrowser(self.short_draft), send=True,
                loop=True, continue_independent_lanes=True,
                max_independent_lanes=1, monotonic=lambda: 0,
                sleeper=lambda _: None)
        self.assertTrue(result["boundedLaneBudgetExhausted"])
        dispatch.assert_not_called()

    def test_invalid_non_sha_task_exclusion_fails_before_selection(self):
        with self.assertRaisesRegex(protocol.AuthorHold,
                                    "BSA441_EXCLUSION_TASK_ID_NOT_SHA_BOUND"):
            author._select_independent_lane(
                queue=eligible(self.first, self.second), state=self.state,
                head=self.first.base_head, source_sha=self.first.source_sha,
                candidate_sha=self.first.candidate_sha,
                exclude_task_id="foreign_or_guess")

    def test_exclusion_cannot_skip_a_different_source_task(self):
        with self.assertRaisesRegex(protocol.AuthorHold,
                                    "BSA441_EXCLUSION_NOT_PREVIOUS_SOURCE_TASK"):
            author._dispatch_same_frontier_independent_lane(
                state=self.state, previous=self.first, root=self.state,
                private=self.state, source=self.state, candidate=self.state,
                exclude_task_id=self.second.task_id)

    def test_real_short_original_chat_url_is_same_pinned_project(self):
        short = "https://chatgpt.com/g/g-p-6aaa9eee1a2c81918790af188ada29cf"
        self.prior["conversationUrl"] = short + "/c/verified-original-task-chat"
        protocol._atomic_json(protocol.attempt_path(self.state,self.first),
                              self.prior)
        browser = FakeBrowser(short + "/project")
        with patch.object(protocol, "original_unfinished_attempt",
                          return_value=self.first):
            out = repair.drive_repair_cycle(
                state=self.state,current=self.first,browser=browser,
                source_repo=self.state,send=True)
        self.assertEqual(out["status"],
                         "BSA441_OVERSIZED_FRESH_REPAIR_DEFERRED_NO_SEND")
        self.assertEqual(browser.sent,0)
        self.assertFalse(repair.repair_path(self.state,repair.repair_id(
            self.first,self.raw_sha)).exists())

    def test_exact_slugless_source_chat_intent_preserves_unchanged_task(self):
        short="https://chatgpt.com/g/g-p-6aaa9eee1a2c81918790af188ada29cf"
        self.prior["conversationUrl"]=short+"/c/verified-original-task-chat"
        key=repair.repair_id(self.first,self.raw_sha)
        prompt=repair.repair_prompt(
            self.first,self.raw_sha,repair.source_paths(self.raw))
        intent=repair.create_repair_intent(
            self.state,original=self.first,prior=self.prior,prompt=prompt,
            key=key,mode="fresh_project")
        self.assertEqual(intent["originalJob"],self.first.as_dict())
        self.assertEqual(intent["originalConversationUrl"],
                         self.prior["conversationUrl"])
        result=repair.record_repair_reply(
            self.state,original=self.first,key=key,reply=None,
            paths=repair.source_paths(self.raw),repo=self.state,
            live_url=short+"/project")
        self.assertEqual(result["status"],"REPAIR_OUTCOME_UNCERTAIN")
        self.assertFalse(result["replyConfirmed"])

    def test_foreign_project_id_must_never_become_repair_intent(self):
        key=repair.repair_id(self.first,self.raw_sha)
        prompt=repair.repair_prompt(
            self.first,self.raw_sha,repair.source_paths(self.raw))
        original=dict(self.prior)
        original["conversationUrl"]=(
            "https://chatgpt.com/g/g-p-6aaa9eee1a2c81918790af188ada29ce"
            "/c/foreign-chat")
        with self.assertRaisesRegex(protocol.AuthorHold,
                                    "BSA419_UNVERIFIED_ORIGINAL_CONVERSATION"):
            repair.create_repair_intent(
                self.state,original=self.first,prior=original,
                prompt=prompt,key=key,mode="fresh_project")
        self.assertFalse(repair.repair_path(self.state,key).exists())

    def test_foreign_project_draft_does_not_defer_or_send(self):
        browser=FakeBrowser(
            "https://chatgpt.com/g/g-p-6aaa9eee1a2c81918790af188ada29ce"
            "/project")
        with patch.object(protocol, "original_unfinished_attempt",
                          return_value=self.first):
            result=repair.drive_repair_cycle(
                state=self.state,current=self.first,browser=browser,
                source_repo=self.state,send=True)
        self.assertEqual(result["status"],
                         "BSA419_AUTHENTICATED_ORIGINAL_CHAT_REQUIRED")
        self.assertEqual(browser.sent,0)
