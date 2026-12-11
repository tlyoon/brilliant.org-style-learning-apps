"""Adversarial BSA450 verifier tests; all keys below are disposable fixtures."""
from __future__ import annotations

import copy
from hashlib import sha256
import json
import unittest

try:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
    CRYPTO = True
except ImportError:
    CRYPTO = False

from app_generator.validation.bsa450_detached_review_admission import (
    SCIENCE_ASSERTIONS, CODE_ASSERTIONS, OWNER_ASSERTIONS, ROLES, STATUSES,
    ReviewAdmissionHold, admission_subject, canonical_bytes,
    verify_authority, verify_admission_packet,
)

SOURCE = "cdbea066436ace273b94aedc2eb1b22f94d0fd5b0b3f810d6bfc27469a5e7b50"
CANDIDATE = "454715ec1a3e23ce19099d4f1ed56babb1de3c8561473b9072c6e01ffbae9c38"
TASK = "66847a8e6236deb38f974aa73bef327868559e39affa63daac770053478de881"
EVIDENCE = "8ffce762c7cf333234e3ffc5ae0d47c6fbbb8249dc169bf955bf6a987bd66b53"
PASSAGE = "a" * 64
HEAD = "a" * 40
PRODUCER = "bsa447-proof-author"
ASSERTIONS = {"science": SCIENCE_ASSERTIONS, "code": CODE_ASSERTIONS,
              "owner": OWNER_ASSERTIONS}


