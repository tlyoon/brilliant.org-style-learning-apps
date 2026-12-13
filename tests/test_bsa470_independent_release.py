"""BSA470 hostile regression: independent source release and no merge replay."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from app_generator.runtime.bsa468_recovery_graph import choose_safe_lane
from scripts import bosla_bsa443_reviewed_integration_broker as legacy
from scripts import bosla_bsa444_general_reviewed_integration as standing
from scripts import bosla_bsa470_independent_release as bootstrap
from scripts import bosla_bsa470_state_io as store

HEAD = "a" * 40
MAIN = "b" * 40
PROOF_SHA = "c" * 64


class IndependentReleaseTest(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "repo"
        self.root.mkdir()
        self.state = Path(self.tmp.name) / "state"
        self.state.mkdir()
        self.private = Path(self.tmp.name) / "private"
        self.private.mkdir()
        self.lease = Path(self.tmp.name) / "lease.json"
        store._write(self.state / "last-completed.json", {
            "currentMainSha": MAIN, "scientificAccepted": 106,
            "newAcademicAdmissions": 0, "publicationAuthorized": False})
        self.proof = {
            "status": bootstrap.SCIENCE_STATUS,
            "academicProofHead": HEAD,
            "independentlyAccepted": 106,
            "verifiedEvidenceSha256": PROOF_SHA,
            "newAcademicAdmissions": 0,
            "publicationAuthorized": False}
        self.git = {"mainSha": MAIN, "localSha": MAIN, "branch": "main"}

    def _mock_originals(self):
        """Mock only preverified original adapters; BSA444 remains test spy."""
        from contextlib import ExitStack
        stack = ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(patch.object(
            bootstrap.governor, "validate_project_policy",
            return_value={"codexAllowed": False}))
        stack.enter_context(patch.object(
            bootstrap, "_verify_master_lease",
            return_value={"masterSha256": PROOF_SHA, "liveLeaseFresh": True}))
        stack.enter_context(patch.object(
            bootstrap.governor, "git_reconcile", return_value=self.git))
        stack.enter_context(patch.object(
            bootstrap, "_reopen_original_science", return_value=self.proof))
        stack.enter_context(patch.object(
            bootstrap, "independently_reopen_latest_signed_stage",
            return_value={"verifiedCount": 106, "sourceHead": HEAD}))
        return stack

    def test_no_controller_checkpoint_needed_for_l0(self):
        self._mock_originals()
        (self.state / "last-completed.json").unlink()
        with patch.object(standing, "reconcile",
                          return_value={"status": "BSA444_NO_ELIGIBLE_PR"}):
            r = bootstrap.release_one(root=self.root, state=self.state,
                                      private=self.private, lease=self.lease)
        self.assertEqual(r["status"], "BSA470_INDEPENDENT_RELEASE_EVALUATED")
        self.assertEqual(r["nativeCheckpointStatus"],
                         "ABSENT_NO_CONTROLLER_REQUIRED")
        self.assertEqual(r["newAcademicAdmissions"], 0)

    def test_stale_controller_main_cannot_block_independent_l0(self):
        self._mock_originals()
        store._write(self.state / "last-completed.json", {
            "currentMainSha": "f" * 40, "scientificAccepted": 106,
            "newAcademicAdmissions": 0, "publicationAuthorized": False})
        with patch.object(standing, "reconcile",
                          return_value={"status": "BSA444_NO_ELIGIBLE_PR"}):
            r = bootstrap.release_one(root=self.root, state=self.state,
                                      private=self.private, lease=self.lease)
        self.assertEqual(r["status"], "BSA470_INDEPENDENT_RELEASE_EVALUATED")
        self.assertEqual(r["nativeCheckpointStatus"],
                         "STALE_CHECKPOINT_NOT_RELEASE_AUTHORITY")

    def test_native_checkpoint_claim_above_signed_frontier_is_rejected(self):
        self._mock_originals()
        store._write(self.state / "last-completed.json", {
            "currentMainSha": MAIN, "scientificAccepted": 107,
            "newAcademicAdmissions": 0, "publicationAuthorized": False})
        with patch.object(standing, "reconcile") as broker:
            r = bootstrap.release_one(root=self.root, state=self.state,
                                      private=self.private, lease=self.lease)
        self.assertEqual(r["status"], "BSA470_SCOPED_RELEASE_HELD")
        self.assertIn("UNVERIFIED_NATIVE_FRONTIER", r["hold"]["errorCode"])
        broker.assert_not_called()

    def test_independent_signer_source_head_disagreement_is_rejected(self):
        self._mock_originals()
        with patch.object(bootstrap, "independently_reopen_latest_signed_stage",
                          return_value={"verifiedCount": 106,
                                        "sourceHead": "f" * 40}):
            with patch.object(standing, "reconcile") as broker:
                r = bootstrap.release_one(root=self.root, state=self.state,
                                          private=self.private, lease=self.lease)
        self.assertEqual(r["status"], "BSA470_SCOPED_RELEASE_HELD")
        self.assertIn("FRONTIER_MISMATCH", r["hold"]["errorCode"])
        broker.assert_not_called()

    def test_independent_signed_frontier_wrong_count_refused(self):
        self._mock_originals()
        with patch.object(bootstrap, "independently_reopen_latest_signed_stage",
                          return_value={"verifiedCount": 430,
                                        "sourceHead": HEAD}):
            with patch.object(standing, "reconcile") as broker:
                r = bootstrap.release_one(root=self.root, state=self.state,
                                          private=self.private, lease=self.lease)
        self.assertEqual(r["status"], "BSA470_SCOPED_RELEASE_HELD")
        self.assertIn("FRONTIER_INVALID", r["hold"]["errorCode"])
        broker.assert_not_called()

    def test_controller_checkpoint_forged_publication_claim_rejected(self):
        self._mock_originals()
        store._write(self.state / "last-completed.json", {
            "currentMainSha": MAIN, "scientificAccepted": 106,
            "newAcademicAdmissions": 0, "publicationAuthorized": True})
        with patch.object(standing, "reconcile") as broker:
            r = bootstrap.release_one(root=self.root, state=self.state,
                                      private=self.private, lease=self.lease)
        self.assertEqual(r["status"], "BSA470_SCOPED_RELEASE_HELD")
        broker.assert_not_called()

    def test_atomic_state_roundtrip(self):
        path = self.state / "nested" / "record.json"
        store._write(path, {"x": [1, 2], "source": "original"})
        self.assertEqual(store._read(path)["x"], [1, 2])

    def test_reject_nonobject_or_oversize_state(self):
        path = self.state / "bad.json"
        path.write_text("[]", encoding="utf8")
        with self.assertRaises(store.StateHold):
            store._read(path)
        path.write_text(json.dumps({"x": "a" * 300}), encoding="utf8")
        with self.assertRaises(store.StateHold):
            store._read(path, maximum=40)

    def test_missing_record_does_not_become_permission(self):
        with self.assertRaises(store.StateHold):
            store._read(self.state / "nonexistent.json")

    def test_reject_nonfinite_state_payload(self):
        with self.assertRaises(ValueError):
            store._write(self.state / "nan.json", {"x": float("nan")})

    def test_bsa444_duplicate_identical_intent_requires_readback(self):
        standing._record_intent(self.state, 291, HEAD, MAIN)
        file = standing._intent_file(self.state, 291)
        original = file.read_bytes()
        with self.assertRaisesRegex(
                standing.ReviewHold, "PRIOR_MERGE_INTENT_REQUIRES_READBACK"):
            standing._record_intent(self.state, 291, HEAD, MAIN)
        self.assertEqual(file.read_bytes(), original)

    def test_bsa444_different_head_rejects_intent_replay(self):
        standing._record_intent(self.state, 291, HEAD, MAIN)
        with self.assertRaisesRegex(
                standing.ReviewHold, "PRIOR_UNCERTAIN_MERGE_INTENT"):
            standing._record_intent(self.state, 291, "f" * 40, MAIN)

    def test_bsa443_identical_intent_rejected(self):
        legacy._record_merge_intent(
            self.state, pr=288, head=HEAD, old_main=MAIN)
        with self.assertRaisesRegex(
                legacy.IntegrationHold, "PRIOR_MERGE_INTENT_REQUIRES_READBACK"):
            legacy._record_merge_intent(
                self.state, pr=288, head=HEAD, old_main=MAIN)

    def test_same_hold_is_one_content_addressed_event(self):
        a = bootstrap._hold_once(self.state, code="MISSING_PERMISSION", main=MAIN)
        b = bootstrap._hold_once(self.state, code="MISSING_PERMISSION", main=MAIN)
        self.assertEqual(a["status"], "BSA470_NEW_SCOPED_HOLD")
        self.assertEqual(b["status"], "BSA470_EXISTING_SCOPED_HOLD")
        self.assertEqual(a["holdSha256"], b["holdSha256"])
        self.assertEqual(len(list(self.state.glob("bsa470-scoped-hold-*"))), 1)

    def test_tampered_existing_hold_cannot_pass_replay(self):
        a = bootstrap._hold_once(self.state, code="MISSING_PERMISSION")
        file = self.state / ("bsa470-scoped-hold-" + a["holdSha256"] + ".json")
        file.write_text('{"forged":true}\n', encoding="utf8")
        with self.assertRaisesRegex(
                bootstrap.ReleaseHold, "EXISTING_HOLD_TAMPERED"):
            bootstrap._hold_once(self.state, code="MISSING_PERMISSION")

    def test_forged_master_integrity_does_not_authenticate(self):
        store._write(self.lease, {
            "taskName": "BoslaBSA400-NoCodex-Dell115",
            "masterFileId": bootstrap.governor.MASTER_ID,
            "verifiedVia": "AUTHENTICATED_GOOGLE_DRIVE_CONNECTOR",
            "integritySha256": "0" * 64})
        with self.assertRaisesRegex(
                bootstrap.ReleaseHold, "LEASE_NOT_VERIFIED"):
            bootstrap._verify_master_lease(
                self.root, self.lease, execute=False,
                now=datetime.now(timezone.utc))

    def test_expired_master_cannot_mutate_but_can_read_pinned(self):
        now = datetime(2026, 12, 13, tzinfo=timezone.utc)
        body = {
            "taskName": "BoslaBSA400-NoCodex-Dell115",
            "masterFileId": bootstrap.governor.MASTER_ID,
            "verifiedVia": "AUTHENTICATED_GOOGLE_DRIVE_CONNECTOR",
            "authenticatedAtUtc": (now - timedelta(hours=25)).isoformat(),
            "validUntilUtc": (now - timedelta(hours=1)).isoformat(),
            "masterSha256": PROOF_SHA, "masterRevision": "r1"}
        store._write(self.lease, {
            **body, "integritySha256": bootstrap._digest(body)})
        with patch.object(bootstrap.governor, "validate_master"):
            self.assertFalse(bootstrap._verify_master_lease(
                self.root, self.lease, execute=False,
                now=now)["liveLeaseFresh"])
            with self.assertRaisesRegex(
                    bootstrap.ReleaseHold, "FRESH_LIVE_MASTER_REQUIRED"):
                bootstrap._verify_master_lease(
                    self.root, self.lease, execute=True, now=now)

    def test_original_pdf_hash_mismatch_blocks_reuse(self):
        with patch.object(bootstrap, "_hash_file", return_value="0" * 64):
            with self.assertRaisesRegex(
                    bootstrap.ReleaseHold, "ORIGINAL_SERWAY"):
                bootstrap._reopen_original_science(self.private, 106)

    def test_fake_signer_result_cannot_change_frontier(self):
        owner = {
            "sourceSha256": bootstrap.SOURCE_SHA,
            "candidateSha256": bootstrap.CANDIDATE_SHA, "gitHead": HEAD}
        with patch.object(bootstrap, "_hash_file",
                          side_effect=[bootstrap.SOURCE_SHA,
                                       bootstrap.CANDIDATE_SHA]), \
             patch.object(bootstrap, "read_long_horizon_development",
                          return_value=owner), \
             patch.object(bootstrap.science, "reconcile_independent_science",
                          return_value={
                              "status": "NOT_SIGNED", "acceptedCount": 107,
                              "independentVerifierExecuted": False,
                              "publicationAuthorized": False}):
            with self.assertRaisesRegex(
                    bootstrap.ReleaseHold, "READBACK_UNVERIFIED"):
                bootstrap._reopen_original_science(self.private, 106)

    def test_original_reproof_never_claims_new_admission(self):
        owner = {
            "sourceSha256": bootstrap.SOURCE_SHA,
            "candidateSha256": bootstrap.CANDIDATE_SHA, "gitHead": HEAD}
        def verified(*, private, state, head, now, cycle):
            state["scienceAcceptance"]["verifiedEvidenceSha256"] = PROOF_SHA
            return {"status": "BSA303_SIGNED_SCIENTIFIC_PROGRESS_RECONCILED",
                    "acceptedCount": 106,
                    "independentVerifierExecuted": True,
                    "publicationAuthorized": False}
        with patch.object(bootstrap, "_hash_file",
                          side_effect=[bootstrap.SOURCE_SHA,
                                       bootstrap.CANDIDATE_SHA]), \
             patch.object(bootstrap, "read_long_horizon_development",
                          return_value=owner), \
             patch.object(bootstrap.science, "reconcile_independent_science",
                          side_effect=verified):
            result = bootstrap._reopen_original_science(self.private, 106)
        self.assertEqual(result["status"], bootstrap.SCIENCE_STATUS)
        self.assertEqual(result["independentlyAccepted"], 106)
        self.assertEqual(result["newAcademicAdmissions"], 0)

    def test_blocked_pr_does_not_block_independent_safe_lane(self):
        self._mock_originals()
        tasks = [{"id": "BSA470-QA", "dependsOn": [], "state": "READY",
                  "action": "RUN_OFFLINE_QA",
                  "evidenceSha256": PROOF_SHA}]
        with patch.object(standing, "reconcile", return_value={
                "status": "BSA444_NO_INDEPENDENTLY_APPROVED_ELIGIBLE_CODE_PR",
                "technicalReviewHolds": [{"pr": 313,
                                          "reason": "MISSING_PERMISSION"}]
                }) as broker:
            result = bootstrap.release_one(
                root=self.root, state=self.state, private=self.private,
                lease=self.lease, independent_tasks=tasks)
        self.assertEqual(result["status"], "BSA470_INDEPENDENT_RELEASE_EVALUATED")
        self.assertEqual(result["independentSafeLane"]["taskId"], "BSA470-QA")
        self.assertFalse(result["independentSafeLane"]["authorizesEffect"])
        self.assertEqual(result["newAcademicAdmissions"], 0)
        self.assertFalse(broker.call_args.kwargs["execute"])

    def test_forged_arbitrary_action_not_dispatched(self):
        tasks = [{"id": "UNTRUSTED", "dependsOn": [], "state": "READY",
                  "action": "MERGE_PROTECTED_MAIN",
                  "evidenceSha256": PROOF_SHA}]
        self.assertFalse(choose_safe_lane(tasks)["authorizesEffect"])
        self.assertNotIn("taskId", choose_safe_lane(tasks))

    def test_current_main_must_equal_installed_source(self):
        self._mock_originals()
        self.git["localSha"] = "d" * 40
        with patch.object(standing, "reconcile") as broker:
            result = bootstrap.release_one(
                root=self.root, state=self.state, private=self.private,
                lease=self.lease)
        self.assertEqual(result["status"], "BSA470_SCOPED_RELEASE_HELD")
        self.assertIn("PROTECTED_MAIN", result["hold"]["errorCode"])
        broker.assert_not_called()

    def test_source_science_cannot_be_substituted_from_input(self):
        self._mock_originals()
        with patch.object(bootstrap, "_reopen_original_science",
                          side_effect=bootstrap.ReleaseHold("BAD_SOURCE")), \
             patch.object(standing, "reconcile") as broker:
            result = bootstrap.release_one(
                root=self.root, state=self.state, private=self.private,
                lease=self.lease)
        self.assertEqual(result["status"], "BSA470_SCOPED_RELEASE_HELD")
        broker.assert_not_called()

    def test_exact_owner_json_alone_cannot_merge_from_l0(self):
        self._mock_originals()
        decision = {"pr": 314, "headSha": HEAD, "mainBefore": MAIN,
                    "authorizationMode":
                        "BSA456_EXPLICIT_OWNER_EXACT_HEAD_DUAL_CI",
                    "reviewers": []}
        eligible = {"status": "BSA444_STANDING_APPROVED_CODE_ELIGIBLE",
                    "authorizationMode":
                        "BSA456_EXPLICIT_OWNER_EXACT_HEAD_DUAL_CI",
                    "pr": 314, "headSha": HEAD, "releaseDecision": decision}
        with patch.object(bootstrap, "ROOT", self.root), \
             patch.object(bootstrap, "STATE_DIR", self.state), \
             patch.object(bootstrap, "PRIVATE", self.private), \
             patch.object(bootstrap, "LEASE", self.lease), \
             patch.object(standing, "reconcile",
                          return_value=eligible) as broker:
            result = bootstrap.release_one(
                root=self.root, state=self.state, private=self.private,
                lease=self.lease, execute=True)
        self.assertEqual(result["status"], "BSA470_SCOPED_RELEASE_HELD")
        self.assertIn("INDEPENDENT_OWNER_ISSUER", result["hold"]["errorCode"])
        self.assertEqual(broker.call_count, 1)
        self.assertFalse(broker.call_args.kwargs["execute"])

    def test_eligible_standing_route_rechecked_before_effect(self):
        self._mock_originals()
        decision = {"pr": 314, "headSha": HEAD, "mainBefore": MAIN,
                    "authorizationMode": "OWNER_DELEGATED_DUAL_CI",
                    "reviewers": []}
        ready = {"status": "BSA444_STANDING_APPROVED_CODE_ELIGIBLE",
                 "pr": 314, "headSha": HEAD, "releaseDecision": decision,
                 "authorizationMode": "OWNER_DELEGATED_DUAL_CI"}
        claimed = {"status": "BSA444_APPROVED_CODE_MERGED_GUARDED_DEPLOYED",
                   "pr": 314, "headSha": HEAD, "mainBefore": MAIN,
                   "authorizationMode": "OWNER_DELEGATED_DUAL_CI"}
        with patch.object(bootstrap, "ROOT", self.root), \
             patch.object(bootstrap, "STATE_DIR", self.state), \
             patch.object(bootstrap, "PRIVATE", self.private), \
             patch.object(bootstrap, "LEASE", self.lease), \
             patch.object(standing, "reconcile",
                          side_effect=[ready, claimed]) as broker:
            result = bootstrap.release_one(
                root=self.root, state=self.state, private=self.private,
                lease=self.lease, execute=True)
        self.assertEqual(result["release"], claimed)
        self.assertEqual([v.kwargs["execute"] for v in
                          broker.call_args_list], [False, True])
        self.assertFalse(result["authorizesEffect"])
        self.assertEqual(result["newAcademicAdmissions"], 0)

    def test_swapped_second_pass_merge_receipt_is_not_accepted(self):
        self._mock_originals()
        decision={"pr":314,"headSha":HEAD,"mainBefore":MAIN,
                  "authorizationMode":"OWNER_DELEGATED_DUAL_CI",
                  "reviewers":[]}
        ready={"status":"BSA444_STANDING_APPROVED_CODE_ELIGIBLE",
               "pr":314,"headSha":HEAD,
               "authorizationMode":"OWNER_DELEGATED_DUAL_CI",
               "releaseDecision":decision}
        swapped={"status":"BSA444_APPROVED_CODE_MERGED_GUARDED_DEPLOYED",
                 "pr":315,"headSha":HEAD,"mainBefore":MAIN,
                 "authorizationMode":"OWNER_DELEGATED_DUAL_CI"}
        with patch.object(bootstrap,"ROOT",self.root), \
             patch.object(bootstrap,"STATE_DIR",self.state), \
             patch.object(bootstrap,"PRIVATE",self.private), \
             patch.object(bootstrap,"LEASE",self.lease), \
             patch.object(standing,"reconcile",
                          side_effect=[ready,swapped]) as integration:
            result=bootstrap.release_one(
                root=self.root,state=self.state,private=self.private,
                lease=self.lease,execute=True)
        self.assertEqual(result["status"],"BSA470_SCOPED_RELEASE_HELD")
        self.assertIn("BSA473_EXECUTED_RELEASE_EFFECT_UNVERIFIED",
                      result["hold"]["errorCode"])
        self.assertEqual(integration.call_args.kwargs["expected_decision"],
                         decision)

    def test_wrong_execution_path_refuses_mutation(self):
        self._mock_originals()
        with patch.object(standing, "reconcile") as broker:
            result = bootstrap.release_one(
                root=self.root, state=self.state, private=self.private,
                lease=self.lease, execute=True)
        self.assertEqual(result["status"], "BSA470_SCOPED_RELEASE_HELD")
        self.assertIn("EXECUTION_HOST", result["hold"]["errorCode"])
        broker.assert_not_called()


if __name__ == "__main__":
    unittest.main()
