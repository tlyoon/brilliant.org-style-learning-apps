"""BSA455 adversarial cancelled-CI, scope, replay and normal-dispatch tests."""
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from scripts import bosla_bsa455_stalled_integration_recovery as r
from scripts import bosla_bsa444_general_reviewed_integration as b

HEAD = "a" * 40
BASE = "b" * 40
RUN = {
    "id": 987, "head_sha": HEAD, "head_branch": "feature/bsa455",
    "event": "push", "head_repository": r.REPO,
    "path": ".github/workflows/validate.yml",
    "status": "completed", "conclusion": "cancelled",
    "run_attempt": 1, "created_at": "2026-12-11T08:00:00Z",
}
PR = {
    "number": 296, "headRefOid": HEAD,
    "headRefName": "feature/bsa455",
    "baseRefName": "main", "baseRefOid": BASE,
    "isDraft": False, "mergeStateStatus": "BLOCKED",
    "reviewDecision": "", "author": {"login": "tlyoon"},
    "createdAt": "2026-12-11T09:00:00Z",
}
SRC = Path(__file__).resolve().parents[1]


class CIRecoveryTests(TestCase):
    def setUp(self):
        t = TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        self.state = self.root / "state"
        self.pr = dict(PR)
        self.run = dict(RUN)

    def _github(self, root, args):
        if args[0] == "api" and "/actions/runs?" in args[1]:
            return {"workflow_runs": [self.run]}
        if args[:2] == ["pr", "view"]:
            return {k: self.pr[k] for k in (
                "number", "headRefOid", "baseRefName", "baseRefOid",
                "isDraft", "mergeStateStatus")}
        raise AssertionError(args)

    def call(self, execute=True, approved=True):
        return r.recover_cancelled_push_ci_once(
            root=self.root, state=self.state, pr=self.pr,
            main_sha=BASE, approved_code_scope=approved, execute=execute)

    def test_dispositions_never_skip_silently(self):
        for attr, val, expected in [
            ("baseRefName", "another-branch", "STACKED"),
            ("baseRefOid", "c"*40, "STALE_BASE"),
            ("isDraft", True, "DRAFT"),
            ("mergeStateStatus", "DIRTY", "CONFLICT"),
            ("mergeStateStatus", "BEHIND", "NOT_READY"),
        ]:
            pr = dict(self.pr, **{attr: val})
            reason = r.precheck_hold(pr, BASE)
            self.assertIsNotNone(reason)
            if expected != "NOT_READY":
                self.assertIn(expected, reason)
        self.assertIsNone(r.precheck_hold(dict(self.pr, mergeStateStatus="CLEAN"), BASE))

    def test_exact_cancelled_push_run_submits_once_with_durable_intent(self):
        with patch.object(r.g, "_gh_json", side_effect=self._github), \
             patch.object(r, "_windowless_rerun", return_value=0) as send:
            result = self.call()
            second = self.call()
        self.assertEqual(result["status"], "BSA455_CANCELLED_CI_RERUN_SUBMITTED")
        self.assertEqual(second["status"], "BSA455_PREVIOUS_SEND_UNCERTAIN_NO_REPLAY")
        send.assert_called_once_with(self.root, 987)
        body = json.loads(r._intention_path(self.state, self.pr).read_text())
        self.assertEqual(body["headSha"], HEAD)
        self.assertEqual(body["mainSha"], BASE)
        self.assertEqual(body["runId"], 987)
        self.assertEqual(body["newAcademicAdmissions"], 0)

    def test_dry_run_does_not_create_intent_or_send(self):
        with patch.object(r.g, "_gh_json", side_effect=self._github), \
             patch.object(r, "_windowless_rerun") as send:
            out = self.call(execute=False)
        self.assertEqual(out["status"], "BSA455_CI_RETRY_ELIGIBLE_READ_ONLY")
        self.assertFalse(self.state.exists())
        send.assert_not_called()

    def test_without_scope_approval_no_remote_query(self):
        with patch.object(r.g, "_gh_json") as query:
            out = self.call(approved=False)
        self.assertEqual(out["reason"], "BSA455_CODE_SCOPE_NOT_INDEPENDENTLY_AUTHORIZED")
        query.assert_not_called()

    def test_nonmatching_head_or_repository_must_not_trigger_send(self):
        self.run["head_sha"] = "f" * 40
        with patch.object(r.g, "_gh_json", side_effect=self._github), \
             patch.object(r, "_windowless_rerun") as send:
            out = self.call()
        self.assertEqual(out["reason"], "BSA455_NO_EXACT_HEAD_PUSH_VALIDATION_RUN")
        send.assert_not_called()

    def test_active_ci_refuses_second_run(self):
        self.run["status"] = "in_progress"
        with patch.object(r.g, "_gh_json", side_effect=self._github), \
             patch.object(r, "_windowless_rerun") as send:
            out = self.call()
        self.assertEqual(out["reason"], "BSA455_EXACT_HEAD_CI_ALREADY_ACTIVE")
        send.assert_not_called()

    def test_completed_success_is_not_retried(self):
        self.run["conclusion"] = "success"
        with patch.object(r.g, "_gh_json", side_effect=self._github), \
             patch.object(r, "_windowless_rerun") as send:
            out = self.call()
        self.assertEqual(out["reason"], "BSA455_LATEST_CI_NOT_CANCELLED_NO_BLIND_RETRY")
        send.assert_not_called()

    def test_repeated_cancelled_attempt_exhausted(self):
        self.run["run_attempt"] = 3
        with patch.object(r.g, "_gh_json", side_effect=self._github), \
             patch.object(r, "_windowless_rerun") as send:
            out = self.call()
        self.assertEqual(out["reason"], "BSA455_CANCELLED_CI_RETRY_EXHAUSTED")
        send.assert_not_called()

    def test_newer_success_prevents_retry_of_older_cancelled_run(self):
        success = dict(self.run, id=988, conclusion="success",
                       created_at="2026-12-11T08:30:00Z")
        def query(root, args):
            if args[0] == "api":
                return {"workflow_runs": [self.run, success]}
            return self._github(root, args)
        with patch.object(r.g, "_gh_json", side_effect=query), \
             patch.object(r, "_windowless_rerun") as send:
            out = self.call()
        self.assertEqual(out["reason"], "BSA455_LATEST_CI_NOT_CANCELLED_NO_BLIND_RETRY")
        send.assert_not_called()

    def test_changed_remote_pr_after_candidate_check_cannot_send(self):
        def changed(root, args):
            data = self._github(root, args)
            if args[:2] == ["pr", "view"]:
                data["headRefOid"] = "c" * 40
            return data
        with patch.object(r.g, "_gh_json", side_effect=changed), \
             patch.object(r, "_windowless_rerun") as send:
            out = self.call()
        self.assertEqual(out["reason"], "BSA455_GITHUB_PR_CHANGED_DURING_RECHECK")
        send.assert_not_called()
        self.assertFalse(self.state.exists())

    def test_ambiguous_exit_never_replays_even_after_retry(self):
        with patch.object(r.g, "_gh_json", side_effect=self._github), \
             patch.object(r, "_windowless_rerun",
                          side_effect=subprocess.TimeoutExpired("gh", 60)) as send:
            first = self.call()
            second = self.call()
        self.assertEqual(first["status"], "BSA455_CI_RETRY_OUTCOME_UNCERTAIN_NO_REPLAY")
        self.assertEqual(second["status"], "BSA455_PREVIOUS_SEND_UNCERTAIN_NO_REPLAY")
        send.assert_called_once()

    def test_returncode_failure_does_not_replay(self):
        with patch.object(r.g, "_gh_json", side_effect=self._github), \
             patch.object(r, "_windowless_rerun", return_value=1) as send:
            first = self.call()
            second = self.call()
        self.assertEqual(first["reason"], "BSA455_GITHUB_RETRY_NONZERO")
        self.assertEqual(second["status"], "BSA455_PREVIOUS_SEND_UNCERTAIN_NO_REPLAY")
        send.assert_called_once()

    def test_existing_intent_replay_holds_without_api_call(self):
        path = r._intention_path(self.state, self.pr)
        path.parent.mkdir(parents=True)
        path.write_text('{"partial": true}', encoding="utf8")
        with patch.object(r.g, "_gh_json") as query, \
             patch.object(r, "_windowless_rerun") as send:
            out = self.call()
        self.assertEqual(out["status"], "BSA455_PREVIOUS_SEND_UNCERTAIN_NO_REPLAY")
        query.assert_not_called()
        send.assert_not_called()

    def test_windowless_spawn_and_no_shell(self):
        with patch.object(r.subprocess, "run") as sub:
            sub.return_value.returncode = 0
            self.assertEqual(r._windowless_rerun(self.root, 987), 0)
        opts = sub.call_args.kwargs
        self.assertEqual(opts["cwd"], self.root)
        self.assertEqual(opts["timeout"], 60)
        self.assertFalse(opts.get("shell", False))
        self.assertEqual(opts["creationflags"],
                         getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self.assertNotIn("powershell", str(sub.call_args).lower())


    def test_same_sha_from_alias_branch_can_recover_blocking_check(self):
        # Real PR #296 had newest required validation on an alias branch.
        self.run["head_branch"] = "feature/bsa454-authenticated-science-sign-once"
        with patch.object(r.g, "_gh_json", side_effect=self._github), \
             patch.object(r, "_windowless_rerun", return_value=0) as send:
            out = self.call()
        self.assertEqual(out["status"], "BSA455_CANCELLED_CI_RERUN_SUBMITTED")
        send.assert_called_once()

    def test_foreign_repository_on_same_commit_cannot_rerun(self):
        self.run["head_repository"] = "unauthorized/fork"
        with patch.object(r.g, "_gh_json", side_effect=self._github), \
             patch.object(r, "_windowless_rerun") as send:
            out = self.call()
        self.assertEqual(out["reason"], "BSA455_NO_EXACT_HEAD_PUSH_VALIDATION_RUN")
        send.assert_not_called()


class ControllerIntegrationTests(TestCase):
    def setUp(self):
        t = TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name) / "root"
        (self.root / "docs").mkdir(parents=True)
        self.state = Path(t.name) / "state"
        for file in (b.POLICY, b.PIN):
            (self.root / file).write_bytes((SRC / file).read_bytes())
        self.controller = {
            "scienceEvidence": {
                "status": "BSA400_ORIGINAL_SERWAY_SIGNED_SCIENCE_REVERIFIED",
                "independentlyAccepted": 106, "publicationAuthorized": False},
            "scientificAccepted": 106, "currentMainSha": BASE,
            "newAcademicAdmissions": 0, "publicationAuthorized": False,
            "sourceMutationAuthorizedByThisCycle": False,
        }
        self.pr = dict(PR)

    def _github(self, root, args):
        s = " ".join(args)
        if args[:2] == ["pr", "list"]:
            return [self.pr]
        if "/files?per_page=100" in s:
            names = [
                "app_generator/validation/bsa450_new_source.py",
                "tests/test_bsa450_new_source.py",
                "docs/code_pr_manifests/BSA450-source.json",
                "docs/recurrence_registry.json",
                "docs/FAILURE_TO_FIX_LEDGER.md",
            ]
            return [{"filename": x, "status": "added"} for x in names]
        if "/reviews?per_page=100" in s:
            return []
        raise AssertionError(args)

    def test_blocked_owner_validation_invokes_registered_recovery_not_merge(self):
        with patch.object(b.g, "git_reconcile", return_value={
                 "localSha": BASE, "mainSha": BASE, "branch": ""}), \
             patch.object(b.g, "_gh_json", side_effect=self._github), \
             patch.object(b.stalled, "recover_cancelled_push_ci_once",
                          return_value={"status": "BSA455_CANCELLED_CI_RERUN_SUBMITTED"}) as ci, \
             patch.object(b.integrator, "merge_verified_pr") as merge:
            out = b.reconcile(root=self.root, state=self.state,
                              controller=self.controller, execute=True)
        self.assertEqual(out["status"], "BSA455_CI_RECOVERY_CHECKPOINTED")
        self.assertEqual(out["technicalReviewHolds"][0]["pr"], 296)
        self.assertEqual(out["newAcademicAdmissions"], 0)
        ci.assert_called_once()
        merge.assert_not_called()

    def test_draft_stacked_and_dirty_appear_as_explicit_holds(self):
        for overrides, name in [
            ({"isDraft": True}, "DRAFT"),
            ({"baseRefName": "other"}, "STACKED"),
            ({"mergeStateStatus": "DIRTY"}, "CONFLICT"),
        ]:
            self.pr.update(dict(PR, **overrides))
            with patch.object(b.g, "git_reconcile", return_value={
                     "localSha": BASE, "mainSha": BASE, "branch": ""}), \
                 patch.object(b.g, "_gh_json", side_effect=self._github), \
                 patch.object(b.stalled, "recover_cancelled_push_ci_once") as ci:
                out = b.reconcile(root=self.root, state=self.state,
                                  controller=self.controller, execute=False)
            self.assertIn(name, out["technicalReviewHolds"][0]["reason"])
            ci.assert_not_called()

    def test_large_pr_patch_is_filtered_at_github_boundary(self):
        """Do not capture unused 82-KB raw patch JSON in pythonw.exe."""
        names = [
            "app_generator/validation/bsa450_new_source.py",
            "tests/test_bsa450_new_source.py",
            "docs/code_pr_manifests/BSA450-source.json",
            "docs/recurrence_registry.json",
            "docs/FAILURE_TO_FIX_LEDGER.md",
        ]
        with patch.object(b.g, "_gh_json",
                          return_value=[{"filename": x, "status": "added"}
                                        for x in names]) as query:
            needed = b._change_scope(self.root, 296, b.owner_policy(self.root))
        self.assertEqual(needed, 0)
        args = query.call_args.args[1]
        self.assertIn("--jq", args)
        self.assertIn("filename", args[args.index("--jq") + 1])
        self.assertIn("status", args[args.index("--jq") + 1])

    def test_uncaptured_stdout_is_bounded_gate_not_unhandled_attribute_error(self):
        from scripts import bosla_portable_development_governor as g
        done = subprocess.CompletedProcess(["gh", "api"], 0,
                                           stdout=None, stderr="")
        with patch.object(g, "run_captured_without_console", return_value=done):
            with self.assertRaisesRegex(
                    g.GateStop, "BSA455_UNCAPTURED_GITHUB_OR_GIT_OUTPUT"):
                g._call(["gh", "api"], cwd=self.root)
