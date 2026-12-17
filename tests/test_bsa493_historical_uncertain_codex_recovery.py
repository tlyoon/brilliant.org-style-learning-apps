"""BSA493 replay historical BSA431/432 recovery against real BSA465 journals.

These adversarial tests NEVER start a model, create a GitHub claim, delete an
old receipt or change a native worker/scheduler. The old Send is always UNKNOWN
when only a write-ahead outcome, empty log and no completed receipt exist.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import unittest

from app_generator.runtime import bsa465_conditional_codex_invocation as gate
from scripts import bosla_bsa493_historical_uncertain_codex_recovery as historic
from scripts import bosla_bsa489_engineering_handoff as handoff
from scripts import bosla_bsa490_independent_l3_executor as l3

MAIN = "a" * 40
CASE = "b" * 64
START = datetime(2026, 12, 16, 23, 51, 42, tzinfo=timezone.utc)
NOW = START + timedelta(hours=7)


class HistoricalUnknownCodexCase(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.owner = Path(temp.name) / "Microvid"
        self.owner.mkdir()
        self.journals = self.owner / "BoslaBSA465"
        self.claims = self.journals / "claims"
        self.runs = self.journals / "runs"
        self.claims.mkdir(parents=True)
        self.runs.mkdir()
        self.claim = {
            "schemaVersion": 1,
            "status": "BSA465_RESERVED_BEFORE_POSSIBLE_SEND",
            "mainSha": MAIN, "caseSha256": CASE,
            "issue": "AUTHORIZED_A107_GEMINI_SOURCE_REVIEW_TRANSPORT_MISSING",
            "globalClaimSha256": "d" * 64,
            "createdAtUtc": START.isoformat(),
            "academicAcceptanceAuthorized": False,
            "studentPublicationAuthorized": False,
        }
        self.stem = gate.sha(self.claim)
        self.claim_path = self.claims / ("claim-" + self.stem + ".json")
        self.claim_path.write_bytes(gate.canonical(self.claim))
        self.outcome_path = self.runs / ("outcome-" + self.stem + ".json")
        self.outcome = {
            "status": "BSA465_CODEX_RESULT_MAY_BE_UNKNOWN",
            "claimSha256": self.stem, "exitCode": None,
            "newAcademicAdmissions": 0,
            "studentPublicationAuthorized": False,
        }
        self.outcome_path.write_bytes(gate.canonical(self.outcome))
        self.log_path = self.runs / ("codex-" + self.stem + ".log")
        self.log_path.write_bytes(b"")

    def recon(self, **kwargs):
        return historic.reconcile(
            owner_state=self.owner, case_sha=CASE, main_sha=MAIN,
            now=kwargs.pop("now", NOW),
            worker_alive=kwargs.pop("worker_alive", False),
            **kwargs)

    def test_age_qualified_uncertain_send_remains_unknown_without_replay(self):
        r = self.recon()
        self.assertEqual(r["status"], "BSA493_AGED_UNCERTAIN_CODEX_DEFERRED_NO_RESEND")
        self.assertFalse(r["modelRequestOutcomeCertain"])
        self.assertTrue(r["originalOutcomeStillUncertain"])
        self.assertFalse(r["mayReplayOriginalCase"])
        self.assertTrue(r["maySelectDifferentSourceBoundTask"])
        self.assertEqual(r["newModelRequests"], 0)
        self.assertEqual(r["logBytes"], 0)
        self.assertEqual(self.outcome_path.read_bytes(), gate.canonical(self.outcome))
        self.assertEqual(self.claim_path.read_bytes(), gate.canonical(self.claim))
        files = list((self.owner / "BoslaBSA493" / "reconciled").glob("*.json"))
        self.assertEqual(len(files), 1)
        self.assertEqual(files[0].name, "reconciliation-" + self.stem + ".json")
        self.assertEqual(r["reconciliationSha256"], gate.sha(json.loads(
            files[0].read_text("utf8"))))

    def test_identical_recovery_reuses_one_receipt_and_no_new_send(self):
        a = self.recon()
        b = self.recon()
        self.assertFalse(a["reconciliationReused"])
        self.assertTrue(b["reconciliationReused"])
        self.assertEqual(a["reconciliationSha256"], b["reconciliationSha256"])
        self.assertEqual(len(list((self.owner / "BoslaBSA493").rglob("*.json"))), 1)

    def test_live_worker_and_too_young_attempt_cannot_be_deferred(self):
        self.assertEqual(self.recon(worker_alive=True)["status"],
                         "BSA493_ORIGINAL_CODEX_PROCESS_STILL_ACTIVE")
        self.assertEqual(self.recon(now=START+timedelta(minutes=7))["status"],
                         "BSA493_ORIGINAL_OUTCOME_TOO_RECENT_TO_DEFER")
        self.assertFalse((self.owner / "BoslaBSA493").exists())

    def test_absent_claim_not_interpreted_as_authorized_send(self):
        self.claim_path.unlink()
        r = self.recon()
        self.assertEqual(r["status"], "BSA493_NO_ORIGINAL_CASE_CLAIM")
        self.assertFalse(r["mayReplayOriginalCase"])

    def test_corrupt_case_or_outcome_holds_without_replay(self):
        with self.subTest("claim"):
            self.claim_path.write_bytes(b"{}")
            with self.assertRaises(historic.UncertainSendHold):
                self.recon()
        self.claim_path.write_bytes(gate.canonical(self.claim))
        for bad in (
            {"status": "BSA465_CODEX_PROCESS_COMPLETED"},
            {"status": "BSA465_CODEX_RESULT_MAY_BE_UNKNOWN",
             "claimSha256": "f" * 64, "exitCode": None},
            {"status": "BSA465_CODEX_RESULT_MAY_BE_UNKNOWN",
             "claimSha256": self.stem, "exitCode": 0},
        ):
            with self.subTest(outcome=bad):
                self.outcome_path.write_bytes(gate.canonical(bad))
                with self.assertRaises(historic.UncertainSendHold):
                    self.recon()
        self.assertFalse((self.owner / "BoslaBSA493").exists())

    def test_changed_forensic_log_after_reconciliation_holds(self):
        self.recon()
        self.log_path.write_bytes(b"new observed data; not proof of completed Send")
        with self.assertRaisesRegex(historic.UncertainSendHold, "TAMPERED"):
            self.recon()

    def test_missing_process_inventory_dependency_fails_closed(self):
        # CI does not install psutil; absence is never proof of no worker.
        from unittest.mock import patch as patch_imports
        with patch_imports.dict("sys.modules", {"psutil": None}):
            with self.assertRaisesRegex(
                    historic.UncertainSendHold,
                    "BSA493_PROCESS_INVENTORY_UNAVAILABLE"):
                historic.inspect(
                    owner_state=self.owner, case_sha=CASE, main_sha=MAIN,
                    now=NOW, worker_alive=None)
        self.assertFalse((self.owner / "BoslaBSA493").exists())

    def test_terminal_receipt_is_independent_and_never_resends(self):
        completed = self.runs / ("completed-" + self.stem + ".json")
        completed.write_text(json.dumps({
            "status": "BSA465_CODEX_PROCESS_COMPLETED",
            "claimSha256": self.stem, "exitCode": 0,
            "newAcademicAdmissions": 0,
            "studentPublicationAuthorized": False,
        }), encoding="utf8")
        r = self.recon()
        self.assertEqual(r["status"], "BSA493_ORIGINAL_SEND_ALREADY_HAS_TERMINAL_RECEIPT")
        self.assertFalse(r["mayReplayOriginalCase"])
        self.assertFalse((self.owner / "BoslaBSA493").exists())

    def test_terminal_unknown_exception_is_aged_without_same_case_retry(self):
        completed = self.runs / ("completed-" + self.stem + ".json")
        completed.write_text(json.dumps({
            "status": "BSA465_CODEX_PROCESS_FAILED_OR_UNCERTAIN",
            "claimSha256": self.stem, "exitCode": None,
            "errorClass": "UNHANDLED_SEND_EXCEPTION_OUTCOME_UNKNOWN_PilotHold",
            "newAcademicAdmissions": 0,
            "studentPublicationAuthorized": False,
        }), encoding="utf8")
        recent = self.recon(now=START + timedelta(minutes=3))
        self.assertEqual(recent["status"], "BSA493_ORIGINAL_OUTCOME_TOO_RECENT_TO_DEFER")
        aged = self.recon()
        self.assertEqual(aged["status"], "BSA493_AGED_UNCERTAIN_CODEX_DEFERRED_NO_RESEND")
        self.assertTrue(aged["terminalUnknownRecorded"])
        self.assertFalse(aged["mayReplayOriginalCase"])
        self.assertFalse(aged["modelRequestOutcomeCertain"])
        self.assertEqual(aged["newModelRequests"], 0)
        self.assertEqual(aged["terminalErrorClass"],
                         "UNHANDLED_SEND_EXCEPTION_OUTCOME_UNKNOWN_PilotHold")

    def test_bsa490_reuses_historical_resolver_not_fatal_polling_old_name(self):
        # BSA490 is the dynamically reloaded worker already deployed in the
        # owner-resident BSA491. This integration takes effect on new main
        # without adding a second Windows scheduled task.
        # Portable CI may not ship psutil. This test injects only a
        # measured no-worker inventory; production must use native evidence.
        with (patch.object(historic, "_native_running_codex", return_value=False),
              self.assertRaisesRegex(
                  l3.L3ConsumeHold, "BSA493_ORIGINAL_SEND_DEFERRED")):
            l3._prior_claims_reconciled(self.owner, CASE)
        self.assertEqual(len(list((self.owner / "BoslaBSA493").rglob("*.json"))), 1)

    def test_bsa489_routes_existing_held_task_to_registered_reconciler(self):
        state = self.owner / "BoslaBSA400"
        cases = state / gate.PROTECTED_CASE_DIR
        cases.mkdir(parents=True)
        case = {
            "schemaVersion": 1, "currentProtectedMainSha": MAIN,
            "academicAcceptedBefore": 106,
            "observedRootCause": self.claim["issue"],
            "dependencyClass": "ENGINEERING_REPAIR_REQUIRED",
            "requiresNewSourceCodePR": True,
            "normalHandlerExecutionVerified": True,
            "newProviderCalls": 0, "newAcademicAdmissions": 0,
            "studentPublicationAuthorized": False,
            "rawModelCodeMayExecute": False,
        }
        digest = gate.sha(case)
        self.claim["caseSha256"] = digest
        self.claim_path.unlink()
        self.stem = gate.sha(self.claim)
        self.claim_path = self.claims / ("claim-" + self.stem + ".json")
        self.claim_path.write_bytes(gate.canonical(self.claim))
        self.outcome_path.unlink()
        self.outcome["claimSha256"] = self.stem
        self.outcome_path = self.runs / ("outcome-" + self.stem + ".json")
        self.outcome_path.write_bytes(gate.canonical(self.outcome))
        self.log_path.unlink()
        self.log_path = self.runs / ("codex-" + self.stem + ".log")
        self.log_path.write_bytes(b"")
        (cases / ("case-" + digest + ".json")).write_bytes(gate.canonical(case))
        selected = {
            "status": "BSA482_L1_SOURCE_BOUND_TASK_SELECTED",
            "sourceMainSha": MAIN,
            "decision": {
                "status": gate.STATUS_UNCERTAIN,
                "sourceMainSha": MAIN, "caseSha256": digest,
                "nextAction": "RECONCILE_ALREADY_RESERVED_CODEX_TASK",
                "codexLaunchPerformed": False,
                "newAcademicAdmissions": 0,
                "studentPublicationAuthorized": False,
            }
        }
        # Production BSA489 reads actual native liveness; this isolated
        # synthetic temp-worktree test injects a verified empty inventory.
        with patch.object(historic, "_native_running_codex", return_value=False):
            r = handoff.prepare(selected=selected, state_dir=state,
                                owner_state=self.owner)
        self.assertEqual(r["status"],
                         "BSA489_PRIOR_CODEX_CLAIM_DEFERRED_NO_RESEND")
        self.assertFalse(r["mayReplayOriginalCase"])
        self.assertEqual(r["modelRequests"], 0)
        self.assertFalse((self.owner / "BoslaBSA489").exists())


if __name__ == "__main__":
    unittest.main()
