"""BSA426: terminal untrusted proposal does not globally block independent work."""
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from app_generator.runtime import v3_noncodex_browser_science_worker as protocol
from app_generator.runtime import v3_noncodex_browser_format_repair as repair
from scripts import bosla_bsa415_browser_noncodex_author as driver


def sample(num: int, count: int = 106):
    return protocol.SourceBoundJob(
        task_id=f"{num:064x}", base_head="b" * 40,
        source_sha="c" * 64, candidate_sha="d" * 64,
        signed_count=count, activity_id=f"act-test-{num}",
        kind="COMPLETE_SCIENTIFIC_MEANING",
        surface_path="feedback", surface_sha=f"{num+100:064x}")


def eligible(*jobs):
    return {
        "status": "BSA411_VERIFIED_SIGNED_EXCLUSION_PENDING_SCIENCE_PROOF",
        "sourceSha256": jobs[0].source_sha,
        "independentScienceProofStillRequired": True,
        "academicAcceptanceAdvanced": False,
        "newAcademicAdmissions": 0,
        "signedAcademicCount": jobs[0].signed_count,
        "pendingAcademicCount": 429 - jobs[0].signed_count,
        "eligibleNotYetIndependentlyProven": len(jobs),
        "quarantinedCount": 429 - jobs[0].signed_count - len(jobs),
        "firstEligible": [dict(taskId=j.task_id, activityId=j.activity_id,
                               kind=j.kind, surfacePath=j.surface_path,
                               surfaceSha256=j.surface_sha) for j in jobs[:12]],
        "eligibleTasks": [dict(taskId=j.task_id, activityId=j.activity_id,
                               kind=j.kind, surfacePath=j.surface_path,
                               surfaceSha256=j.surface_sha) for j in jobs],
    }


