"""BSA442 regression: multiple oversized repair receipts cannot ping-pong.

No browser calls, model sends, independent science signatures, or protected
integration occur. All original job identities are synthetic signed-format IDs.
"""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from app_generator.runtime import v3_noncodex_browser_science_worker as protocol
from app_generator.runtime import v3_noncodex_browser_format_repair as repair
from app_generator.runtime import bsa442_oversized_deferral_registry as ledger
from scripts import bosla_bsa415_browser_noncodex_author as author
from tests.test_bsa426_independent_lane_continuation import sample, eligible


class MultiTaskOversizedRecovery(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.state = Path(tmp.name)
        self.a, self.b, self.c = sample(510), sample(511), sample(512)
        self.raw_sha = sha256(b"original rejected raw answer").hexdigest()
        for job in (self.a, self.b, self.c):
            protocol._atomic_json(protocol.attempt_path(self.state, job), {
                "jobIdentity": job.identity,
                "job": job.as_dict(),
                "status": "MODEL_REPLY_REJECTED",
                "replyConfirmed": True,
                "modelReplySha256": self.raw_sha,
            })

    def _reply_outcome(self, job):
        return {
            "status": ledger.STATUS,
            "sendAttempted": False,
            "originalReplySha256": self.raw_sha,
            "repairIdentity": repair.repair_id(job, self.raw_sha),
            "newAcademicAdmissions": 0,
        }

    def _select(self, *jobs, exclude=None):
        return author._select_independent_lane(
            queue=eligible(*jobs), state=self.state,
            head=self.a.base_head,
            source_sha=self.a.source_sha,
            candidate_sha=self.a.candidate_sha,
            exclude_task_id=exclude)

    def test_persistent_a_then_b_deferrals_select_c_not_a(self):
        # First BSA441 defers task A. Same-run B is the next source task.
        ledger.record(self.state, job=self.a, outcome=self._reply_outcome(self.a))
        self.assertEqual(self._select(self.a, self.b, self.c).task_id,
                         self.b.task_id)
        # B has the same size failure: the previous BSA441 code incorrectly
        # selected A when excluding only B's ID.
        ledger.record(self.state, job=self.b, outcome=self._reply_outcome(self.b))
        self.assertEqual(self._select(self.a, self.b, self.c,
                                      exclude=self.b.task_id).task_id,
                         self.c.task_id)
        # Across an entirely new BSA400/BSA415 run, no in-memory exclusion
        # argument is available; persisted evidence must still select C.
        self.assertEqual(self._select(self.a, self.b, self.c).task_id,
                         self.c.task_id)
        receipt = protocol._read_json(self.state / ledger.FILE)
        self.assertEqual(len(receipt["deferrals"]), 2)
        self.assertEqual(receipt["newAcademicAdmissions"], 0)
        self.assertFalse(receipt["publicationAuthorized"])
        disposition = protocol._read_json(self.state / "lane-disposition.json")
        self.assertEqual(disposition["selectedUnsignedTaskId"], self.c.task_id)
        self.assertEqual(len(disposition["technicalOrReviewHolds"]), 2)

    def test_new_main_head_preserves_same_source_technical_exclusions(self):
        ledger.record(self.state, job=self.a, outcome=self._reply_outcome(self.a))
        merged_a = replace(self.a, base_head="e"*40)
        from_new_head = ledger.active_ids(
            self.state, head=merged_a.base_head,
            source_sha=merged_a.source_sha,
            candidate_sha=merged_a.candidate_sha,
            signed_count=merged_a.signed_count,
            eligible_jobs={merged_a.task_id:merged_a})
        self.assertEqual(from_new_head, {self.a.task_id})

    def test_new_source_sha_invalidates_prior_technical_exclusions(self):
        ledger.record(self.state, job=self.a, outcome=self._reply_outcome(self.a))
        changed_source = ledger.active_ids(
            self.state, head="e"*40, source_sha="f"*64,
            candidate_sha=self.a.candidate_sha,
            signed_count=self.a.signed_count,
            eligible_jobs={})
        self.assertEqual(changed_source, set())

    def test_historical_original_send_survives_code_merge_and_new_record(self):
        # The real Dell original rejected response remains attached to the
        # main SHA *before* its recovery PRs are merged; BSA418 deliberately
        # retains that immutable original head across Git code revisions.
        historic_a = replace(self.a, base_head="a"*40)
        old_path = protocol.attempt_path(self.state, self.a)
        receipt = protocol._read_json(old_path)
        old_path.unlink()
        receipt["job"] = historic_a.as_dict()
        receipt["jobIdentity"] = historic_a.identity
        protocol._atomic_json(protocol.attempt_path(self.state, historic_a),
                              receipt)
        # BSA442 must record the original format-repair key, NOT rebuild
        # that key using the selected *new-head* job.
        ledger.record(self.state, job=self.a,
                      outcome=self._reply_outcome(historic_a))
        stored = protocol._read_json(self.state / ledger.FILE)
        self.assertEqual(stored["deferrals"][0]["originalIdentity"],
                         historic_a.identity)
        self.assertEqual(stored["deferrals"][0]["repairIdentity"],
                         repair.repair_id(historic_a, self.raw_sha))
        self.assertFalse(protocol.attempt_path(self.state, self.a).exists())

        # Another protected integration changes HEAD again, but the original
        # source, frozen candidate and signed predecessor are unchanged.
        newer_a = replace(self.a, base_head="e"*40)
        newer_b = replace(self.b, base_head="e"*40)
        newer_c = replace(self.c, base_head="e"*40)
        ids = ledger.active_ids(
            self.state, head=newer_a.base_head,
            source_sha=newer_a.source_sha,
            candidate_sha=newer_a.candidate_sha,
            signed_count=newer_a.signed_count,
            eligible_jobs={newer_a.task_id: newer_a})
        self.assertEqual(ids, {newer_a.task_id})
        ledger.record(self.state, job=newer_b,
                      outcome=self._reply_outcome(self.b))
        next_job = author._select_independent_lane(
            queue=eligible(newer_a, newer_b, newer_c),
            state=self.state, head=newer_a.base_head,
            source_sha=newer_a.source_sha,
            candidate_sha=newer_a.candidate_sha)
        self.assertEqual(next_job.task_id, newer_c.task_id)
        self.assertFalse(protocol.attempt_path(self.state, newer_b).exists())
        receipt = protocol._read_json(self.state / ledger.FILE)
        self.assertEqual(len(receipt["deferrals"]), 2)
        self.assertEqual(receipt["newAcademicAdmissions"], 0)
        self.assertFalse(receipt["publicationAuthorized"])

    def test_historical_original_reply_identity_mismatch_fails_closed(self):
        historic_a = replace(self.a, base_head="a"*40)
        old_path = protocol.attempt_path(self.state, self.a)
        receipt = protocol._read_json(old_path)
        old_path.unlink()
        receipt["job"] = historic_a.as_dict()
        receipt["jobIdentity"] = historic_a.identity
        protocol._atomic_json(protocol.attempt_path(self.state, historic_a),
                              receipt)
        ledger.record(self.state, job=self.a,
                      outcome=self._reply_outcome(historic_a))
        path = self.state / ledger.FILE
        record = protocol._read_json(path)
        record["deferrals"][0]["originalIdentity"] = "f"*64
        protocol._atomic_json(path,record)
        with self.assertRaisesRegex(
                protocol.AuthorHold, "BSA442_DEFERRAL_ORIGINAL_IDENTITY_CHANGED"):
            ledger.active_ids(
                self.state, head=self.a.base_head,
                source_sha=self.a.source_sha,
                candidate_sha=self.a.candidate_sha,
                signed_count=self.a.signed_count,
                eligible_jobs={self.a.task_id:self.a})

    def test_modified_original_reply_hash_fails_closed(self):
        ledger.record(self.state, job=self.a, outcome=self._reply_outcome(self.a))
        original_path = protocol.attempt_path(self.state, self.a)
        rec = protocol._read_json(original_path)
        rec["modelReplySha256"] = "d"*64
        protocol._atomic_json(original_path, rec)
        with self.assertRaisesRegex(protocol.AuthorHold,
                                    "BSA442_ORIGINAL_REJECTION_CHANGED"):
            self._select(self.a, self.b)

    def test_forged_task_ledger_cannot_suppress_source_task(self):
        ledger.record(self.state, job=self.a, outcome=self._reply_outcome(self.a))
        path = self.state / ledger.FILE
        data = protocol._read_json(path)
        data["deferrals"][0]["taskId"] = "f"*64
        protocol._atomic_json(path,data)
        with self.assertRaisesRegex(protocol.AuthorHold,
                                    "BSA442_UNROSTERED_DEFERRED_SOURCE_TASK"):
            self._select(self.a, self.b)

    def test_ambiguous_send_never_becomes_deferral(self):
        invalid = self._reply_outcome(self.a)
        invalid["sendAttempted"] = True
        with self.assertRaisesRegex(protocol.AuthorHold,
                                    "BSA442_AMBIGUOUS_SEND_MUST_NOT_DEFER"):
            ledger.record(self.state, job=self.a, outcome=invalid)
        self.assertFalse((self.state / ledger.FILE).exists())

    def test_no_distinct_source_task_is_explicit_bounded_hold(self):
        ledger.record(self.state, job=self.a, outcome=self._reply_outcome(self.a))
        ledger.record(self.state, job=self.b, outcome=self._reply_outcome(self.b))
        with self.assertRaisesRegex(protocol.AuthorHold,
                                    "BSA426_ALL_ELIGIBLE_MODEL_LANES_REQUIRE_REVIEW"):
            self._select(self.a, self.b)
        self.assertFalse((self.state / "scientific-hmac-signature.json").exists())

    def test_resolved_repair_journal_no_longer_excluded(self):
        ledger.record(self.state, job=self.a, outcome=self._reply_outcome(self.a))
        journal = repair.repair_path(
            self.state, repair.repair_id(self.a, self.raw_sha))
        protocol._atomic_json(journal, {"status":"REPAIR_CODE_QUARANTINED"})
        ids = ledger.active_ids(
            self.state, head=self.a.base_head, source_sha=self.a.source_sha,
            candidate_sha=self.a.candidate_sha,
            signed_count=self.a.signed_count,
            eligible_jobs={self.a.task_id:self.a})
        self.assertNotIn(self.a.task_id, ids)


    def test_normal_worker_records_old_head_and_runs_distinct_task(self):
        # Exercise the real BSA415 normal-loop integration instead of only
        # calling the ledger directly. No Chrome Send or scientific signing.
        from tests.test_bsa441_oversized_repair_continues_independent_lane import FakeBrowser
        historic = replace(self.a, base_head="a"*40)
        current = protocol.attempt_path(self.state, self.a)
        prior_receipt = protocol._read_json(current)
        current.unlink()
        prior_receipt["job"] = historic.as_dict()
        prior_receipt["jobIdentity"] = historic.identity
        protocol._atomic_json(
            protocol.attempt_path(self.state, historic), prior_receipt)
        outcome = self._reply_outcome(historic)
        outcome.update(replyConfirmed=False, originalReplyPreserved=True,
                       noDuplicateSend=True)
        boot = {
            "status": "BSA396_PORTABLE_FIVE_GATE_BOOTSTRAP_VERIFIED",
            "git": {"localSha": self.a.base_head,
                    "mainSha": self.a.base_head, "branch": ""}
        }
        browser = FakeBrowser(repair.PROJECT.rsplit("/c/", 1)[0] + "/project")
        with (
            patch.object(author.g, "bootstrap", return_value=boot),
            patch.object(author, "_verified_source_task",
                         return_value=(self.a, {"en": "old"})),
            patch.object(author, "_cycle", side_effect=[
                {"status": "BSA415_PREVIOUS_PROPOSAL_REVIEW_REQUIRED"},
                {"status": "BSA442_SECOND_REAL_SOURCE_TASK_SELECTED"},
            ]) as cycle,
            patch.object(author.format_repair, "drive_repair_cycle",
                         return_value=outcome) as repair_cycle,
            patch.object(author, "_dispatch_same_frontier_independent_lane",
                         return_value=(self.b, {"en": "new"})) as handoff,
            patch.object(author, "_reconcile_exact_old_worker_draft_on_launch",
                         return_value=None),
            patch.object(author.lifecycle, "reconcile", return_value=None),
        ):
            result = author.run(
                root=self.state, private=self.state, source=self.state,
                candidate=self.state, master=self.state,
                live_sha="c"*64, live_revision="test", state=self.state,
                browser=browser, send=True, loop=True,
                continue_independent_lanes=True, max_independent_lanes=2,
                monotonic=lambda: 0.0, sleeper=lambda _: None)
        self.assertEqual(result["status"],
                         "BSA442_SECOND_REAL_SOURCE_TASK_SELECTED")
        self.assertEqual(cycle.call_count, 2)
        self.assertEqual(repair_cycle.call_count, 1)
        self.assertEqual(handoff.call_args.kwargs["exclude_task_id"],
                         self.a.task_id)
        stored = protocol._read_json(self.state / ledger.FILE)
        self.assertEqual(stored["deferrals"][0]["originalIdentity"],
                         historic.identity)
        self.assertFalse(protocol.attempt_path(self.state, self.a).exists())
        self.assertEqual(browser.sent, 0)
        self.assertEqual(browser.closed, 1)

    def test_original_receipt_missing_fails_closed_not_fake_review(self):
        ledger.record(self.state, job=self.a, outcome=self._reply_outcome(self.a))
        protocol.attempt_path(self.state, self.a).unlink()
        with self.assertRaisesRegex(protocol.AuthorHold,
                                    "BSA442_ORIGINAL_REJECTION_MISSING"):
            self._select(self.a, self.b)
