"""BSA443 adversarial safety and normal BSA400 integration tests.

Synthetic hosted CI and GitHub mutations are mocked; green tests do NOT imply
a real protected merge or independent model review. No network/browser/Send.
"""
from __future__ import annotations

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from scripts import bosla_bsa443_reviewed_integration_broker as a
from scripts import bosla_bsa400_continuation_supervisor as s
from scripts import bosla_portable_development_governor as g

REAL = Path(__file__).resolve().parents[1]
HEAD = "3e3fe69a912409ab0fe6bd62725e5d309f90283e"
NEXT = "a" * 40


class OwnerApprovedTechnicalIntegrationTests(TestCase):
    def setUp(self):
        t = TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name) / "repo"
        (self.root / "docs").mkdir(parents=True)
        self.state = Path(t.name) / "state"
        for f in (a.POLICY, a.PIN):
            dest = self.root / f
            dest.write_bytes((REAL / f).read_bytes())
        self.policy = a._read_owner_policy(self.root)
        self.p288, self.p289 = self.policy["exactReviewedPullRequests"]
        self.controller = {
            "scienceEvidence": {
                "status": "BSA400_ORIGINAL_SERWAY_SIGNED_SCIENCE_REVERIFIED",
                "independentlyAccepted": 106,
                "publicationAuthorized": False,
            },
            "scientificAccepted": 106,
            "currentMainSha": HEAD,
            "sourceMutationAuthorizedByThisCycle": False,
            "newAcademicAdmissions": 0,
            "publicationAuthorized": False,
        }
        self.git = {"mainSha":HEAD,"localSha":HEAD,"branch":""}
        self.review = {
            "status":"BSA396_GUARDED_MAIN_MERGE_ELIGIBLE",
            "mainBefore":HEAD,
            "ci":{"status":"BSA396_EXACT_TWO_CI_GREEN",
                  "commit":self.p288["headSha"],
                  "events":["pull_request","push"]}
        }
        self.first = {
            "number":288,"state":"OPEN","isDraft":False,
            "headRefOid":self.p288["headSha"],"baseRefName":"main",
            "baseRefOid":HEAD,"mergeStateStatus":"CLEAN",
        }
        self.second = {
            "number":289,"state":"OPEN","isDraft":False,
            "headRefOid":self.p289["headSha"],
            "baseRefName":self.p289["initialBase"],
            "baseRefOid":self.p288["headSha"],
            "mergeStateStatus":"CLEAN",
        }

    def _basic(self, *, execute=True, first=None, second=None):
        first = self.first if first is None else first
        second = self.second if second is None else second
        with (
            patch.object(a.gov, "git_reconcile", return_value=self.git),
            patch.object(a.integrator, "get_pr", side_effect=lambda root,n:
                         first if n == 288 else second),
            patch.object(a, "_scope") as scope,
            patch.object(a.integrator, "premerge_review",
                         return_value=self.review) as gate,
            patch.object(a.integrator, "merge_verified_pr",
                         return_value={
                             "status":"BSA396_PROTECTED_MAIN_INTEGRATION_VERIFIED",
                             "mainBefore":HEAD,"mainAfter":NEXT,
                         }) as merge,
            patch.object(a, "_worker_inventory") as worker,
            patch.object(a, "_refresh") as refresh,
        ):
            result = a.reconcile(root=self.root, state=self.state,
                                 controller=self.controller, execute=execute)
        return result,scope,gate,merge,worker,refresh

    def test_policy_is_sha_pinned_and_never_approves_raw_model_code(self):
        self.assertTrue(self.policy["automaticReviewedCodeMergeAuthorized"])
        self.assertFalse(self.policy["genericUnreviewedModelCodeMergeAuthorized"])
        self.assertFalse(self.policy["unreviewedModelCodeMayBeExecuted"])
        self.assertFalse(self.policy["scientificHmacAdmissionAuthorized"])
        self.assertFalse(self.policy["studentCoursePublicationAuthorized"])
        self.assertFalse(self.policy["newScheduledTasksAuthorized"])
        self.assertEqual([x["number"] for x
                          in self.policy["exactReviewedPullRequests"]], [288,289])

    def test_tampered_owner_scope_is_rejected_before_git_api_calls(self):
        path = self.root / a.POLICY
        raw = path.read_text()
        path.write_text(raw.replace('"codexAllowed": false',
                                    '"codexAllowed": true'))
        with patch.object(a.gov, "git_reconcile") as git:
            out = a.reconcile(root=self.root, state=self.state,
                              controller=self.controller, execute=True)
        self.assertEqual(out["status"],"BSA443_SCOPED_INTEGRATION_HELD")
        self.assertEqual(out["errorCode"],
                         "BSA443_OWNER_POLICY_SHA_PIN_MISMATCH")
        git.assert_not_called()

    def test_owner_pin_with_restricted_scope_will_not_execute_model_code(self):
        path = self.root / a.POLICY
        data = json.loads(path.read_text())
        data["unreviewedModelCodeMayBeExecuted"] = True
        raw = json.dumps(data, sort_keys=True).encode()
        path.write_bytes(raw)
        pin = self.root / a.PIN
        d = json.loads(pin.read_text())
        from hashlib import sha256
        d["sha256"] = sha256(raw).hexdigest()
        pin.write_text(json.dumps(d))
        out = a.reconcile(root=self.root, state=self.state,
                          controller=self.controller, execute=True)
        self.assertEqual(out["errorCode"],
                         "BSA443_OWNER_SCOPED_INTEGRATION_NOT_AUTHORIZED")

    def test_read_only_candidate_does_not_merge_or_refresh(self):
        out,scope,gate,merge,workers,refresh = self._basic(execute=False)
        self.assertEqual(out["status"],"BSA443_EXACT_SOURCE_REVIEW_ELIGIBLE")
        self.assertFalse(out["automaticCodeMerge"])
        scope.assert_called_once()
        gate.assert_called_once()
        merge.assert_not_called()
        refresh.assert_not_called()
        workers.assert_not_called()

    def test_exact_owner_approved_pr_and_ci_one_merge_one_deploy(self):
        out,scope,gate,merge,worker,refresh = self._basic()
        self.assertEqual(out["status"],
                         "BSA443_REVIEWED_PR_MERGED_AND_GUARDED_DEPLOYED")
        self.assertTrue(out["automaticCodeMerge"])
        self.assertEqual(out["mainAfter"],NEXT)
        self.assertEqual(out["newAcademicAdmissions"],0)
        self.assertFalse(out["publicationAuthorized"])
        merge.assert_called_once_with(self.root,288,self.p288["headSha"],
                                      execute=True)
        refresh.assert_called_once_with(self.root,HEAD,NEXT)
        worker.assert_called_once()
        gate.assert_called_once_with(self.root,288,self.p288["headSha"])
        self.assertTrue((self.state / a.STATUS_FILE).is_file())

    def test_stale_pr_head_never_calls_code_merge(self):
        changed = dict(self.first,headRefOid="b"*40)
        out,_,gate,merge,_,refresh = self._basic(first=changed)
        self.assertEqual(out["status"],"BSA443_SCOPED_INTEGRATION_HELD")
        self.assertEqual(out["errorCode"],"BSA443_REVIEWED_BSA441_SHA_CHANGED")
        gate.assert_not_called()
        merge.assert_not_called()
        refresh.assert_not_called()

    def test_missing_independent_science_proof_blocks_merger(self):
        self.controller["scienceEvidence"]["independentlyAccepted"]=105
        out,_,gate,merge,_,_ = self._basic()
        self.assertEqual(out["errorCode"],
                         "BSA443_ORIGINAL_SCIENCE_CONTROLLER_NOT_VERIFIED")
        gate.assert_not_called()
        merge.assert_not_called()

    def test_science_frontier_can_advance_with_independent_evidence(self):
        self.controller["scientificAccepted"]=107
        self.controller["scienceEvidence"]["independentlyAccepted"]=107
        out,_,gate,merge,_,_ = self._basic(execute=False)
        self.assertEqual(out["status"],"BSA443_EXACT_SOURCE_REVIEW_ELIGIBLE")

    def test_latest_ci_pending_never_merges_or_refreshes(self):
        with patch.object(a.integrator,"premerge_review",
                          side_effect=g.GateStop(
                              "BSA396_EXACT_HEAD_PUSH_AND_PR_CI_REQUIRED")),\
             patch.object(a,"_scope") as scope,\
             patch.object(a,"_next",return_value=(self.p288,self.first)),\
             patch.object(a.gov,"git_reconcile",return_value=self.git),\
             patch.object(a.integrator,"merge_verified_pr") as merge:
            out = a.reconcile(root=self.root,state=self.state,
                              controller=self.controller,execute=True)
        self.assertEqual(out["errorCode"],
                         "BSA396_EXACT_HEAD_PUSH_AND_PR_CI_REQUIRED")
        merge.assert_not_called()

    def test_worker_guard_blocks_merge_without_retries(self):
        with patch.object(a, "_worker_inventory",side_effect=a.IntegrationHold(
                "BSA443_ACTIVE_BOSLA_WORKER_OR_SUPERVISOR")),\
             patch.object(a, "_scope"),\
             patch.object(a.gov,"git_reconcile",return_value=self.git),\
             patch.object(a.integrator,"get_pr",return_value=self.first),\
             patch.object(a.integrator,"premerge_review",
                          return_value=self.review),\
             patch.object(a.integrator,"merge_verified_pr") as merge:
            out = a.reconcile(root=self.root,state=self.state,
                              controller=self.controller,execute=True)
        self.assertEqual(out["errorCode"],
                         "BSA443_ACTIVE_BOSLA_WORKER_OR_SUPERVISOR")
        merge.assert_not_called()

    def test_pr_scope_fail_closed_for_added_workflow_or_policy(self):
        with patch.object(a.gov,"_gh_json",return_value=[[{
            "filename":p,"status":"modified"} for p in
            self.p288["allowedPaths"] + [".github/workflows/validate.yml"]
        ]]):
            with self.assertRaisesRegex(a.IntegrationHold,
                                        "BSA443_PR_PATHS_NOT_EXACT_OWNER_APPROVED"):
                a._scope(self.root,self.p288)

    def test_second_pr_base_is_not_merged_into_feature_branch(self):
        merged = dict(self.first,state="MERGED")
        with patch.object(a, "_next",return_value=(self.p289,self.second)),\
             patch.object(a.gov,"git_reconcile",return_value=self.git),\
             patch.object(a,"_scope"),\
             patch.object(a,"_worker_inventory"),\
             patch.object(a.integrator,"get_pr",return_value=merged),\
             patch.object(a.gov,"_call",return_value="") as cli,\
             patch.object(a.integrator,"merge_verified_pr") as merge:
            out = a.reconcile(root=self.root,state=self.state,
                              controller=self.controller,execute=True)
        self.assertEqual(out["status"],
                         "BSA443_BSA442_TARGETED_MAIN_AWAITING_EXACT_CI")
        cli.assert_called_once_with(
            ["gh","pr","edit","289","--repo",a.ALLOWED_PROJECT,
             "--base","main"],cwd=self.root,timeout=120)
        merge.assert_not_called()

    def test_all_verified_prs_merged_is_clean_noop(self):
        done = dict(self.second,state="MERGED")
        with patch.object(a, "_next",return_value=(self.p289,done)),\
             patch.object(a.gov,"git_reconcile",return_value=self.git),\
             patch.object(a.integrator,"merge_verified_pr") as merge:
            out = a.reconcile(root=self.root,state=self.state,
                              controller=self.controller,execute=True)
        self.assertEqual(out["status"],
                         "BSA443_ALL_EXACT_REPAIRS_ALREADY_INTEGRATED")
        merge.assert_not_called()

    def test_existing_bsa400_path_invokes_reviewed_integrator_and_fails_safe(self):
        original = dict(self.controller,isolatedBlockers=[{"lane":"science"}])
        with patch("scripts.bosla_bsa444_general_reviewed_integration.recover_pending",
                   return_value={"status":"BSA444_NO_OWNED_MERGE_INTENT"}),\
             patch.object(s,"run_once",return_value=original),\
             patch.object(a,"reconcile",return_value={
                 "status":"BSA443_REVIEWED_PR_MERGED_AND_GUARDED_DEPLOYED",
                 "mainAfter":NEXT,"newAcademicAdmissions":0,
                 "publicationAuthorized":False}) as called,\
             patch("scripts.bosla_bsa431_existing_task_author_broker.reconcile") as author,\
             patch("builtins.print") as display:
            status = s.main(["--once"])
        self.assertEqual(status,0)
        called.assert_called_once()
        author.assert_not_called()
        self.assertEqual(original["currentMainSha"],NEXT)
        self.assertEqual(original["status"],
                         "BSA443_PROTECTED_REVIEWED_MAIN_ADVANCED")
        display.assert_called_once()

    def test_no_intent_is_noop_without_github(self):
        with patch.object(a.gov,"git_reconcile") as git,\
             patch.object(a.integrator,"get_pr") as remote:
            r=a.recover_prior_merge(root=self.root,state=self.state)
        self.assertEqual(r["status"],"BSA443_NO_IN_FLIGHT_MERGE")
        git.assert_not_called()
        remote.assert_not_called()

    def test_crash_after_merge_recovers_only_exact_prior_owner_intent(self):
        a._record_merge_intent(self.state,pr=288,
                               head=self.p288["headSha"],old_main=HEAD)
        merged=dict(self.first,state="MERGED")
        drift={"mainSha":NEXT,"localSha":HEAD,"branch":""}
        with (
            patch.object(a.gov,"git_reconcile",return_value=drift),
            patch.object(a.integrator,"get_pr",return_value=merged),
            patch.object(a.integrator,"verify_protected_main"),
            patch.object(a.gov,"_call",
                         side_effect=lambda args,**kwargs:
                         NEXT if args[:3]==["git","rev-parse","FETCH_HEAD"]
                         else ""),
            patch.object(a.subprocess,"run",
                         return_value=type("Result",(),{"returncode":0})()),
            patch.object(a,"_refresh") as refresh,
            patch.object(a.integrator,"merge_verified_pr") as remerge,
        ):
            got=a.recover_prior_merge(root=self.root,state=self.state)
        self.assertEqual(got["status"],
                         "BSA443_CRASH_RECOVERED_GUARDED_PROTECTED_MAIN")
        self.assertEqual(got["newGitHubMergeRequests"],0)
        refresh.assert_called_once_with(self.root,HEAD,NEXT)
        remerge.assert_not_called()

    def test_pending_merge_not_confirmed_cannot_replay_or_checkout(self):
        a._record_merge_intent(self.state,pr=288,
                               head=self.p288["headSha"],old_main=HEAD)
        with patch.object(a.gov,"git_reconcile",return_value={
                "mainSha":NEXT,"localSha":HEAD,"branch":""}),\
             patch.object(a.integrator,"get_pr",return_value=self.first),\
             patch.object(a,"_refresh") as refresh,\
             patch.object(a.integrator,"merge_verified_pr") as remerge:
            got=a.recover_prior_merge(root=self.root,state=self.state)
        self.assertEqual(got["errorCode"],
                         "BSA443_MERGE_RESULT_NOT_INDEPENDENTLY_CONFIRMED")
        refresh.assert_not_called()
        remerge.assert_not_called()

    def test_tampered_crash_intent_cannot_rewrite_protected_main(self):
        a._record_merge_intent(self.state,pr=288,
                               head=self.p288["headSha"],old_main=HEAD)
        path=self.state / (a.INTENT_PREFIX+"288.json")
        body=json.loads(path.read_text())
        body["headSha"]="0"*40
        path.write_text(json.dumps(body))
        with patch.object(a.gov,"git_reconcile",return_value={
                "mainSha":NEXT,"localSha":HEAD,"branch":""}),\
             patch.object(a.integrator,"get_pr") as gh:
            got=a.recover_prior_merge(root=self.root,state=self.state)
        self.assertEqual(got["errorCode"],
                         "BSA443_INFLIGHT_MERGE_INTENT_TAMPERED")
        gh.assert_not_called()

    def test_preexisting_different_merge_intent_cannot_be_overwritten(self):
        a._record_merge_intent(self.state,pr=288,
                               head=self.p288["headSha"],old_main=HEAD)
        with self.assertRaisesRegex(a.IntegrationHold,
                                    "BSA443_INCOMPATIBLE_PRIOR_MERGE_INTENT"):
            a._record_merge_intent(self.state,pr=288,
                                   head=self.p288["headSha"],
                                   old_main="e"*40)

    def test_existing_controller_reconciles_unfinished_merge_before_science(self):
        with patch("scripts.bosla_bsa444_general_reviewed_integration.recover_pending",
                   return_value={"status":"BSA444_NO_OWNED_MERGE_INTENT"}),\
             patch.object(a,"recover_prior_merge",return_value={
                 "status":"BSA443_CRASH_RECOVERED_GUARDED_PROTECTED_MAIN",
                 "mainAfter":NEXT}),\
             patch.object(s,"run_once") as original,\
             patch("builtins.print") as output:
            code=s.main(["--once"])
        self.assertEqual(code,0)
        original.assert_not_called()
        output.assert_called_once()


if __name__ == "__main__":
    from unittest import main
    main()