class IndependentLaneTests(unittest.TestCase):
    def setUp(self):
        t = TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.state = Path(t.name) / "state"
        self.first, self.second = sample(1), sample(2)
        self.queue = eligible(self.first, self.second)

    def attempt(self, j, *, status="MODEL_REPLY_REJECTED",
                sha="f" * 64, repaired=None):
        protocol._atomic_json(protocol.attempt_path(self.state, j), {
            "job": j.as_dict(), "jobIdentity": j.identity,
            "status": status, "modelReplySha256": sha,
        })
        if repaired is not None:
            key = repair.repair_id(j, sha)
            protocol._atomic_json(repair.repair_path(self.state, key), {
                "repairIdentity": key, "originalIdentity": j.identity,
                "originalReplySha256": sha, "originalJob": j.as_dict(),
                "status": repaired,
            })

    def choose(self):
        return driver._select_independent_lane(
            queue=self.queue, state=self.state,
            head=self.first.base_head, source_sha=self.first.source_sha,
            candidate_sha=self.first.candidate_sha)

    def test_terminal_format_failure_advances_to_distinct_unsigned_task(self):
        self.attempt(self.first, repaired="REPAIR_MODEL_CODE_REJECTED")
        j = self.choose()
        self.assertEqual(j.task_id, self.second.task_id)
        receipt = json.loads((self.state / "lane-disposition.json").read_text())
        self.assertEqual(receipt["verifiedSignedCount"], 106)
        self.assertEqual(receipt["newAcademicAdmissions"], 0)
        self.assertFalse(receipt["publicationAuthorized"])
        self.assertEqual(receipt["technicalOrReviewHolds"][0]["taskId"],
                         self.first.task_id)
        self.assertTrue(protocol.attempt_path(self.state, self.first).exists())

    def test_pending_first_repair_is_not_silently_skipped(self):
        self.attempt(self.first, repaired=None)
        self.assertEqual(self.choose().task_id, self.first.task_id)

    def test_uncertain_send_does_not_become_a_fake_terminal_status(self):
        self.attempt(self.first, status="SEND_OUTCOME_UNCERTAIN")
        self.assertEqual(self.choose().task_id, self.first.task_id)

    def test_valid_quarantined_proposal_remains_pending_independent_review(self):
        self.attempt(self.first, status="PROPOSAL_QUARANTINED")
        self.assertEqual(self.choose().task_id, self.second.task_id)
        self.assertEqual(json.loads(
            (self.state / "lane-disposition.json").read_text()
        )["technicalOrReviewHolds"][0]["reason"],
                         "INDEPENDENT_SCIENCE_REVIEW_PENDING")

    def test_repair_code_quarantined_skipped_without_signing(self):
        self.attempt(self.first, repaired="REPAIR_CODE_QUARANTINED")
        self.assertEqual(self.choose().task_id, self.second.task_id)

    def test_tampered_repair_fails_closed(self):
        self.attempt(self.first, repaired="REPAIR_MODEL_CODE_REJECTED")
        key = repair.repair_id(self.first, "f" * 64)
        path = repair.repair_path(self.state, key)
        data = json.loads(path.read_text())
        data["originalJob"]["taskId"] = "9" * 64
        protocol._atomic_json(path, data)
        with self.assertRaisesRegex(protocol.AuthorHold,
                                    "REPAIR_RECEIPT_TAMPERED"):
            self.choose()

    def test_all_terminal_lanes_report_hold_not_success(self):
        self.attempt(self.first, repaired="REPAIR_MODEL_CODE_REJECTED")
        self.attempt(self.second, status="PROPOSAL_QUARANTINED")
        with self.assertRaisesRegex(protocol.AuthorHold,
                                    "ALL_ELIGIBLE_MODEL_LANES_REQUIRE_REVIEW"):
            self.choose()
        final = json.loads((self.state / "lane-disposition.json").read_text())
        self.assertIsNone(final["selectedUnsignedTaskId"])
        self.assertEqual(final["newAcademicAdmissions"], 0)

    def test_no_unsigned_roster_bypass(self):
        for changed in (
            {**self.queue, "eligibleTasks": []},
            {**self.queue, "eligibleNotYetIndependentlyProven": 3},
            {**self.queue, "pendingAcademicCount": 324},
        ):
            with self.subTest(changed=changed), self.assertRaises(
                    protocol.AuthorHold):
                protocol.select_job(
                    changed, head=self.first.base_head,
                    source_sha=self.first.source_sha,
                    candidate_sha=self.first.candidate_sha,
                    requested_task_id=self.second.task_id)
        with self.assertRaisesRegex(protocol.AuthorHold, "TASK_NOT_IN_ELIGIBLE"):
            protocol.select_job(
                self.queue, head=self.first.base_head,
                source_sha=self.first.source_sha,
                candidate_sha=self.first.candidate_sha,
                requested_task_id="a" * 64)

    def test_main_drift_blocks_nonacademic_handoff(self):
        with patch.object(driver.g, "git_reconcile", return_value={
            "localSha": "a"*40, "mainSha": "b"*40, "branch": ""}):
            with self.assertRaisesRegex(protocol.AuthorHold, "VERIFIED_PROTECTED_MAIN"):
                driver._dispatch_same_frontier_independent_lane(
                    state=self.state, previous=self.first,
                    root=Path("."), private=Path("."),
                    source=Path("."), candidate=Path("."))


    def test_real_runner_hands_terminal_repair_to_next_source_lane_same_run(self):
        """Normal --loop must dispatch B immediately, not just record A failure."""
        class Browser:
            def __init__(self):
                self.closed = 0
            def close(self):
                self.closed += 1
        b = Browser()
        first = self.first
        next_job = self.second
        cycle_results = [
            {"status": "BSA415_PREVIOUS_PROPOSAL_REVIEW_REQUIRED"},
            {"status": "BSA426_TEST_NEW_INDEPENDENT_LANE_ACTIVE"},
        ]
        bootstrap = {
            "status": "BSA396_PORTABLE_FIVE_GATE_BOOTSTRAP_VERIFIED",
            "git": {"localSha": first.base_head,
                    "mainSha": first.base_head, "branch": ""},
        }
        with (patch.object(driver.g, "bootstrap", return_value=bootstrap),
              patch.object(driver, "_verified_source_task",
                           return_value=(first, {"en": "scientific data"})),
              patch.object(driver, "_cycle", side_effect=cycle_results) as cycle,
              patch.object(driver.protocol, "original_unfinished_attempt",
                           return_value=first),
              patch.object(driver.protocol, "_read_json",
                           return_value={"status": "MODEL_REPLY_REJECTED"}),
              patch.object(driver.format_repair, "drive_repair_cycle",
                           return_value={"status": "BSA419_REPAIR_MODEL_CODE_REJECTED"}
                           ) as repair_called,
              patch.object(driver, "_dispatch_same_frontier_independent_lane",
                           return_value=(next_job, {"en": "next data"})) as dispatch):
            outcome = driver.run(
                root=self.state, private=self.state, source=self.state,
                candidate=self.state, master=self.state,
                live_sha="c"*64, live_revision="version",
                state=self.state, browser=b, send=True, loop=True,
                continue_independent_lanes=True, max_independent_lanes=2,
                monotonic=lambda: 0.0, sleeper=lambda _: None)
        self.assertEqual(outcome["status"], "BSA426_TEST_NEW_INDEPENDENT_LANE_ACTIVE")
        self.assertEqual(cycle.call_count, 2)
        self.assertEqual(repair_called.call_count, 1)
        self.assertEqual(dispatch.call_count, 1)
        self.assertEqual(cycle.call_args_list[1].kwargs["job"].task_id,
                         next_job.task_id)
        self.assertEqual(b.closed, 1)

    def test_runner_honors_bounded_model_lane_budget(self):
        class Browser:
            def close(self):
                pass
        bootstrap = {
            "status": "BSA396_PORTABLE_FIVE_GATE_BOOTSTRAP_VERIFIED",
            "git": {"localSha": self.first.base_head,
                    "mainSha": self.first.base_head, "branch": ""},
        }
        with (patch.object(driver.g, "bootstrap", return_value=bootstrap),
              patch.object(driver, "_verified_source_task",
                           return_value=(self.first, "current")),
              patch.object(driver, "_cycle",
                           return_value={"status": "BSA415_PREVIOUS_PROPOSAL_REVIEW_REQUIRED"}),
              patch.object(driver.protocol, "original_unfinished_attempt",
                           return_value=self.first),
              patch.object(driver.protocol, "_read_json",
                           return_value={"status": "MODEL_REPLY_REJECTED"}),
              patch.object(driver.format_repair, "drive_repair_cycle",
                           return_value={"status": "BSA419_REPAIR_MODEL_CODE_REJECTED"}),
              patch.object(driver, "_dispatch_same_frontier_independent_lane") as dispatch):
            result = driver.run(
                root=self.state, private=self.state, source=self.state,
                candidate=self.state, master=self.state,
                live_sha="c"*64, live_revision="version", state=self.state,
                browser=Browser(), send=True, loop=True,
                continue_independent_lanes=True, max_independent_lanes=1,
                monotonic=lambda: 0.0, sleeper=lambda _: None)
        self.assertEqual(result["status"], "BSA419_REPAIR_MODEL_CODE_REJECTED")
        self.assertTrue(result["boundedLaneBudgetExhausted"])
        dispatch.assert_not_called()

if __name__ == "__main__":
    unittest.main()
