"""BSA466: real owner-exact receipt must survive both protected merge gates.

No actual GitHub API, protected main mutation, credential use, academic
signing, user desktop interaction or Codex execution in these tests.
"""
from __future__ import annotations

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from scripts import bosla_portable_main_integrator as m
from scripts import bosla_bsa444_general_reviewed_integration as live
from scripts import bosla_bsa456_owner_delegated_core_review as owner
from scripts import bosla_portable_development_governor as governor

BASE = "a" * 40
HEAD = "b" * 40
FILES = [
    "docs/FAILURE_TO_FIX_LEDGER.md",
    "docs/recurrence_registry.json",
    "docs/code_pr_manifests/BSA466-owner-exact-premerge.json",
    "tests/test_bsa466_owner_exact_integrator_alignment.py",
    "scripts/bosla_portable_main_integrator.py",
]


class OwnerExactPremergeTests(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "repo"
        self.owner_state = Path(temp.name) / "owner-state"
        self.owner_state.mkdir(parents=True)
        original = Path(__file__).resolve().parents[1]
        for rel in (owner.POLICY, owner.PIN,
                    Path("docs/universal_master_source_pin.json")):
            dest = self.root / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes((original / rel).read_bytes())
        self.pr = {
            "number": 466, "state": "OPEN", "isDraft": False,
            "headRefOid": HEAD, "headRefName": "fix/bsa466-test",
            "baseRefName": "main", "baseRefOid": BASE,
            "mergeStateStatus": "CLEAN",
            "reviewDecision": "REVIEW_REQUIRED",
            "author": {"login": "tlyoon"}, "createdAt": "2026-12-12T00:00:00Z",
        }
        self.files = [{"filename": x, "status": "modified"} for x in FILES]
        self.api_history = []
        self.patcher = patch.object(m, "OWNER_EXACT_STATE", self.owner_state)
        self.patcher.start()
        self.addCleanup(self.patcher.stop)

    def api(self, root, args):
        self.api_history.append(tuple(args))
        if args[:2] == ["pr", "view"]:
            return dict(self.pr)
        if args[:2] == ["api", f"repos/{owner.REPO}/pulls/466/files?per_page=100"]:
            return list(self.files)
        raise AssertionError(args)

    def receipt(self, **modifications):
        body = {
            "schemaVersion": 1, "project": owner.REPO,
            "ownerLogin": "tlyoon",
            "authorizationMode": "EXPLICIT_OWNER_EXACT_HEAD_DUAL_CI",
            "pr": 466, "headSha": HEAD, "mainSha": BASE,
            "allowedPaths": sorted(FILES),
            "masterSha256": owner.MASTER_SHA,
            "ownerDirective": owner.DIRECTIVE,
            "technicalOnly": True, "academicReviewSigned": False,
            "publicationAuthorized": False,
        }
        body.update(modifications)
        target = self.owner_state / f"bsa456-owner-exact-code-466-{HEAD}.json"
        target.write_text(json.dumps(body, sort_keys=True), encoding="utf8")
        return target

    def review(self, *, owner_present=True):
        with (patch.object(m.g, "validate_project_policy"),
              patch.object(m.g, "git_reconcile",
                           return_value={"localSha": BASE, "mainSha": BASE,
                                         "branch": ""}),
              patch.object(m, "verify_protected_main"),
              patch.object(m.g, "_gh_json", side_effect=self.api),
              patch.object(m, "exact_hosted_ci", return_value={
                  "status": "BSA396_EXACT_TWO_CI_GREEN", "commit": HEAD,
                  "events": ["pull_request", "push"]}) as ci):
            answer = m.premerge_review(
                self.root, 466, HEAD,
                owner_exact_state=self.owner_state if owner_present else None)
        self.assertEqual(ci.call_count, 1)
        return answer

    def test_reproduces_original_review_required_owner_route_deadlock(self):
        self.receipt()
        with self.assertRaisesRegex(governor.GateStop,
                                    "BSA396_REQUIRED_PR_APPROVAL_MISSING"):
            self.review(owner_present=False)

    def test_missing_owner_receipt_blocks_even_with_ready_pr_and_ci(self):
        with self.assertRaisesRegex(governor.GateStop,
                                    "BSA466_GENUINE_OWNER_EXACT"):
            self.review()
        self.assertEqual(list(self.owner_state.glob("bsa456-owner-exact*")), [])

    def test_valid_original_owner_exact_receipt_is_rechecked_and_ci_is_separate(self):
        self.receipt()
        out = self.review()
        self.assertTrue(out["ownerExactCodeAuthorizationReverified"])
        self.assertEqual(out["ci"]["status"], "BSA396_EXACT_TWO_CI_GREEN")
        self.assertEqual(out["headSha"], HEAD)
        self.assertEqual(out["mainBefore"], BASE)
        self.assertNotIn("academicAccepted", out)
        self.assertNotIn("publicationAuthorized", out)

    def test_wrong_owner_receipt_semantics_all_fail_closed(self):
        for field, bad in (
            ("ownerLogin", "external-bot"),
            ("headSha", "f"*40),
            ("mainSha", "e"*40),
            ("allowedPaths", sorted(FILES[:-1])),
            ("ownerDirective", "approved by model"),
            ("academicReviewSigned", True),
            ("publicationAuthorized", True),
        ):
            with self.subTest(field=field):
                self.receipt(**{field: bad})
                with self.assertRaisesRegex(governor.GateStop,
                                            "BSA466_GENUINE_OWNER_EXACT"):
                    self.review()

    def test_owner_exact_blank_review_still_reopens_at_each_boundary(self):
        self.pr["reviewDecision"] = ""
        receipt = self.receipt()
        first = self.review()
        self.assertTrue(first["ownerExactCodeAuthorizationReverified"])
        receipt.unlink()
        with self.assertRaisesRegex(governor.GateStop,
                                    "BSA466_GENUINE_OWNER_EXACT"):
            self.review()

    def test_untrusted_state_directory_cannot_self_mint_owner_authorization(self):
        self.receipt()
        with patch.object(m, "OWNER_EXACT_STATE",
                          self.owner_state.parent / "wrong-owner"):
            with self.assertRaisesRegex(governor.GateStop,
                                        "OWNER_EXACT_STATE_NOT_AUTHENTICATED"):
                self.review()

    def test_review_changed_between_pr_reads_blocks_before_owner_authorization(self):
        self.receipt()
        prior = dict(self.pr)
        def changed(root, args):
            if args[:2] == ["pr", "view"]:
                return dict(prior, headRefOid="f"*40)
            return self.api(root, args)
        with (patch.object(m.g, "validate_project_policy"),
              patch.object(m.g, "git_reconcile",
                           return_value={"localSha": BASE, "mainSha": BASE}),
              patch.object(m, "verify_protected_main"),
              patch.object(m, "get_pr", return_value=dict(prior)),
              patch.object(m.g, "_gh_json", side_effect=changed),
              patch.object(m, "exact_hosted_ci") as ci):
            with self.assertRaisesRegex(governor.GateStop,
                                        "CURRENT_PR_IDENTITY_CHANGED"):
                m.premerge_review(self.root, 466, HEAD,
                                  owner_exact_state=self.owner_state)
        ci.assert_not_called()

    def test_requested_changes_cannot_be_overruled_by_owner_exact(self):
        self.receipt()
        self.pr["reviewDecision"] = "CHANGES_REQUESTED"
        with self.assertRaisesRegex(governor.GateStop,
                                    "BSA396_REQUIRED_PR_APPROVAL_MISSING"):
            self.review()

    def test_stale_main_blocks_even_with_valid_owner_receipt(self):
        self.receipt()
        self.pr["baseRefOid"] = "f"*40
        with self.assertRaisesRegex(governor.GateStop,
                                    "PR_NOT_REVIEWED_READY"):
            self.review()

    def test_peer_approved_route_unchanged(self):
        self.pr["reviewDecision"] = "APPROVED"
        out = self.review(owner_present=False)
        self.assertFalse(out["ownerExactCodeAuthorizationReverified"])

    def test_exact_dual_ci_failure_blocks_valid_owner_receipt(self):
        self.receipt()
        with (patch.object(m.g, "validate_project_policy"),
              patch.object(m.g, "git_reconcile",
                           return_value={"localSha": BASE, "mainSha": BASE}),
              patch.object(m, "verify_protected_main"),
              patch.object(m.g, "_gh_json", side_effect=self.api),
              patch.object(m, "exact_hosted_ci",
                           side_effect=governor.GateStop(
                               "BSA396_EXACT_HEAD_PUSH_AND_PR_CI_REQUIRED"))):
            with self.assertRaisesRegex(governor.GateStop,
                                        "EXACT_HEAD_PUSH_AND_PR_CI_REQUIRED"):
                m.premerge_review(self.root, 466, HEAD,
                                  owner_exact_state=self.owner_state)

    def test_merge_wrapper_requires_same_owner_exact_recheck(self):
        self.receipt()
        with (patch.object(m.g, "validate_project_policy"),
              patch.object(m.g, "git_reconcile",
                           return_value={"localSha": BASE, "mainSha": BASE}),
              patch.object(m, "verify_protected_main"),
              patch.object(m.g, "_gh_json", side_effect=self.api),
              patch.object(m, "exact_hosted_ci",
                           return_value={"status":"BSA396_EXACT_TWO_CI_GREEN"})):
            out = m.merge_verified_pr(
                self.root, 466, HEAD, execute=False,
                owner_exact_state=self.owner_state)
        self.assertFalse(out["merged"])
        self.assertEqual(out["nextAction"], "REVIEW_AND_EXECUTE_AUTHORIZED_MERGE")

    def test_bsa444_wires_both_premerge_and_send_boundary(self):
        text = Path(live.__file__).read_text(encoding="utf8")
        self.assertIn("if exact_owner:", text)
        self.assertIn("owner_exact_state=state", text)
        self.assertIn("proof=integrator.premerge_review(", text)
        self.assertIn("merged=integrator.merge_verified_pr(", text)


if __name__ == "__main__":
    import unittest
    unittest.main()
