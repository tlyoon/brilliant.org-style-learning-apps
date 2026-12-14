"""BSA475 source-bound regression, historical bug and fault-injection tests.

No real GitHub mutation, worker, subprocess, owner key or academic admission.
The live native source refresh and actual no-focus acceptance are separate.
"""
from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import bosla_bsa475_postmerge_continuation as sut
from scripts import bosla_bsa449_windowless_supervisor as wrapper


OLD = "ea181080cace91e8af3201e1d4a173695496f2e6"
NEW = "6a7df8ce86619677736f2e7c792efa14c4718f43"
PR = "aad60abbc0776afd365c2f18e83d428514c01a21"
PR2 = "28af30a77c88ea1f87d7f048b351b2f43dc70dda"


def git(local=NEW, remote=NEW):
    return {"localSha": local, "mainSha": remote, "branch": "main"}


def pr(number, *, head=PR, merge_state="clean", main=NEW):
    return {
        "number": number, "state": "open", "draft": False,
        "head": {"sha": head, "repo": {"full_name": sut.REPO}},
        "base": {"ref": "main", "sha": main},
        "user": {"login": "tlyoon"}, "mergeable_state": merge_state,
    }


class RepairTests(unittest.TestCase):
    def setUp(self):
        self.context = tempfile.TemporaryDirectory()
        self.addCleanup(self.context.cleanup)
        base = Path(self.context.name)
        self.root = base / "source"
        self.root.mkdir()
        self.state = base / "private" / "BSA475"
        self.patchers = [
            patch.object(sut.gov, "validate_project_policy", return_value={}),
            patch.object(sut.integrator, "verify_protected_main", return_value={}),
            patch.object(sut.legacy, "_worker_inventory", return_value=None),
            patch.object(sut.gov, "audit_open_prs", return_value=[
                {"number": 314, "baseBranch": "main", "draft": False},
                {"number": 315, "baseBranch": "main", "draft": False},
            ]),
        ]
        for p in self.patchers:
            p.start()
            self.addCleanup(p.stop)

    def test_independent_bootstrap_does_not_import_stale_bsa400(self):
        code = (Path(__file__).resolve().parents[1] /
                "scripts/bosla_bsa475_postmerge_continuation.py").read_text(
                    encoding="utf-8")
        self.assertNotIn(
            "from scripts.bosla_bsa400_continuation_supervisor import", code)
        self.assertNotIn(
            "import scripts.bosla_bsa400_continuation_supervisor", code)
        self.assertIn("def _atomic_local_json(", code)

    def test_external_protected_merge_refreshes_before_old_controller(self):
        with (patch.object(sut.gov, "git_reconcile",
                           side_effect=[git(OLD, NEW), git(NEW, NEW)]),
              patch.object(sut.gov, "_call",
                           side_effect=lambda cmd, **kw: NEW if
                               cmd[:3] == ["git", "rev-parse", "FETCH_HEAD"]
                               else ""),
              patch.object(sut.legacy, "_refresh") as refresh):
            out = sut.precycle(root=self.root, state=self.state)
        self.assertEqual(out["status"], "BSA475_PROTECTED_MAIN_REFRESHED")
        refresh.assert_called_once_with(self.root, OLD, NEW)
        self.assertTrue(out["skipStaleControllerThisCycle"])
        self.assertFalse(out["creativeWorkerStarted"])
        self.assertFalse(out["codexInvoked"])
        self.assertEqual(out["newAcademicAdmissions"], 0)
        intents = list(self.state.glob("refresh-*.intent.json"))
        self.assertEqual(len(intents), 1)
        self.assertEqual(json.loads(intents[0].read_text())["after"], NEW)

    def test_guarded_refresh_does_not_replay_crash_before_or_during_mutation(self):
        with (patch.object(sut.gov, "git_reconcile", return_value=git(OLD, NEW)),
              patch.object(sut.gov, "_call",
                           side_effect=lambda cmd, **kw: NEW if
                               cmd[:3] == ["git", "rev-parse", "FETCH_HEAD"]
                               else ""),
              patch.object(sut.legacy, "_refresh",
                           side_effect=RuntimeError("simulated OS termination")) as refresh):
            with self.assertRaises(RuntimeError):
                sut.precycle(root=self.root, state=self.state)
        self.assertEqual(refresh.call_count, 1)
        with (patch.object(sut.gov, "git_reconcile", return_value=git(OLD, NEW)),
              patch.object(sut.gov, "_call") as command,
              patch.object(sut.legacy, "_refresh") as refresh_again):
            out = sut.precycle(root=self.root, state=self.state)
        self.assertEqual(out["status"], "BSA475_RECOVERY_HELD_NO_UNSAFE_RETRY")
        self.assertIn("BSA475_PRIOR_REFRESH_UNCERTAIN_NO_REPLAY", out["errorCode"])
        command.assert_not_called()
        refresh_again.assert_not_called()

    def test_dirty_or_untrusted_remote_never_fetches_or_mutates(self):
        with (patch.object(sut.gov, "git_reconcile",
                           side_effect=sut.gov.GateStop("BSA396_DIRTY_INITIAL_WORKTREE")),
              patch.object(sut.gov, "_call") as command,
              patch.object(sut.legacy, "_refresh") as refresh):
            out = sut.precycle(root=self.root, state=self.state)
        self.assertEqual(out["status"], "BSA475_RECOVERY_HELD_NO_UNSAFE_RETRY")
        command.assert_not_called()
        refresh.assert_not_called()
        self.assertFalse(out["studentPublicationAuthorized"])

    def test_unrelated_history_cannot_fast_forward_live_owner_checkout(self):
        with (patch.object(sut.gov, "git_reconcile", return_value=git(OLD, NEW)),
              patch.object(sut.gov, "_call",
                           side_effect=sut.gov.GateStop("NOT_ANCESTOR")),
              patch.object(sut.legacy, "_refresh") as refresh):
            out = sut.precycle(root=self.root, state=self.state)
        self.assertEqual(out["status"], "BSA475_RECOVERY_HELD_NO_UNSAFE_RETRY")
        refresh.assert_not_called()
        self.assertEqual(list(self.state.glob("refresh-*.intent.json")), [])

    def test_conflicted_pr314_does_not_starve_pr315_stale_branch_recovery(self):
        observed = []
        def api(root, argv):
            observed.append(list(argv))
            if argv[-1].endswith("/314"):
                return pr(314, merge_state="dirty")
            if argv[-1].endswith("/315"):
                return pr(315, head=PR2, merge_state="behind")
            if "update-branch" in " ".join(argv):
                return {"message": "Updating pull request branch"}
            raise AssertionError(argv)
        with (patch.object(sut.gov, "git_reconcile", return_value=git()),
              patch.object(sut.gov, "_gh_json", side_effect=api)):
            out = sut.precycle(root=self.root, state=self.state)
        self.assertEqual(out["status"], "BSA475_PR_BRANCH_UPDATE_SUBMITTED")
        self.assertEqual(out["pr"], 315)
        self.assertEqual(out["oldHead"], PR2)
        self.assertTrue(out["ciRevalidationRequired"])
        self.assertTrue(any("expected_head_sha="+PR2 in " ".join(row)
                            for row in observed))
        self.assertFalse(out["studentPublicationAuthorized"])

    def test_historical_pr_base_sha_can_advance_if_github_conflict_free(self):
        def api(root, argv):
            if argv[-1].endswith("/314"):
                return pr(314, merge_state="behind", main=OLD)
            if "update-branch" in " ".join(argv):
                return {"message": "Updating pull request branch"}
            raise AssertionError(argv)
        with (patch.object(sut.gov, "git_reconcile", return_value=git()),
              patch.object(sut.gov, "_gh_json", side_effect=api)):
            out = sut.precycle(root=self.root, state=self.state)
        self.assertEqual(out["status"], "BSA475_PR_BRANCH_UPDATE_SUBMITTED")
        self.assertEqual(out["pr"], 314)
        self.assertTrue(out["ciRevalidationRequired"])

    def test_conflict_only_keeps_unrelated_review_and_science_lanes_running(self):
        def api(root, argv):
            return pr(314 if argv[-1].endswith("/314") else 315,
                      merge_state="dirty")
        with (patch.object(sut.gov, "git_reconcile", return_value=git()),
              patch.object(sut.gov, "_gh_json", side_effect=api)):
            out = sut.precycle(root=self.root, state=self.state)
        self.assertEqual(out["status"], "BSA475_PR_CONFLICTS_ISOLATED")
        self.assertEqual([x["pr"] for x in out["heldPRs"]], [314, 315])
        self.assertEqual(out["nextSafeAction"],
                         "CONTINUE_REVIEWED_BSA400_AND_SAFE_WORK")

    def test_pr_branch_update_failed_transport_never_replayed(self):
        def api(root, argv):
            if argv[-1].endswith("/314"):
                return pr(314, merge_state="behind")
            raise sut.gov.GateStop("GITHUB_TRANSPORT_FAILED")
        with (patch.object(sut.gov, "git_reconcile", return_value=git()),
              patch.object(sut.gov, "_gh_json", side_effect=api)):
            first = sut.precycle(root=self.root, state=self.state)
            second = sut.precycle(root=self.root, state=self.state)
        self.assertEqual(first["status"], "BSA475_RECOVERY_HELD_NO_UNSAFE_RETRY")
        self.assertIn("OUTCOME_UNCERTAIN", first["errorCode"])
        self.assertEqual(second["status"], "BSA475_PR_UPDATE_NOT_ELIGIBLE")
        self.assertEqual(second["reason"], "PRIOR_INTENT_NO_REPLAY")

    def test_foreign_pr_rejected_without_blocking_second_pr(self):
        def api(root, argv):
            x = pr(314 if argv[-1].endswith("/314") else 315,
                   merge_state="clean")
            if x["number"] == 314:
                x["user"]["login"] = "untrusted"
            return x
        with (patch.object(sut.gov, "git_reconcile", return_value=git()),
              patch.object(sut.gov, "_gh_json", side_effect=api)):
            out = sut.precycle(root=self.root, state=self.state)
        self.assertEqual(out["status"], "BSA475_PR_CONFLICTS_ISOLATED")
        self.assertEqual(out["heldPRs"][0]["reason"], "FOREIGN_OR_WRONG_BASE")

    def test_future_owner_pr_is_discovered_without_source_rewrite(self):
        def api(_root, argv):
            if argv[-1].endswith("/317"):
                return pr(317, head=PR2, merge_state="behind")
            if "update-branch" in " ".join(argv):
                return {"message": "Updating pull request branch"}
            raise AssertionError(argv)
        with (patch.object(sut.gov, "audit_open_prs", return_value=[
                  {"number": 317, "baseBranch": "main", "draft": False}]),
              patch.object(sut.gov, "git_reconcile", return_value=git()),
              patch.object(sut.gov, "_gh_json", side_effect=api)):
            out = sut.precycle(root=self.root, state=self.state)
        self.assertEqual(out["status"], "BSA475_PR_BRANCH_UPDATE_SUBMITTED")
        self.assertEqual(out["pr"], 317)

    def test_draft_and_legacy_prs_are_never_selected(self):
        with patch.object(sut.gov, "audit_open_prs", return_value=[
            {"number": 312, "baseBranch": "main", "draft": False},
            {"number": 318, "baseBranch": "main", "draft": True},
            {"number": 319, "baseBranch": "feature/other", "draft": False},
            {"number": 320, "baseBranch": "main", "draft": False},
        ]):
            self.assertEqual(sut._candidate_prs(self.root), [320])

    def test_malformed_remote_pr_owner_fails_closed_before_mutation(self):
        def api(root, argv):
            number = 314 if argv[-1].endswith("/314") else 315
            bad = pr(number, merge_state="clean")
            if number == 314:
                bad["head"]["repo"] = None
            return bad
        with (patch.object(sut.gov, "git_reconcile", return_value=git()),
              patch.object(sut.gov, "_gh_json", side_effect=api) as remote):
            out = sut.precycle(root=self.root, state=self.state)
        self.assertEqual(out["status"], "BSA475_PR_CONFLICTS_ISOLATED")
        self.assertEqual(out["heldPRs"][0]["reason"], "FOREIGN_OR_WRONG_BASE")
        self.assertEqual(remote.call_count, 2)

    def test_unknown_github_update_response_is_not_reported_success(self):
        def api(root, argv):
            if argv[-1].endswith("/314"):
                return pr(314, merge_state="behind")
            if "update-branch" in " ".join(argv):
                return {}
            raise AssertionError(argv)
        with (patch.object(sut.gov, "git_reconcile", return_value=git()),
              patch.object(sut.gov, "_gh_json", side_effect=api)):
            out = sut.precycle(root=self.root, state=self.state)
        self.assertEqual(out["status"], "BSA475_RECOVERY_HELD_NO_UNSAFE_RETRY")
        self.assertIn("BSA475_PR_UPDATE_OUTCOME_UNCERTAIN_NO_REPLAY",
                      out["errorCode"])
        self.assertTrue(list(self.state.glob("update-pr-*.intent.json")))

    def test_unbounded_or_duplicate_pr_inventory_fails_closed(self):
        with patch.object(sut.gov, "audit_open_prs", return_value=[
            {"number": 314, "baseBranch": "main", "draft": False},
            {"number": 314, "baseBranch": "main", "draft": False},
        ]):
            with self.assertRaisesRegex(sut.ContinuationHold, "DUPLICATE_PR"):
                sut._candidate_prs(self.root)

    def test_existing_scheduler_skips_old_controller_after_refresh(self):
        seen = []
        def repaired(*, root, state):
            seen.append((root, state))
            return {"status": "BSA475_PROTECTED_MAIN_REFRESHED",
                    "newAcademicAdmissions": 0,
                    "studentPublicationAuthorized": False,
                    "newScheduledTasks": 0, "codexInvoked": False}
        with tempfile.TemporaryDirectory() as td:
            called=[]
            result = wrapper.run_once(
                ["--once"], platform="nt", executable="C:/conda/pythonw.exe",
                state=Path(td),
                controller_main=lambda _: called.append(1) or 0,
                postmerge_precycle=repaired)
            receipt=json.loads((Path(td)/"last.json").read_text())
        self.assertEqual(result, 0)
        self.assertEqual(called, [])
        self.assertEqual(len(seen), 1)
        self.assertEqual(receipt["status"], "BSA449_POSTMERGE_RECOVERY_EXIT_ZERO")
        self.assertFalse(receipt["actualControllerInvoked"])

    def test_original_bsa444_no_unique_prior_intent_is_bypassed_only_for_verified_refresh(self):
        def legacy_controller(_):
            raise RuntimeError("BSA444_NO_UNIQUE_PRIOR_MERGE_ORIGINAL")
        with tempfile.TemporaryDirectory() as td:
            state=Path(td)
            result=wrapper.run_once(
                ["--once"], platform="nt", executable="C:/conda/pythonw.exe",
                state=state, controller_main=legacy_controller,
                postmerge_precycle=lambda **_: {
                    "status": "BSA475_PROTECTED_MAIN_REFRESHED",
                    "newAcademicAdmissions": 0,
                    "studentPublicationAuthorized": False,
                    "newScheduledTasks": 0, "codexInvoked": False,
                })
            receipt=json.loads((state/"last.json").read_text())
        self.assertEqual(result, 0)
        self.assertFalse(receipt["actualControllerInvoked"])
        self.assertEqual(receipt["status"], "BSA449_POSTMERGE_RECOVERY_EXIT_ZERO")

    def test_untrusted_precycle_cannot_forge_publication_or_admission(self):
        with tempfile.TemporaryDirectory() as td:
            result=wrapper.run_once(
                ["--once"], platform="nt", executable="C:/conda/pythonw.exe",
                state=Path(td),
                controller_main=lambda _: self.fail("unsafe controller launch"),
                postmerge_precycle=lambda **_: {
                    "status": "BSA475_CURRENT_SOURCE_READY",
                    "newAcademicAdmissions": 1,
                    "studentPublicationAuthorized": True,
                    "newScheduledTasks": 0, "codexInvoked": False,
                })
            receipt=json.loads((Path(td)/"last.json").read_text())
        self.assertEqual(result, 70)
        self.assertEqual(receipt["status"], "BSA449_CONTROLLER_FAILED_OR_HELD")


if __name__ == "__main__":
    unittest.main()
