"""BSA463 adversarial owner-action handoff; never self-provision science review."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from scripts import bosla_bsa463_external_authority_handoff as stage


class BSA463Tests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.packet = self.root / "review-request.json"
        self.state = self.root / "BoslaBSA463"
        self.subject = dict(schemaVersion=1, signedBefore=106,
            signedAfterRequested=107, publicationAuthorized=False,
            sourceSha256="a"*64, candidateSha256="b"*64,
            canonicalTaskId="c"*64, sourceProofEvidenceSha256="d"*64,
            originalPdfPassageSha256="e"*64, reviewedCodeHead="f"*40)
        request = dict(kind="BSA461_UNADMITTED_PRIVATE_A107_EXTERNAL_REVIEW_REQUEST",
            subject=self.subject, producer="bsa415-noncodex-browser",
            newAcademicAdmissions=0, studentPublicationAuthorized=False,
            modelOrReviewerApprovalClaimed=False)
        self.packet.write_text(json.dumps(request))
        self.digest = hashlib.sha256(self.packet.read_bytes()).hexdigest()

    def prepare(self, **overrides):
        args = dict(state_dir=self.state, request_path=self.packet,
            request_sha256=self.digest, subject=self.subject,
            source_producer_id="bsa415-noncodex-browser",
            reviewer_provisioned=False)
        args.update(overrides)
        return stage.prepare(**args)

    def test_create_once_repeat_without_rewrite(self):
        first = self.prepare()
        p = Path(first["authorityHandoffPath"])
        mtime = p.stat().st_mtime_ns
        second = self.prepare()
        self.assertTrue(first["newAuthorityHandoffCreated"])
        self.assertFalse(second["newAuthorityHandoffCreated"])
        self.assertTrue(second["sameAuthorityDependencyNotReplayed"])
        self.assertEqual(first["authorityHandoffSha256"], second["authorityHandoffSha256"])
        self.assertEqual(mtime, p.stat().st_mtime_ns)
        self.assertEqual(len(list(self.state.glob("authority-handoff-*.json"))), 1)

    def test_no_authority_or_private_leakage(self):
        p = Path(self.prepare()["authorityHandoffPath"])
        data = json.loads(p.read_text())
        for field in ("externalDeliveryPerformed", "reviewerIdentityGenerated",
                      "reviewerApprovalClaimed", "privateSignerCreatedOrUsed",
                      "reviewerKeyIncluded", "privateCredentialsIncluded",
                      "sourceTextIncluded", "studentPublicationAuthorized"):
            self.assertFalse(data[field], field)
        self.assertEqual(data["newAcademicAdmissions"], 0)
        self.assertIn("OWNER_APPROVED_EXACT_HEAD", data["reviewerOnboardingRoute"])
        self.assertEqual(data["reviewerMustDifferFromSourceProducer"],
                         "bsa415-noncodex-browser")
        self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),
                         self.prepare()["authorityHandoffSha256"])

    def test_unsafe_source_request_rejected(self):
        self.packet.write_text('{"modelOrReviewerApprovalClaimed":true}')
        with self.assertRaisesRegex(stage.AuthorityHandoffHold, "HASH_MISMATCH"):
            self.prepare()

    def test_self_review_or_fake_actor_not_provisioned(self):
        for producer in ("someone", "", "science-reviewer"):
            with self.subTest(producer=producer):
                with self.assertRaisesRegex(stage.AuthorityHandoffHold, "PRODUCER"):
                    self.prepare(source_producer_id=producer)
        with self.assertRaisesRegex(stage.AuthorityHandoffHold, "NOT_ABSENT"):
            self.prepare(reviewer_provisioned=True)

    def test_spoofed_science_progress_and_source_rejected(self):
        for field, bad in (("signedBefore", 107),
                           ("canonicalTaskId", "bad"),
                           ("publicationAuthorized", True),
                           ("reviewedCodeHead", "1"*64)):
            changed = {**self.subject, field: bad}
            with self.subTest(field=field):
                with self.assertRaises(stage.AuthorityHandoffHold):
                    self.prepare(subject=changed)

    def test_request_with_forged_approval_rejected_even_with_correct_hash(self):
        data = json.loads(self.packet.read_text())
        data["modelOrReviewerApprovalClaimed"] = True
        self.packet.write_text(json.dumps(data))
        self.digest = hashlib.sha256(self.packet.read_bytes()).hexdigest()
        with self.assertRaisesRegex(stage.AuthorityHandoffHold, "NOT_SOURCE_BOUND"):
            self.prepare()

    def test_tamper_existing_handoff_fails_closed(self):
        p = Path(self.prepare()["authorityHandoffPath"])
        p.write_text('{"approved":true}')
        with self.assertRaisesRegex(stage.AuthorityHandoffHold, "TAMPERED"):
            self.prepare()

    def test_symlink_handoff_directory_rejected(self):
        try:
            self.state.symlink_to(self.root, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("OS does not permit symlinks")
        with self.assertRaisesRegex(stage.AuthorityHandoffHold, "UNSAFE_PRIVATE"):
            self.prepare()

    def test_reviewer_request_is_not_replaced_on_rerun(self):
        self.prepare()
        self.assertEqual(hashlib.sha256(self.packet.read_bytes()).hexdigest(), self.digest)

    def test_registered_normal_path_wiring(self):
        root = Path(__file__).resolve().parents[1]
        bridge = (root / "scripts" /
                  "bosla_bsa461_independent_review_and_author_bridge.py").read_text()
        controller = (root / "scripts" /
                      "bosla_bsa400_continuation_supervisor.py").read_text()
        self.assertIn("handoff = authority.prepare(", bridge)
        self.assertIn("provision.reconcile(", controller)
        self.assertIn("automaticAuthorityRecovery", bridge)
        self.assertNotIn("create_reviewer_private_key", bridge)
        self.assertNotIn("owner_sign_once(", bridge)


    def signer(self, **overrides):
        args = dict(state_dir=self.state, source_sha=self.subject["sourceSha256"],
            candidate_sha=self.subject["candidateSha256"],
            task_id=self.subject["canonicalTaskId"],
            proof_sha=self.subject["sourceProofEvidenceSha256"],
            current_main_sha=self.subject["reviewedCodeHead"],
            producer_id="bsa415-noncodex-browser",
            consumer_result=dict(
                status="BSA459_AUTHENTIC_SCIENCE_REVIEW_READY_FOR_SEPARATE_SIGN_ONCE",
                externalScienceReviewAuthenticated=True,
                verifiedScientificAcceptedBefore=106,
                canonicalTaskId=self.subject["canonicalTaskId"],
                verifiedExternalActorId="independent-actor",
                authenticatedReviewEvidenceSha256="8"*64,
                newAcademicAdmissions=0, studentPublicationAuthorized=False),
            trust_roster=dict(ownerProvisioned=True,
                separatePrivateSignerRequired=True,
                sourceProducerId="bsa415-noncodex-browser",
                sourceSha256=self.subject["sourceSha256"],
                candidateSha256=self.subject["candidateSha256"],
                reviewedCodeHead=self.subject["reviewedCodeHead"],
                scienceReviewerPublicKeys={"independent-actor": "9"*64}))
        args.update(overrides)
        return stage.prepare_signer(**args)

    def test_authenticated_review_signer_handoff_exact_once(self):
        first = self.signer()
        path = Path(first["signerHandoffPath"])
        original_time = path.stat().st_mtime_ns
        second = self.signer()
        self.assertTrue(first["newSignerHandoffCreated"])
        self.assertFalse(second["newSignerHandoffCreated"])
        self.assertTrue(second["sameSignerDependencyNotReplayed"])
        self.assertEqual(path.stat().st_mtime_ns, original_time)
        obj = json.loads(path.read_text())
        self.assertEqual(obj["signedBefore"], 106)
        self.assertFalse(obj["ownerSignatureCreated"])
        self.assertFalse(obj["privateKeyIncluded"])
        self.assertFalse(obj["studentPublicationAuthorized"])

    def test_forged_authenticated_review_flag_does_not_route_signer(self):
        base = dict(status="BSA459_AUTHENTIC_SCIENCE_REVIEW_READY_FOR_SEPARATE_SIGN_ONCE",
            externalScienceReviewAuthenticated=False,
            verifiedScientificAcceptedBefore=106,
            canonicalTaskId=self.subject["canonicalTaskId"],
            verifiedExternalActorId="independent-actor",
            authenticatedReviewEvidenceSha256="8"*64,
            newAcademicAdmissions=0, studentPublicationAuthorized=False)
        with self.assertRaisesRegex(stage.AuthorityHandoffHold, "NOT_AUTHENTICATED"):
            self.signer(consumer_result=base)
        self.assertFalse(self.state.exists())

    def test_signer_authority_cannot_come_from_source_producer(self):
        with self.assertRaisesRegex(stage.AuthorityHandoffHold, "UNTRUSTED"):
            self.signer(trust_roster=dict(ownerProvisioned=True,
                separatePrivateSignerRequired=True,
                sourceProducerId="bsa415-noncodex-browser",
                sourceSha256=self.subject["sourceSha256"],
                candidateSha256=self.subject["candidateSha256"],
                reviewedCodeHead=self.subject["reviewedCodeHead"],
                scienceReviewerPublicKeys={"bsa415-noncodex-browser": "9"*64}))
        self.assertFalse(self.state.exists())

    def test_signer_handoff_tamper_is_a_hold(self):
        p = Path(self.signer()["signerHandoffPath"])
        p.write_text('{"privateKeyIncluded":true}')
        with self.assertRaisesRegex(stage.AuthorityHandoffHold, "TAMPERED_SIGNER"):
            self.signer()

    def test_signer_review_evidence_change_produces_distinct_request(self):
        earlier = self.signer()
        base = dict(status="BSA459_AUTHENTIC_SCIENCE_REVIEW_READY_FOR_SEPARATE_SIGN_ONCE",
            externalScienceReviewAuthenticated=True, verifiedScientificAcceptedBefore=106,
            canonicalTaskId=self.subject["canonicalTaskId"],
            verifiedExternalActorId="independent-actor",
            authenticatedReviewEvidenceSha256="a"*64,
            newAcademicAdmissions=0, studentPublicationAuthorized=False)
        later = self.signer(consumer_result=base)
        self.assertNotEqual(earlier["signerHandoffSha256"], later["signerHandoffSha256"])
        self.assertTrue(later["newSignerHandoffCreated"])


if __name__ == "__main__":
    unittest.main()
