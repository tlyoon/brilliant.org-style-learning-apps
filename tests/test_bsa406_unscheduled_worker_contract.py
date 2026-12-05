"""BSA406 real standalone native-process contract; no new scheduled tasks."""
from __future__ import annotations
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from scripts import bosla_bsa406_unscheduled_singleflight_driver as w
from scripts import bosla_portable_development_governor as g

HEAD="a"*40
MAIN="b"*40
MASTER="c"*64


class BSA406NoScheduleWorkerTests(TestCase):
    def test_normal_run_dispatches_real_source_then_three_proofs_merge_refresh(self):
        with TemporaryDirectory() as td:
            root=Path(td)
            (root/"root").mkdir()
            events=[]
            def launch(*args,**kwargs):
                events.append((args[1],tuple(args[2])))
            with patch.object(w.g,"bootstrap",return_value={
                    "git":{"localSha":HEAD,
                           "branch":"feature/bsa406-persistent-science-worker",
                           "mainSha":MAIN}
                 }),patch.object(w,"_hosted_ci",side_effect=lambda **kw:
                                  events.append(("CI_GREEN",()))),\
                 patch.object(w,"_run_python",side_effect=launch),\
                 patch.object(w,"read_long_horizon_development",side_effect=[
                     {"gitHead":MAIN},{"gitHead":HEAD,
                                      "signedV36ReceiptSha256":"1"*64}
                 ]),patch.object(w,"_progress",return_value={
                    "acceptedCount":95,
                    "status":"BSA303_SIGNED_SCIENTIFIC_PROGRESS_RECONCILED"
                 }),patch.object(w,"_refresh_main_checkout",return_value=MAIN):
                result=w.run_once(
                    root=root/"root",private=root/"private",
                    master=root/"master.md",live_sha=MASTER,
                    live_revision="2026-12-04T06:47:37.971Z",
                    source=root/"source.pdf",candidate=root/"frozen.json",
                    reviewed_pr=253,reviewed_head=HEAD,
                    checkout=root/"owner",state_dir=root/"state",
                    ci_wait_seconds=100)
            self.assertEqual(result["academicAccepted"],95)
            self.assertEqual([x[0] for x in events],[
                "CI_GREEN",
                "scripts.bosla_portable_sourcefree_v36",
                "scripts.bosla_bsa406_items_continuation",
                "scripts.bosla_portable_main_integrator",
            ])
            self.assertEqual(events[2][1][-1],"--admit-all")
            self.assertEqual(result["newProviderCalls"],0)
            self.assertFalse(result["publicationAuthorized"])
            self.assertFalse(result["generalCreativeCodeAuthorAvailable"])
            self.assertTrue((root/"state"/"last.json").is_file())

    def test_failed_live_contract_blocks_all_mutations_and_ai(self):
        with TemporaryDirectory() as td:
            root=Path(td)
            with patch.object(w.g,"bootstrap",side_effect=g.GateStop(
                 "BSA396_LIVE_DRIVE_METADATA_ATTESTATION_REQUIRED")),\
                 patch.object(w,"_run_python") as launch:
                with self.assertRaises(g.GateStop):
                    w.run_once(
                        root=root,private=root/"private",
                        master=root/"master",live_sha=MASTER,
                        live_revision="x",source=root/"pdf",
                        candidate=root/"candidate",
                        reviewed_pr=253,reviewed_head=HEAD,
                        checkout=root/"main",state_dir=root/"state")
                launch.assert_not_called()

    def test_pending_exact_ci_retries_but_red_or_wrong_branch_fail_closed(self):
        seen=[]
        def try_ci(*args,**kw):
            seen.append(1)
            if len(seen)<3:
                raise g.GateStop("BSA396_EXACT_HEAD_PUSH_AND_PR_CI_REQUIRED")
            return {"status":"BSA396_EXACT_TWO_CI_GREEN"}
        with (patch.object(w,"exact_hosted_ci",side_effect=try_ci),
              patch.object(w,"_fail_closed_if_red_hosted_ci")):
            w._hosted_ci(root=Path("."),branch="feature/test",sha=HEAD,
                         now=lambda:0,sleeper=lambda x:None,
                         max_seconds=60,step=1)
        self.assertEqual(len(seen),3)
        with patch.object(w,"exact_hosted_ci",side_effect=g.GateStop(
            "BSA396_REQUIRED_PR_APPROVAL_MISSING")):
            with self.assertRaisesRegex(w.UnsafeStop,"CI_FAIL_CLOSED"):
                w._hosted_ci(root=Path("."),branch="feature/test",
                             sha=HEAD,now=lambda:0,sleeper=lambda x:None)
        with (patch.object(w,"exact_hosted_ci",side_effect=g.GateStop(
            "BSA396_EXACT_HEAD_PUSH_AND_PR_CI_REQUIRED")),
              patch.object(w,"_fail_closed_if_red_hosted_ci")):
            with self.assertRaisesRegex(w.UnsafeStop,"DEADLINE_UNMET"):
                w._hosted_ci(root=Path("."),branch="feature/test",
                             sha=HEAD,now=iter([0,61]).__next__,
                             sleeper=lambda x:None,max_seconds=60)

    def test_actual_red_hosted_ci_fails_immediately_not_after_timeout(self):
        import json
        from types import SimpleNamespace
        events=[
            {"event":"pull_request","headSha":HEAD,
             "status":"completed","conclusion":"failure"},
            {"event":"push","headSha":HEAD,
             "status":"in_progress","conclusion":""},
        ]
        response=SimpleNamespace(returncode=0,stdout=json.dumps(events))
        with patch.object(w.subprocess,"run",return_value=response):
            with self.assertRaisesRegex(w.UnsafeStop,"HOSTED_RED_PULL_REQUEST"):
                w._fail_closed_if_red_hosted_ci(
                    Path("."),"feature/test",HEAD)
        events[0]["status"]="in_progress"
        events[0]["conclusion"]=""
        response=SimpleNamespace(returncode=0,stdout=json.dumps(events))
        with patch.object(w.subprocess,"run",return_value=response):
            w._fail_closed_if_red_hosted_ci(Path("."),"feature/test",HEAD)
        response=SimpleNamespace(returncode=0,stdout=json.dumps([
            {"event":"pull_request","headSha":"b"*40,
             "status":"completed","conclusion":"failure"},
            events[1]]))
        with patch.object(w.subprocess,"run",return_value=response):
            w._fail_closed_if_red_hosted_ci(Path("."),"feature/test",HEAD)

    def test_unapproved_command_or_nonexistent_script_cannot_execute(self):
        with self.assertRaisesRegex(w.UnsafeStop,"UNREVIEWED_EXECUTION"):
            w._run_python(Path("."),"scripts.codex",[],10)
        with self.assertRaisesRegex(w.UnsafeStop,"UNREVIEWED_EXECUTION"):
            w._run_python(Path("."),"scripts.openai_paid_api",[],10)

    def test_immutable_singleflight_and_no_new_schedule_calls(self):
        import inspect
        source=inspect.getsource(w)
        forbidden=("Register-ScheduledTask","New-ScheduledTask",
                   "schtasks /create","mcp__Automations__create",
                   "CodexClient","openai.OpenAI(")
        for term in forbidden:
            self.assertNotIn(term,source)
        with TemporaryDirectory() as td:
            lock=Path(td)/"worker.lock"
            with w._singleflight(lock):
                with self.assertRaisesRegex(RuntimeError,"ANOTHER_SUPERVISOR"):
                    with w._singleflight(lock):
                        pass
