"""BSA431 incident: existing interactive BSA400 must really launch BSA415.

No tests create a Windows scheduled task or call an AI provider. The
artificial launcher proves durable native process dispatch and exact scope.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from hashlib import sha256
from itertools import cycle
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch
import json

from scripts import bosla_bsa431_existing_task_author_broker as b
from scripts import bosla_bsa400_continuation_supervisor as s


HEAD = "a" * 40
NOW = datetime(2026, 12, 7, 15, 0, tzinfo=timezone.utc)


class ExistingSchedulerCreativeDispatchTests(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name) / "repo"
        (self.root / "docs").mkdir(parents=True)
        self.state = Path(folder.name) / "state"
        self.state.mkdir()
        self.lease = Path(folder.name) / "lease.json"
        self.conf = {
            "schemaVersion": 1,
            "taskName": b.EXPECTED_TASK,
            "scope": b.EXPECTED_SCOPE,
            "existingWindowsTaskOnly": True,
            "nonCodexChromeProposalWorkerAllowed": True,
            "existingUserChromeNewWindowRecoveryAllowed": True,
            "existingUserChromeSharedWindowRecoveryAllowed": False,
            "automatedConversationArchiveAfterVerifiedEvidenceAllowed": True,
            "automatedConversationDeletionAuthorized": False,
            "newScheduledTasksAuthorized": False,
            "codexAllowed": False,
            "paidModelApiCallsAllowed": False,
            "unreviewedModelCodeMayBeExecuted": False,
            "automaticGitHubMergeAuthorized": False,
            "scientificHmacAdmissionAuthorized": False,
            "publicCoursePublicationAuthorized": False,
            "freshAuthenticatedMasterLeaseRequired": True,
            "requireRealSignedSerwayEvidence": True,
        }
        self.save_conf()
        self.bind()
        self.controller = {
            "scienceEvidence": {
                "status": "BSA400_ORIGINAL_SERWAY_SIGNED_SCIENCE_REVERIFIED",
                "independentlyAccepted": 106,
                "publicationAuthorized": False,
            },
            "scientificAccepted": 106,
            "sourceMutationAuthorizedByThisCycle": False,
            "codexAllowed": False,
            "currentMainSha": HEAD,
        }
        self.fresh = {
            "masterSha256": "c" * 64,
            "masterRevision": "2026-12-04T06:47:37.971Z",
            "authenticatedAtUtc": (NOW - timedelta(minutes=15)).isoformat(),
            "validUntilUtc": (NOW + timedelta(hours=22)).isoformat(),
            "contractVerificationMode": "WITHIN_RECENT_LIVE_ATTESTATION_WINDOW",
        }
        self.launched = []
        self.chrome_checked = []
        self.worker = SimpleNamespace(pid=27891)
        self._patches = [
            patch.object(b.governor, "validate_project_policy",
                         return_value={"codexAllowed": False,
                             "existingTaskCreativeBrokerAuthorized": True}),
            patch.object(b.governor, "git_reconcile",
                         return_value={"localSha": HEAD,"mainSha": HEAD,"branch":""}),
            patch.object(b.governor, "_load_json",
                         return_value={"verifiedSourceSha256":"c"*64}),
            # BSA436 reopens original source SHA after browser recovery:
            # keep the test's immutable owner fixtures available for both
            # independent reads (not only the first preflight).
            patch.object(b.previous, "_hash_file",
                         side_effect=cycle((
                             b.previous.SOURCE_SHA,
                             b.previous.CANDIDATE_SHA))),
            patch.object(b.previous, "_live_lease",return_value=self.fresh),
        ]
        for patcher in self._patches:
            patcher.start()
            self.addCleanup(patcher.stop)

    def save_conf(self):
        (self.root / b.POLICY).write_text(json.dumps(self.conf),encoding="utf8")

    def bind(self):
        row={"schemaVersion":1,"origin":"BSA431_AUTHENTICATED_EXISTING_ONE_TAB_UIA",
             "chromePid":14076,"chromeHwnd":30017974,"sessionId":1}
        token=sha256(json.dumps(row,sort_keys=True,separators=(",",":"),
                                ensure_ascii=True).encode("utf8")).hexdigest()
        (self.state/b.BINDING).write_text(
            json.dumps({**row,"integritySha256":token}),encoding="utf8")

    def checked(self,pid,hwnd,session):
        self.chrome_checked.append((pid,hwnd,session))

    def start(self,argv,root):
        self.launched.append((argv,root))
        return self.worker

    @staticmethod
    def process(pid, hwnd="30017974", chrome="14076"):
        return SimpleNamespace(pid=pid, info={"cmdline":[
            "python.exe", "-m", b.RUNNER_MODULE,
            "--master", str(b.previous.MASTER),
            "--existing-chrome-pid",chrome,
            "--existing-chrome-hwnd",hwnd,
            "--loop","--continue-independent-lanes"]})

    def dispatch(self,**kwargs):
        return b.reconcile(
            root=self.root,state=self.state,lease=self.lease,
            controller=self.controller,now=NOW,
            processes=kwargs.pop("processes",[]),
            session_check=kwargs.pop("session_check",self.checked),start_worker=self.start,**kwargs)

    def test_actual_author_process_started_not_just_next_action_identified(self):
        r=self.dispatch()
        self.assertEqual(r["status"],"BSA431_AUTHOR_PROCESS_LAUNCHED")
        self.assertTrue(r["workerStarted"])
        self.assertEqual(r["startedPid"],27891)
        self.assertEqual(r["currentMain"],HEAD)
        self.assertEqual(self.chrome_checked,[(14076,30017974,1)])
        self.assertEqual(len(self.launched),1)
        argv,root=self.launched[0]
        self.assertEqual(root,self.root)
        self.assertIn(b.RUNNER_MODULE,argv)
        self.assertEqual(argv[argv.index("--live-sha")+1],"c"*64)
        self.assertEqual(argv[argv.index("--existing-chrome-hwnd")+1],"30017974")
        self.assertIn("--continue-independent-lanes",argv)
        self.assertFalse(any(str(x).lower() in ("codex", "codex.exe", "codex-cli")
                             for x in argv))
        self.assertEqual(r["newScheduledTasks"],0)
        self.assertFalse(r["academicAcceptanceAdvanced"])
        self.assertFalse(r["automaticCodeMerge"])
        self.assertFalse(r["publicationAuthorized"])
        saved=json.loads((self.state/"last.json").read_text())
        self.assertEqual(saved["startedPid"],27891)

    def test_already_running_worker_never_spawns_duplicate(self):
        r=self.dispatch(processes=[self.process(18656)])
        self.assertEqual(r["status"],"BSA431_EXISTING_AUTHOR_PROCESS_VERIFIED")
        self.assertFalse(r["workerStarted"])
        self.assertEqual(r["existingPid"],18656)
        self.assertFalse(self.launched)
        self.assertEqual(self.chrome_checked,[(14076,30017974,1)])

    def test_running_worker_unsafe_shared_window_is_not_creative_progress(self):
        def shared_window(pid, hwnd, session):
            raise b.DispatchHold("BSA416_REFUSE_SHARED_MULTI_TAB_BROWSER_WINDOW")
        r=self.dispatch(
            processes=[self.process(18656)],session_check=shared_window)
        self.assertEqual(r["status"],"BSA431_EXISTING_AUTHOR_BROWSER_UNSAFE")
        self.assertEqual(r["existingPid"],18656)
        self.assertEqual(r["errorCode"],
                         "BSA416_REFUSE_SHARED_MULTI_TAB_BROWSER_WINDOW")
        self.assertTrue(r["processAliveButBrowserUnsafe"])
        self.assertTrue(r["progressNotClaimed"])
        self.assertEqual(r["newAcademicAdmissions"],0)
        self.assertFalse(r["workerStarted"])
        self.assertFalse(self.launched)
        self.assertEqual(
            json.loads((self.state/"last.json").read_text())["status"],
            "BSA431_EXISTING_AUTHOR_BROWSER_UNSAFE")

    def test_running_worker_missing_auth_is_not_healthy(self):
        def logged_out(pid,hwnd,session):
            raise b.DispatchHold("BSA431_SIGNED_IN_ONE_TAB_CHATGPT_REQUIRED")
        r=self.dispatch(
            processes=[self.process(18656)],session_check=logged_out)
        self.assertEqual(r["status"],"BSA431_EXISTING_AUTHOR_BROWSER_UNSAFE")
        self.assertIn("SIGNED_IN_ONE_TAB",r["errorCode"])
        self.assertFalse(self.launched)

    def test_repeated_uncertain_worker_is_reported_not_counted(self):
        old=self.state.parent/"BoslaBSA415"
        old.mkdir()
        (old/"last.json").write_text(json.dumps({
            "status":"BSA419_REPAIR_OUTCOME_UNCERTAIN",
            "taskId":"f"*64,"cycle":200}),encoding="utf8")
        r=self.dispatch(processes=[self.process(18656)])
        self.assertEqual(r["status"],"BSA431_EXISTING_AUTHOR_REPAIR_UNCERTAIN")
        self.assertFalse(r["workerStarted"])
        self.assertTrue(r["progressNotClaimed"])
        self.assertFalse(self.launched)

    def test_two_authors_fail_closed_without_another_launch(self):
        r=self.dispatch(processes=[
            self.process(200),self.process(201)])
        self.assertEqual(r["status"],"BSA431_EXISTING_TASK_AUTHOR_DISPATCH_HELD")
        self.assertIn("DUPLICATE_CREATIVE",r["errorCode"])
        self.assertFalse(self.launched)

    def test_expired_remote_attestation_denies_creative_work(self):
        self.fresh["validUntilUtc"]=(NOW-timedelta(seconds=1)).isoformat()
        r=self.dispatch()
        self.assertIn("EXPIRED_CREATIVE",r["errorCode"])
        self.assertFalse(r["workerStarted"])
        self.assertFalse(self.launched)

    def test_ancient_local_pin_cannot_be_called_fresh(self):
        self.fresh["authenticatedAtUtc"]=(NOW-timedelta(days=3)).isoformat()
        r=self.dispatch()
        self.assertIn("EXPIRED_CREATIVE",r["errorCode"])
        self.assertFalse(self.launched)

    def test_changed_master_sha_rejects_model_launch(self):
        self.fresh["masterSha256"]="d"*64
        r=self.dispatch()
        self.assertIn("MASTER_DRIVE_PIN_MISMATCH",r["errorCode"])
        self.assertFalse(self.launched)

    def test_no_independent_original_source_signer_holds(self):
        self.controller["scienceEvidence"]={}
        r=self.dispatch()
        self.assertIn("SCIENTIFIC_CONTROLLER",r["errorCode"])
        self.assertFalse(self.launched)

    def test_synthetic_increment_rejected(self):
        self.controller["scienceEvidence"]["independentlyAccepted"]=107
        r=self.dispatch()
        self.assertIn("SCIENTIFIC_CONTROLLER",r["errorCode"])
        self.assertFalse(self.launched)

    def test_unverified_policy_extension_rejected(self):
        self.conf["paidModelApiCallsAllowed"]=True
        self.save_conf()
        r=self.dispatch()
        self.assertIn("OWNER_SCOPE_NOT_AUTHORIZED",r["errorCode"])
        self.assertFalse(self.launched)

    def test_forged_or_edited_chrome_binding_rejected(self):
        path=self.state/b.BINDING
        row=json.loads(path.read_text())
        row["chromePid"]=2345
        path.write_text(json.dumps(row),encoding="utf8")
        r=self.dispatch()
        self.assertIn("BROWSER_BINDING_INTEGRITY",r["errorCode"])
        self.assertFalse(self.launched)

    def test_failed_chrome_login_fails_before_process_creation(self):
        def deny(*_):
            raise b.DispatchHold("BSA431_SIGNED_IN_ONE_TAB_CHATGPT_REQUIRED")
        r=b.reconcile(root=self.root,state=self.state,lease=self.lease,
                      controller=self.controller,now=NOW,processes=[],
                      session_check=deny,start_worker=self.start)
        self.assertIn("SIGNED_IN_ONE_TAB",r["errorCode"])
        self.assertFalse(self.launched)

    def test_failed_native_start_durable_failure_no_fake_pid(self):
        def fail(_args,_root):
            raise OSError("native process start failed")
        r=b.reconcile(root=self.root,state=self.state,lease=self.lease,
                      controller=self.controller,now=NOW,processes=[],
                      session_check=self.checked,start_worker=fail)
        self.assertEqual(r["status"],"BSA431_EXISTING_TASK_AUTHOR_DISPATCH_HELD")
        self.assertFalse(r["workerStarted"])
        self.assertNotIn("startedPid",r)
        self.assertEqual(json.loads((self.state/"last.json").read_text())["status"],
                         "BSA431_EXISTING_TASK_AUTHOR_DISPATCH_HELD")

    def test_not_a_blanket_unattended_scheduler_permission(self):
        self.assertFalse(self.conf["newScheduledTasksAuthorized"])
        self.assertFalse(self.conf["codexAllowed"])
        self.assertFalse(self.conf["automaticGitHubMergeAuthorized"])
        self.assertEqual(b.EXPECTED_TASK,s.TASK_NAME)

    def test_existing_bsa400_main_calls_broker_after_signed_readonly_sweep(self):
        base={"isolatedBlockers":[{"lane":"nextScientificProofAuthor"}],
              "nextCreativeCodeWorkerStarted":False}
        def persist(a,d):
            a["nextCreativeCodeWorkerStarted"]=d["workerStarted"]
            a["existingTaskCreativeAuthorDispatch"]=d
            return a
        with patch.object(s,"run_once",return_value=base),\
             patch.object(b,"reconcile",return_value={
                 "status":"BSA431_AUTHOR_PROCESS_LAUNCHED","workerStarted":True}),\
             patch.object(s,"_checkpoint_verified_native_author",
                          side_effect=persist) as persist_call,\
             patch("builtins.print") as output:
            code=s.main(["--once"])
        self.assertEqual(code,3)  # audit's original blocker remains visible
        persist_call.assert_called_once()
        self.assertTrue(base["nextCreativeCodeWorkerStarted"])
        self.assertEqual(base["existingTaskCreativeAuthorDispatch"]["status"],
                         "BSA431_AUTHOR_PROCESS_LAUNCHED")
        output.assert_called_once()


if __name__=="__main__":
    import unittest
    unittest.main()
