"""BSA456: historical two-collaborator deadlock and owner-route regressions."""
import base64
from hashlib import sha256
import json
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from scripts import bosla_bsa456_owner_delegated_core_review as v
from scripts import bosla_bsa444_general_reviewed_integration as b

SRC = Path(__file__).resolve().parents[1]
MAIN = "a" * 40
HEAD = "b" * 40
AFTER = "c" * 40
BASE_PR = {
    "number": 456, "baseRefName": "main", "baseRefOid": MAIN,
    "headRefOid": HEAD, "headRefName": "feature/technical-repair",
    "mergeStateStatus": "CLEAN", "isDraft": False,
    "reviewDecision": "", "author": {"login": "tlyoon"},
    "createdAt": "2026-12-11T00:00:00Z",
}
DOCS = [
    "docs/code_pr_manifests/BSA456-repair.json",
    "docs/recurrence_registry.json",
    "docs/FAILURE_TO_FIX_LEDGER.md",
    "tests/test_bsa456_registered_adversarial.py",
]
SAFE = DOCS + ["scripts/bosla_bsa456_checkpoint_visualizer.py"]
CORE = DOCS + ["scripts/bosla_bsa400_continuation_supervisor.py"]


class OwnerQuorumTests(TestCase):
    def setUp(self):
        t = TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name) / "root"
        self.state = Path(t.name) / "state"
        for file in (v.POLICY, v.PIN, Path("docs/universal_master_source_pin.json"),
                     b.POLICY, b.PIN):
            p = self.root / file
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes((SRC / file).read_bytes())
        # Test-only independently supplied trust anchor, never a production
        # fallback or developer-generated production owner signature.
        self.owner_key=Ed25519PrivateKey.generate()
        public=self.owner_key.public_key().public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw)
        self.owner_pin=sha256(public).hexdigest()
        self.owner_key_file=Path(t.name)/"owner-issuer-public.b64"
        self.owner_key_file.write_text(base64.b64encode(public).decode("ascii"))
        for name,value in (
            ("OWNER_RELEASE_PIN_SHA256",self.owner_pin),
            ("OWNER_RELEASE_PUBLIC_KEY_FILE",self.owner_key_file)):
            patcher=patch.object(v,name,value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.pr = dict(BASE_PR)
        self.files = [{"filename": x, "status": (
            "modified" if x == CORE[-1] else "added")}
            for x in SAFE]

    def _api(self, root, args):
        if "/files?per_page=100" in " ".join(args):
            return self.files
        if "/reviews?per_page=100" in " ".join(args):
            return []
        if args[:2] == ["pr", "list"]:
            return [self.pr]
        raise AssertionError(args)

    def _set_paths(self, paths):
        self.files = [{"filename": x, "status": (
            "modified" if x.startswith("scripts/bosla_bsa400_")
            or x == "docs/bosla_portable_development_policy_v9.json"
            else "added")} for x in paths]

    def _owner_receipt(self):
        self.state.mkdir(parents=True, exist_ok=True)
        d = {
            "schemaVersion": 1, "project": v.REPO, "ownerLogin": "tlyoon",
            "authorizationMode": "EXPLICIT_OWNER_EXACT_HEAD_DUAL_CI",
            "pr": self.pr["number"], "headSha": HEAD, "mainSha": MAIN,
            "allowedPaths": sorted(x["filename"] for x in self.files),
            "masterSha256": v.MASTER_SHA, "ownerDirective": v.DIRECTIVE,
            "technicalOnly": True, "academicReviewSigned": False,
            "publicationAuthorized": False,
        }
        d["issuerKeyId"]="owner-ed25519:"+self.owner_pin
        d["signatureEd25519"]=base64.b64encode(self.owner_key.sign(
            v.issuer473.canonical({
                k: value for k,value in d.items()
                if k not in ("issuerKeyId","signatureEd25519")}))).decode("ascii")
        path = self.state / f"bsa456-owner-exact-code-{self.pr['number']}-{HEAD}.json"
        path.write_text(json.dumps(d), encoding="utf8")
        return path, d

    def test_development_process_cannot_self_provision_owner_key(self):
        self._set_paths(CORE)
        self._owner_receipt()
        with patch.object(v,"OWNER_RELEASE_PIN_SHA256",None), \
             patch.object(v.g,"_gh_json",side_effect=self._api):
            with self.assertRaisesRegex(v.AuthorizationHold,
                                        "BSA473_OWNER_KEY_ATTESTATION_MISSING"):
                v.owner_exact(root=self.root,state=self.state,
                              pr=self.pr,main_sha=MAIN)

    def test_legacy_unsigned_json_is_not_owner_authorization(self):
        self._set_paths(CORE)
        path,claim=self._owner_receipt()
        claim.pop("signatureEd25519")
        claim.pop("issuerKeyId")
        path.write_text(json.dumps(claim),encoding="utf8")
        with patch.object(v.g,"_gh_json",side_effect=self._api):
            with self.assertRaisesRegex(v.AuthorizationHold,
                                        "BSA473_RELEASE_FIELDS_NOT_EXACT"):
                v.owner_exact(root=self.root,state=self.state,
                              pr=self.pr,main_sha=MAIN)

    def test_authentic_owner_key_not_substitutable_from_local_json(self):
        self._set_paths(CORE)
        path,claim=self._owner_receipt()
        claim["issuerKeyId"]="owner-ed25519:"+"f"*64
        path.write_text(json.dumps(claim),encoding="utf8")
        with patch.object(v.g,"_gh_json",side_effect=self._api):
            with self.assertRaisesRegex(v.AuthorizationHold,
                                        "BSA473_OWNER_ISSUER_KEY_MISMATCH"):
                v.owner_exact(root=self.root,state=self.state,
                              pr=self.pr,main_sha=MAIN)

    def test_pin_master_and_separate_academic_safety(self):
        j = v._policy(self.root)
        self.assertTrue(j["ownerExactCurrentHeadAlternativeAuthorized"])
        self.assertTrue(j["standingSafeNewTechnicalModulesAuthorized"])
        self.assertFalse(j["academicScienceSignerGranted"])
        self.assertFalse(j["independentAcademicReviewerGranted"])
        self.assertFalse(j["rawModelCodeMayExecute"])
        self.assertEqual(v.MASTER_SHA,
                         json.loads((self.root / "docs/universal_master_source_pin.json").read_text())[
                             "verifiedSourceSha256"])

    def test_safe_new_runtime_script_does_not_need_two_collaborators(self):
        with patch.object(v.g, "_gh_json", side_effect=self._api):
            result = v.standing_safe_new_technical(
                root=self.root, pr=self.pr, main_sha=MAIN)
        self.assertEqual(result["authorizationMode"],
                         "BSA456_OWNER_DELEGATED_BOUNDED_DUAL_CI")
        self.assertEqual(result["reviewers"], [])
        self.assertFalse(result["humanReviewClaimed"])

    def test_modified_controller_not_in_standing_lane(self):
        self._set_paths(CORE)
        with patch.object(v.g, "_gh_json", side_effect=self._api):
            with self.assertRaisesRegex(v.AuthorizationHold,
                                        "REQUIRES_OWNER_EXACT"):
                v.standing_safe_new_technical(root=self.root, pr=self.pr,
                                               main_sha=MAIN)

    def test_reviewer_or_signer_named_module_not_in_standing_lane(self):
        self._set_paths(DOCS + ["app_generator/runtime/bsa456_academic_signer.py"])
        with patch.object(v.g, "_gh_json", side_effect=self._api):
            with self.assertRaisesRegex(v.AuthorizationHold,
                                        "REQUIRES_OWNER_EXACT"):
                v.standing_safe_new_technical(root=self.root, pr=self.pr,
                                               main_sha=MAIN)

    def test_policy_file_rejected_on_standing_lane(self):
        self._set_paths(SAFE + ["docs/bosla_bsa456_owner_review_quorum_policy.json"])
        with patch.object(v.g, "_gh_json", side_effect=self._api):
            with self.assertRaisesRegex(v.AuthorizationHold,
                                        "POLICY_SCOPE_REQUIRES_OWNER_EXACT"):
                v.standing_safe_new_technical(root=self.root, pr=self.pr,
                                               main_sha=MAIN)

    def test_foreign_owner_never_gets_machine_route(self):
        self.pr["author"] = {"login": "attacker"}
        with patch.object(v.g, "_gh_json") as api:
            with self.assertRaisesRegex(v.AuthorizationHold, "OWNER_OR_EXACT"):
                v.standing_safe_new_technical(root=self.root, pr=self.pr,
                                               main_sha=MAIN)
        api.assert_not_called()

    def test_stale_base_and_wrong_head_rejected_before_diff(self):
        for d in ({"baseRefOid": "d"*40},
                  {"headRefOid": "invalid"},
                  {"isDraft": True},
                  {"mergeStateStatus": "BLOCKED"}):
            with patch.object(v.g, "_gh_json") as api:
                with self.assertRaises(v.AuthorizationHold):
                    v.standing_safe_new_technical(
                        root=self.root, pr={**self.pr, **d}, main_sha=MAIN)
            api.assert_not_called()

    def test_missing_owner_receipt_never_fabricated(self):
        self._set_paths(CORE)
        with patch.object(v.g, "_gh_json", side_effect=self._api):
            with self.assertRaisesRegex(v.AuthorizationHold,
                                        "EXPLICIT_OWNER_EXACT_HEAD"):
                v.owner_exact(root=self.root, state=self.state,
                              pr=self.pr, main_sha=MAIN)
        self.assertFalse(self.state.exists())

    def test_exact_owner_receipt_applies_only_to_current_sha_and_paths(self):
        self._set_paths(CORE)
        receipt, _ = self._owner_receipt()
        with patch.object(v.g, "_gh_json", side_effect=self._api):
            r = v.owner_exact(root=self.root, state=self.state,
                              pr=self.pr, main_sha=MAIN)
        self.assertEqual(r["authorizationMode"],
                         "BSA456_EXPLICIT_OWNER_EXACT_HEAD_DUAL_CI")
        self.assertFalse(r["humanReviewClaimed"])
        self.files.append({"filename": "docs/other.md", "status": "added"})
        with patch.object(v.g, "_gh_json", side_effect=self._api):
            with self.assertRaisesRegex(v.AuthorizationHold,
                                        "EXACT_SCOPE_OR_DIRECTIVE"):
                v.owner_exact(root=self.root, state=self.state,
                              pr=self.pr, main_sha=MAIN)
        self.assertTrue(receipt.exists())

    def test_claim_false_owner_approval_and_science_change_fail_closed(self):
        self._set_paths(CORE)
        receipt, record = self._owner_receipt()
        for field, bad in [("ownerLogin", "model"), ("headSha", "f"*40),
                           ("ownerDirective", "approved by a script"),
                           ("academicReviewSigned", True),
                           ("publicationAuthorized", True)]:
            modified = dict(record, **{field: bad})
            receipt.write_text(json.dumps(modified), encoding="utf8")
            with patch.object(v.g, "_gh_json", side_effect=self._api):
                with self.assertRaisesRegex(v.AuthorizationHold,
                                            "EXACT_SCOPE_OR_DIRECTIVE"):
                    v.owner_exact(root=self.root, state=self.state,
                                  pr=self.pr, main_sha=MAIN)

    def test_project_owner_policy_change_requires_exact_and_blocks_old_peer(self):
        self._set_paths(CORE + ["docs/bosla_portable_development_policy_v9.json"])
        with patch.object(v.g, "_gh_json", side_effect=self._api):
            with self.assertRaisesRegex(b.ReviewHold,
                                        "PROTECTED_OR_DESTRUCTIVE"):
                b._change_scope(self.root, self.pr["number"],
                                b.owner_policy(self.root))
        self._owner_receipt()
        with patch.object(v.g, "_gh_json", side_effect=self._api):
            exact = v.owner_exact(root=self.root,state=self.state,
                                  pr=self.pr,main_sha=MAIN)
            required = b._change_scope(
                self.root, self.pr["number"], b.owner_policy(self.root),
                allowed_owner_exact_paths=frozenset(
                    exact["allowedExceptionalPaths"]))
        self.assertEqual(required, 2)

    def test_protected_bsa444_authorization_never_bypassed_even_owner_exact(self):
        self._set_paths(CORE + ["docs/bosla_bsa444_reviewed_integration_pin.json"])
        self._owner_receipt()
        with patch.object(v.g, "_gh_json", side_effect=self._api):
            with self.assertRaisesRegex(v.AuthorizationHold,
                                        "ALWAYS_DENIED_PATH"):
                v.owner_exact(root=self.root,state=self.state,
                              pr=self.pr,main_sha=MAIN)

    def test_master_pin_drift_blocks_before_standing_route(self):
        p = self.root / "docs/universal_master_source_pin.json"
        j = json.loads(p.read_text())
        j["verifiedSourceSha256"] = "0"*64
        p.write_text(json.dumps(j))
        with patch.object(v.g,"_gh_json") as gh:
            with self.assertRaisesRegex(v.AuthorizationHold,
                                        "MASTER_PIN_MISMATCH"):
                v.standing_safe_new_technical(root=self.root,pr=self.pr,
                                               main_sha=MAIN)
        gh.assert_not_called()

    def test_actual_bsa444_dispatch_falls_back_to_safe_machine_ci(self):
        controller = {
            "scienceEvidence": {"status":"BSA400_ORIGINAL_SERWAY_SIGNED_SCIENCE_REVERIFIED",
                                "independentlyAccepted": 106,
                                "publicationAuthorized": False},
            "scientificAccepted": 106, "currentMainSha": MAIN,
            "newAcademicAdmissions": 0, "publicationAuthorized": False,
            "sourceMutationAuthorizedByThisCycle": False,
        }
        with patch.object(b.g, "git_reconcile",
                          return_value={"localSha":MAIN,"mainSha":MAIN,"branch":""}), \
             patch.object(b.g, "_gh_json", side_effect=self._api), \
             patch.object(b.integrator, "premerge_review",
                          return_value={"mainBefore": MAIN, "ci":{
                              "status":"BSA396_EXACT_TWO_CI_GREEN"}}), \
             patch.object(b.integrator, "merge_verified_pr",
                          return_value={"mainBefore": MAIN, "mainAfter":AFTER}) as merge, \
             patch.object(b.legacy, "_worker_inventory"), \
             patch.object(b.legacy, "_refresh"):
            result = b.reconcile(root=self.root, state=self.state,
                                 controller=controller, execute=True)
        self.assertEqual(result["status"],
                         "BSA444_APPROVED_CODE_MERGED_GUARDED_DEPLOYED", str(result))
        self.assertEqual(result["authorizationMode"],
                         "BSA456_OWNER_DELEGATED_BOUNDED_DUAL_CI")
        self.assertEqual(result["reviewers"], [])
        merge.assert_called_once_with(self.root, self.pr["number"],
                                      HEAD, execute=True)

    def test_controller_requires_real_exact_owner_receipt_for_existing_core(self):
        self._set_paths(CORE)
        controller = {
            "scienceEvidence": {"status":"BSA400_ORIGINAL_SERWAY_SIGNED_SCIENCE_REVERIFIED",
                                "independentlyAccepted": 106,
                                "publicationAuthorized": False},
            "scientificAccepted": 106, "currentMainSha": MAIN,
            "newAcademicAdmissions": 0, "publicationAuthorized": False,
            "sourceMutationAuthorizedByThisCycle": False,
        }
        with patch.object(b.g,"git_reconcile",
                          return_value={"localSha":MAIN,"mainSha":MAIN,"branch":""}), \
             patch.object(b.g, "_gh_json", side_effect=self._api), \
             patch.object(b.integrator,"merge_verified_pr") as merge:
            result = b.reconcile(root=self.root,state=self.state,
                                 controller=controller,execute=True)
        self.assertEqual(result["status"],
                         "BSA444_NO_INDEPENDENTLY_APPROVED_ELIGIBLE_CODE_PR")
        self.assertIn("BSA456_SENSITIVE_OR_MODIFIED_CORE_REQUIRES_OWNER_EXACT",
                      str(result["technicalReviewHolds"]))
        merge.assert_not_called()
