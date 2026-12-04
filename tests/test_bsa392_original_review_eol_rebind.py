"""BSA392: frozen Section 9.1 review records survive only exact EOL identity."""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest

from app_generator.runtime import v3_original_reviewer_evidence_reuse as m


class OriginalV19EolProvenanceTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.repo = self.root / "repo"
        self.private = self.root / "private"
        self.course = self.repo / "content" / "chapter-9"
        self.file = self.course / "section-9-1" / "package.json"
        self.file.parent.mkdir(parents=True)
        self.private.mkdir()
        self.lf = b'{"activities": [1, 2], "physics": "momentum"}\n'
        self.file.write_bytes(self.lf)
        self.checkout_sha = sha256(self.lf).hexdigest()
        self.archive_sha = sha256(self.lf.replace(b"\n", b"\r\n")).hexdigest()
        self.progress = {
            "scopeSource": "FROZEN_CANDIDATE_MANIFEST",
            "sectionsTotal": 6,
            "publicationAuthorized": False,
            "sectionProgress": [{
                "section": "section-9-1",
                "frozenIdentityBasis": "EOL_NORMALIZED_GIT_BLOB",
                "packageSha256": self.archive_sha,
                "activitiesTotal": 18,
            }],
        }

    def verify(self, *, original_sha=None, checkout_sha=None):
        with patch.object(m, "course_readiness", return_value=self.progress):
            return m._verified_original_review_source_identity(
                course=self.course, repo=self.repo, private=self.private,
                original_sha=self.archive_sha if original_sha is None else original_sha,
                audited_checkout_sha=(
                    self.checkout_sha if checkout_sha is None else checkout_sha
                ),
            )

    def test_real_lf_checkout_exact_crlf_archive_proven_without_rewriting(self):
        before = self.file.read_bytes()
        proof = self.verify()
        self.assertEqual(proof["basis"], "EOL_NORMALIZED_GIT_BLOB")
        self.assertEqual(proof["auditedCheckoutPackageSha256"], self.checkout_sha)
        self.assertEqual(proof["frozenOriginalReviewPackageSha256"], self.archive_sha)
        self.assertNotEqual(self.checkout_sha, self.archive_sha)
        self.assertEqual(self.file.read_bytes(), before)

    def test_exact_sha_identity_needs_no_eol_bridge(self):
        with patch.object(m, "course_readiness") as loaded:
            proof = m._verified_original_review_source_identity(
                course=self.course, repo=self.repo, private=self.private,
                original_sha=self.checkout_sha,
                audited_checkout_sha=self.checkout_sha,
            )
        self.assertEqual(proof["basis"], "EXACT_PACKAGE_BYTES")
        loaded.assert_not_called()

    def test_changed_checkout_bytes_are_not_accepted_by_old_signed_v18(self):
        self.file.write_bytes(self.lf.replace(b"momentum", b"fakeforce"))
        with self.assertRaisesRegex(ValueError,"CHECKOUT_BYTES_DIFFER"):
            self.verify()

    def test_unrelated_archival_sha_cannot_be_inferred_from_old_review(self):
        with self.assertRaisesRegex(ValueError,"NOT_EXACT_EOL_TWIN"):
            self.verify(original_sha="a"*64)

    def test_forged_frozen_manifest_basis_cannot_rebind_old_review(self):
        self.progress["sectionProgress"][0]["frozenIdentityBasis"]="UNVERIFIED_REPLACEMENT"
        with self.assertRaisesRegex(ValueError,"NOT_IN_FROZEN_MANIFEST"):
            self.verify()

    def test_frozen_manifest_sha_mismatch_blocks_reuse(self):
        self.progress["sectionProgress"][0]["packageSha256"]="c"*64
        with self.assertRaisesRegex(ValueError,"NOT_IN_FROZEN_MANIFEST"):
            self.verify()

    def test_frozen_manifest_must_have_eighteen_original_activities(self):
        self.progress["sectionProgress"][0]["activitiesTotal"]=17
        with self.assertRaisesRegex(ValueError,"NOT_IN_FROZEN_MANIFEST"):
            self.verify()

    def test_altered_original_review_has_no_arbitrary_newline_fallback(self):
        self.file.write_bytes(self.lf.replace(b"\n",b"\r\n"))
        # Reject a new checkout that does not match the previously signed V18.
        with self.assertRaisesRegex(ValueError,"CHECKOUT_BYTES_DIFFER"):
            self.verify()

    def test_manifest_publication_claim_must_remain_false(self):
        self.progress["publicationAuthorized"]=True
        with self.assertRaisesRegex(ValueError,"NOT_IN_FROZEN_MANIFEST"):
            self.verify()

    def test_missing_checkout_cannot_be_used_as_a_source(self):
        self.file.unlink()
        with self.assertRaisesRegex(ValueError,"UNTRUSTED_ARCHIVAL"):
            self.verify()


if __name__ == "__main__":
    unittest.main()
