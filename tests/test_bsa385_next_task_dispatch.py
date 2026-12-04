"""BSA385 long-horizon next-task scheduling and fail-isolated restart tests."""
from __future__ import annotations

from contextlib import nullcontext
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import bosla_dell115_next_task_dispatch as dispatch
from scripts import bosla_dell115_no_codex_controller as owner


class PersistentNextTaskDispatcher(unittest.TestCase):
    def setUp(self):
        self.tmp=Path(self.enterContext(TemporaryDirectory()))
        self.head="a"*40
        self.generation="b"*64
        self.info={
            "academicCountConfirmedOnDell":86,
            "lastSignedHead":"c"*40,
            "lastHead":self.head,
            "lastSignedReadbackForCodeHead":self.head,
            "lastSignedEvidenceFingerprint":"d"*64,
            "codexAllowed":False,
            "a88OriginalSourcePreflight":{
                "status":"BSA384_A88_ORIGINAL_SERWAY_REPROVEN_NOT_ADMITTED",
                "head":self.head,"taskId":dispatch._TASKS[0][1],
                "academicAcceptanceAdvanced":False,
                "sourcePassageSha256":"e"*64,
            },
        }
        self.real_selected=dispatch._selected_owner_context
        self.owner_patch=self.enterContext(patch.object(owner,"STATUS_DIR",self.tmp))
        self.enterContext(patch.object(owner,"SingleFlight",return_value=nullcontext()))
        self.enterContext(patch.object(dispatch,"_selected_owner_context",
                                      return_value=(self.info,self.head,self.generation)))
        self.confirm=self.enterContext(patch.object(dispatch,"_ready_a88",
            return_value={"taskId":dispatch._TASKS[0][1],
                          "sourcePassageSha256":"e"*64,"witnessSha256":"f"*64}))
        self.hints=self.enterContext(patch.object(dispatch,"_compact_verified_hint_witnesses",
            return_value=[
                {"taskId":dispatch._TASKS[1][1],
                 "sourcePassageSha256":"e"*64,"witnessSha256":"0"*64},
                {"taskId":dispatch._TASKS[2][1],
                 "sourcePassageSha256":"e"*64,"witnessSha256":"1"*64},
            ]))

    def test_executes_three_and_resumes_without_faking_progress(self):
        first=dispatch.dispatch_next_tasks()
        second=dispatch.dispatch_next_tasks()
        self.assertEqual(first["newSourceBoundProofPreviewsThisCycle"],3)
        self.assertEqual(first["sourceBoundProofPreviewsCompleted"],3)
        self.assertEqual(second["newSourceBoundProofPreviewsThisCycle"],0)
        self.assertEqual(second["sourceBoundProofPreviewsCompleted"],3)
        self.assertEqual(second["academicProofTasksAccepted"],86)
        self.assertFalse(second["academicAcceptanceAdvanced"])
        self.assertEqual(self.confirm.call_count,1)
        self.assertEqual(self.hints.call_count,1)
        checkpoint=json.loads((self.tmp/"bsa385-next-task-state.json").read_text())
        self.assertEqual(checkpoint["runs"],2)
        self.assertEqual(checkpoint["activeTaskCursor"],3)
        self.assertEqual(len(checkpoint["completed"]),3)
        self.assertEqual(len((self.tmp/"bsa385-events.jsonl").read_text().splitlines()),1)
        self.assertEqual(checkpoint["status"],
                         "BSA385_NO_NEW_ELIGIBLE_PROOF_AUTHORIZED_OWNER_OR_MODEL_REQUIRED")

    def test_new_code_generation_invalidates_successful_cache(self):
        dispatch.dispatch_next_tasks()
        self.generation="5"*64
        with patch.object(dispatch,"_selected_owner_context",
                          return_value=(self.info,self.head,self.generation)):
            changed=dispatch.dispatch_next_tasks()
        self.assertEqual(changed["newSourceBoundProofPreviewsThisCycle"],3)
        self.assertEqual(self.confirm.call_count,2)
        self.assertEqual(self.hints.call_count,2)

    def test_a88_failure_isolates_only_dependent_work(self):
        self.confirm.side_effect=dispatch.DispatchStop("BSA385_A88_SOURCE_EVIDENCE_CHANGED")
        result=dispatch.dispatch_next_tasks()
        self.assertEqual(result["sourceBoundProofPreviewsCompleted"],0)
        self.assertFalse(result["academicAcceptanceAdvanced"])
        self.hints.assert_not_called()
        state=json.loads((self.tmp/"bsa385-next-task-state.json").read_text())
        self.assertIn(dispatch._TASKS[0][0],state["blocked"])

    def test_hint_producer_failure_does_not_discard_previous_a88(self):
        self.hints.side_effect=dispatch.DispatchStop("BSA385_ORIGINAL_SOURCE_HINT_PRODUCER_REJECTED")
        first=dispatch.dispatch_next_tasks()
        self.assertEqual(first["sourceBoundProofPreviewsCompleted"],1)
        s=json.loads((self.tmp/"bsa385-next-task-state.json").read_text())
        self.assertEqual(len(s["blocked"]),2)
        self.hints.side_effect=None
        self.hints.return_value=[
            {"taskId":dispatch._TASKS[1][1],"sourcePassageSha256":"e"*64,"witnessSha256":"0"*64},
            {"taskId":dispatch._TASKS[2][1],"sourcePassageSha256":"e"*64,"witnessSha256":"1"*64},
        ]
        second=dispatch.dispatch_next_tasks()
        self.assertEqual(second["newSourceBoundProofPreviewsThisCycle"],2)
        self.assertEqual(second["sourceBoundProofPreviewsCompleted"],3)
        self.assertEqual(self.confirm.call_count,1)

    def test_rejects_unreviewed_hint_task_swap_and_never_sets_academic_pass(self):
        self.hints.return_value=[
            {"taskId":dispatch._TASKS[2][1],"sourcePassageSha256":"e"*64,"witnessSha256":"0"*64},
            {"taskId":dispatch._TASKS[1][1],"sourcePassageSha256":"e"*64,"witnessSha256":"1"*64},
        ]
        result=dispatch.dispatch_next_tasks()
        self.assertEqual(result["sourceBoundProofPreviewsCompleted"],1)
        self.assertEqual(result["academicProofTasksAccepted"],86)
        self.assertFalse(result["academicAcceptanceAdvanced"])

    def test_untrusted_checkpoint_and_symlink_cannot_auto_accept(self):
        path=self.tmp/"bsa385-next-task-state.json"
        path.write_text('{"schema":"MALICIOUS","completed":{"fake":{}}}')
        with self.assertRaisesRegex(dispatch.DispatchStop,"STATE_UNTRUSTED"):
            dispatch.dispatch_next_tasks()
        # Windows often lacks symlink privilege: fault-inject the symlink
        # predicate rather than silently dropping this security regression.
        with patch.object(Path,"is_symlink",return_value=True):
            with self.assertRaisesRegex(dispatch.DispatchStop,"UNSAFE_DISPATCH_STATE"):
                dispatch.dispatch_next_tasks()

    def test_fingerprint_requires_exact_sha_provenance(self):
        with self.assertRaisesRegex(dispatch.DispatchStop,"IDENTITY_MISSING"):
            dispatch._fingerprint(head="wrong",history_sha="b"*64)
        with self.assertRaisesRegex(dispatch.DispatchStop,"IDENTITY_MISSING"):
            dispatch._fingerprint(head="a"*40,history_sha="corrupt")
        self.assertRegex(dispatch._fingerprint(head=self.head,history_sha=self.generation),
                         r"^[0-9a-f]{64}$")

    def test_model_backend_is_not_hallucinated_or_paid(self):
        status=dispatch._existing_model_author()
        self.assertFalse(status["modelAvailable"])
        self.assertFalse(status["codeProducerInvoked"])
        self.assertFalse(status["costAuthorizedForProvider"])
        self.assertTrue(status["noCodex"])

    def test_authoritative_source_and_readback_preflight_is_fail_closed(self):
        for changed in [
            ("_ci_state","BSA382_EXACT_HOSTED_CI_RUNNING",
             "BSA385_CURRENT_HEAD_CI_NOT_GREEN"),
            ("_source_preflight","BSA382_SELECTED_SOURCE_HASH_MISMATCH",
             "BSA385_ORIGINAL_SOURCE_SHA_CHANGED"),
        ]:
            name,result,expected=changed
            with (patch.object(owner,"_host_guard"),
                  patch.object(owner,"_repo_guard",return_value=self.head),
                  patch.object(owner,"_ci_state",return_value="BSA382_EXACT_HOSTED_CI_PASSED"),
                  patch.object(owner,"_source_preflight",return_value="BSA382_ORIGINAL_SOURCE_VERIFIED"),
                  patch.object(owner,"_load_state",return_value=self.info),
                  patch.object(owner,"_history_fingerprint",return_value=self.info["lastSignedEvidenceFingerprint"]),
                  patch.object(owner,name,return_value=result)):
                with self.assertRaisesRegex(dispatch.DispatchStop,expected):
                    self.real_selected()
        info={**self.info,"lastSignedEvidenceFingerprint":"x"*64}
        with (patch.object(owner,"_host_guard"),
              patch.object(owner,"_repo_guard",return_value=self.head),
              patch.object(owner,"_ci_state",return_value="BSA382_EXACT_HOSTED_CI_PASSED"),
              patch.object(owner,"_source_preflight",return_value="BSA382_ORIGINAL_SOURCE_VERIFIED"),
              patch.object(owner,"_load_state",return_value=info),
              patch.object(owner,"_history_fingerprint",return_value=self.info["lastSignedEvidenceFingerprint"])):
            with self.assertRaisesRegex(dispatch.DispatchStop,"READBACK_NOT_CURRENT"):
                self.real_selected()

    def test_recovery_runner_runs_dispatch_after_approved_repair(self):
        from scripts import bosla_dell115_recovery_runner as runner
        with (patch.object(owner,"_host_guard"),
              patch.object(runner,"preflight",return_value={
                  "developmentHead":"a"*40,
                  "progressDiagnosis":{"state":"BSA394_NO_GAIN_UNDER_THRESHOLD",
                                       "consecutiveNoGain":1}}),
              patch.object(owner,"main",return_value=0),
              patch.object(runner,"tick",return_value={"status":"BSA384_REPAIR_COMPLETED"}),
              patch.object(runner,"dispatch_next_tasks",return_value={
                  "status":"BSA385_NO_NEW_ELIGIBLE_PROOF_AUTHORIZED_OWNER_OR_MODEL_REQUIRED",
                  "academicAcceptanceAdvanced":False,
              }) as next_step):
            self.assertEqual(runner.main(),0)
            next_step.assert_called_once()
        saved=json.loads((self.tmp/"bsa385-last-dispatch.json").read_text())
        self.assertFalse(saved["academicAcceptanceAdvanced"])

    def test_recovery_runner_marks_true_dispatch_failure_and_retains_schedule(self):
        from scripts import bosla_dell115_recovery_runner as runner
        with (patch.object(owner,"_host_guard"),
              patch.object(runner,"preflight",return_value={
                  "developmentHead":"a"*40,
                  "progressDiagnosis":{"state":"BSA394_NO_GAIN_UNDER_THRESHOLD",
                                       "consecutiveNoGain":1}}),
              patch.object(owner,"main",return_value=0),
              patch.object(runner,"tick",return_value={"status":"BSA384_REPAIR_COMPLETED"}),
              patch.object(runner,"dispatch_next_tasks",
                           side_effect=dispatch.DispatchStop("BSA385_CURRENT_HEAD_CI_NOT_GREEN"))):
            self.assertEqual(runner.main(),3)
        saved=json.loads((self.tmp/"bsa385-last-dispatch.json").read_text())
        self.assertEqual(saved["status"],"BSA385_DISPATCH_BLOCKER_ISOLATED")
        self.assertFalse(saved["academicAcceptanceAdvanced"])


if __name__=="__main__":
    unittest.main()
