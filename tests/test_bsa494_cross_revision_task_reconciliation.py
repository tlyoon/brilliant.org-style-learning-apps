"""BSA494: adversarial cross-revision canonical-task no-replay tests.

No Codex, browser, GitHub mutation, science signature, protected merge or
native scheduler is run. The 106/429 A107 identity is deliberately reproduced
with the immutable SHA fields observed on Dell-115.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from hashlib import sha256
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
        with self.assertRaisesRegex(cross.CrossRevisionHold, "CHANGED_CANDIDATE|IDENTITY_COLLISION"):
            self.classify()
        self.assertFalse((self.owner / "BoslaBSA494").exists())

    def test_renaming_both_issue_and_task_id_does_not_bypass_original_source(self):
        self.current = self.add_case(
            NEW_MAIN, canonical="f" * 64,
            source=SOURCE, frozen=CANDIDATE,
            issue="NEW_NAME_FOR_THE_SAME_A107_SOURCE")
        result = self.classify()
        self.assertEqual(result["status"], cross.SAME_TASK)
        self.assertFalse(result["mayReplayOriginalCase"])
        self.assertEqual(result["sameTaskPriorClaims"], 1)

    def test_changed_candidate_on_same_source_requires_independent_review(self):
        self.current = self.add_case(
            NEW_MAIN, canonical="f" * 64,
            source=SOURCE, frozen="c" * 64,
            issue="RENAMED_A107_REPAIR")
        with self.assertRaisesRegex(cross.CrossRevisionHold,
                                    "CHANGED_CANDIDATE"):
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

    def request(self, main=NEW_MAIN, case_sha=None):
        from scripts import bosla_bsa489_engineering_handoff as handoff
        row = {
            "schemaVersion": 1,
            "kind": "BSA489_INDEPENDENT_ENGINEERING_SOURCE_HANDOFF",
            "status": "BSA489_UNCONSUMED_SOURCE_BOUND_REPAIR_REQUEST",
            "protectedMainSha": main,
            "caseSha256": case_sha or self.current[0],
            "issue": ISSUE, "scienceAcceptedBefore": 106,
            "requiresIndependentWorkerAuthorization": True,
            "modelAuthorizationFromThisRecord": False,
            "protectedMergeAuthorized": False,
            "academicSigningAuthorized": False,
            "studentPublicationAuthorized": False,
            "newAcademicAdmissions": 0, "newProviderCalls": 0,
            "newScheduledTasks": 0,
        }
        folder = self.owner / "BoslaBSA489" / "requests"
        folder.mkdir(parents=True, exist_ok=True)
        canonical = gate.canonical(row)
        (folder / ("request-" + sha256(canonical).hexdigest() + ".json")).write_bytes(
            canonical)
        return row

    def selected_unknown(self):
        return {
            "status": "BSA482_L1_SOURCE_BOUND_TASK_SELECTED",
            "sourceMainSha": NEW_MAIN,
            "decision": {
                "status": gate.STATUS_UNCERTAIN,
                "nextAction": "RECONCILE_PREVIOUS_REVISION_SAME_CANONICAL_TASK",
                "sourceMainSha": NEW_MAIN,
                "caseSha256": self.current[0],
                "codexLaunchPerformed": False,
                "newAcademicAdmissions": 0,
                "studentPublicationAuthorized": False,
            },
        }

    def test_forged_zero_exit_with_terminal_error_does_not_free_disjoint_task(self):
        self.current = self.add_case(
            NEW_MAIN, canonical="c" * 64,
            source="e" * 64, frozen="d" * 64,
            issue="OTHER_INDEPENDENT_REPAIR_TASK", proof="b" * 64)
        digest = gate.sha(self.claim)
        (self.runs / ("completed-" + digest + ".json")).write_bytes(
            gate.canonical({
                "status": "BSA465_CODEX_PROCESS_COMPLETED",
                "claimSha256": digest, "exitCode": 0,
                "errorClass": "UNVERIFIED_ERROR_DESPITE_EXIT_ZERO",
                "newAcademicAdmissions": 0,
                "studentPublicationAuthorized": False,
            }))
        with self.assertRaisesRegex(
                cross.CrossRevisionHold,
                "PRIOR_TERMINAL_SUCCESS_PROOF_INCONSISTENT"):
            self.classify(ancestry=lambda r,a,b: True)
        self.assertFalse((self.owner / "BoslaBSA494").exists())

    def test_bsa489_quarantines_prior_revision_without_new_handoff(self):
        from scripts import bosla_bsa489_engineering_handoff as handoff
        with patch.object(prior, "_native_running_codex", return_value=False):
            first = handoff.prepare(
                selected=self.selected_unknown(),
                state_dir=self.owner / "BoslaBSA400",
                owner_state=self.owner)
            again = handoff.prepare(
                selected=self.selected_unknown(),
                state_dir=self.owner / "BoslaBSA400",
                owner_state=self.owner)
        self.assertEqual(
            first["status"],
            "BSA489_CROSS_HEAD_CANONICAL_TASK_DEFERRED_NO_RESEND")
        self.assertEqual(first["reconciliationSha256"],
                         again["reconciliationSha256"])
        self.assertFalse(first["mayReplayOriginalCase"])
        self.assertEqual(first["modelRequests"], 0)
        self.assertEqual(first["newAcademicAdmissions"], 0)
        self.assertFalse((self.owner / "BoslaBSA489").exists())
        self.assertEqual(len(list((self.owner / "BoslaBSA494").rglob("*.json"))), 1)

    def test_bsa492_keeps_idle_resident_restartable_without_forging_handoff(self):
        from scripts import bosla_bsa489_engineering_handoff as handoff
        from scripts import bosla_bsa492_owner_resident_bootstrap as boot
        from scripts import bosla_bsa483_engineering_role_gate as role
        from scripts import bosla_portable_development_governor as governor
        with patch.object(prior, "_native_running_codex", return_value=False):
            deferred = handoff.prepare(
                selected=self.selected_unknown(),
                state_dir=self.owner / "BoslaBSA400",
                owner_state=self.owner)
            with (patch.object(role, "verified_source_scope", return_value={
                    "l3SourceDevelopmentAuthorized": True,
                    "l2CodexAllowed": False,
                    "protectedMergeAuthorized": False,
                    "academicAdmissionAuthorized": False}),
                  patch.object(governor, "git_reconcile", return_value={
                    "mainSha": NEW_MAIN, "localSha": NEW_MAIN,
                    "branch": "main"}),
                  patch.object(governor, "_call", return_value="")):
                allowed = boot.verify_source_bound_activation(
                    root=self.root, owner_state=self.owner,
                    master={
                        "contractVerificationMode": role.MASTER_STATUS,
                        "remoteFreshnessVerifiedThisCycle": True,
                        "transportAuthenticated": True,
                    },
                    preflight={
                        "status": "BSA488_NO_SEND_HOST_OBSERVED",
                        "sourceMainSha": NEW_MAIN,
                        "noSendInputDesktopObserved": True,
                        "independentWitnessVerified": False,
                        "modelSendAuthorized": False, "modelRequests": 0,
                    },
                    handoff=deferred,
                    postmerge="BSA475_CURRENT_SOURCE_READY")
        self.assertEqual(allowed, NEW_MAIN)
        self.assertFalse((self.owner / "BoslaBSA489").exists())

    def test_bsa490_native_entry_quarantines_before_new_model_or_provider(self):
        from scripts import bosla_bsa490_independent_l3_executor as l3
        from scripts import bosla_portable_development_governor as governor
        original = self.request()
        forbidden = lambda *args, **kwargs: self.fail(
            "BSA494 attempted new global claim, worktree or Codex Send")
        # Do not patch global os.name: pathlib would wrongly create
        # WindowsPath on Linux CI. Patch only the BSA490 module's native
        # platform gate; all effects remain mocked and source-only.
        from types import SimpleNamespace
        fake_native_os = SimpleNamespace(
            name="nt", fdopen=l3.os.fdopen, fsync=l3.os.fsync,
            replace=l3.os.replace)
        with (patch.object(l3, "os", fake_native_os),
              patch.object(l3.sys, "executable", "C:/trusted/pythonw.exe"),
              patch.object(governor, "git_reconcile", return_value={
                  "mainSha": NEW_MAIN, "localSha": NEW_MAIN,
                  "branch": "main"}),
              patch.object(l3, "atomic_global_claim", side_effect=forbidden),
              patch.object(l3, "isolated_worktree", side_effect=forbidden),
              patch.object(prior, "_native_running_codex", return_value=False)):
            result = l3.run_once(root=self.root, owner_state=self.owner)
        self.assertEqual(
            result["status"], "BSA490_CROSS_HEAD_TASK_QUARANTINED_NO_SEND")
        self.assertEqual(result["canonicalTaskId"], ID)
        self.assertFalse(result["mayReplay"])
        self.assertEqual(result["modelRequests"], 0)
        self.assertFalse(result["newCodeWorkerStarted"])
        saved = json.loads((self.owner / "BoslaBSA490" / "last.json").read_text("utf8"))
        self.assertEqual(saved["sourceMainSha"], NEW_MAIN)
        self.assertEqual(saved["status"], result["status"])

    def test_bsa491_recognizes_bsa490_quarantine_without_false_worker_success(self):
        from scripts import bosla_bsa491_independent_l3_resident as resident
        self.request()
        count = []
        def no_model(*, root, owner_state):
            count.append(1)
            return {
                "status": "BSA490_CROSS_HEAD_TASK_QUARANTINED_NO_SEND",
                "sourceMainSha": NEW_MAIN,
                "caseSha256": self.current[0],
                "canonicalTaskId": ID,
                "reconciliationSha256": "b" * 64,
                "nextSafeAction": "SELECT_DIFFERENT_VERIFIED_SOURCE_BOUND_TASK",
                "mayReplay": False, "modelRequests": 0,
            }
        result = resident.tick(
            root=self.root, owner_state=self.owner,
            state=self.owner / "BoslaBSA491",
            current_main=NEW_MAIN, consumer=no_model)
        self.assertEqual(len(count), 1)
        self.assertEqual(
            result["status"], "BSA491_CROSS_HEAD_CANONICAL_TASK_QUARANTINED")
        self.assertFalse(result["newCodeWorkerStarted"])
        self.assertFalse(result["mayReplayOriginalCase"])
        self.assertFalse(result["studentPublicationAuthorized"])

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
