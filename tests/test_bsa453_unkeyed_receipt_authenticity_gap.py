"""BSA453: demonstrate that legacy 'signed' receipts are unkeyed checksums.

This is a deliberate negative test against a scratch TEMPORARY file.
Never touch live academic receipts or fabricate a science admission.
"""
from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from app_generator.runtime.v3_five_stage_completion import _hash as legacy_hash
from app_generator.runtime.v3_long_horizon_development import _read_signed
from app_generator.runtime.v3_native_release_adapter import _v6_checkpoint


class LegacyAcademicReceiptAuthenticationGapTests(unittest.TestCase):
    def test_legacy_checksum_can_be_recomputed_without_secret(self):
        # The production format only appends SHA-256 of public JSON fields.
        original = {
            "gitHead": "a" * 40,
            "proposalSha256": "b" * 64,
            "status": "SOURCE_EVIDENCE_UNADMITTED",
            "publicationAuthorized": False,
            "academicAcceptedProofTaskCount": 0,
        }
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "SCRATCH_ONLY_NOT_ACADEMIC.json"
            saved = _v6_checkpoint(path, original)
            self.assertEqual(saved["integritySha256"], legacy_hash(original))
            impostor = dict(original)
            impostor["status"] = "FAKE_REVIEW_APPROVED"
            impostor["integritySha256"] = legacy_hash(impostor)
            path.write_text(json.dumps(impostor), encoding="utf-8")
            reread = _read_signed(path)
            self.assertEqual(reread["status"], "FAKE_REVIEW_APPROVED")
            self.assertEqual(reread["integritySha256"], legacy_hash({k: v for k, v in impostor.items() if k != "integritySha256"}))
            # This negative control proves that the historical SHA alone
            # does NOT authenticate an independent review or HMAC signer.

    def test_legacy_checksum_requires_no_signing_authority(self):
        fake = {"source": "untrusted", "accepted": 107}
        signed_looking = {**fake, "integritySha256": legacy_hash(fake)}
        self.assertEqual(
            signed_looking["integritySha256"],
            legacy_hash({k: v for k, v in signed_looking.items()
                         if k != "integritySha256"}),
        )
        self.assertNotIn("reviewerSignature", signed_looking)
        self.assertNotIn("hmacSha256", signed_looking)


if __name__ == "__main__":
    unittest.main()
