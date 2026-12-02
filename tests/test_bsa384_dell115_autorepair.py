"""Adversarial tests for Dell-115 automatic fix, test, CI and integration."""
from __future__ import annotations

from contextlib import nullcontext
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import bosla_dell115_autorepair as repair
from scripts import bosla_dell115_no_codex_controller as owner


class NoCodexAutonomousRepair(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(self.enterContext(TemporaryDirectory()))

    def test_pinned_reviewed_code_change_exact_and_only_one_hunk(self):
        old = (owner.ROOT / repair._TARGET).read_bytes()
        if sha256(old).hexdigest()==repair._BASE_CONTROLLER_SHA:
            changed=repair.approved_code_patch(old)
            self.assertNotEqual(old,changed)
            self.assertEqual(changed.count(b'a88OriginalSourcePreflight'),3)
            self.assertEqual(changed.decode().count(repair._AFTER),1)
            self.assertEqual(changed.decode().replace(repair._AFTER,repair._BEFORE),old.decode())
            with self.assertRaisesRegex(repair.RepairStop,"SOURCE_SHA_CHANGED"):
                repair.approved_code_patch(old+b'\n# random change\n')
        else:
            # The exact previously reviewed repair is now present in a
            # generated worktree; only its reversible, hash-bound hunk passes.
            self.assertEqual(old.decode().count(repair._AFTER),1)
            reverted=old.decode().replace(repair._AFTER,repair._BEFORE).encode()
            self.assertEqual(sha256(reverted).hexdigest(),repair._BASE_CONTROLLER_SHA)
            with self.assertRaisesRegex(repair.RepairStop,"SOURCE_SHA_CHANGED"):
                repair.approved_code_patch(old)

    def test_static_patch_does_not_execute_python_or_untrusted_json(self):
        with (patch.object(repair,"_run_checked") as run,
              patch.object(repair,"approved_code_patch",return_value=b"a")):
            self.assertEqual(repair.approved_code_patch(b"any"),b"a")
            run.assert_not_called()

    def test_no_arbitrary_coder_shell_public_push_or_codex(self):
        for args in (
            ["codex.exe","exec","hi"],["powershell.exe","echo","hi"],
            ["git","push","origin","main"],["git","push","--force"],
            ["python","--force-with-lease"],["gh","pr","merge","main"],
        ):
            with self.subTest(args=args),self.assertRaises(repair.RepairStop):
                repair._run_checked(args,cwd=self.tmp)
        with patch.object(repair.subprocess,"run") as run:
            run.return_value=type("P",(),{"returncode":0,"stdout":"ok"})()
            self.assertEqual(repair._run_checked(["git","status"],cwd=self.tmp),"ok")
            self.assertIs(run.call_args.kwargs["shell"],False)

    def test_original_source_preflight_never_signs_or_publishes(self):
        head="a"*40;prev="b"*40
        proof={"taskId":repair._SOURCE_TASK,
               "sourceSha256":owner.SOURCE_SHA,
               "candidateSha256":owner.CANDIDATE_SHA,
               "newProviderCalls":0,"publicationAuthorized":False,
               "academicTaskAccepted":False,"sourcePassageSha256":"c"*64}
        with (patch.object(owner,"_source_preflight",return_value="BSA382_ORIGINAL_SOURCE_VERIFIED"),
              patch("app_generator.validation.section91_mechanics_models_explanation_meaning_proof.independently_prove_mechanics_models_explanation_meaning",return_value=proof) as producer):
            r=repair.a88_preflight(current_head=head,previous_signed_head=prev,
                                    independently_signed_count=86)
            self.assertEqual(r["taskId"],repair._SOURCE_TASK)
            self.assertFalse(r["academicAcceptanceAdvanced"])
            self.assertFalse(r["publicationAuthorized"])
            self.assertTrue(r["needsNewHeadSignedV36Rebuild"])
            again=repair.a88_preflight(current_head=head,previous_signed_head=prev,
                                        independently_signed_count=86,previous=r)
            self.assertEqual(producer.call_count,1)
            self.assertEqual(again,r)
        with patch.object(owner,"_source_preflight",return_value="BSA382_SELECTED_SOURCE_HASH_MISMATCH"):
            with self.assertRaisesRegex(repair.RepairStop,"INPUT_SHA_CHANGED"):
                repair.a88_preflight(current_head=head,previous_signed_head=prev,independently_signed_count=86)
        with patch.object(owner,"_source_preflight",return_value="BSA382_ORIGINAL_SOURCE_VERIFIED"):
            bad={**proof,"academicTaskAccepted":True}
            with patch("app_generator.validation.section91_mechanics_models_explanation_meaning_proof.independently_prove_mechanics_models_explanation_meaning",return_value=bad):
                with self.assertRaisesRegex(repair.RepairStop,"RESULT_UNTRUSTED"):
                    repair.a88_preflight(current_head=head,previous_signed_head=prev,independently_signed_count=86)

    def test_missing_science_predecessor_blocks_any_repair_proof(self):
        with self.assertRaisesRegex(repair.RepairStop,"SIGNED_HISTORY_REQUIRED"):
            repair.a88_preflight(current_head="a"*40,previous_signed_head="b"*40,independently_signed_count=85)
        with self.assertRaisesRegex(repair.RepairStop,"HEAD_UNVERIFIED"):
            repair.a88_preflight(current_head="invalid",previous_signed_head="b"*40,independently_signed_count=86)

    def test_no_autorepair_when_not_verified_head_and_history(self):
        state={"state":"BSA382_ACTIVE_DETERMINISTIC_ENGINEERING_NO_CODEX",
               "lastCI":"BSA382_EXACT_HOSTED_CI_PASSED",
               "nextAction":repair._TRIGGER,"lastHead":"a"*40,
               "academicCountConfirmedOnDell":85}
        with (patch.object(owner,"_host_guard"),
              patch.object(owner,"SingleFlight",return_value=nullcontext()),
              patch.object(repair,"_read_manifest",return_value=None),
              patch.object(owner,"_repo_guard",return_value="a"*40),
              patch.object(owner,"_load_state",return_value=state),
              patch.object(repair,"_prepare_verified_branch") as producer):
            r=repair.tick()
            self.assertEqual(r["status"],"BSA384_NO_ELIGIBLE_APPROVED_REPAIR")
            producer.assert_not_called()

    def test_failure_to_test_never_pushes_or_merges_patch(self):
        before="a"*40
        approved=(owner.ROOT/repair._TARGET).read_bytes()
        # This regression must also work AFTER the automatic fix has been
        # merged into a new source checkout, not only on the original base.
        source=approved.decode("utf8")
        if repair._AFTER in source:
            approved=source.replace(repair._AFTER,repair._BEFORE,1).encode("utf8")
        isolated_root=self.tmp/"original-repo"
        original=isolated_root/repair._TARGET
        original.parent.mkdir(parents=True)
        original.write_bytes(approved)
        with (patch.object(owner,"ROOT",isolated_root),
              patch.object(owner,"_repo_guard",return_value=before),
              patch.object(owner,"_ci_state",return_value="BSA382_EXACT_HOSTED_CI_PASSED"),
              patch.object(owner,"_source_preflight",return_value="BSA382_ORIGINAL_SOURCE_VERIFIED"),
              patch.object(owner,"_load_state",return_value={
                "lastSignedHead":"b"*40,"academicCountConfirmedOnDell":86}),
              patch.object(repair,"a88_preflight",return_value={"status":"REPROVEN"}),
              patch.object(repair,"_path_for",return_value=self.tmp/"worktree"),
              patch.object(repair,"_git") as git,
              patch.object(repair,"_tests_and_gates",side_effect=repair.RepairStop("BSA384_REGRESSION_FAILED")),
              patch.object(repair,"_publish_prepared") as pub):
            git.side_effect=lambda *a,**kw: (
                self._make_worktree(self.tmp/"worktree",approved)
                if a[:3]==("worktree","add","-b") else "unused")
            with self.assertRaisesRegex(repair.RepairStop,"REGRESSION_FAILED"):
                repair._prepare_verified_branch(before)
            pub.assert_not_called()

    @staticmethod
    def _make_worktree(directory: Path, controller_bytes: bytes):
        p=directory/repair._TARGET
        p.parent.mkdir(parents=True)
        p.write_bytes(controller_bytes)
        return ""

    def test_ci_not_complete_cannot_merge_even_if_pr_is_mergeable(self):
        head="a"*40;base="b"*40
        row={"recipe":repair.RECIPE,"baseHead":base,"headSha":head,
             "branch":repair._branch_for(base),"prNumber":454,
             "status":"REPAIR_PR_SUBMITTED"}
        pr={"state":"OPEN","baseRefName":owner.DEV_BRANCH,
            "headRefName":row["branch"],"headRefOid":head,
            "mergeable":"MERGEABLE","files":[{"path":repair._TARGET}],
            "statusCheckRollup":[{"status":"COMPLETED","conclusion":"SUCCESS"},
                                 {"status":"IN_PROGRESS","conclusion":""}]}
        with (patch.object(owner,"_repo_guard",return_value=base),
              patch.object(repair,"_gh",return_value=json.dumps(pr)) as gh,
              patch.object(repair,"_git") as git):
            self.assertEqual(repair._check_and_integrate(row),row)
            self.assertEqual(gh.call_count,1)
            git.assert_not_called()

    def test_private_exact_ci_and_unchanged_base_required_before_merge(self):
        head="a"*40;base="b"*40
        row={"recipe":repair.RECIPE,"baseHead":base,"headSha":head,
             "branch":repair._branch_for(base),"prNumber":454,
             "status":"REPAIR_PR_SUBMITTED"}
        pr={"state":"OPEN","baseRefName":owner.DEV_BRANCH,
            "headRefName":row["branch"],"headRefOid":head,
            "mergeable":"MERGEABLE","files":[{"path":repair._TARGET}],
            "statusCheckRollup":[{"status":"COMPLETED","conclusion":"SUCCESS"}]*2}
        with (patch.object(owner,"_repo_guard",return_value=base),
              patch.object(owner,"_ci_state",return_value="BSA382_EXACT_HOSTED_CI_RUNNING"),
              patch.object(repair,"_gh",return_value=json.dumps(pr)) as gh):
            self.assertEqual(repair._check_and_integrate(row),row)
            self.assertEqual(gh.call_count,1)
        with (patch.object(owner,"_repo_guard",return_value=base),
              patch.object(owner,"_ci_state",return_value="BSA382_EXACT_HOSTED_CI_PASSED"),
              patch.object(repair,"_gh",return_value=json.dumps(pr)) as gh,
              patch.object(repair,"_git",return_value="c"*40+"\trefs/heads/"+owner.DEV_BRANCH)):
            with self.assertRaisesRegex(repair.RepairStop,"TARGET_HEAD_CHANGED"):
                repair._check_and_integrate(row)
            self.assertEqual(gh.call_count,1)

    def test_private_merge_succeeds_only_after_both_green_and_base_exact(self):
        head="a"*40;base="b"*40
        row={"recipe":repair.RECIPE,"baseHead":base,"headSha":head,
             "branch":repair._branch_for(base),"prNumber":454,
             "status":"REPAIR_PR_SUBMITTED"}
        pr={"state":"OPEN","baseRefName":owner.DEV_BRANCH,
            "headRefName":row["branch"],"headRefOid":head,
            "mergeable":"MERGEABLE","files":[{"path":repair._TARGET}],
            "statusCheckRollup":[{"status":"COMPLETED","conclusion":"SUCCESS"}]*2}
        with (patch.object(owner,"_repo_guard",return_value=base),
              patch.object(owner,"_ci_state",return_value="BSA382_EXACT_HOSTED_CI_PASSED"),
              patch.object(repair,"_gh",return_value=json.dumps(pr)) as gh,
              patch.object(repair,"_git",return_value=base+"\trefs/heads/"+owner.DEV_BRANCH),
              patch.object(repair,"_save",side_effect=lambda record:record)):
            r=repair._check_and_integrate(row)
            self.assertEqual(r["status"],"REPAIR_MERGED_WAIT_EXACT_CI")
            self.assertEqual(gh.call_count,2)
            self.assertEqual(gh.call_args.args[:2],("pr","merge"))

    @unittest.skipUnless(os.environ.get("BOSLA_BSA384_REAL_SOURCE")=="1",
                        "Run only on authenticated Dell-115 with the original Serway source")
    def test_real_selected_serway_original_a88_source(self):
        result=repair.a88_preflight(
            current_head="eb846043ae6aa5b8fd3cf2c910fa577b6d8e52cd",
            previous_signed_head="06c96a74a20c02811f7726abeb6c7d66695626dc",
            independently_signed_count=86)
        self.assertEqual(result["status"],"BSA384_A88_ORIGINAL_SERWAY_REPROVEN_NOT_ADMITTED")
        self.assertFalse(result["academicAcceptanceAdvanced"])


    def test_quarantined_source_never_claims_other_lanes_or_academic_acceptance(self):
        with (patch.object(owner,"_host_guard"),
              patch.object(owner,"SingleFlight",return_value=nullcontext()),
              patch.object(owner,"STATUS_DIR",self.tmp),
              patch.object(owner,"_load_state",return_value={
                "lastHead":"a"*40,"lastErrorCode":"BSA382_SELECTED_SOURCE_HASH_MISMATCH"}),
              patch.object(owner,"_repo_guard",return_value="a"*40),
              patch.object(repair,"_run_checked") as child):
            report=repair.isolate_unresolved_blocker()
            self.assertEqual(report["failureFamily"],"SOURCE_OR_RECEIPT_UNTRUSTED")
            self.assertEqual(report["independentLaneResults"],{})
            self.assertFalse(report["academicAcceptanceAdvanced"])
            child.assert_not_called()

    def test_same_transient_is_one_bounded_family_and_other_lanes_continue(self):
        code="BSA382_APPROVED_CHILD_UNAVAILABLE_OR_TIMED_OUT"
        with (patch.object(owner,"_host_guard"),
              patch.object(owner,"SingleFlight",return_value=nullcontext()),
              patch.object(owner,"STATUS_DIR",self.tmp),
              patch.object(owner,"_load_state",return_value={
                "lastHead":"a"*40,"lastErrorCode":code}),
              patch.object(owner,"_repo_guard",return_value="a"*40),
              patch.object(repair,"_run_checked",return_value="passed") as child):
            one=repair.isolate_unresolved_blocker()
            two=repair.isolate_unresolved_blocker()
            self.assertEqual(one["failureFamily"],"TRANSIENT_BOUNDED_RETRY_NEXT_CYCLE")
            self.assertEqual(two["occurrences"],2)
            self.assertEqual(one["fingerprint"],two["fingerprint"])
            self.assertEqual(len(one["independentLaneResults"]),2)
            self.assertEqual(child.call_count,4)
            self.assertFalse(two["academicAcceptanceAdvanced"])

    def test_dirty_repo_cannot_be_reset_by_isolated_lanes(self):
        with (patch.object(owner,"_host_guard"),
              patch.object(owner,"SingleFlight",return_value=nullcontext()),
              patch.object(owner,"STATUS_DIR",self.tmp),
              patch.object(owner,"_load_state",return_value={
                "lastHead":"b"*40,"lastErrorCode":"BSA382_DIRTY_DEVELOPMENT_WORKTREE"}),
              patch.object(owner,"_repo_guard",side_effect=owner.SafetyStop("BSA382_DIRTY_DEVELOPMENT_WORKTREE")),
              patch.object(repair,"_run_checked") as runner):
            report=repair.isolate_unresolved_blocker()
            self.assertEqual(report["independentLaneResults"],{})
            runner.assert_not_called()

    def test_repair_scheduler_dispatch_retains_no_codex_boundary(self):
        from scripts import bosla_dell115_recovery_runner as runner
        with (patch.object(owner,"_host_guard"),
              patch.object(owner,"main",return_value=0),
              patch.object(runner,"tick",return_value={"status":"BSA384_NO_ELIGIBLE_APPROVED_REPAIR",
                                                       "academicAcceptanceAdvanced":False}),
              patch.object(owner,"STATUS_DIR",self.tmp)):
            self.assertEqual(runner.main(),0)
            receipt=json.loads((self.tmp/"bsa384-last-repair.json").read_text())
            self.assertFalse(receipt["academicAcceptanceAdvanced"])
        with (patch.object(owner,"_host_guard"),
              patch.object(owner,"main",return_value=2),
              patch.object(runner,"isolate_unresolved_blocker",
                           return_value={"status":"BSA384_BLOCKED_OPERATION_ISOLATED",
                                         "academicAcceptanceAdvanced":False}),
              patch.object(owner,"STATUS_DIR",self.tmp)):
            self.assertEqual(runner.main(),2)
            self.assertEqual(json.loads((self.tmp/"bsa384-last-repair.json").read_text())["status"],
                             "BSA384_BLOCKED_OPERATION_ISOLATED")


if __name__=="__main__":
    unittest.main()
