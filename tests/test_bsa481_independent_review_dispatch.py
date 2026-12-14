"""BSA481: independent actor, exact head, no-replay and no fake approval."""
from __future__ import annotations
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import hashlib
import json

from scripts import bosla_bsa481_independent_review_dispatch as b
from scripts import bosla_bsa444_general_reviewed_integration as integrator

SOURCE=Path(__file__).resolve().parents[1]
MAIN="a"*40
HEAD="b"*40
AUTHOR="tlyoon"
PR={"number":317,"headRefOid":HEAD,"baseRefOid":MAIN,
    "baseRefName":"main","isDraft":False,"mergeStateStatus":"BLOCKED",
    "author":{"login":AUTHOR},"reviewDecision":"REVIEW_REQUIRED",
    "createdAt":"2026-12-14T01:00:00Z"}
BOT1="reviewerbotone"
BOT2="reviewerbottwo"

class IndependentReviewBrokerTests(TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)/"repo"
        self.state=Path(tmp.name)/"private-state"
        for name in (b.POLICY,b.PIN):
            p=self.root/name
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes((SOURCE/name).read_bytes())
        self.pr=dict(PR)

    def configure(self,bots):
        policy=json.loads((self.root/b.POLICY).read_text(encoding="utf8"))
        policy["reviewerAutomationIdentities"]=bots
        raw=(json.dumps(policy,indent=2,ensure_ascii=True)+"\n").encode("utf8")
        (self.root/b.POLICY).write_bytes(raw)
        pin={"schemaVersion":1,"policyFile":b.POLICY.as_posix(),
             "sha256":hashlib.sha256(raw).hexdigest()}
        (self.root/b.PIN).write_text(json.dumps(pin,indent=2)+"\n",encoding="utf8")

    def fake_api(self,root,args):
        endpoint=" ".join(args)
        if "/reviews?" in endpoint:
            return []
        if "/permission" in endpoint:
            return {"permission":"write"}
        if "/requested_reviewers" in endpoint:
            return {"requested_reviewers":[{"login":BOT1},{"login":BOT2}]}
        raise AssertionError(endpoint)

    def test_unconfigured_reviewer_never_creates_approval_or_mutation(self):
        with patch.object(b.g,"_gh_json") as gh:
            result=b.reconcile(root=self.root,state=self.state,pr=self.pr,
                               main_sha=MAIN,execute=True)
        self.assertEqual(result["status"],b.NO_REVIEWER)
        self.assertFalse(result["automaticProtectedMerge"])
        self.assertEqual(result["newAcademicAdmissions"],0)
        self.assertFalse(result["publicationAuthorized"])
        self.assertFalse(self.state.exists())
        gh.assert_not_called()

    def test_genuine_distinct_review_request_is_single_effect(self):
        self.configure([BOT1,BOT2])
        with patch.object(b.g,"_gh_json",side_effect=self.fake_api) as gh:
            result=b.reconcile(root=self.root,state=self.state,pr=self.pr,
                               main_sha=MAIN,execute=True)
            second=b.reconcile(root=self.root,state=self.state,pr=self.pr,
                               main_sha=MAIN,execute=True)
        self.assertEqual(result["status"],b.REQUESTED)
        self.assertEqual(result["newReviewRequests"],1)
        self.assertEqual(second["status"],b.PENDING)
        self.assertEqual(second["newReviewRequests"],0)
        self.assertFalse(result["automaticProtectedMerge"])
        self.assertEqual(sum("/requested_reviewers" in " ".join(x.args[1])
                for x in gh.call_args_list),1)
        self.assertEqual(len(list(self.state.glob("*.json"))),1)

    def test_controller_calls_review_broker_before_review_hold(self):
        text=(SOURCE/"scripts/bosla_bsa444_general_reviewed_integration.py").read_text(encoding="utf8")
        self.assertIn("auto481.reconcile(",text)
        self.assertIn("BSA455_REQUIRED_CHECK_OR_REVIEW_BLOCKED",text)
        self.assertLess(text.index("auto481.reconcile("),
                        text.index("recovery_result=stalled.recover_cancelled_push_ci_once("))

    def test_bsa444_preserves_broker_receipt_when_peer_approval_is_held(self):
        from contextlib import nullcontext
        with patch.object(integrator.legacy,"_singleflight",return_value=nullcontext()), \
             patch.object(integrator,"owner_policy",return_value={}), \
             patch.object(integrator,"_check_controller",
                          return_value={"mainSha":MAIN}), \
             patch.object(integrator,"_open_prs",return_value=[self.pr]), \
             patch.object(integrator,"_change_scope",return_value=2), \
             patch.object(integrator,"_independent_approvals",
                          side_effect=integrator.ReviewHold("MISSING_INDEPENDENT_PEER")), \
             patch.object(integrator,"_checkpoint",
                          side_effect=lambda state,body:body), \
             patch.object(b,"reconcile",
                          return_value={"status":b.NO_REVIEWER,
                                        "newReviewRequests":0}) as broker:
            result=integrator._reconcile_inner(
                root=self.root,state=self.state,controller={},execute=False)
        self.assertEqual(result["status"],
                         "BSA444_NO_INDEPENDENTLY_APPROVED_ELIGIBLE_CODE_PR")
        record=result["technicalReviewHolds"][0]
        self.assertEqual(record["automaticTechnicalReview"]["status"],b.NO_REVIEWER)
        self.assertIn("MISSING_INDEPENDENT_PEER",record["ciRecoveryHeld"])
        broker.assert_called_once()
        self.assertEqual(record["reason"],"BSA455_REQUIRED_CHECK_OR_REVIEW_BLOCKED")

    def test_forged_same_author_review_does_not_count(self):
        self.configure([AUTHOR])
        with patch.object(b.g,"_gh_json") as gh:
            with self.assertRaisesRegex(b.ReviewHold,"IDENTITY_NOT_TRUSTED"):
                b.reconcile(root=self.root,state=self.state,pr=self.pr,
                            main_sha=MAIN,execute=True)
        gh.assert_not_called()

    def test_missing_write_permission_blocks_before_mutation(self):
        self.configure([BOT1])
        def api(_,args):
            if "/reviews" in " ".join(args):return []
            if "/permission" in " ".join(args):return {"permission":"read"}
            raise AssertionError(args)
        with patch.object(b.g,"_gh_json",side_effect=api):
            with self.assertRaisesRegex(b.ReviewHold,"UNAUTHORIZED"):
                b.reconcile(root=self.root,state=self.state,pr=self.pr,
                            main_sha=MAIN,execute=True)
        self.assertFalse(self.state.exists())

    def test_wrong_head_or_base_cannot_send(self):
        self.configure([BOT1])
        for change in ({"headRefOid":"e"*39},
                       {"baseRefOid":"e"*40},
                       {"isDraft":True},
                       {"mergeStateStatus":"DIRTY"},
                       {"baseRefName":"release"}):
            with patch.object(b.g,"_gh_json") as api:
                with self.assertRaises(b.ReviewHold):
                    b.reconcile(root=self.root,state=self.state,pr={**self.pr,**change},
                                main_sha=MAIN,execute=True)
            api.assert_not_called()
        self.assertFalse(self.state.exists())

    def test_unverified_policy_change_holds(self):
        file=self.root/b.POLICY
        file.write_text(file.read_text()+"\n",encoding="utf8")
        with self.assertRaisesRegex(b.ReviewHold,"PIN_CHANGED"):
            b.reconcile(root=self.root,state=self.state,pr=self.pr,
                        main_sha=MAIN,execute=True)

    def test_untrusted_review_reply_on_wrong_commit_cannot_approve(self):
        self.configure([BOT1])
        def api(_,args):
            endpoint=" ".join(args)
            if "/reviews?" in endpoint:return [
                {"user":{"login":BOT1},"state":"APPROVED","commit_id":"c"*40,
                 "submitted_at":"2026-12-14T02:00:00Z"}]
            if "/permission" in endpoint:return {"permission":"write"}
            raise AssertionError(endpoint)
        with patch.object(b.g,"_gh_json",side_effect=api):
            result=b.reconcile(root=self.root,state=self.state,pr=self.pr,
                               main_sha=MAIN,execute=False)
        self.assertEqual(result["status"],"BSA481_REVIEW_REQUEST_ELIGIBLE_NOT_SENT")
        self.assertEqual(result["newReviewRequests"],0)

    def test_two_real_current_head_reviewers_are_evidence_only(self):
        self.configure([BOT1,BOT2])
        def api(_,args):
            endpoint=" ".join(args)
            if "/reviews?" in endpoint:
                return [{"user":{"login":bot},"state":"APPROVED",
                         "commit_id":HEAD,"submitted_at":"2026-12-14T02:00:00Z"}
                        for bot in (BOT1,BOT2)]
            if "/permission" in endpoint:return {"permission":"write"}
            raise AssertionError(endpoint)
        with patch.object(b.g,"_gh_json",side_effect=api):
            result=b.reconcile(root=self.root,state=self.state,
                               pr=self.pr,main_sha=MAIN,execute=True)
        self.assertEqual(result["status"],b.READY)
        self.assertEqual(result["reviewerActors"],[BOT1,BOT2])
        self.assertFalse(result["automaticProtectedMerge"])
        self.assertEqual(result["newAcademicAdmissions"],0)
        self.assertFalse(self.state.exists())

    def test_uncertain_external_request_is_never_retried(self):
        self.configure([BOT1])
        sends=[]
        def api(_,args):
            endpoint=" ".join(args)
            if "/reviews?" in endpoint:return []
            if "/permission" in endpoint:return {"permission":"write"}
            if "/requested_reviewers" in endpoint:
                sends.append(args)
                raise b.g.GateStop("BSA481_NETWORK_UNCERTAIN")
            raise AssertionError(endpoint)
        with patch.object(b.g,"_gh_json",side_effect=api):
            first=b.reconcile(root=self.root,state=self.state,
                               pr=self.pr,main_sha=MAIN,execute=True)
            second=b.reconcile(root=self.root,state=self.state,
                               pr=self.pr,main_sha=MAIN,execute=True)
        self.assertEqual(first["status"],"BSA481_REVIEW_REQUEST_UNCERTAIN_NO_REPLAY")
        self.assertEqual(second["status"],b.PENDING)
        self.assertEqual(len(sends),1)

    def test_changes_requested_overrides_older_approval(self):
        self.configure([BOT1])
        def api(_,args):
            endpoint=" ".join(args)
            if "/reviews?" in endpoint:return [
                {"user":{"login":BOT1},"state":"APPROVED","commit_id":HEAD,
                 "submitted_at":"2026-12-14T01:00:00Z"},
                {"user":{"login":BOT1},"state":"CHANGES_REQUESTED",
                 "commit_id":HEAD,"submitted_at":"2026-12-14T02:00:00Z"}]
            raise AssertionError(endpoint)
        with patch.object(b.g,"_gh_json",side_effect=api):
            with self.assertRaisesRegex(b.ReviewHold,"CHANGE_REQUEST"):
                b.reconcile(root=self.root,state=self.state,
                               pr=self.pr,main_sha=MAIN,execute=True)

    def test_bot_review_not_authority_to_sign_science(self):
        self.configure([BOT1,BOT2])
        p=b._load_policy(self.root)
        self.assertIs(p["machineCIIsPeerApproval"],False)
        self.assertIs(p["academicSignerAuthorized"],False)
        self.assertIs(p["protectedMergeAuthorizedByThisPolicy"],False)

    def test_review_request_without_execute_is_nonmutating(self):
        self.configure([BOT1])
        with patch.object(b.g,"_gh_json",side_effect=self.fake_api):
            result=b.reconcile(root=self.root,state=self.state,pr=self.pr,
                               main_sha=MAIN,execute=False)
        self.assertEqual(result["status"],"BSA481_REVIEW_REQUEST_ELIGIBLE_NOT_SENT")
        self.assertFalse(self.state.exists())


if __name__=="__main__":
    import unittest
    unittest.main()
