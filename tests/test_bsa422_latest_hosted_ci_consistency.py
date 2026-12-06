"""BSA422: latest exact-SHA CI must supersede stale green runs.

The CI verifier is read-only. No source change, force rerun, direct main
push or bypass of protected GitHub PR checks is authorized.
"""
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import bosla_portable_main_integrator as merge
from scripts import bosla_portable_development_governor as governor

SHA="a"*40
OTHER_SHA="b"*40
ROOT=Path(".")
WORKFLOW="Validate repository"


def run(event,number,*,status="completed",conclusion="success",
        sha=SHA,workflow=WORKFLOW):
    return {"event":event,"databaseId":number,"workflowName":workflow,
            "status":status,"conclusion":conclusion,"headSha":sha}


class LatestExactHeadCI(unittest.TestCase):
    def call(self,records):
        with patch.object(governor,"_gh_json",return_value=records) as gh:
            try:
                result=merge.exact_hosted_ci(ROOT,"feature/bsa422",SHA)
            finally:
                self.assertEqual(gh.call_count,1)
                args=gh.call_args.args[1]
                self.assertIn("--workflow",args)
                self.assertIn("validate.yml",args)
                self.assertIn("--branch",args)
                self.assertIn("feature/bsa422",args)
                self.assertEqual(args[args.index("--limit")+1],"100")
        return result

    def test_latest_green_push_and_pr_same_sha_pass(self):
        got=self.call([run("push",12),run("pull_request",21)])
        self.assertEqual(got["status"],"BSA396_EXACT_TWO_CI_GREEN")
        self.assertEqual(got["runIds"],{"push":12,"pull_request":21})

    def test_older_green_does_not_mask_latest_failed_push(self):
        for state,conclusion in [
            ("completed","failure"),("completed","cancelled"),
            ("in_progress",""),("queued",""),("completed","timed_out")]:
            with self.subTest(state=state,conclusion=conclusion),\
                 patch.object(governor,"_gh_json",
                              return_value=[run("push",100),
                                            run("push",101,status=state,
                                                conclusion=conclusion),
                                            run("pull_request",110)]):
                with self.assertRaisesRegex(governor.GateStop,
                                            "PUSH_AND_PR_CI_REQUIRED"):
                    merge.exact_hosted_ci(ROOT,"feature/test",SHA)

    def test_older_green_does_not_mask_latest_failed_pr(self):
        records=[run("push",100),run("pull_request",99),
                 run("pull_request",101,conclusion="failure")]
        with self.assertRaisesRegex(governor.GateStop,"PUSH_AND_PR_CI_REQUIRED"):
            self.call(records)

    def test_newer_success_supersedes_previous_red(self):
        actual=self.call([run("push",100,conclusion="failure"),
                          run("push",102),run("pull_request",103)])
        self.assertEqual(actual["runIds"]["push"],102)

    def test_query_order_does_not_change_latest_decision(self):
        old=run("push",10)
        new=run("push",11,conclusion="failure")
        pr=run("pull_request",12)
        for items in ([pr,new,old],[old,pr,new],[new,old,pr]):
            with self.subTest(items=[x["databaseId"] for x in items]),\
                 self.assertRaisesRegex(governor.GateStop,
                                        "PUSH_AND_PR_CI_REQUIRED"):
                self.call(items)

    def test_other_workflows_cannot_invent_required_validate(self):
        for event in ("push","pull_request"):
            bad=[run("push",10),run("pull_request",20)]
            idx=0 if event=="push" else 1
            bad[idx]=run(event,22,workflow="Irrelevant dashboard workflow")
            with self.subTest(event=event),\
                 self.assertRaisesRegex(governor.GateStop,
                                        "CI_WORKFLOW_OR_RUN_ID"):
                self.call(bad)

    def test_malformed_id_is_not_silent_fallback_to_old_green(self):
        for ident in (None,"104",0,-5,True):
            records=[run("push",100),run("pull_request",110)]
            records.append(run("push",120))
            records[-1]["databaseId"]=ident
            with self.subTest(ident=ident),\
                 self.assertRaisesRegex(governor.GateStop,
                                        "CI_WORKFLOW_OR_RUN_ID"):
                self.call(records)

    def test_mismatched_sha_not_reused_after_code_update(self):
        with self.assertRaisesRegex(governor.GateStop,
                                    "PUSH_AND_PR_CI_REQUIRED"):
            self.call([run("push",99,sha=OTHER_SHA),
                       run("pull_request",100,sha=SHA)])

    def test_workflow_dispatch_not_substitute_for_pr(self):
        with self.assertRaisesRegex(governor.GateStop,
                                    "PUSH_AND_PR_CI_REQUIRED"):
            self.call([run("push",99),run("workflow_dispatch",100)])

    def test_conflicting_same_run_identity_must_fail_closed(self):
        records=[run("push",99),run("pull_request",100),
                 run("push",99,conclusion="failure")]
        with self.assertRaisesRegex(governor.GateStop,
                                    "CONFLICTING_SAME_CI_RUN_RECORD"):
            self.call(records)

    def test_no_pr_no_signing(self):
        with self.assertRaisesRegex(governor.GateStop,
                                    "PUSH_AND_PR_CI_REQUIRED"):
            self.call([run("push",200)])

    def test_missing_or_invalid_sha_rejected_before_query(self):
        for invalid in ("","x"*40,"b"*39,None):
            with self.subTest(value=invalid),\
                 patch.object(governor,"_gh_json") as gh,\
                 self.assertRaisesRegex(governor.GateStop,
                                        "HOSTED_CI_LIST_UNVERIFIED"):
                merge.exact_hosted_ci(ROOT,"branch",invalid)
            gh.assert_not_called()


if __name__=="__main__":
    unittest.main()