@unittest.skipUnless(CRYPTO, "Ed25519 unavailable; runtime must fail closed")
class IndependentReviewAuthorityTests(unittest.TestCase):
    def setUp(self):
        self.subject = admission_subject(
            source_sha=SOURCE, candidate_sha=CANDIDATE, task_id=TASK,
            evidence_sha=EVIDENCE, source_passage_sha=PASSAGE,
            signed_before=106, reviewed_code_head=HEAD)
        self.keys = {role: Ed25519PrivateKey.generate() for role in ROLES}
        self.actors = {role: role + "-approved-actor" for role in ROLES}
        self.public = {role: {self.actors[role]:
            self.keys[role].public_key().public_bytes(
                Encoding.Raw, PublicFormat.Raw).hex()} for role in ROLES}
        self.signed = {
            role: self._sign(role)
            for role in ROLES
        }

    def _sign(self, role, *, body=None, actor=None, key=None):
        value = (copy.deepcopy(body) if body is not None else {
            "schemaVersion": 1,
            "status": STATUSES[role],
            "role": role,
            "actorId": actor or self.actors[role],
            "sourceProducerId": PRODUCER,
            "subject": copy.deepcopy(self.subject),
            "assertions": copy.deepcopy(ASSERTIONS[role]),
        })
        return {"body": value, "signatureHex":
                (key or self.keys[role]).sign(canonical_bytes(value)).hex()}

    def _verify(self, *, signed=None, public=None, subject=None):
        return verify_admission_packet(
            subject=subject or self.subject,
            signed_authorities=signed if signed is not None else self.signed,
            trusted_public_keys=public if public is not None else self.public,
            source_producer_id=PRODUCER)

    def test_real_three_role_detached_signatures_make_only_unsigned_intent(self):
        result = self._verify()
        self.assertEqual(result["status"],
                         "BSA450_THREE_AUTHORITIES_VERIFIED_SIGNER_STILL_REQUIRED")
        self.assertEqual(result["signedBefore"], 106)
        self.assertEqual(result["signedAfterRequested"], 107)
        self.assertEqual(result["newAcademicAdmissions"], 0)
        self.assertIs(result["academicAcceptedByThisVerifier"], False)
        self.assertIs(result["externalSignOnceHmacRequired"], True)
        self.assertIs(result["publicationAuthorized"], False)

    def test_self_reviewer_is_blocked_even_with_real_signature(self):
        signed = copy.deepcopy(self.signed)
        signed["science"] = self._sign("science", actor=PRODUCER)
        pub = copy.deepcopy(self.public)
        pub["science"][PRODUCER] = pub["science"][self.actors["science"]]
        with self.assertRaisesRegex(ReviewAdmissionHold, "SELF_REVIEW"):
            self._verify(signed=signed, public=pub)

    def test_unsigned_json_boolean_is_not_an_attestation(self):
        signed = copy.deepcopy(self.signed)
        signed["science"] = {"approved": True}
        with self.assertRaises(ReviewAdmissionHold):
            self._verify(signed=signed)

    def test_missing_role_holds(self):
        signed = copy.deepcopy(self.signed)
        del signed["owner"]
        with self.assertRaisesRegex(ReviewAdmissionHold, "INCOMPLETE_INTENT"):
            self._verify(signed=signed)

    def test_foreign_key_cannot_impersonate_authorized_reviewer(self):
        signed = copy.deepcopy(self.signed)
        signed["science"] = self._sign("science", key=Ed25519PrivateKey.generate())
        with self.assertRaisesRegex(ReviewAdmissionHold, "NOT_AUTHENTIC"):
            self._verify(signed=signed)

    def test_all_signed_fields_are_immutable(self):
        for role in ROLES:
            with self.subTest(role=role):
                signed = copy.deepcopy(self.signed)
                signed[role]["body"]["subject"]["canonicalTaskId"] = "f" * 64
                with self.assertRaises(ReviewAdmissionHold):
                    self._verify(signed=signed)

    def test_original_source_and_frozen_candidate_identity_changed(self):
        for field in ("sourceSha256", "candidateSha256", "sourceProofEvidenceSha256",
                      "originalPdfPassageSha256"):
            with self.subTest(field=field):
                subject = copy.deepcopy(self.subject)
                subject[field] = "0" * 64
                with self.assertRaises(ReviewAdmissionHold):
                    self._verify(subject=subject)

    def test_false_academic_count_jump_is_blocked(self):
        subject = copy.deepcopy(self.subject)
        subject["signedAfterRequested"] = 109
        with self.assertRaisesRegex(ReviewAdmissionHold, "TAMPERED"):
            self._verify(subject=subject)

    def test_git_head_swap_is_blocked(self):
        subject = copy.deepcopy(self.subject)
        subject["reviewedCodeHead"] = "b" * 40
        with self.assertRaises(ReviewAdmissionHold):
            self._verify(subject=subject)

    def test_missing_locale_or_counterexample_check_blocks_even_if_signed(self):
        for field, value in (
                ("trilingualSemanticEquivalenceChecked",
                 {"en": True, "ms": True, "zh": False}),
                ("negativePhysicsCasesChecked", False)):
            with self.subTest(field=field):
                signed = copy.deepcopy(self.signed)
                body = copy.deepcopy(signed["science"]["body"])
                body["assertions"][field] = value
                signed["science"] = self._sign("science", body=body)
                with self.assertRaisesRegex(ReviewAdmissionHold, "INCOMPLETE_AUTHORITY"):
                    self._verify(signed=signed)

    def test_owner_cannot_authorize_publication(self):
        signed = copy.deepcopy(self.signed)
        body = copy.deepcopy(signed["owner"]["body"])
        body["assertions"]["studentPublicationAuthorized"] = True
        signed["owner"] = self._sign("owner", body=body)
        with self.assertRaisesRegex(ReviewAdmissionHold, "INCOMPLETE_AUTHORITY"):
            self._verify(signed=signed)

    def test_false_code_ci_verification_blocks(self):
        signed = copy.deepcopy(self.signed)
        body = copy.deepcopy(signed["code"]["body"])
        body["assertions"]["exactHeadPushCiVerified"] = False
        signed["code"] = self._sign("code", body=body)
        with self.assertRaises(ReviewAdmissionHold):
            self._verify(signed=signed)

    def test_reuse_of_public_keys_between_roles_blocks(self):
        signed = copy.deepcopy(self.signed)
        public = copy.deepcopy(self.public)
        body = copy.deepcopy(signed["owner"]["body"])
        public["owner"][self.actors["owner"]] = public["science"][self.actors["science"]]
        signed["owner"] = self._sign("owner", body=body, key=self.keys["science"])
        with self.assertRaisesRegex(ReviewAdmissionHold, "NOT_SEPARATED"):
            self._verify(signed=signed, public=public)

    def test_same_actor_with_different_keys_cannot_fill_two_roles(self):
        signed = copy.deepcopy(self.signed)
        public = copy.deepcopy(self.public)
        body = copy.deepcopy(signed["code"]["body"])
        body["actorId"] = self.actors["science"]
        public["code"][self.actors["science"]] = public[
            "code"][self.actors["code"]]
        signed["code"] = self._sign("code", body=body)
        with self.assertRaisesRegex(ReviewAdmissionHold, "ACTORS_NOT_SEPARATED"):
            self._verify(signed=signed, public=public)

    def test_signature_hex_malformed_blocks(self):
        signed = copy.deepcopy(self.signed)
        signed["science"]["signatureHex"] = "not a signature"
        with self.assertRaisesRegex(ReviewAdmissionHold, "INVALID_DETACHED"):
            self._verify(signed=signed)

    def test_keys_must_come_from_trusted_roster(self):
        with self.assertRaisesRegex(ReviewAdmissionHold, "NO_EXTERNAL_TRUST"):
            self._verify(public={})

    def test_untrusted_role_in_envelope_is_blocked(self):
        signed = copy.deepcopy(self.signed)
        signed["science"]["body"]["role"] = "owner"
        with self.assertRaisesRegex(ReviewAdmissionHold, "SCOPE_OR_SCHEMA"):
            self._verify(signed=signed)

    def test_source_producer_identity_cannot_be_silently_changed(self):
        with self.assertRaises(ReviewAdmissionHold):
            verify_authority(signed=self.signed["science"], role="science",
                             subject=self.subject, trusted_public_keys=self.public,
                             source_producer_id="replacement-author")


class FailClosedDependencyTests(unittest.TestCase):
    def test_invalid_identity_types_block(self):
        for bad in (True, -1, "abc", "f" * 63):
            with self.subTest(bad=bad):
                with self.assertRaises(ReviewAdmissionHold):
                    admission_subject(source_sha=SOURCE, candidate_sha=CANDIDATE,
                                      task_id=bad, evidence_sha=EVIDENCE,
                                      source_passage_sha=PASSAGE,
                                      signed_before=106, reviewed_code_head=HEAD)

    def test_no_untrusted_signer_or_browser_action_in_module(self):
        import inspect
        from app_generator.validation import bsa450_detached_review_admission as module
        src = inspect.getsource(module)
        self.assertNotIn("subprocess.", src)
        self.assertNotIn("requests.", src)
        self.assertNotIn("private_key.sign(", src)
        self.assertNotIn("v3_native_release_adapter", src)


if __name__ == "__main__":
    unittest.main()
