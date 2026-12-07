"""BSA431: old uncertain one-time repair cannot starve unrelated source tasks.

A technically pending reply remains pending, no resend and no academic HMAC
increment. The separately verified Chrome adapter forbids leaving actively
streaming responses and unsent user drafts.
"""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from app_generator.runtime import v3_noncodex_browser_science_worker as protocol
from app_generator.runtime import v3_noncodex_browser_format_repair as repair
from scripts import bosla_bsa415_browser_noncodex_author as author
from tests.test_bsa426_independent_lane_continuation import sample, eligible

NOW=datetime.now(timezone.utc)


class UncertainRepairScope(TestCase):
    def setUp(self):
        h=TemporaryDirectory()
        self.addCleanup(h.cleanup)
        self.state=Path(h.name)/"state"
        self.state.mkdir()
        self.first,self.second=sample(900),sample(901)
        self.sha="f"*64
        self.url=repair.PROJECT+"test-original"

    def write(self,*,age_minutes=120,original_age_minutes=160,
              status="REPAIR_OUTCOME_UNCERTAIN",confirmed=False,
              include_created=True):
        prior={
            "job":self.first.as_dict(),
            "jobIdentity":self.first.identity,
            "status":"MODEL_REPLY_REJECTED",
            "modelReplySha256":self.sha,
            "replyConfirmed":True,
            "conversationUrl":self.url,
            "recordedAtUtc":(NOW-timedelta(minutes=original_age_minutes)).isoformat(),
        }
        protocol._atomic_json(protocol.attempt_path(self.state,self.first),prior)
        key=repair.repair_id(self.first,self.sha)
        journal={
            "repairIdentity":key,
            "originalIdentity":self.first.identity,
            "originalReplySha256":self.sha,
            "originalJob":self.first.as_dict(),
            "originalConversationUrl":self.url,
            "repairMode":"original_chat",
            "status":status,
            "possibleSend":True,
            "replyConfirmed":confirmed,
        }
        if include_created:
            journal["createdAtUtc"]=(NOW-timedelta(minutes=age_minutes)).isoformat()
        protocol._atomic_json(repair.repair_path(self.state,key),journal)
        return prior,journal

    def test_aged_uncertain_repair_skips_only_technical_lane_no_signature(self):
        self.write()
        selected=author._select_independent_lane(
            queue=eligible(self.first,self.second),state=self.state,
            head=self.first.base_head,source_sha=self.first.source_sha,
            candidate_sha=self.first.candidate_sha)
        self.assertEqual(selected.task_id,self.second.task_id)
        decision=protocol._read_json(self.state/"lane-disposition.json")
        self.assertEqual(decision["verifiedSignedCount"],106)
        self.assertEqual(decision["newAcademicAdmissions"],0)
        self.assertEqual(decision["technicalOrReviewHolds"][0]["reason"],
                         "BSA431_AGED_UNCERTAIN_REPAIR_DEFERRED_NO_RESEND")
        journal=protocol._read_json(repair.repair_path(
            self.state,repair.repair_id(self.first,self.sha)))
        self.assertEqual(journal["status"],"REPAIR_OUTCOME_UNCERTAIN")
        self.assertFalse(journal["replyConfirmed"])

    def test_recent_repair_is_not_deferred(self):
        self.write(age_minutes=2)
        self.assertIsNone(author._terminal_model_lane(self.state,self.first))
        self.assertEqual(author._select_independent_lane(
            queue=eligible(self.first,self.second),state=self.state,
            head=self.first.base_head,source_sha=self.first.source_sha,
            candidate_sha=self.first.candidate_sha).task_id,self.first.task_id)

    def test_legacy_journal_requires_conservative_age(self):
        receipt,journal=self.write(age_minutes=0,original_age_minutes=35,
                                   include_created=False)
        self.assertFalse(author._aged_once_only_repair_can_be_deferred(
            self.state,self.first,receipt,journal,now=NOW))
        receipt,journal=self.write(age_minutes=0,original_age_minutes=90,
                                   include_created=False)
        self.assertTrue(author._aged_once_only_repair_can_be_deferred(
            self.state,self.first,receipt,journal,now=NOW))

    def test_future_or_naive_timestamps_fail_closed(self):
        prior,journal=self.write()
        journal["createdAtUtc"]=(NOW+timedelta(days=1)).isoformat()
        with self.assertRaisesRegex(protocol.AuthorHold,"CLOCK_INVALID"):
            author._aged_once_only_repair_can_be_deferred(
                self.state,self.first,prior,journal,now=NOW)
        journal["createdAtUtc"]="2026-12-07T00:00:00"
        with self.assertRaisesRegex(protocol.AuthorHold,"CLOCK_INVALID"):
            author._aged_once_only_repair_can_be_deferred(
                self.state,self.first,prior,journal,now=NOW)

    def test_repair_identity_tampering_halts(self):
        receipt,journal=self.write()
        journal["originalJob"]["taskId"]="0"*64
        with self.assertRaisesRegex(protocol.AuthorHold,"JOURNAL_TAMPERED"):
            author._aged_once_only_repair_can_be_deferred(
                self.state,self.first,receipt,journal,now=NOW)

    def test_possible_send_and_reply_confirmed_require_canonical_values(self):
        receipt,journal=self.write()
        for corrupt in (
            {"possibleSend":False},
            {"replyConfirmed":True},
            {"status":"REPAIR_MODEL_CODE_REJECTED"},
        ):
            with self.subTest(corrupt=corrupt):
                changed={**journal,**corrupt}
                self.assertFalse(author._aged_once_only_repair_can_be_deferred(
                    self.state,self.first,receipt,changed,now=NOW))

    def test_live_loop_dispatches_distinct_task_without_replaying_old_repair(self):
        class Browser:
            def __init__(self):self.closed=False
            def close(self):self.closed=True
        browser=Browser()
        head=self.first.base_head
        bootstrap={"status":"BSA396_PORTABLE_FIVE_GATE_BOOTSTRAP_VERIFIED",
                   "git":{"localSha":head,"mainSha":head,"branch":""}}
        with (patch.object(author.g,"bootstrap",return_value=bootstrap),
              patch.object(author,"_verified_source_task",
                           return_value=(self.first,{"en":"source"})),
              patch.object(author,"_cycle",side_effect=[
                    {"status":"BSA415_PREVIOUS_PROPOSAL_REVIEW_REQUIRED"},
                    {"status":"BSA431_TEST_NEXT_ELIGIBLE_TASK_STARTED"}]) as cycles,
              patch.object(author.protocol,"original_unfinished_attempt",
                           return_value=self.first),
              patch.object(author.protocol,"_read_json",
                           return_value={"status":"MODEL_REPLY_REJECTED"}),
              patch.object(author.format_repair,"drive_repair_cycle",
                           return_value={"status":"BSA419_REPAIR_OUTCOME_UNCERTAIN"}
                           ) as repair_once,
              patch.object(author,"_terminal_model_lane",
                           return_value="BSA431_AGED_UNCERTAIN_REPAIR_DEFERRED_NO_RESEND"),
              patch.object(author,"_clear_journaled_aged_worker_repair_draft",
                           return_value={"status":"BSA432_COMPOSER_ALREADY_EMPTY_NO_REPLAY"}) as cleanup,
              patch.object(author,"_dispatch_same_frontier_independent_lane",
                           return_value=(self.second,{"en":"different"})) as handoff):
            result=author.run(
                root=self.state,private=self.state,source=self.state,
                candidate=self.state,master=self.state,live_sha="c"*64,
                live_revision="test",state=self.state,browser=browser,
                send=True,loop=True,max_independent_lanes=2,
                continue_independent_lanes=True,
                monotonic=lambda:0,sleeper=lambda _:None)
        self.assertEqual(result["status"],"BSA431_TEST_NEXT_ELIGIBLE_TASK_STARTED")
        self.assertEqual(cycles.call_count,2)
        self.assertEqual(repair_once.call_count,1)
        cleanup.assert_called_once()
        handoff.assert_called_once()
        self.assertEqual(cycles.call_args_list[1].kwargs["job"].task_id,
                         self.second.task_id)
        self.assertTrue(browser.closed)


if __name__=="__main__":
    import unittest
    unittest.main()
