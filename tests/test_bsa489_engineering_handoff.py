"""BSA489 source-bound engineering handoff regressions; no model or scheduler."""
from __future__ import annotations

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from app_generator.runtime import bsa465_conditional_codex_invocation as gate
from scripts import bosla_bsa489_engineering_handoff as handoff

MAIN = "d" * 40


class EngineeringHandoffTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name)
        self.state = self.home / "BoslaBSA400"
        (self.state / gate.PROTECTED_CASE_DIR).mkdir(parents=True)
        self.case = {
            "schemaVersion": 1,
            "currentProtectedMainSha": MAIN,
            "academicAcceptedBefore": 106,
            "observedRootCause": "NEW_SOURCE_BOUND_ENGINEERING_DEFECT",
            "requiresNewSourceCodePR": True,
            "normalHandlerExecutionVerified": True,
            "newAcademicAdmissions": 0,
            "studentPublicationAuthorized": False,
            "rawModelCodeMayExecute": False,
            "newProviderCalls": 0,
            "dependencyClass": "ENGINEERING_REPAIR_REQUIRED",
        }
        self.digest = gate.sha(self.case)
        self.case_file = self.state / gate.PROTECTED_CASE_DIR / ("case-" + self.digest + ".json")
        self.case_file.write_text(json.dumps(self.case), encoding="utf-8")
        self.selected = {
            "status": "BSA482_L1_SOURCE_BOUND_TASK_SELECTED",
            "sourceMainSha": MAIN,
            "decision": {
                "status": gate.STATUS_DISABLED,
                "caseSha256": self.digest,
                "sourceMainSha": MAIN,
                "codexLaunchPerformed": False,
                "newAcademicAdmissions": 0,
                "studentPublicationAuthorized": False,
            },
        }

    def call(self, **changes):
        source = {**self.selected, **changes}
        return handoff.prepare(selected=source, state_dir=self.state, owner_state=self.home)

    def test_creates_one_exact_non_authorizing_task(self):
        first = self.call()
        second = self.call()
        self.assertEqual(first["status"], "BSA489_SOURCE_BOUND_HANDOFF_CREATED")
        self.assertEqual(second["status"], "BSA489_EXISTING_HANDOFF_REUSED")
        self.assertFalse(first["newCodeWorkerStarted"])
        paths = list((self.home / "BoslaBSA489" / "requests").glob("request-*.json"))
        self.assertEqual(len(paths), 1)
        record = json.loads(paths[0].read_text(encoding="utf-8"))
        self.assertEqual(record["caseSha256"], self.digest)
        self.assertEqual(record["protectedMainSha"], MAIN)
        self.assertFalse(record["modelAuthorizationFromThisRecord"])
        self.assertFalse(record["protectedMergeAuthorized"])
        self.assertFalse(record["academicSigningAuthorized"])
        self.assertEqual(record["newScheduledTasks"], 0)
        self.assertEqual(record["newAcademicAdmissions"], 0)

    def test_stale_or_unverified_plans_cannot_create_requests(self):
        variants = (
            {"status": "BSA482_L1_NO_VERIFIED_DISPATCH"},
            {"sourceMainSha": "a" * 40},
            {"decision": {**self.selected["decision"], "caseSha256": "a" * 64}},
            {"decision": {**self.selected["decision"], "codexLaunchPerformed": True}},
            {"decision": {**self.selected["decision"], "studentPublicationAuthorized": True}},
            {"decision": {**self.selected["decision"], "status": gate.STATUS_UNVERIFIED}},
        )
        for row in variants:
            with self.subTest(row=row):
                with self.assertRaises(handoff.HandoffHold):
                    self.call(**row)

    def test_modifying_original_case_without_repinning_fails(self):
        self.case["observedRootCause"] = "CHANGED"
        self.case_file.write_text(json.dumps(self.case), encoding="utf-8")
        with self.assertRaisesRegex(handoff.HandoffHold, "INCONSISTENT"):
            self.call()
        self.assertFalse((self.home / "BoslaBSA489").exists())

    def test_malicious_prompt_issue_is_rejected_without_write(self):
        for malicious in ("bad\ninstructions", "bad{json}", "bad\\escape", "bad\"quote", "bad'quote"):
            with self.subTest(malicious=malicious):
                item = {**self.case, "observedRootCause": malicious}
                digest = gate.sha(item)
                target = self.state / gate.PROTECTED_CASE_DIR / ("case-" + digest + ".json")
                target.write_text(json.dumps(item), encoding="utf-8")
                selected = {**self.selected, "decision": {
                    **self.selected["decision"], "caseSha256": digest}}
                with self.assertRaisesRegex(handoff.HandoffHold, "UNSAFE_FAILURE_ISSUE"):
                    handoff.prepare(selected=selected, state_dir=self.state, owner_state=self.home)

    def test_existing_request_tamper_detected_without_replay(self):
        self.call()
        file = next((self.home / "BoslaBSA489" / "requests").glob("request-*.json"))
        file.write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(handoff.HandoffHold, "TAMPERED"):
            self.call()

    def test_symlink_original_case_cannot_be_accepted(self):
        self.case_file.unlink()
        try:
            self.case_file.symlink_to(self.home / "wrong.json")
        except (OSError, NotImplementedError):
            self.skipTest("Windows symlink privilege unavailable")
        with self.assertRaises(handoff.HandoffHold):
            self.call()


if __name__ == "__main__":
    unittest.main()
