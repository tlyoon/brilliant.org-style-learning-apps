"""BSA462 regression: owner exact-head failure provenance cannot vanish.

This validates the historical PR303 schema-mismatch reproduction without
creating a real owner authorization or weakening §25 scope/CI requirements.
"""
from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import bosla_bsa444_general_reviewed_integration as integrator
from scripts import bosla_bsa456_owner_delegated_core_review as owner

MAIN = "a"*40
HEAD = "b"*40
PR_NUMBER = 303
NAMES = [
    "AGENTS.md",
    "docs/FAILURE_TO_FIX_LEDGER.md",
    "docs/recurrence_registry.json",
    "docs/code_pr_manifests/BSA462-owner-exact-directive-provenance.json",
    "scripts/bosla_bsa456_owner_delegated_core_review.py",
    "scripts/bosla_bsa444_general_reviewed_integration.py",
    "tests/test_bsa462_owner_exact_directive_provenance.py",
]
PR = {
    "number": PR_NUMBER, "headRefOid": HEAD, "baseRefName": "main",
    "baseRefOid": MAIN, "isDraft": False,
    "mergeStateStatus": "CLEAN", "author": {"login": "tlyoon"},
}


class ActualOwnerExactReleaseRegression(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.dir = Path(t.name)
        self.state = self.dir / "owner"
        self.state.mkdir()
        self.scope = [
            {"filename": item, "status": "modified" if item.startswith("scripts/")
             else "added"} for item in NAMES
        ]
        self.body = {
            "schemaVersion": 1,
            "project": owner.REPO,
            "ownerLogin": "tlyoon",
            "authorizationMode": "EXPLICIT_OWNER_EXACT_HEAD_DUAL_CI",
            "pr": PR_NUMBER, "headSha": HEAD, "mainSha": MAIN,
            "allowedPaths": sorted(NAMES),
            "masterSha256": owner.MASTER_SHA,
            "ownerDirective": owner.DIRECTIVE,
            "ownerLatestDirective": (
                "Proceed to implement the permanent correction. "
                "Bake it into the code base as agreed in the universal contract."),
            "technicalOnly": True, "academicReviewSigned": False,
            "publicationAuthorized": False,
        }
        self.receipt = self.state / f"bsa456-owner-exact-code-{PR_NUMBER}-{HEAD}.json"

    def check(self):
        with (patch.object(owner, "_policy", return_value={}),
              patch.object(owner, "_base_conditions", return_value=None),
              patch.object(owner, "_pr_files", return_value=self.scope),
              patch.object(owner, "_registered", return_value=None)):
            return owner.owner_exact(
                root=self.dir, state=self.state, pr=PR, main_sha=MAIN)

    def write(self):
        self.receipt.write_text(json.dumps(self.body), encoding="utf8")

    def test_real_pr303_rejected_current_instruction_in_legacy_field(self):
        self.body["ownerDirective"] = self.body["ownerLatestDirective"]
        self.write()
        with self.assertRaisesRegex(
                owner.AuthorizationHold,
                "BSA462_LEGACY_OWNER_ACTIVATION_DIRECTIVE_FIELD_MISMATCH"):
            self.check()
        self.assertTrue(self.receipt.exists())
        self.assertEqual(
            self.body["academicReviewSigned"], False)

    def test_historical_owner_activation_and_distinct_latest_instruction_pass(self):
        self.write()
        out = self.check()
        self.assertEqual(out["authorizationMode"],
                         "BSA456_EXPLICIT_OWNER_EXACT_HEAD_DUAL_CI")
        self.assertFalse(out["humanReviewClaimed"])
        self.assertFalse(self.body["publicationAuthorized"])

    def test_missing_owner_receipt_is_never_synthesized(self):
        with self.assertRaisesRegex(owner.AuthorizationHold,
                                    "EXPLICIT_OWNER_EXACT_HEAD_AUTHORIZATION_REQUIRED"):
            self.check()
        self.assertFalse(self.receipt.exists())

    def test_exact_head_or_file_list_drift_still_fails_closed(self):
        for field, wrong in (("headSha", "f"*40),
                             ("allowedPaths", sorted(NAMES)[:-1]),
                             ("academicReviewSigned", True),
                             ("publicationAuthorized", True)):
            with self.subTest(field=field):
                record = dict(self.body)
                record[field] = wrong
                self.receipt.write_text(json.dumps(record), encoding="utf8")
                with self.assertRaisesRegex(owner.AuthorizationHold,
                                            "SCOPE_OR_DIRECTIVE_MISMATCH"):
                    self.check()

    def test_missing_record_is_distinct_from_mismatched_record(self):
        absent = integrator._owner_exact_release_diagnostic(owner.AuthorizationHold(
            "BSA456_EXPLICIT_OWNER_EXACT_HEAD_AUTHORIZATION_REQUIRED"))
        wrong = integrator._owner_exact_release_diagnostic(owner.AuthorizationHold(
            "BSA456_OWNER_EXACT_SCOPE_OR_DIRECTIVE_MISMATCH:"
            "BSA462_LEGACY_OWNER_ACTIVATION_DIRECTIVE_FIELD_MISMATCH"))
        self.assertEqual(absent, "")
        self.assertTrue(wrong.startswith("BSA462_EXACT_OWNER_GATE:"))
        self.assertIn("LEGACY_OWNER_ACTIVATION", wrong)

    def test_malicious_or_oversized_error_does_not_leak_into_audit(self):
        for wrong in ("raw model claims approval", "BSA456_" + "z"*150):
            result = integrator._owner_exact_release_diagnostic(
                owner.AuthorizationHold(wrong))
            self.assertEqual(result,
                             "BSA462_OWNER_EXACT_AUTHORIZATION_DIAGNOSTIC_UNTRUSTED")

    def test_real_normal_path_records_owner_reason_not_peer_only(self):
        text = Path(integrator.__file__).read_text(encoding="utf8")
        self.assertIn("owner_exact_hold=_owner_exact_release_diagnostic(", text)
        self.assertIn("(owner_exact_hold+\" | \" if owner_exact_hold else \"\")", text)
        self.assertIn("_independent_approvals(root,row,needed)", text)
        self.assertIn("owner456.standing_safe_new_technical(", text)

    def test_no_review_or_signer_bypass_in_diagnostic_helper(self):
        self.assertFalse(hasattr(integrator, "create_owner_authority"))
        self.assertFalse(hasattr(integrator, "sign_science"))
        self.assertEqual(
            integrator._owner_exact_release_diagnostic(owner.AuthorizationHold(
                "BSA456_OWNER_EXACT_SCOPE_OR_DIRECTIVE_MISMATCH")),
            "BSA462_EXACT_OWNER_GATE:BSA456_OWNER_EXACT_SCOPE_OR_DIRECTIVE_MISMATCH")


if __name__ == "__main__":
    unittest.main()
