"""BSA400 recovery: stage handoff, no false science, no old worker replay."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import json

from scripts import bosla_bsa400_continuation_supervisor as s
from app_generator.runtime import v3_incremental_signed_science_progress as stages
from app_generator.runtime import v3_mechanics_models_hints_meaning_academic_admission as hints


HEAD = "a" * 40
OWNER = "b" * 40
NOW = datetime(2026, 12, 4, 15, 30, tzinfo=timezone.utc)


def signed(count: int) -> dict:
    return {
        "status": "BSA397_ORIGINAL_HINT_MEANING_REVERIFIED",
        "currentGitHead": OWNER,
        "batchProofOriginGitHead": OWNER,
        "independentlyAcceptedAcademicTasks": count,
        "fullAcademicTasksStillOpen": 429 - count,
        "acceptedAcademicTaskIds": [f"{i + 1:064x}" for i in range(count)],
        "completeAcademicProofGatesStillOpen": 90,
        "fullAcademicActivityPASS": 0,
        "publicationAuthorized": False,
        "newProviderCalls": 0,
    }


class BSA400Supervisor(TestCase):
    def setUp(self):
        holder = TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.root = Path(holder.name) / "repo"
        self.root.mkdir()
        self.private = Path(holder.name) / "private"
        self.private.mkdir()
        self.state = Path(holder.name) / "status"
        self.lease = Path(holder.name) / "lease.json"
        (self.root / "docs").mkdir()
        authorization = {
            "schemaVersion": 1, "taskName": s.TASK_NAME,
            "ownerReauthorizationDate": "2026-12-04",
            "scope": "bounded-deterministic-continuation-only",
            "schedulerAuthorizedForThisOneTask": True,
            "codexAllowed": False,
            "newAIProviderCallsAllowed": False,
            "publicCoursePublicationAuthorized": False,
            "automaticNovelCodeAuthorAvailable": False,
            "leaseMaximumHours": 24,
        }
        (self.root / s.AUTHORIZATION).write_text(
            json.dumps(authorization), encoding="utf8")
        self.lease_body = {
            "taskName": s.TASK_NAME,
            "masterFileId": s.governor.MASTER_ID,
            "masterSha256": "c" * 64,
            "masterRevision": "2026-12-04T06:47:37.971Z",
            "verifiedVia": "AUTHENTICATED_GOOGLE_DRIVE_CONNECTOR",
            "authenticatedAtUtc": (NOW - timedelta(minutes=1)).isoformat(),
            "validUntilUtc": (NOW + timedelta(hours=12)).isoformat(),
        }
        self.save_lease()

    def save_lease(self):
        body = self.lease_body
        self.lease.write_text(json.dumps(
            {**body, "integritySha256": s._digest(body)}), encoding="utf8")

    def test_expired_attestation_window_keeps_readonly_pinned_checks_alive(self):
        with patch.object(s.governor, "validate_master",
                          return_value={"status": "reviewed-pin"}) as check:
            verified=s._live_lease(self.root, self.lease, NOW + timedelta(days=2))
        self.assertEqual(verified["contractVerificationMode"],
                         "OFFLINE_PINNED_MASTER_READ_ONLY_NOT_REMOTE_FRESH")
        self.assertIs(verified["remoteFreshnessVerifiedThisCycle"], False)
        check.assert_called_once()

    def test_future_issued_attestation_rejected_even_in_readonly_mode(self):
        self.lease_body["authenticatedAtUtc"]=(NOW+timedelta(days=3)).isoformat()
        self.lease_body["validUntilUtc"]=(NOW+timedelta(days=3,hours=12)).isoformat()
        self.save_lease()
        with patch.object(s.governor, "validate_master") as check:
            with self.assertRaisesRegex(s.Hold, "INVALID_ATTESTATION_WINDOW_OR_FUTURE"):
                s._live_lease(self.root,self.lease,NOW)
            check.assert_not_called()

    def test_offline_reviewed_pin_mismatch_fails_closed_after_expiry(self):
        with patch.object(s.governor, "validate_master",
                          side_effect=s.governor.GateStop("BSA396_MASTER_AMENDMENT_REQUIRES_REVIEWED_PIN")):
            with self.assertRaisesRegex(s.governor.GateStop,"MASTER_AMENDMENT"):
                s._live_lease(self.root,self.lease,NOW+timedelta(days=4))

    def test_altered_signed_lease_and_wrong_connector_identity_rejected(self):
        raw=json.loads(self.lease.read_text())
        raw["masterSha256"] = "d" * 64
        self.lease.write_text(json.dumps(raw), encoding="utf8")
        with self.assertRaisesRegex(s.Hold,"LEASE_INTEGRITY"):
            s._live_lease(self.root, self.lease, NOW)
        self.lease_body["verifiedVia"] = "SYNCHRONIZED_DRIVE_MIRROR"
        self.save_lease()
        with self.assertRaisesRegex(s.Hold,"ATTESTATION_REQUIRED"):
            s._live_lease(self.root, self.lease, NOW)

    def test_valid_connector_lease_rechecks_exact_reviewed_master(self):
        with patch.object(s.governor,"validate_master",
                          return_value={"status":"verified"}) as gate:
            out=s._live_lease(self.root,self.lease,NOW)
        self.assertEqual(out["masterSha256"],"c"*64)
        self.assertEqual(out["contractVerificationMode"],
                         "WITHIN_RECENT_LIVE_ATTESTATION_WINDOW")
        self.assertFalse(out["remoteFreshnessVerifiedThisCycle"])
        gate.assert_called_once_with(
            self.root,s.MASTER,live_sha="c"*64,
            live_revision="2026-12-04T06:47:37.971Z")

    def test_new_owner_scope_explicitly_denies_codex_paid_and_course_release(self):
        s._authorization(self.root)
        path=self.root/s.AUTHORIZATION
        for bad in ("codexAllowed","newAIProviderCallsAllowed",
                    "publicCoursePublicationAuthorized"):
            data=json.loads(path.read_text())
            data[bad]=True
            path.write_text(json.dumps(data))
            with self.subTest(field=bad),self.assertRaisesRegex(s.Hold,"OWNER_SCHEDULER"):
                s._authorization(self.root)
            data[bad]=False
            path.write_text(json.dumps(data))

    def test_normal_execution_dispatches_independent_lanes_and_no_fake_new_proof(self):
        ready={"localSha":HEAD,"mainSha":HEAD,"branch":""}
        proof={"status":"signed","academicProofHead":OWNER,
               "independentlyAccepted":89,"remaining":340,
               "newAcademicAdmissions":0,"publicationAuthorized":False}
        def check(root,name):
            return {"stage":name,"exitCode":0,"passed":True}
        with patch.object(s.governor,"validate_project_policy",
                          return_value={"codexAllowed":False}),\
             patch.object(s,"_live_lease",return_value=self.lease_body),\
             patch.object(s.governor,"git_reconcile",return_value=ready),\
             patch.object(s,"_reverify_science",return_value=proof) as ver,\
             patch.object(s,"_run_safe_check",side_effect=check) as tests,\
             patch.object(s.governor,"audit_open_prs",return_value=[{},{}]),\
             patch.object(s.governor,"lookup_registered_repair",return_value={
                 "matched":[{"handler":"app_generator/runtime/v3_autonomous_development_stall_recovery.py"}]
             }),\
             patch.object(s,"independently_reopen_latest_signed_stage",return_value={
                 "verifiedCount":89,"sourceHead":OWNER,"stage":{"status":"signed"}}),\
             patch.object(s,"select_original_serway_unsigned_tasks",return_value={
                 "signedAcademicCount":89,"sourceSha256":s.SOURCE_SHA,
                 "firstEligible":[{"taskId":"e"*64,"kind":"COMPLETE_SCIENTIFIC_MEANING"}]
             }):
            out=s.run_once(root=self.root,private=self.private,lease=self.lease,
                           state_dir=self.state,now=NOW)
            twice=s.run_once(root=self.root,private=self.private,lease=self.lease,
                             state_dir=self.state,now=NOW+timedelta(minutes=15))
        self.assertEqual(out["status"],"BSA413_UNRESOLVED_CREATIVE_WORKER_ABSENT")
        self.assertEqual(out["nextVerifiedUnsignedTask"]["taskId"],"e"*64)
        self.assertEqual(twice["noScienceGainCycles"],1)
        self.assertFalse(twice["nextCreativeCodeWorkerStarted"])
        self.assertIn(s.stall.SIGNATURE,{b["errorClass"] for b in out["isolatedBlockers"]})
        self.assertEqual(out["scientificAccepted"],89)
        self.assertEqual(twice["scientificAccepted"],89)
        self.assertEqual(out["openPRCount"],2)
        self.assertEqual(out["newAcademicAdmissions"],0)
        self.assertFalse(out["sourceMutationAuthorizedByThisCycle"])
        self.assertFalse(out["remoteFreshnessVerifiedThisCycle"])
        self.assertFalse(out["nextCreativeCodeWorkerStarted"])
        self.assertEqual(tests.call_count,4)
        self.assertEqual(ver.call_count,2)
        self.assertIn("INDEPENDENT_ALL_OPEN_PRS_AUDITED",out["completedStages"])
        self.assertEqual(json.loads((self.state/"last.json").read_text())["scientificAccepted"],89)

    def test_failed_sci_lane_quarantined_while_other_real_lanes_dispatch(self):
        ready={"localSha":HEAD,"mainSha":HEAD,"branch":"main"}
        with patch.object(s.governor,"validate_project_policy",
                          return_value={"codexAllowed":False}),\
             patch.object(s,"_live_lease",return_value=self.lease_body),\
             patch.object(s.governor,"git_reconcile",return_value=ready),\
             patch.object(s,"_reverify_science",
                          side_effect=s.Hold("BSA400_UNTRUSTED_SCIENCE")),\
             patch.object(s,"_run_safe_check",
                          return_value={"passed":True,"exitCode":0}) as later,\
             patch.object(s.governor,"audit_open_prs",return_value=[]) as prs:
            result=s.run_once(root=self.root,private=self.private,
                              lease=self.lease,state_dir=self.state,now=NOW)
        self.assertEqual(result["status"],"BSA400_INDEPENDENT_LANES_QUARANTINED")
        self.assertEqual(result["scientificAccepted"],89)
        self.assertEqual(len(result["isolatedBlockers"]),1)
        self.assertEqual(later.call_count,2)
        prs.assert_called_once()
        self.assertEqual(result["newAcademicAdmissions"],0)

    def test_unreviewed_or_stale_main_stops_before_source_or_other_dispatch(self):
        with patch.object(s.governor,"validate_project_policy",
                          return_value={"codexAllowed":False}),\
             patch.object(s,"_live_lease",return_value=self.lease_body),\
             patch.object(s.governor,"git_reconcile",return_value={
                 "localSha":HEAD,"mainSha":"f"*40,"branch":""}),\
             patch.object(s,"_reverify_science") as proof,\
             patch.object(s,"_run_safe_check") as tests:
            with self.assertRaisesRegex(s.Hold,"MAIN_REFRESH_REQUIRED"):
                s.run_once(root=self.root,private=self.private,
                           lease=self.lease,state_dir=self.state,now=NOW)
            proof.assert_not_called()
            tests.assert_not_called()

    def test_existing_signed_highwater_cannot_roll_back(self):
        self.state.mkdir()
        (self.state/"last.json").write_text(
            json.dumps({"scientificAccepted":90}),encoding="utf8")
        with patch.object(s.governor,"validate_project_policy",
                          return_value={"codexAllowed":False}),\
             patch.object(s,"_live_lease",return_value=self.lease_body),\
             patch.object(s.governor,"git_reconcile",return_value={
                 "localSha":HEAD,"mainSha":HEAD,"branch":""}),\
             patch.object(s,"_reverify_science",
                          side_effect=s.Hold("PROOF_NOT_REPROVEN")):
            out=s.run_once(root=self.root,private=self.private,
                           lease=self.lease,state_dir=self.state,now=NOW)
        self.assertEqual(out["scientificAccepted"],90)
        self.assertEqual(out["newAcademicAdmissions"],0)
        self.assertTrue(out["isolatedBlockers"])


class BSA400ActualScienceStages(TestCase):
    def test_89_and_88_registered_in_descending_independent_stage_order(self):
        historic = [entry for entry in stages.STAGES if entry[0] <= 105]
        self.assertEqual([row[0] for row in historic[1:19]],[104,103,102,101,100,99,98,97,96,95,94,93,92,91,90,89,88,87])
        self.assertEqual([r[3] for r in historic[1:4]],
                         ["verify_full_hint2","verify_full_hint1","verify_full_hint0"])
        self.assertEqual([r[3] for r in historic[4:6]],
                         ["verify_accessibility1","verify_accessibility0"])
        self.assertEqual([r[3] for r in historic[6:10]],
                         ["verify_feedback3","verify_feedback2","verify_feedback1","verify_feedback0"])
        self.assertEqual(historic[10][3],"verify_item2")
        self.assertEqual(historic[11][3],"verify_item1")
        self.assertEqual(historic[12][3],"verify_item0")
        self.assertEqual(historic[13][3],"verify_target2")
        self.assertEqual(historic[14][3],"verify_target1")
        self.assertEqual(historic[15][3],"verify_target0")
        self.assertEqual(historic[16][3],"verify_hint1")
        self.assertEqual(historic[17][3],"verify_hint0")
        self.assertNotEqual(hints._FRONTIER_HINT0,hints._FRONTIER_HINT1)

    def test_missing_89_readback_falls_back_to_existing_signed_88(self):
        with TemporaryDirectory() as tmp:
            private=Path(tmp)
            queue=private/"long-horizon-development"
            queue.mkdir()
            for name in (hints._FRONTIER_HINT0,hints._FRONTIER_HINT1):
                (queue/name).write_text("test only",encoding="utf8")
            from app_generator.runtime import v3_incremental_signed_science_progress as r
            with patch.object(r,"read_long_horizon_development",
                              return_value={"gitHead":OWNER}),\
                 patch.object(hints,"verify_hint1",
                              side_effect=ValueError("changed exact source")),\
                 patch.object(hints,"verify_hint0",return_value=signed(88)):
                result=r.reconcile_independent_science(
                    private=private,state={},head=OWNER,now=NOW.isoformat(),cycle=1)
            self.assertEqual(result["acceptedCount"],88)
            self.assertEqual(result["higherFrontiersQuarantined"],
                             [{"count":89,"class":"ValueError"}])

    def test_signed_89_is_readback_not_new_admission(self):
        with TemporaryDirectory() as tmp:
            private=Path(tmp)
            queue=private/"long-horizon-development"
            queue.mkdir()
            (queue/hints._FRONTIER_HINT1).write_text("synthetic",encoding="utf8")
            from app_generator.runtime import v3_incremental_signed_science_progress as r
            state={"scienceAcceptance":{"acceptedCount":89,"lastVerifiedHead":OWNER}}
            with patch.object(r,"read_long_horizon_development",
                              return_value={"gitHead":OWNER}),\
                 patch.object(hints,"verify_hint1",return_value=signed(89)):
                outcome=r.reconcile_independent_science(
                    private=private,state=state,head=OWNER,now=NOW.isoformat(),cycle=2)
            self.assertEqual(outcome["acceptedCount"],89)
            self.assertEqual(outcome["pendingCount"],340)
            self.assertFalse(state["scienceAcceptance"]["advancedThisObservation"])
