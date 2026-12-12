"""BSA454: adversarial authenticated cumulative academic science tests.

Every signing key generated here is an EPHEMERAL TEST FIXTURE, never a real
reviewer, owner, protected academic signer or production credential.
"""
from __future__ import annotations

import copy
import inspect
import unittest

try:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
    HAVE_CRYPTO = True
except ImportError:
    HAVE_CRYPTO = False

from app_generator.validation.bsa450_detached_review_admission import (
    SCIENCE_ASSERTIONS, STATUSES, admission_subject, canonical_bytes,
)
from app_generator.runtime import v3_authenticated_science_chain_academic_admission as a

TASK = "66847a8e6236deb38f974aa73bef327868559e39affa63daac770053478de881"
HEAD = "d" * 40
PRODUCER = "original-source-code-producer"


@unittest.skipUnless(HAVE_CRYPTO, "crypto unavailable; production must fail closed")
class RealCryptographicFixtureTests(unittest.TestCase):
    def setUp(self):
        self.owner = Ed25519PrivateKey.generate()
        self.science = Ed25519PrivateKey.generate()
        self.owner_key = self.owner.public_key().public_bytes(
            Encoding.Raw, PublicFormat.Raw).hex()
        self.science_key = self.science.public_key().public_bytes(
            Encoding.Raw, PublicFormat.Raw).hex()
        self.legacy = [format(i + 1, "064x") for i in range(106)]
        self.canonical = [*self.legacy, TASK] + [
            format(i + 2000, "064x") for i in range(322)]
        self.assertEqual(len(self.canonical), 429)
        self.subject107 = self._subject(task=TASK, count=106)
        self.science_keys = {"reviewer-other-than-producer": self.science_key}

    def _subject(self, *, task, count):
        return admission_subject(
            source_sha=a.SOURCE_SHA, candidate_sha=a.CANDIDATE_SHA,
            task_id=task, evidence_sha="c" * 64,
            source_passage_sha="e" * 64, signed_before=count,
            reviewed_code_head=HEAD)

    def _science_review(self, subject, actor="reviewer-other-than-producer",
                        key=None):
        body = {
            "schemaVersion": 1,
            "status": STATUSES["science"], "role": "science",
            "actorId": actor, "sourceProducerId": PRODUCER,
            "subject": subject, "assertions": copy.deepcopy(SCIENCE_ASSERTIONS),
        }
        return {"body": body, "signatureHex":
                (key or self.science).sign(canonical_bytes(body)).hex()}

    def _record(self, subject, prior, accepted, *, reviewer=None, owner=None):
        review = reviewer or self._science_review(subject)
        payload = a.owner_signing_payload(
            subject=subject, reviewer_envelope=review,
            prior_digest=prior, prior_ids=accepted)
        return {
            "subject": copy.deepcopy(subject),
            "scienceReview": copy.deepcopy(review),
            "ownerSignatureHex": (owner or self.owner).sign(
                canonical_bytes(payload)).hex(),
        }

    def _first(self):
        prior = a.digest({
            "historicalTaskIds": self.legacy,
            "historicalCount": 106,
            "sourceSha256": a.SOURCE_SHA,
            "candidateSha256": a.CANDIDATE_SHA,
        })
        return self._record(self.subject107, prior, self.legacy)

    def _verify(self, receipts, **updates):
        kwargs = dict(
            historical_106_ids=self.legacy,
            canonical_429_ids=self.canonical,
            externally_signed_receipts=receipts,
            trusted_science_keys=self.science_keys,
            trusted_owner_public_key=self.owner_key,
            source_producer_id=PRODUCER,
            real_ci_approved_code_heads=[HEAD],
        )
        kwargs.update(updates)
        return a.verify_science_chain(**kwargs)

    def test_107_requires_real_owner_and_science_signatures(self):
        result = self._verify([self._first()])
        self.assertEqual(result["independentlyAcceptedAcademicTasks"], 107)
        self.assertEqual(result["fullAcademicTasksStillOpen"], 322)
        self.assertEqual(result["ownerAuthenticatedNewTaskCount"], 1)
        self.assertEqual(result["acceptedAcademicTaskIds"][-1], TASK)
        self.assertEqual(result["newAcademicAdmissionsByThisVerifier"], 0)
        self.assertFalse(result["publicationAuthorized"])

    def test_108_continues_without_another_verifier_module(self):
        first = self._first()
        second = self._record(
            self._subject(task=self.canonical[107], count=107),
            a.digest(first), [*self.legacy, TASK])
        result = self._verify([first, second])
        self.assertEqual(result["independentlyAcceptedAcademicTasks"], 108)
        self.assertEqual(result["acceptedAcademicTaskIds"][-1],
                         self.canonical[107])

    def test_historical_106_is_not_newly_authenticated_without_owner_signature(self):
        result = self._verify([])
        self.assertEqual(result["independentlyAcceptedAcademicTasks"], 106)
        self.assertEqual(result["ownerAuthenticatedNewTaskCount"], 0)
        self.assertIsNone(result["lastAuthenticatedReceiptSha256"])
        self.assertTrue(result["historical106PreviouslyChecksumOnly"])

    def test_wrong_owner_signing_key_does_not_admit(self):
        previous = self._first()
        previous["ownerSignatureHex"] = Ed25519PrivateKey.generate().sign(
            b"anything").hex()
        with self.assertRaisesRegex(a.AcademicAuthenticationHold,
                                    "OWNER_SIGNATURE_INVALID"):
            self._verify([previous])

    def test_missing_external_sci_reviewer_blocks(self):
        record = self._first()
        record["scienceReview"]["signatureHex"] = "0" * 128
        with self.assertRaisesRegex(a.AcademicAuthenticationHold,
                                    "INDEPENDENT_REVIEW_INVALID"):
            self._verify([record])

    def test_fake_owner_boolean_and_sha_only_cannot_admit(self):
        record = self._first()
        record["ownerSignatureHex"] = "1" * 64
        with self.assertRaises(a.AcademicAuthenticationHold):
            self._verify([record])

    def test_review_producer_cannot_self_attest_even_with_valid_key(self):
        prior = a.digest({
            "historicalTaskIds": self.legacy, "historicalCount": 106,
            "sourceSha256": a.SOURCE_SHA,
            "candidateSha256": a.CANDIDATE_SHA,
        })
        review = self._science_review(self.subject107, actor=PRODUCER)
        record = self._record(self.subject107, prior, self.legacy, reviewer=review)
        with self.assertRaisesRegex(a.AcademicAuthenticationHold,
                                    "INDEPENDENT_REVIEW_INVALID"):
            self._verify([record], trusted_science_keys={
                PRODUCER: self.science_key})

    def test_same_cryptographic_key_for_owner_and_reviewer_blocks(self):
        record = self._first()
        with self.assertRaisesRegex(a.AcademicAuthenticationHold,
                                    "OWNER_AND_REVIEWER_IDENTICAL_KEY"):
            self._verify([record], trusted_owner_public_key=self.science_key)

    def test_changed_task_count_and_code_head_block(self):
        for field, value in (
                ("canonicalTaskId", "f" * 64),
                ("signedBefore", 108),
                ("signedAfterRequested", 110),
                ("reviewedCodeHead", "a" * 40),
                ("sourceSha256", "f" * 64),
                ("candidateSha256", "f" * 64)):
            with self.subTest(field=field):
                record = self._first()
                record["subject"][field] = value
                with self.assertRaises(a.AcademicAuthenticationHold):
                    self._verify([record])

    def test_missing_real_ci_head_blocks(self):
        with self.assertRaisesRegex(a.AcademicAuthenticationHold,
                                    "REAL_CI_HEAD_UNTRUSTED|CODE_HEAD"):
            self._verify([self._first()], real_ci_approved_code_heads=[])

    def test_duplicate_107_in_108_position_blocks(self):
        first = self._first()
        with self.assertRaisesRegex(a.AcademicAuthenticationHold,
                                    "WRONG_TASK_COUNT_OR_CODE_HEAD"):
            self._verify([first, copy.deepcopy(first)])

    def test_changed_predecessor_and_order_blocks(self):
        first = self._first()
        second = self._record(
            self._subject(task=self.canonical[107], count=107),
            a.digest(first), [*self.legacy, TASK])
        second["ownerSignatureHex"] = "0" * 128
        with self.assertRaises(a.AcademicAuthenticationHold):
            self._verify([first, second])

    def test_wrong_429_or_106_roster_blocks(self):
        with self.assertRaises(a.AcademicAuthenticationHold):
            self._verify([self._first()], canonical_429_ids=self.canonical[:-1])
        with self.assertRaises(a.AcademicAuthenticationHold):
            self._verify([self._first()], historical_106_ids=self.legacy[:-1])

    def test_authority_keys_cannot_come_from_receipt(self):
        with self.assertRaisesRegex(a.AcademicAuthenticationHold, "INDEPENDENT_REVIEW_INVALID"):
            self._verify([self._first()], trusted_science_keys={})

    def test_source_hash_drift_blocks(self):
        with self.assertRaisesRegex(a.AcademicAuthenticationHold,
                                    "SOURCE_OR_CANDIDATE_CHANGED|ORIGINAL"):
            self._verify([self._first()], source_sha256="0" * 64)


class SourceContractTests(unittest.TestCase):
    def test_verifier_never_generates_secret_or_science_pass(self):
        source = inspect.getsource(a)
        for forbidden in ("private_key.sign(", "Ed25519PrivateKey.generate(",
                          "subprocess.", "requests.", "os.environ[",
                          "publish_course(", "hmac.new("):
            self.assertNotIn(forbidden, source)
        self.assertIn("externally_signed_receipts", source)


if __name__ == "__main__":
    unittest.main()
