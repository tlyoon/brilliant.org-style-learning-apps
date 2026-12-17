"""BSA494: adversarial cross-revision canonical-task no-replay tests.

No Codex, browser, GitHub mutation, science signature, protected merge or
native scheduler is run. The 106/429 A107 identity is deliberately reproduced
with the immutable SHA fields observed on Dell-115.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch
import unittest

from app_generator.runtime import bsa465_conditional_codex_invocation as gate
from scripts import bosla_bsa494_cross_revision_task_reconciliation as cross
from scripts import bosla_bsa493_historical_uncertain_codex_recovery as prior

OLD_MAIN = "1" * 40
NEW_MAIN = "2" * 40
ID = "66847a8e6236deb38f974aa73bef327868559e39affa63daac770053478de881"
SOURCE = "cdbea066436ace273b94aedc2eb1b22f94d0fd5b0b3f810d6bfc27469a5e7b50"
CANDIDATE = "454715ec1a3e23ce19099d4f1ed56babb1de3c8561473b9072c6e01ffbae9c38"
PROOF = "8ffce762c7cf333234e3ffc5ae0d47c6fbbb8249dc169bf955bf6a987bd66b53"
ISSUE = "AUTHORIZED_A107_GEMINI_SOURCE_REVIEW_TRANSPORT_MISSING"
START = datetime(2026, 12, 16, 23, 51, 42, tzinfo=timezone.utc)
NOW = START + timedelta(hours=10)


class CrossRevisionCanonicalTaskTests(TestCase):
    def setUp(self):
        d = TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name)
        self.owner = self.root / "Microvid"
        self.owner.mkdir()
        self.cases = self.owner / "BoslaBSA400" / gate.PROTECTED_CASE_DIR
        self.cases.mkdir(parents=True)
        self.claims = self.owner / "BoslaBSA465" / "claims"
        self.runs = self.owner / "BoslaBSA465" / "runs"
        self.claims.mkdir(parents=True)
        self.runs.mkdir()
        self.old = self.add_case(OLD_MAIN)
        self.current = self.add_case(NEW_MAIN)
        self.claim = self.add_claim(OLD_MAIN, self.old[0])
        self.log = self.runs / ("codex-" + gate.sha(self.claim) + ".log")
        self.log.write_bytes(b"")
        self.new_report = None

    def add_case(self, main, *, canonical=ID, source=SOURCE,
                 frozen=CANDIDATE, issue=ISSUE, frontier=106, proof=PROOF):
        case = {
            "schemaVersion": 1, "currentProtectedMainSha": main,
            "canonicalTaskId": canonical,
            "originalSourceSha256": source,
            "frozenCandidateSha256": frozen,
            "sourceProofEvidenceSha256": proof,
            "academicAcceptedBefore": frontier,
            "observedRootCause": issue,
            "registeredIncidentId": "BSA-20261212-459",
            "historicalRegisteredRemedyIds": ["BSA-20261212-459"],
            "noIdenticalRepairReplay": True,
            "requiresNewSourceCodePR": True,
            "normalHandlerExecutionVerified": True,
            "dependencyClass": "ENGINEERING_REPAIR_REQUIRED",
            "rawModelCodeMayExecute": False,
            "newProviderCalls": 0,
            "newAcademicAdmissions": 0,
            "studentPublicationAuthorized": False,
        }
        digest = gate.sha(case)
        (self.cases / ("case-" + digest + ".json")).write_bytes(
            gate.canonical(case))
        return digest, case

    def add_claim(self, main, case_sha, *, issue=ISSUE, created=START):
        obj = {
            "schemaVersion": 1,
            "status": "BSA465_RESERVED_BEFORE_POSSIBLE_SEND",
            "mainSha": main, "caseSha256": case_sha,
            "issue": issue, "globalClaimSha256": "b"*64,
            "academicAcceptanceAuthorized": False,
            "studentPublicationAuthorized": False,
            "createdAtUtc": created.isoformat(),
        }
        digest = gate.sha(obj)
        (self.claims / ("claim-" + digest + ".json")).write_bytes(
            gate.canonical(obj))
        (self.runs / ("outcome-" + digest + ".json")).write_bytes(
            gate.canonical({
                "status": "BSA465_CODEX_RESULT_MAY_BE_UNKNOWN",
                "claimSha256": digest, "exitCode": None,
                "newAcademicAdmissions": 0,
                "studentPublicationAuthorized": False,
            }))
        return obj

    def classify(self, *, current=None, worker=False,
                 ancestry=None, at=NOW):
        return cross.inspect(
            owner_state=self.owner, main_sha=NEW_MAIN,
            case_sha=self.current[0] if current is None else current,
            root=self.root, now=at, worker_alive=worker,
            ancestry_checker=ancestry)

    def defer(self, *, ancestry=None):
        return cross.reconcile(
            owner_state=self.owner, main_sha=NEW_MAIN,
            case_sha=self.current[0],
            root=self.root, now=NOW, worker_alive=False,
            ancestry_checker=ancestry)

    def test_actual_a107_across_main_is_not_a_new_send(self):
        finding = self.classify()
        self.assertEqual(finding["status"], cross.SAME_TASK)
        self.assertEqual(finding["canonicalTaskId"], ID)
        self.assertEqual(finding["sameTaskPriorClaims"], 1)
        self.assertEqual(finding["priorClaims"][0]["priorCaseSha256"], self.old[0])
        self.assertFalse(finding["mayReplayOriginalCase"])
        self.assertEqual(finding["newModelRequests"], 0)
        self.assertEqual(finding["newAcademicAdmissions"], 0)
        self.assertFalse((self.owner / "BoslaBSA493").exists())
        self.assertFalse((self.owner / "BoslaBSA494").exists())

    def test_readonly_old_claim_unknown_and_deduplicated_cross_head_receipts(self):
        original_claim_bytes = next(self.claims.glob("claim-*.json")).read_bytes()
        original_outcome_bytes = next(self.runs.glob("outcome-*.json")).read_bytes()
        original_log_bytes = self.log.read_bytes()
        first = self.defer()
        again = self.defer()
        self.assertEqual(first["status"], cross.SAME_TASK)
        self.assertEqual(first["reconciliationSha256"], again["reconciliationSha256"])
        self.assertFalse(first["reconciliationReused"])
        self.assertTrue(again["reconciliationReused"])
        self.assertEqual(len(list((self.owner / "BoslaBSA493").rglob("*.json"))), 1)
        self.assertEqual(len(list((self.owner / "BoslaBSA494").rglob("*.json"))), 1)
        self.assertFalse(first["mayReplayOriginalCase"])
        self.assertFalse(first["newCodeWorkerStarted"])
        self.assertEqual(first["newScheduledTasks"], 0)
        self.assertEqual(original_claim_bytes, next(self.claims.glob("claim-*.json")).read_bytes())
        self.assertEqual(original_outcome_bytes, next(self.runs.glob("outcome-*.json")).read_bytes())
        self.assertEqual(original_log_bytes, self.log.read_bytes())
        self.assertEqual(len(list(self.runs.glob("completed-*.json"))), 0)

    def test_renamed_task_id_cannot_bypass_source_identity(self):
        new = self.add_case(NEW_MAIN, canonical="f"*64)
        self.current = new
        self.assertEqual(self.classify()["status"], cross.SAME_TASK)
        self.assertFalse(self.defer()["mayReplayOriginalCase"])

    def test_reused_canonical_id_with_changed_candidate_requires_review(self):
        self.current = self.add_case(NEW_MAIN, frozen="e"*64)
        with self.assertRaisesRegex(cross.CrossRevisionHold, "IDENTITY_COLLISION"):
            self.classify()
        self.assertFalse((self.owner / "BoslaBSA494").exists())

    def test_live_worker_or_recent_unknown_is_not_deferred(self):
        active = self.classify(worker=True)
        self.assertEqual(active["status"], cross.PRIOR_HOLD)
        self.assertFalse(active["mayReplayOriginalCase"])
        recent = self.classify(at=START + timedelta(minutes=3))
        self.assertEqual(recent["status"], cross.PRIOR_HOLD)
        self.assertFalse((self.owner / "BoslaBSA493").exists())

    def test_truly_distinct_task_may_proceed_only_after_old_claim_deferred(self):
        self.current = self.add_case(
            NEW_MAIN, canonical="c"*64, source="e"*64,
            frozen="d"*64, issue="OTHER_INDEPENDENT_REPAIR_TASK", proof="b"*64)
        proof = []
        def check(root, old, new):
            proof.append((old, new))
            return True
        evidence = self.classify(ancestry=check)
        self.assertEqual(evidence["status"], cross.DISTINCT_OK)
        self.assertEqual(proof, [(OLD_MAIN, NEW_MAIN)])
        self.assertEqual(self.defer(ancestry=check)["status"], cross.DISTINCT_OK)
        self.assertFalse((self.owner / "BoslaBSA494").exists())
        self.assertEqual(len(list((self.owner / "BoslaBSA493").rglob("*.json"))), 1)

    def test_untrusted_or_divergent_git_ancestry_is_not_new_authorization(self):
        self.current = self.add_case(
            NEW_MAIN, canonical="c"*64, source="e"*64,
            issue="DIFFERENT_REPAIR_SCOPE")
        with self.assertRaises(cross.CrossRevisionHold):
            self.classify(ancestry=lambda a,b,c: False)
        with patch.object(cross, "_ancestry", side_effect=cross.CrossRevisionHold(
                "BSA494_PRIOR_CLAIM_NOT_ON_CURRENT_PROTECTED_ANCESTRY")):
            with self.assertRaises(cross.CrossRevisionHold):
                self.classify()
        self.assertFalse((self.owner / "BoslaBSA494").exists())

    def test_claim_or_original_source_tampering_never_enables_send(self):
        old_case_file = self.cases / ("case-" + self.old[0] + ".json")
        old_case_file.write_text("{}", encoding="utf8")
        with self.assertRaisesRegex(cross.CrossRevisionHold, "ORIGINAL_CASE"):
            self.classify()
        self.assertFalse((self.owner / "BoslaBSA494").exists())

    def test_terminal_success_on_same_canonical_task_still_blocks_replay(self):
        digest = gate.sha(self.claim)
        (self.runs / ("completed-" + digest + ".json")).write_bytes(
            gate.canonical({
                "status": "BSA465_CODEX_PROCESS_COMPLETED",
                "claimSha256": digest, "exitCode": 0,
                "errorClass": None, "newAcademicAdmissions": 0,
                "studentPublicationAuthorized": False,
            }))
        # Terminal success could be a proposal, not independent code adoption;
        # the same canonical task cannot be silently reissued under new main.
        out = self.classify()
        self.assertEqual(out["status"], cross.SAME_TASK)
        self.assertFalse(out["priorClaims"][0]["originalOutcomeStillUncertain"])
        self.assertFalse(self.defer()["mayReplayOriginalCase"])


if __name__ == "__main__":
    unittest.main()
