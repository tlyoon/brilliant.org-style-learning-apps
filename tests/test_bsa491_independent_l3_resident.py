"""BSA491 resident L3 tests: no process, model or scheduler is started."""
from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import json
import unittest

from scripts import bosla_bsa491_independent_l3_resident as resident

MAIN = "a"*40
CASE = "b"*64


class BSA491ResidentTests(TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.owner = self.root / "Microvid"
        self.owner.mkdir()
        self.state = self.owner / "BoslaBSA491"
        self.calls = []

    def handoff(self, *, source=MAIN, case=CASE):
        folder = self.owner / "BoslaBSA489" / "requests"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / ("request-" + case + ".json")).write_text(json.dumps({
            "protectedMainSha": source, "caseSha256": case
        }), encoding="utf-8")

    def tick(self, response=None, main=MAIN):
        def worker(*, root, owner_state):
            self.calls.append((root, owner_state))
            return response or {
                "modelExecution": "BSA465_CODEX_PROCESS_COMPLETED",
                "modelExitCode": 0,
                "hostObservation": {
                    "modelProcessStarted": True, "quietHostObserved": True,
                    "independentWitnessVerified": False},
            }
        return resident.tick(
            root=self.root, owner_state=self.owner, state=self.state,
            current_main=main, consumer=worker)

    def test_no_request_is_safe_idle_without_worker_call(self):
        result = self.tick()
        self.assertEqual(result["status"],
                         "BSA491_L3_IDLE_NO_SOURCE_BOUND_REQUEST")
        self.assertEqual(self.calls, [])
        self.assertFalse(result["newCodeWorkerStarted"])
        self.assertEqual(result["newScheduledTasks"], 0)
        self.assertEqual(result["newAcademicAdmissions"], 0)
        self.assertFalse(result["protectedMergeAuthorized"])

    def test_real_bound_request_reaches_independent_consumer(self):
        self.handoff()
        result = self.tick()
        self.assertEqual(result["status"], "BSA491_REAL_L3_CODE_WORKER_COMPLETED")
        self.assertEqual(len(self.calls), 1)
        self.assertTrue(result["newCodeWorkerStarted"])
        saved = json.loads((self.state / "last.json").read_text("utf8"))
        self.assertEqual(saved["caseSha256"], CASE)
        self.assertFalse(saved["studentPublicationAuthorized"])

    def test_proposal_failure_is_not_reported_as_completed_code(self):
        self.handoff()
        out = self.tick(response={
            "modelExecution": "BSA465_CODEX_PROCESS_FAILED_OR_UNCERTAIN",
            "modelExitCode": 1,
            "hostObservation": {
                "modelProcessStarted": True, "quietHostObserved": True}})
        self.assertEqual(out["status"], "BSA491_L3_WORKER_FAILED_OR_HELD")
        self.assertFalse(out["newCodeWorkerStarted"])
        self.assertEqual(out["newAcademicAdmissions"], 0)

    def test_previously_consumed_case_never_replays(self):
        self.handoff()
        dir = self.owner / "BoslaBSA490"
        dir.mkdir()
        (dir / "last.json").write_text(json.dumps({
            "sourceMainSha": MAIN, "caseSha256": CASE, "mayReplay": False,
            "status": "BSA490_FIRST_SEND_ATTEMPT_COMPLETE_NOT_INTEGRATED",
        }), encoding="utf8")
        out = self.tick()
        self.assertEqual(out["status"], "BSA491_PREVIOUS_L3_SEND_NOT_REPLAYED")
        self.assertFalse(out["newCodeWorkerStarted"])
        self.assertEqual(self.calls, [])

    def test_an_old_main_request_does_not_trigger_model(self):
        self.handoff(source="c"*40)
        self.assertEqual(self.tick()["status"],
                         "BSA491_L3_IDLE_NO_SOURCE_BOUND_REQUEST")
        self.assertEqual(self.calls, [])

    def test_malformed_existing_status_cannot_infer_success(self):
        self.handoff()
        dir = self.owner / "BoslaBSA490"
        dir.mkdir()
        (dir / "last.json").write_text("not JSON", encoding="utf8")
        self.assertEqual(self.tick()["status"], "BSA491_L3_BOUNDED_HOLD")
        self.assertEqual(self.calls, [])

    def test_stale_main_requires_readback_and_no_model(self):
        self.handoff()
        with patch.object(resident.governor, "git_reconcile", return_value={
            "mainSha": MAIN, "localSha": "f"*40, "branch": "main"}):
            def worker(*args, **kwargs):
                self.fail("must not invoke stale L3")
            x = resident.tick(root=self.root, owner_state=self.owner,
                              state=self.state, consumer=worker)
        self.assertEqual(x["status"], "BSA491_L3_BOUNDED_HOLD")
        self.assertEqual(x["reason"], "BSA491_REPO_REFRESH_PENDING")

    def test_no_second_scheduler_or_old_bsa400_codex_grant(self):
        text = Path(resident.__file__).read_text(encoding="utf8")
        self.assertIn("importlib.reload", text)
        self.assertIn("def loop", text) if "def loop" in text else self.assertIn("def main", text)
        self.assertNotIn("Register-ScheduledTask", text)
        self.assertNotIn("from scripts.bosla_bsa400_continuation_supervisor", text)


if __name__ == "__main__":
    unittest.main()
