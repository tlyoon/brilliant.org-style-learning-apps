"""BSA377: no-model continuation and independently verified ChatGPT handoff.

No live GitHub, no paid model calls, no public deployment, no signed academic PASS.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import os
import subprocess

from scripts import bosla_persistent_development as w
from app_generator.runtime.v3_long_horizon_ci_continuation import decide_next

BASE="a"*40
TIP="b"*40
BRANCH="feature/chat-reviewed-academic-proof"


class ProviderIndependentBoslaTests(TestCase):
    def test_model_backoff_does_not_report_failed_scheduled_work(self):
        state={"schemaVersion":1,"cycle":10,"scienceAcceptance":{
            "acceptedCount":84,"pendingCount":345}}
        def denied(s,*,repair=False):
            s["status"]="BSA288_OBSERVED_PROVIDER_BACKOFF"
            s["modelAdmission"]={"allowed":False,"reason":"AUTHORIZATION_DENIED"}
            return False
        def record(s,stage,**fields):
            s.update(fields,status=stage)
        with patch.object(w,"_codex_stage",side_effect=denied) as model, \
             patch.object(w,"_update",side_effect=record):
            self.assertFalse(w._development_stage(state))
        model.assert_called_once()
        self.assertEqual(state["status"],"BSA377_REVIEWED_CODE_OR_MODEL_REQUIRED")
        self.assertEqual(state["scienceAcceptance"]["acceptedCount"],84)
        self.assertFalse(state["academicAcceptanceAdvanced"])
        self.assertEqual(decide_next(state["status"],pending_branch=None,
                                     recovery_attempts=0),
                         "BSA377_PROVIDER_INDEPENDENT_CHECKPOINT")
        self.assertEqual(w.main(["--queue-reviewed-branch",BRANCH]),2)

    def test_pending_branch_stays_ci_gated_before_model_call(self):
        self.assertEqual(decide_next("BSA377_REVIEWED_CODE_OR_MODEL_REQUIRED",
                                     pending_branch=BRANCH,recovery_attempts=0),
                         "BSA311_WAIT_EXACT_GIT_COMMIT_CI")
        self.assertEqual(decide_next("BSA288_OBSERVED_PROVIDER_BACKOFF",
                                     pending_branch=None,recovery_attempts=0),
                         "BSA311_STOP_UNRESOLVED_OR_SAFETY_BOUNDARY")

    def _attempt_queue(self,*,ci="CI_SUCCESS",tip=TIP,
                       candidate_clean=True,already_pending=False,
                       same_git=True,allowed=True,ancestor=True):
        with TemporaryDirectory() as t:
            private=Path(t)
            worktree=private/"worktrees"/"reviewed"
            worktree.mkdir(parents=True)
            initial={"schemaVersion":1,"cycle":22,
                     "pendingBranch":BRANCH if already_pending else None,
                     "scienceAcceptance":{"acceptedCount":84}}
            updates=[]
            def head(where=w.ROOT):
                return tip if where==worktree else BASE
            def branch(where=w.ROOT):
                return BRANCH if where==worktree else w.MAIN_BRANCH
            def clean(where=w.ROOT):
                return candidate_clean if where==worktree else True
            def git_ok(args,*,cwd=w.ROOT,timeout=40):
                if args[:3]==["git","rev-parse","--git-common-dir"]:
                    return str(private/("same.git" if same_git or cwd==w.ROOT
                                        else "different.git"))
                return "example"
            def run(args,*,cwd=w.ROOT,timeout=40):
                return subprocess.CompletedProcess(args,0 if ancestor else 1,"","")
            def record(s,status,**fields):
                s.update(fields,status=status)
                updates.append(status)
            with patch.dict(os.environ,{"COMPUTERNAME":"YOGA6"}), \
                 patch.object(w,"PRIVATE",private), \
                 patch.object(w,"LongHorizonFlight"), \
                 patch.object(w,"SingleFlight"), \
                 patch.object(w,"_read_state",return_value=initial), \
                 patch.object(w,"_head",side_effect=head), \
                 patch.object(w,"_branch",side_effect=branch), \
                 patch.object(w,"_clean",side_effect=clean), \
                 patch.object(w,"_ok",side_effect=git_ok), \
                 patch.object(w,"_run",side_effect=run), \
                 patch.object(w,"_approved_diff",return_value=allowed), \
                 patch.object(w,"_hosted_ci",return_value=ci) as hosted, \
                 patch.object(w,"_update",side_effect=record):
                try:
                    s=w.register_reviewed_candidate(
                        branch=BRANCH,worktree=worktree,head=TIP)
                    return s.copy(),updates,hosted.call_count,None
                except ValueError as exc:
                    return initial.copy(),updates,hosted.call_count,str(exc)

    def test_valid_chat_reviewed_candidate_queued_not_deployed(self):
        s,updates,n,error=self._attempt_queue()
        self.assertIsNone(error)
        self.assertEqual(n,1)
        self.assertEqual(s["pendingHead"],TIP)
        self.assertEqual(s["developmentSource"],"GPT6_CHAT_REVIEWED")
        self.assertEqual(s["scienceAcceptance"]["acceptedCount"],84)
        self.assertFalse(s["publicationAuthorized"])
        self.assertEqual(updates,["BSA377_CHAT_REVIEWED_CODE_QUEUED"])

    def test_unverified_hosted_ci_never_queues(self):
        for result in ("CI_AWAITING","CI_FAILED","GH_UNAVAILABLE"):
            with self.subTest(result=result):
                _,updates,n,error=self._attempt_queue(ci=result)
                self.assertIn("BSA377_EXACT_HOSTED_CI_NOT_GREEN",error)
                self.assertEqual(updates,[])
                self.assertEqual(n,1)

    def test_changed_sha_dirty_worktree_or_pending_work_refused(self):
        cases=(
            {"tip":"c"*40},
            {"candidate_clean":False},
            {"already_pending":True},
            {"same_git":False},
            {"allowed":False},
            {"ancestor":False},
        )
        for case in cases:
            with self.subTest(case=case):
                _,updates,_,error=self._attempt_queue(**case)
                self.assertTrue(error)
                self.assertEqual(updates,[])

    def test_nonexistent_or_public_worktree_rejected_before_remote_io(self):
        with TemporaryDirectory() as t, \
             patch.dict(os.environ,{"COMPUTERNAME":"YOGA6"}), \
             patch.object(w,"PRIVATE",Path(t)), \
             patch.object(w,"_hosted_ci") as hosted:
            with self.assertRaisesRegex(ValueError,"OUTSIDE_ISOLATED_WORKTREES"):
                w.register_reviewed_candidate(
                    branch=BRANCH,worktree=Path(t),head=TIP)
            hosted.assert_not_called()

    def test_changed_reviewed_commit_cannot_be_promoted(self):
        s={"pendingBranch":BRANCH,"pendingHead":TIP,
           "developmentSource":"GPT6_CHAT_REVIEWED",
           "devWorktree":"C:/fake/reviewed"}
        remote=subprocess.CompletedProcess(["git"],0,"c"*40+"\n","")
        with patch.object(w,"_run",return_value=remote), \
             patch.object(w.Path,"is_dir",return_value=True), \
             patch.object(w,"_branch",return_value=BRANCH), \
             patch.object(w,"_head",return_value="c"*40), \
             patch.object(w,"_clean",return_value=True), \
             patch.object(w,"_update",side_effect=lambda x,status,**k:x.update(k,status=status)), \
             patch.object(w,"_hosted_ci") as hosted:
            self.assertFalse(w._promote_candidate(s,BRANCH))
        hosted.assert_not_called()
        self.assertEqual(s["status"],"BSA377_CHANGED_REVIEWED_CANDIDATE_REFUSED")


if __name__=="__main__":
    import unittest
    unittest.main()
