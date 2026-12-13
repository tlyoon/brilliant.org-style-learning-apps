"""BSA444: standing independently-approved code lane, adversarial tests."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from scripts import bosla_bsa444_general_reviewed_integration as b
from scripts import bosla_bsa400_continuation_supervisor as s
from scripts import bosla_portable_development_governor as g

SRC=Path(__file__).resolve().parents[1]
OLD="b"*40
NEW="c"*40
HEAD="a"*40


class StandingIndependentReviewTests(TestCase):
    def setUp(self):
        temp=TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)/"root"
        (self.root/"docs").mkdir(parents=True)
        self.state=Path(temp.name)/"state"
        for path in (b.POLICY,b.PIN):
            (self.root/path).write_bytes((SRC/path).read_bytes())
        self.policy=b.owner_policy(self.root)
        self.controller={
            "scienceEvidence":{
                "status":"BSA400_ORIGINAL_SERWAY_SIGNED_SCIENCE_REVERIFIED",
                "independentlyAccepted":106,
                "publicationAuthorized":False},
            "scientificAccepted":106,"currentMainSha":OLD,
            "newAcademicAdmissions":0,"publicationAuthorized":False,
            "sourceMutationAuthorizedByThisCycle":False,
        }
        self.git={"localSha":OLD,"mainSha":OLD,"branch":""}
        self.pr=dict(number=291,headRefOid=HEAD,headRefName="feature/bsa415-proof",
                     baseRefName="main",baseRefOid=OLD,isDraft=False,
                     reviewDecision="APPROVED",mergeStateStatus="CLEAN",
                     createdAt="2026-12-10T01:00:00Z",
                     author={"login":"source-author"})
        self.paths=[
            "app_generator/validation/bsa415_new_proof.py",
            "tests/test_bsa415_new_proof.py",
            "docs/code_pr_manifests/BSA415-new-proof.json",
            "docs/recurrence_registry.json",
            "docs/FAILURE_TO_FIX_LEDGER.md"]
        self.review=dict(user={"login":"outside-reviewer"},state="APPROVED",
                         commit_id=HEAD,submitted_at="2026-12-10T02:00:00Z")
        self.proof={"mainBefore":OLD,
                    "ci":{"status":"BSA396_EXACT_TWO_CI_GREEN"}}

    def _github(self,root,args):
        cmd=" ".join(args)
        if args[:2]==["pr","list"]:
            return [self.pr]
        if "/files?per_page=100" in cmd:
            return [dict(filename=n,status="added") for n in self.paths]
        if "/reviews?per_page=100" in cmd:
            return [self.review]
        if "/permission" in cmd:
            return {"permission":"write"}
        raise AssertionError("Unexpected API "+cmd)

    def _call(self,execute=True,expected_decision=None):
        with (patch.object(b.g,"git_reconcile",return_value=self.git),
              patch.object(b.g,"_gh_json",side_effect=self._github),
              patch.object(b.integrator,"premerge_review",
                           return_value=self.proof) as verify,
              patch.object(b.integrator,"merge_verified_pr",
                           return_value=dict(mainBefore=OLD,mainAfter=NEW))
                           as merge,
              patch.object(b.legacy,"_worker_inventory") as worker,
              patch.object(b.legacy,"_refresh") as refresh):
            out=b.reconcile(root=self.root,state=self.state,
                            controller=self.controller,execute=execute,
                            expected_decision=expected_decision)
        return out,verify,merge,worker,refresh

    def test_staged_same_exact_release_decision_can_be_executed(self):
        staged,_,_,_,_=self._call(execute=False)
        decision=staged["releaseDecision"]
        self.assertEqual(decision["pr"],291)
        self.assertEqual(decision["headSha"],HEAD)
        self.assertEqual(decision["mainBefore"],OLD)
        result,_,merge,_,_=self._call(execute=True,expected_decision=decision)
        self.assertEqual(result["status"],
                         "BSA444_APPROVED_CODE_MERGED_GUARDED_DEPLOYED")
        merge.assert_called_once()

    def test_changed_staged_head_never_merges(self):
        staged,_,_,_,_=self._call(execute=False)
        bad={**staged["releaseDecision"],"headSha":"f"*40}
        result,_,merge,_,_=self._call(execute=True,expected_decision=bad)
        self.assertEqual(result["status"],
                         "BSA444_NO_INDEPENDENTLY_APPROVED_ELIGIBLE_CODE_PR")
        self.assertIn("BSA473_STAGED_RELEASE_DECISION_CHANGED_NO_MERGE",
                      str(result["technicalReviewHolds"]))
        merge.assert_not_called()

    def test_changed_staged_pr_never_merges(self):
        staged,_,_,_,_=self._call(execute=False)
        bad={**staged["releaseDecision"],"pr":292}
        result,_,merge,_,_=self._call(execute=True,expected_decision=bad)
        self.assertIn("BSA473_STAGED_RELEASE_DECISION_CHANGED_NO_MERGE",
                      str(result["technicalReviewHolds"]))
        merge.assert_not_called()

    def test_changed_staged_route_never_merges(self):
        staged,_,_,_,_=self._call(execute=False)
        bad={**staged["releaseDecision"],
             "authorizationMode":"BSA456_EXPLICIT_OWNER_EXACT_HEAD_DUAL_CI"}
        result,_,merge,_,_=self._call(execute=True,expected_decision=bad)
        self.assertIn("BSA473_STAGED_RELEASE_DECISION_CHANGED_NO_MERGE",
                      str(result["technicalReviewHolds"]))
        merge.assert_not_called()

    def test_changed_staged_main_never_merges(self):
        staged,_,_,_,_=self._call(execute=False)
        bad={**staged["releaseDecision"],"mainBefore":"d"*40}
        result,_,merge,_,_=self._call(execute=True,expected_decision=bad)
        self.assertIn("BSA473_STAGED_RELEASE_DECISION_CHANGED_NO_MERGE",
                      str(result["technicalReviewHolds"]))
        merge.assert_not_called()

    def test_exact_pinned_standing_policy_does_not_allow_unreviewed_model(self):
        self.assertTrue(self.policy["standingReviewedCodeIntegrationAuthorized"])
        self.assertTrue(self.policy["requireGithubIndependentApproval"])
        self.assertFalse(self.policy["unreviewedModelCodeMayBeExecuted"])
        self.assertFalse(self.policy["automaticUnreviewedModelCodeMergeAuthorized"])
        self.assertFalse(self.policy["scientificHmacAdmissionAuthorized"])
        self.assertFalse(self.policy["studentPublicationAuthorized"])

    def test_wrong_pin_blocks_before_pr_lookup(self):
        path=self.root/b.POLICY
        path.write_text(path.read_text().replace(
            '"codexAllowed": false','"codexAllowed": true'))
        with patch.object(b.g,"_gh_json") as api:
            out=b.reconcile(root=self.root,state=self.state,
                            controller=self.controller,execute=True)
        self.assertEqual(out["errorCode"],"BSA444_OWNER_POLICY_PIN_MISMATCH")
        api.assert_not_called()

    def test_source_science_signatures_never_fabricated(self):
        out,verify,merge,worker,refresh=self._call(execute=True)
        self.assertEqual(out["status"],
                         "BSA444_APPROVED_CODE_MERGED_GUARDED_DEPLOYED")
        self.assertEqual(out["headSha"],HEAD)
        self.assertEqual(out["reviewers"],["outside-reviewer"])
        self.assertEqual(out["newAcademicAdmissions"],0)
        self.assertFalse(out["studentPublicationAuthorized"])
        verify.assert_called_once()
        merge.assert_called_once_with(self.root,291,HEAD,execute=True)
        worker.assert_called_once()
        refresh.assert_called_once_with(self.root,OLD,NEW)
        self.assertEqual(b._read(b._intent_file(self.state,291))["headSha"],HEAD)

    def test_dry_run_never_mutates_github_or_live_checkout(self):
        out,verify,merge,worker,refresh=self._call(execute=False)
        self.assertEqual(out["status"],"BSA444_STANDING_APPROVED_CODE_ELIGIBLE")
        merge.assert_not_called()
        refresh.assert_not_called()
        worker.assert_not_called()

    def test_review_author_is_not_independent(self):
        self.review["user"]["login"]="source-author"
        out,_,merge,_,_=self._call()
        self.assertEqual(out["status"],
                         "BSA444_NO_INDEPENDENTLY_APPROVED_ELIGIBLE_CODE_PR")
        self.assertIn("BSA444_NO_INDEPENDENT_CURRENT_HEAD_REVIEW",
                      str(out["technicalReviewHolds"]))
        merge.assert_not_called()

    def test_stale_approved_commit_never_authorizes_new_head(self):
        self.review["commit_id"]="f"*40
        out,_,merge,_,_=self._call()
        self.assertEqual(out["status"],
                         "BSA444_NO_INDEPENDENTLY_APPROVED_ELIGIBLE_CODE_PR")
        merge.assert_not_called()

    def test_no_github_review_decision_approval(self):
        self.pr["reviewDecision"]=""
        out,_,merge,_,_=self._call()
        self.assertIn("BSA444_INDEPENDENT_GITHUB_APPROVAL_REQUIRED",
                      str(out["technicalReviewHolds"]))
        merge.assert_not_called()

    def test_later_changes_requested_replaces_older_approval(self):
        earlier=dict(self.review)
        earlier["submitted_at"]="2026-12-10T01:00:00Z"
        later=dict(self.review,state="CHANGES_REQUESTED",
                   submitted_at="2026-12-10T04:00:00Z")
        original=self._github
        def with_rev(root,args):
            if "/reviews?per_page=100" in " ".join(args):
                return [earlier,later]
            return original(root,args)
        with patch.object(b.g,"_gh_json",side_effect=with_rev):
            with self.assertRaisesRegex(b.ReviewHold,
                                        "BSA444_NO_INDEPENDENT_CURRENT_HEAD_REVIEW"):
                b._independent_approvals(self.root,self.pr,1)

    def test_dangerous_workflow_change_is_not_admitted(self):
        self.paths.append(".github/workflows/validate.yml")
        out,_,merge,_,_=self._call()
        self.assertIn("BSA444_PROTECTED_OR_DESTRUCTIVE_CODE_CHANGE",
                      str(out["technicalReviewHolds"]))
        merge.assert_not_called()

    def test_protected_owner_scope_change_is_not_admitted(self):
        self.paths.append("docs/bosla_bsa431_existing_task_authorization.json")
        out,_,merge,_,_=self._call()
        self.assertIn("BSA444_PROTECTED_OR_DESTRUCTIVE_CODE_CHANGE",
                      str(out["technicalReviewHolds"]))
        merge.assert_not_called()

    def test_missing_code_repair_manifest_not_admitted(self):
        self.paths.remove("docs/code_pr_manifests/BSA415-new-proof.json")
        out,_,merge,_,_=self._call()
        self.assertIn("BSA444_REGISTERED_TECHNICAL_RECOVERY_EVIDENCE_MISSING",
                      str(out["technicalReviewHolds"]))
        merge.assert_not_called()

    def test_new_main_drift_blocks_code_merge(self):
        self.controller["currentMainSha"]="d"*40
        out,verify,merge,_,_=self._call()
        self.assertEqual(out["errorCode"],"BSA444_NOT_CLEAN_PROTECTED_MAIN")
        verify.assert_not_called()
        merge.assert_not_called()

    def test_one_approval_not_enough_for_core_controller_code(self):
        self.paths.append("scripts/bosla_bsa411_unsigned_science_preflight.py")
        out,_,merge,_,_=self._call()
        self.assertIn("BSA444_NO_INDEPENDENT_CURRENT_HEAD_REVIEW",
                      str(out["technicalReviewHolds"]))
        merge.assert_not_called()

    def test_two_distinct_approved_reviewers_can_review_core_code(self):
        self.paths.append("scripts/bosla_bsa411_unsigned_science_preflight.py")
        first=self.review
        second=dict(self.review,user={"login":"independent-second"},
                    submitted_at="2026-12-10T03:00:00Z")
        original=self._github
        def two_reviews(root,args):
            if "/reviews?per_page=100" in " ".join(args):
                return [first,second]
            return original(root,args)
        with patch.object(b.g,"_gh_json",side_effect=two_reviews):
            reviewers=b._independent_approvals(self.root,self.pr,2)
        self.assertEqual(reviewers,["independent-second","outside-reviewer"])

    def test_unreviewed_older_candidate_does_not_block_next_approved(self):
        older=dict(self.pr,number=290,reviewDecision="")
        original=self._github
        def two_prs(root,args):
            if args[:2]==["pr","list"]:
                return [older,self.pr]
            return original(root,args)
        with patch.object(b.g,"_gh_json",side_effect=two_prs),\
             patch.object(b.g,"git_reconcile",return_value=self.git),\
             patch.object(b.integrator,"premerge_review",
                          return_value=self.proof),\
             patch.object(b.legacy,"_worker_inventory"),\
             patch.object(b.legacy,"_refresh"),\
             patch.object(b.integrator,"merge_verified_pr",
                          return_value=dict(mainBefore=OLD,mainAfter=NEW)):
            out=b.reconcile(root=self.root,state=self.state,
                            controller=self.controller,execute=True)
        self.assertEqual(out["pr"],291)
        self.assertTrue(out["automaticCodeMerge"])

    def test_ambiguous_merge_result_is_not_retried(self):
        with patch.object(b.g,"_gh_json",side_effect=self._github),\
             patch.object(b.g,"git_reconcile",return_value=self.git),\
             patch.object(b.integrator,"premerge_review",
                          return_value=self.proof),\
             patch.object(b.legacy,"_worker_inventory"),\
             patch.object(b.legacy,"_refresh") as refresh,\
             patch.object(b.integrator,"merge_verified_pr",
                          side_effect=g.GateStop("BSA396_MERGE_OUTCOME_UNCERTAIN")) as merge:
            out=b.reconcile(root=self.root,state=self.state,
                            controller=self.controller,execute=True)
            intent = b._intent_file(self.state,291)
            persisted = intent.read_bytes()
            retry=b.reconcile(root=self.root,state=self.state,
                              controller=self.controller,execute=True)
        self.assertEqual(out["status"],
                         "BSA444_NO_INDEPENDENTLY_APPROVED_ELIGIBLE_CODE_PR")
        self.assertEqual(retry["status"],
                         "BSA444_NO_INDEPENDENTLY_APPROVED_ELIGIBLE_CODE_PR")
        self.assertIn("BSA444_PRIOR_MERGE_INTENT_REQUIRES_READBACK",
                      str(retry["technicalReviewHolds"]))
        self.assertEqual(intent.read_bytes(),persisted)
        self.assertEqual(merge.call_count,1)
        refresh.assert_not_called()

    def test_startup_recovers_actual_confirmed_merge_without_replay(self):
        b._record_intent(self.state,291,HEAD,OLD)
        merged=dict(self.pr,number=291,state="MERGED")
        with patch.object(b.g,"git_reconcile",return_value={
                  "mainSha":NEW,"localSha":OLD,"branch":""}),\
             patch.object(b.integrator,"get_pr",return_value=merged),\
             patch.object(b.integrator,"verify_protected_main"),\
             patch.object(b.g,"_call",side_effect=lambda args,**k:
                          NEW if args[:3]==["git","rev-parse","FETCH_HEAD"]
                          else ""),\
             patch.object(b.subprocess,"run",return_value=type(
                 "Result",(),{"returncode":0})()),\
             patch.object(b.legacy,"_refresh") as refresh,\
             patch.object(b.integrator,"merge_verified_pr") as remerge:
            out=b.recover_pending(root=self.root,state=self.state)
        self.assertEqual(out["status"],
                         "BSA444_RECONCILED_PROTECTED_CODE_MERGE_NO_REPLAY")
        self.assertEqual(out["newMergeCalls"],0)
        refresh.assert_called_once_with(self.root,OLD,NEW)
        remerge.assert_not_called()

    def test_startup_uncertain_merge_never_replays(self):
        b._record_intent(self.state,291,HEAD,OLD)
        with patch.object(b.g,"git_reconcile",return_value={
                  "mainSha":NEW,"localSha":OLD,"branch":""}),\
             patch.object(b.integrator,"get_pr",return_value=dict(
                  self.pr,state="OPEN")),\
             patch.object(b.legacy,"_refresh") as refresh:
            out=b.recover_pending(root=self.root,state=self.state)
        self.assertEqual(out["errorCode"],
                         "BSA444_UNCERTAIN_MERGE_RESULT_NO_REPLAY")
        refresh.assert_not_called()

    def test_read_only_reviewer_permission_never_authorizes_merge(self):
        def read_permission(root,args):
            if "/permission" in " ".join(args):
                return {"permission":"read"}
            return self._github(root,args)
        with patch.object(b.g,"_gh_json",side_effect=read_permission):
            with self.assertRaisesRegex(
                    b.ReviewHold,"BSA444_NO_INDEPENDENT_CURRENT_HEAD_REVIEW"):
                b._independent_approvals(self.root,self.pr,1)

    def test_github_queue_includes_owner_delegated_prs_without_review(self):
        with patch.object(b.g,"_gh_json",return_value=[]) as gh:
            self.assertEqual([],b._open_prs(self.root,self.policy))
        argv=gh.call_args.args[1]
        self.assertNotIn("review:approved",argv)
        self.assertIn("--limit",argv)
        self.assertIn("50",argv)

    def _owner_lowrisk(self):
        self.pr["author"]={"login":"tlyoon"}
        self.pr["reviewDecision"]="REVIEW_REQUIRED"
        self.paths=[
            "app_generator/validation/bsa445_verified_new_proof.py",
            "tests/test_bsa445_new_proof.py",
            "docs/code_pr_manifests/BSA445-proof.json",
            "docs/recurrence_registry.json",
            "docs/FAILURE_TO_FIX_LEDGER.md"]
        self.review=dict(user={"login":"external"},state="COMMENTED",
                         commit_id=HEAD,submitted_at="2026-12-10T02:00:00Z")

    def test_genuine_peer_approved_validation_pr_not_shadowed_by_owner_lane(self):
        self._owner_lowrisk()
        self.pr["author"]={"login":"external-author"}
        self.pr["reviewDecision"]="APPROVED"
        self.review=dict(user={"login":"independent-reviewer"},
                         state="APPROVED",commit_id=HEAD,
                         submitted_at="2026-12-10T04:00:00Z")
        out,_,merge,worker,refresh=self._call(execute=False)
        self.assertEqual(out["status"],
                         "BSA444_STANDING_APPROVED_CODE_ELIGIBLE")
        self.assertEqual(out["authorizationMode"],"INDEPENDENT_GITHUB_REVIEW")
        self.assertEqual(out["reviewers"],["independent-reviewer"])
        merge.assert_not_called()

    def test_owner_exact_fallback_not_shadowed_by_approved_peer_state(self):
        self._owner_lowrisk()
        self.pr["reviewDecision"]="APPROVED"
        self.review=dict(user={"login":"independent-reviewer"},
                         state="APPROVED",commit_id=HEAD,
                         submitted_at="2026-12-10T04:00:00Z")
        self.paths.append("scripts/bosla_bsa400_continuation_supervisor.py")
        authenticated={"authorizationMode":
                       "BSA456_EXPLICIT_OWNER_EXACT_HEAD_DUAL_CI",
                       "allowedExceptionalPaths":[],
                       "ownerIssuerVerification": {
                           "status": "BSA473_INDEPENDENT_PINNED_OWNER_SIGNATURE_VERIFIED",
                           "exactReleasePayloadSha256": "f" * 64}}
        # This stub tests route ordering only, not issuer authentication.
        with patch.object(b.owner456,"owner_exact",return_value=authenticated):
            out,_,merge,_,_=self._call(execute=False)
        self.assertEqual(out["status"],
                         "BSA444_STANDING_APPROVED_CODE_ELIGIBLE")
        self.assertEqual(out["authorizationMode"],
                         "BSA456_EXPLICIT_OWNER_EXACT_HEAD_DUAL_CI")
        merge.assert_not_called()

    def test_owner_exact_cannot_override_unresolved_review_objection(self):
        self._owner_lowrisk()
        self.review=dict(user={"login":"external-reviewer"},
                         state="CHANGES_REQUESTED",commit_id=HEAD,
                         submitted_at="2026-12-10T05:00:00Z")
        self.paths.append("scripts/bosla_bsa400_continuation_supervisor.py")
        authenticated={"authorizationMode":
                       "BSA456_EXPLICIT_OWNER_EXACT_HEAD_DUAL_CI",
                       "allowedExceptionalPaths":[]}
        with patch.object(b.owner456,"owner_exact",return_value=authenticated):
            out,_,merge,_,_=self._call(execute=True)
        self.assertEqual(out["status"],
                         "BSA444_NO_INDEPENDENTLY_APPROVED_ELIGIBLE_CODE_PR")
        self.assertIn("BSA445_UNRESOLVED_INDEPENDENT_REVIEW_OBJECTION",
                      str(out["technicalReviewHolds"]))
        merge.assert_not_called()

    def test_owner_delegated_new_validation_module_merged_with_dual_ci(self):
        self._owner_lowrisk()
        out,proof,merge,worker,refresh=self._call(execute=True)
        self.assertEqual(out["status"],
                         "BSA444_APPROVED_CODE_MERGED_GUARDED_DEPLOYED")
        self.assertEqual(out["authorizationMode"],"OWNER_DELEGATED_DUAL_CI")
        self.assertEqual(out["reviewers"],[])
        self.assertEqual(out["newAcademicAdmissions"],0)
        self.assertFalse(out["studentPublicationAuthorized"])
        proof.assert_called_once()
        merge.assert_called_once_with(self.root,291,HEAD,execute=True)
        intent=b._read(b._intent_file(self.state,291))
        self.assertEqual(intent["status"],
                         "BSA445_OWNER_DELEGATED_PR_MERGE_INTENT")

    def test_owner_delegated_dry_run_does_not_merge(self):
        self._owner_lowrisk()
        out,_,merge,worker,refresh=self._call(execute=False)
        self.assertEqual(out["authorizationMode"],"OWNER_DELEGATED_DUAL_CI")
        self.assertFalse(out["automaticCodeMerge"])
        merge.assert_not_called()
        worker.assert_not_called()
        refresh.assert_not_called()

    def test_owner_delegated_rejects_foreign_author(self):
        self._owner_lowrisk()
        self.pr["author"]={"login":"attacker"}
        out,_,merge,_,_=self._call()
        self.assertIn("BSA445_OWNER_SCOPE_OR_REVIEW_OBJECTION",
                      str(out["technicalReviewHolds"]))
        merge.assert_not_called()

    def test_owner_delegated_rejects_raw_bsa415_model_files(self):
        self._owner_lowrisk()
        self.paths[0]="app_generator/validation/bsa415_model_proposal.py"
        out,_,merge,_,_=self._call()
        self.assertIn("BSA444_INDEPENDENT_GITHUB_APPROVAL_REQUIRED",
                      str(out["technicalReviewHolds"]))
        merge.assert_not_called()

    def test_owner_delegated_never_modifies_existing_python(self):
        self._owner_lowrisk()
        original=self._github
        def altered(root,args):
            if "/files?per_page=100" in " ".join(args):
                return [dict(filename=n,status=(
                    "modified" if n.startswith("app_generator/validation/")
                    else "added")) for n in self.paths]
            return original(root,args)
        with patch.object(b.g,"_gh_json",side_effect=altered),\
             patch.object(b.g,"git_reconcile",return_value=self.git),\
             patch.object(b.integrator,"merge_verified_pr") as merge:
            out=b.reconcile(root=self.root,state=self.state,
                            controller=self.controller,execute=True)
        self.assertIn("BSA444_INDEPENDENT_GITHUB_APPROVAL_REQUIRED",
                      str(out["technicalReviewHolds"]))
        merge.assert_not_called()

    def test_owner_delegated_review_objection_blocks_even_with_green_ci(self):
        self._owner_lowrisk()
        self.review["state"]="CHANGES_REQUESTED"
        out,_,merge,_,_=self._call()
        self.assertIn("BSA445_UNRESOLVED_INDEPENDENT_REVIEW_OBJECTION",
                      str(out["technicalReviewHolds"]))
        merge.assert_not_called()

    def test_owner_delegated_ci_failure_blocks_before_intent(self):
        self._owner_lowrisk()
        self.proof["ci"]={"status":"BSA396_CI_NOT_GREEN"}
        out,_,merge,_,_=self._call()
        self.assertIn("BSA444_EXACT_PROTECTED_CODE_GATE_UNVERIFIED",
                      str(out["technicalReviewHolds"]))
        self.assertFalse(b._intent_file(self.state,291).exists())
        merge.assert_not_called()

    def test_owner_delegated_cannot_touch_controller_even_if_owner(self):
        self._owner_lowrisk()
        self.paths.append("scripts/bosla_bsa400_continuation_supervisor.py")
        out,_,merge,_,_=self._call()
        self.assertIn("BSA444_INDEPENDENT_GITHUB_APPROVAL_REQUIRED",
                      str(out["technicalReviewHolds"]))
        merge.assert_not_called()

    def test_no_approved_pr_is_safe_no_merge_and_not_science_acceptance(self):
        with patch.object(b.g,"_gh_json",return_value=[]),\
             patch.object(b.g,"git_reconcile",return_value=self.git),\
             patch.object(b.integrator,"merge_verified_pr") as merge:
            out=b.reconcile(root=self.root,state=self.state,
                            controller=self.controller,execute=True)
        self.assertEqual(out["status"],
                         "BSA444_NO_INDEPENDENTLY_APPROVED_ELIGIBLE_CODE_PR")
        self.assertEqual(out["newAcademicAdmissions"],0)
        merge.assert_not_called()

    def test_existing_controller_dispatches_standing_review_without_extra_task(self):
        with patch.object(b,"recover_pending",
                          return_value={"status":"BSA444_NO_OWNED_MERGE_INTENT"}),\
             patch("scripts.bosla_bsa443_reviewed_integration_broker.recover_prior_merge",
                   return_value={"status":"BSA443_NO_IN_FLIGHT_MERGE"}),\
             patch.object(s,"run_once",return_value=dict(self.controller)),\
             patch("scripts.bosla_bsa443_reviewed_integration_broker.reconcile",
                   return_value={
                       "status":"BSA443_ALL_EXACT_REPAIRS_ALREADY_INTEGRATED",
                       "automaticCodeMerge":False}),\
             patch.object(b,"reconcile",return_value={
                 "status":"BSA444_APPROVED_CODE_MERGED_GUARDED_DEPLOYED",
                 "mainAfter":NEW,"automaticCodeMerge":True}) as review,\
             patch("scripts.bosla_bsa431_existing_task_author_broker.reconcile") as author,\
             patch("builtins.print") as display:
            result=s.main(["--once"])
        self.assertEqual(result,0)
        review.assert_called_once()
        self.assertTrue(review.call_args.kwargs["execute"])
        author.assert_not_called()
        self.assertIn("BSA444_STANDING_REVIEWED_MAIN_ADVANCED",
                      str(display.call_args))

    def test_active_worker_is_bounded_hold_not_unhandled_scheduler_crash(self):
        with patch.object(b.g,"_gh_json",side_effect=self._github),\
             patch.object(b.g,"git_reconcile",return_value=self.git),\
             patch.object(b.integrator,"premerge_review",
                          return_value=self.proof),\
             patch.object(b.legacy,"_worker_inventory",
                          side_effect=b.legacy.IntegrationHold(
                              "BSA443_ACTIVE_BOSLA_WORKER_OR_SUPERVISOR")),\
             patch.object(b.integrator,"merge_verified_pr") as merge:
            outcome=b.reconcile(root=self.root,state=self.state,
                                controller=self.controller,execute=True)
        self.assertIn("BSA443_ACTIVE_BOSLA_WORKER_OR_SUPERVISOR",
                      str(outcome["technicalReviewHolds"]))
        merge.assert_not_called()

    def test_busy_review_lock_gives_durable_hold_not_crash(self):
        with patch.object(b.legacy,"_singleflight",
                          side_effect=b.legacy.IntegrationHold(
                              "BSA443_ANOTHER_INTEGRATION_IN_PROGRESS")):
            outcome=b.reconcile(root=self.root,state=self.state,
                                controller=self.controller,execute=True)
        self.assertEqual(outcome["status"],
                         "BSA444_STANDING_REVIEWED_CODE_INTEGRATION_HELD")
        self.assertIn("ANOTHER_INTEGRATION",outcome["errorCode"])


if __name__=="__main__":
    import unittest
    unittest.main()
