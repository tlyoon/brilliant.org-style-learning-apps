"""BSA473: authentic detached issuer and exact-release anti-forgery tests."""
from __future__ import annotations

import base64
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
)
from cryptography.hazmat.primitives import serialization

from scripts import bosla_bsa473_owner_release_signature as v

MAIN = "a" * 40
HEAD = "b" * 40
MASTER = "c" * 64


class OwnerIssuerSignatureTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.public_file = Path(self.tmp.name) / "owner-public.b64"
        self.signer = Ed25519PrivateKey.generate()
        self.public = self.signer.public_key().public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw,
        )
        self.pin = sha256(self.public).hexdigest()
        self.public_file.write_text(
            base64.b64encode(self.public).decode("ascii"), encoding="ascii")
        self.unsigned = {
            "schemaVersion": 1,
            "project": "tlyoon/brilliant.org-style-learning-apps",
            "ownerLogin": "tlyoon",
            "authorizationMode": "EXPLICIT_OWNER_EXACT_HEAD_DUAL_CI",
            "pr": 314,
            "headSha": HEAD,
            "mainSha": MAIN,
            "allowedPaths": [
                "docs/recurrence_registry.json",
                "scripts/bosla_bsa456_owner_delegated_core_review.py",
            ],
            "masterSha256": MASTER,
            "ownerDirective": "Exact source-bound review",
            "technicalOnly": True,
            "academicReviewSigned": False,
            "publicationAuthorized": False,
        }

    def sign(self, payload=None):
        payload = dict(self.unsigned if payload is None else payload)
        payload.update({
            "issuerKeyId": "owner-ed25519:" + self.pin,
            "signatureEd25519": base64.b64encode(
                self.signer.sign(v.canonical(payload))).decode("ascii"),
        })
        # Callers always sign the payload *without* the metadata.
        return payload

    def verify(self, claim, *, pin=None):
        return v.verify_against_owner_key_file(
            claim,
            independent_key_path=self.public_file,
            independently_attested_key_sha256=self.pin if pin is None else pin,
        )

    def test_valid_cryptographic_owner_signature(self):
        r = self.verify(self.sign())
        self.assertEqual(
            r["status"], "BSA473_INDEPENDENT_PINNED_OWNER_SIGNATURE_VERIFIED")
        self.assertEqual(r["pr"], 314)
        self.assertFalse(r["academicReviewAuthorized"])

    def test_missing_owner_key_pin_refuses_even_genuine_signature(self):
        with self.assertRaisesRegex(v.OwnerIssuerHold, "ATTESTATION_MISSING"):
            v.verify_against_owner_key_file(
                self.sign(), independent_key_path=self.public_file,
                independently_attested_key_sha256=None)

    def test_changed_head_does_not_inherit_old_signoff(self):
        data = self.sign()
        data["headSha"] = "d" * 40
        with self.assertRaisesRegex(v.OwnerIssuerHold, "UNAUTHENTICATED"):
            self.verify(data)

    def test_changed_main_does_not_inherit_old_signoff(self):
        data = self.sign()
        data["mainSha"] = "d" * 40
        with self.assertRaisesRegex(v.OwnerIssuerHold, "UNAUTHENTICATED"):
            self.verify(data)

    def test_changed_pr_does_not_inherit_old_signoff(self):
        data = self.sign()
        data["pr"] = 315
        with self.assertRaisesRegex(v.OwnerIssuerHold, "UNAUTHENTICATED"):
            self.verify(data)

    def test_changed_allowed_paths_does_not_inherit_signoff(self):
        data = self.sign()
        data["allowedPaths"].append("tests/test_unreviewed.py")
        with self.assertRaisesRegex(v.OwnerIssuerHold, "UNAUTHENTICATED"):
            self.verify(data)

    def test_changed_owner_directive_does_not_inherit_signoff(self):
        data = self.sign()
        data["ownerDirective"] = "approve every future PR"
        with self.assertRaisesRegex(v.OwnerIssuerHold, "UNAUTHENTICATED"):
            self.verify(data)

    def test_model_supplied_public_key_is_not_trusted(self):
        fake = Ed25519PrivateKey.generate()
        raw = fake.public_key().public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw)
        self.public_file.write_text(
            base64.b64encode(raw).decode("ascii"), encoding="ascii")
        with self.assertRaisesRegex(v.OwnerIssuerHold, "PIN_MISMATCH"):
            self.verify(self.sign())

    def test_unsigned_local_json_is_not_owner_authentication(self):
        with self.assertRaisesRegex(v.OwnerIssuerHold, "FIELDS_NOT_EXACT"):
            self.verify(dict(self.unsigned))

    def test_injected_verification_boolean_is_not_authority(self):
        claim = self.sign()
        claim["approved"] = True
        with self.assertRaisesRegex(v.OwnerIssuerHold, "FIELDS_NOT_EXACT"):
            self.verify(claim)

    def test_fake_base64_signature_rejected(self):
        claim = self.sign()
        claim["signatureEd25519"] = "yes"
        with self.assertRaisesRegex(v.OwnerIssuerHold, "SIGNATURE_INVALID"):
            self.verify(claim)

    def test_wrong_key_id_rejected(self):
        claim = self.sign()
        claim["issuerKeyId"] = "owner-ed25519:" + "f" * 64
        with self.assertRaisesRegex(v.OwnerIssuerHold, "KEY_MISMATCH"):
            self.verify(claim)

    def test_duplicate_paths_rejected_without_signature_check(self):
        claim = self.sign()
        claim["allowedPaths"].append(claim["allowedPaths"][-1])
        with self.assertRaisesRegex(v.OwnerIssuerHold, "SCOPE_INVALID"):
            self.verify(claim)

    def test_shuffled_paths_rejected_without_signature_check(self):
        claim = self.sign()
        claim["allowedPaths"].reverse()
        with self.assertRaisesRegex(v.OwnerIssuerHold, "SCOPE_INVALID"):
            self.verify(claim)

    def test_academic_signing_claim_is_forbidden(self):
        claim = self.sign()
        claim["academicReviewSigned"] = True
        with self.assertRaisesRegex(v.OwnerIssuerHold, "SCOPE_INVALID"):
            self.verify(claim)

    def test_publication_claim_is_forbidden(self):
        claim = self.sign()
        claim["publicationAuthorized"] = True
        with self.assertRaisesRegex(v.OwnerIssuerHold, "SCOPE_INVALID"):
            self.verify(claim)

    def test_key_file_symlink_rejected(self):
        with TemporaryDirectory() as d:
            p = Path(d) / "alias.b64"
            try:
                p.symlink_to(self.public_file)
            except (OSError, NotImplementedError):
                self.skipTest("OS symlink permission unavailable")
            with self.assertRaisesRegex(v.OwnerIssuerHold, "UNTRUSTED"):
                v.verify_against_owner_key_file(
                    self.sign(), independent_key_path=p,
                    independently_attested_key_sha256=self.pin)

    def test_replay_old_signature_over_other_source_fails(self):
        data = self.sign()
        data["masterSha256"] = "f" * 64
        with self.assertRaisesRegex(v.OwnerIssuerHold, "UNAUTHENTICATED"):
            self.verify(data)

    def test_forged_public_key_id_is_not_trust_anchor(self):
        claim = self.sign()
        with self.assertRaisesRegex(v.OwnerIssuerHold, "NOT_PINNED"):
            v.verify_detached_owner_release(
                claim, independently_pinned_public_key=None,
                independently_pinned_key_id=claim["issuerKeyId"])


if __name__ == "__main__":
    unittest.main()
