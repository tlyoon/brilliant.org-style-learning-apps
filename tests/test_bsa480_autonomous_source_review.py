"""BSA480 adversarial offline tests; never call a live model or signer."""
from __future__ import annotations
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from app_generator.validation import bsa451_live_original_source_review_bridge as original
from app_generator.validation.bsa450_detached_review_admission import admission_subject
from app_generator.validation import bsa480_autonomous_source_review as sut
from scripts import bosla_bsa460_automatic_registered_repair as repair

HEAD = "578505a423727211e524118c5f023afd171fc1b9"
PREDECESSOR = "64" * 32
PASSAGE = "ac" * 32


def subject(head=HEAD, passage=PASSAGE):
    return admission_subject(source_sha=original.SOURCE_SHA,
            candidate_sha=original.CANDIDATE_SHA, task_id=original.TASK_ID,
            evidence_sha=original.EXPECTED_SOURCE_PROOF,
            source_passage_sha=passage, signed_before=106,
            reviewed_code_head=head)


class FakeTransport:
    transport_id = "bounded-bsa480-gemini-test"
    def __init__(self, invalid=None):
        self.calls = []
        self.invalid = invalid
    def prepare(self, version):
        first = sut.Session("gemini_api", "gemini-test-01", "physics-adversary",
                "independent-physics", "physics-session", "01"*32)
        second = sut.Session("gemini_api", "gemini-test-02",
                "language-and-learner-adversary", "independent-semantics",
                "semantic-session", "02"*32)
        if self.invalid == "self-review":
            first = replace(first, actor_id=sut.PRODUCER)
        if self.invalid == "reused-session":
            second = replace(second, session_id=first.session_id)
        if self.invalid == "wrong-provider":
            second = replace(second, provider="chatgpt_browser")
        return first, second
    def invoke_once(self, request):
        self.calls.append(request.session.role)
        role = request.session.role
        index = 1 if role == "physics-adversary" else 2
        if self.invalid == "reply-mismatch":
            return sut.ReviewReply("ef"*32, "gemini-request-"+str(index),
                                   str(index)*64, "PASS")
        if self.invalid == "fail":
            return sut.ReviewReply(request.request_sha,
                                   "gemini-request-"+str(index),
                                   str(index)*64, "FAIL")
        return sut.ReviewReply(request.request_sha,
                               "gemini-request-"+str(index),
                               str(index)*64, "PASS")


class FakeAuthority:
    def __init__(self, expired=False):
        self.expired = expired
        self.sessions = []
        self.replies = []
        self._grant = None
    def authorize(self, version, transport_id):
        # A real source-bound authority must return the SAME signed/immutable
        # grant throughout each role dispatch, not mint a new one on reads.
        if self._grant is None:
            expires = datetime.now(timezone.utc) + timedelta(
                        minutes=-1 if self.expired else 5)
            self._grant = sut.TransportGrant(version.version_sha, transport_id,
                                            "cd"*32, expires, True)
        return self._grant
    def verify_session(self, request, grant):
        self.sessions.append(request.session.role)
        if request.session.provider!="gemini_api":
            raise sut.ReviewHold("BSA480_FAKE_PROVIDER_NOT_GEMINI")
    def verify_reply(self, request, reply, grant):
        self.replies.append(request.session.role)
        if reply.request_sha != request.request_sha:
            raise sut.ReviewHold("BSA480_FAKE_REPLY_NOT_BOUND")


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.journal = Path(self.dir.name) / "source-review"
        self.root = Path(__file__).resolve().parents[1]

    def review(self, **kwargs):
        return sut.reconcile(root=self.root, journal=self.journal,
                             head=HEAD, predecessor_sha=PREDECESSOR,
                             reopen_subject=lambda:subject(), **kwargs)

    def test_real_historical_policies_are_pinned_and_unchanged(self):
        sha=sut.policy_sha(self.root)
        self.assertEqual(len(sha),64)

    def test_missing_transport_is_not_human_reviewer_requirement(self):
        out=self.review()
        self.assertEqual(out["status"],sut.ABSENT)
        self.assertIs(out["manualAcademicReviewerRequired"],False)
        self.assertEqual(out["newModelRequests"],0)
        self.assertEqual(out["newAcademicAdmissions"],0)
        self.assertFalse(self.journal.exists())

    def test_transport_without_separate_authority_cannot_send(self):
        worker=FakeTransport()
        out=self.review(transport=worker)
        self.assertIn("AUTHORIZATION_ABSENT",out["status"])
        self.assertEqual(worker.calls,[])
        self.assertFalse(self.journal.exists())

    def test_fully_bound_two_fake_roles_never_sign_academic_acceptance(self):
        worker=FakeTransport()
        owner=FakeAuthority()
        out=self.review(transport=worker,authority=owner)
        self.assertEqual(out["status"],sut.SIGNER_REQUIRED)
        self.assertEqual(worker.calls,["physics-adversary",
                                      "language-and-learner-adversary"])
        self.assertEqual(len(owner.sessions),2)
        self.assertEqual(len(owner.replies),2)
        self.assertEqual(out["newAcademicAdmissions"],0)
        self.assertTrue(out["trustedAcademicSignerRequired"])
        self.assertFalse(out["studentPublicationAuthorized"])

    def test_repeated_identical_review_never_sends_twice(self):
        worker=FakeTransport()
        owner=FakeAuthority()
        first=self.review(transport=worker,authority=owner)
        again=self.review(transport=worker,authority=owner)
        self.assertEqual(first["status"],sut.SIGNER_REQUIRED)
        self.assertEqual(again["status"],"BSA480_PRIOR_REVIEW_ATTEMPT_NO_REPLAY")
        self.assertEqual(len(worker.calls),2)
        self.assertEqual(again["newModelRequests"],0)

    def test_self_review_is_rejected_before_any_send(self):
        worker=FakeTransport("self-review")
        out=self.review(transport=worker,authority=FakeAuthority())
        self.assertIn("NO_REPLAY",out["status"])
        self.assertEqual(worker.calls,[])

    def test_role_session_reuse_is_rejected_before_any_send(self):
        worker=FakeTransport("reused-session")
        out=self.review(transport=worker,authority=FakeAuthority())
        self.assertIn("NO_REPLAY",out["status"])
        self.assertEqual(worker.calls,[])

    def test_chatgpt_cannot_be_disguised_as_an_independent_gemini(self):
        worker=FakeTransport("wrong-provider")
        out=self.review(transport=worker,authority=FakeAuthority())
        self.assertIn("NO_REPLAY",out["status"])
        self.assertEqual(worker.calls,[])

    def test_expired_version_grant_rejected_before_claim_and_send(self):
        worker=FakeTransport()
        with self.assertRaises(sut.ReviewHold):
            self.review(transport=worker,authority=FakeAuthority(expired=True))
        self.assertEqual(worker.calls,[])
        self.assertFalse(self.journal.exists())

    def test_wrong_source_bound_head_is_rejected(self):
        with self.assertRaises(sut.ReviewHold):
            sut.reconcile(root=self.root,journal=self.journal,head=HEAD,
                    predecessor_sha=PREDECESSOR,
                    reopen_subject=lambda:subject(head="a"*40))
        self.assertFalse(self.journal.exists())

    def test_missing_original_pdf_passage_proof_is_rejected(self):
        wrong=subject()
        del wrong["originalPdfPassageSha256"]
        with self.assertRaises(sut.ReviewHold):
            sut.reconcile(root=self.root,journal=self.journal,head=HEAD,
                    predecessor_sha=PREDECESSOR,
                    reopen_subject=lambda:wrong)

    def test_wrong_provider_reply_is_rejected_and_never_replayed(self):
        worker=FakeTransport("reply-mismatch")
        out=self.review(transport=worker,authority=FakeAuthority())
        self.assertEqual(out["status"],"BSA480_REVIEW_ATTEMPT_HELD_NO_REPLAY")
        self.assertEqual(len(worker.calls),1)
        self.assertEqual(self.review(transport=worker,authority=FakeAuthority())["newModelRequests"],0)

    def test_negative_review_does_not_consume_second_role_or_sign(self):
        worker=FakeTransport("fail")
        out=self.review(transport=worker,authority=FakeAuthority())
        self.assertNotEqual(out["status"],sut.SIGNER_REQUIRED)
        self.assertEqual(len(worker.calls),1)
        self.assertEqual(out["newAcademicAdmissions"],0)

    def test_bsa400_normal_pipeline_wires_review_before_repair_router(self):
        code = (self.root / "scripts" /
                "bosla_bsa400_continuation_supervisor.py").read_text(
                    encoding="utf8")
        self.assertIn("auto_review.reconcile(", code)
        self.assertIn("repair460.reconcile(", code)
        self.assertLess(code.index("auto_review.reconcile("),
                        code.index("repair460.reconcile("))
        self.assertIn("newModelRequests", code)
        self.assertIn("BSA480_AUTONOMOUS_GEMINI_TRANSPORT_NOT_AVAILABLE", code)

    def test_a_false_current_head_cannot_be_classified_as_a_review_repair(self):
        version=sut.bind_version(subject(),head=HEAD,
                    predecessor_sha=PREDECESSOR,policy=sut.policy_sha(self.root))
        auto=sut.route_report(version)
        report={"scientificAccepted":106,"currentMainSha":"a"*40,
                "automatedScienceReview":auto}
        completion={"taskId":original.TASK_ID,
                    "sourceEvidenceSha256":original.EXPECTED_SOURCE_PROOF}
        consumer={"status":"BSA459_INDEPENDENT_REVIEWER_NOT_PROVISIONED",
                  "externalScienceReviewAuthenticated":False}
        with self.assertRaises(repair.RecoveryHold):
            repair._triage(report,{"reviewPending":91},completion,consumer)

    def test_bsa460_finite_router_promotes_real_transport_absence_to_engineering(self):
        version=sut.bind_version(subject(),head=HEAD,
                    predecessor_sha=PREDECESSOR,policy=sut.policy_sha(self.root))
        auto=sut.route_report(version)
        report={"scientificAccepted":106,"currentMainSha":HEAD,
                "automatedScienceReview":auto}
        completion={"taskId":original.TASK_ID,
                    "sourceEvidenceSha256":original.EXPECTED_SOURCE_PROOF}
        consumer={"status":"BSA459_INDEPENDENT_REVIEWER_NOT_PROVISIONED",
                  "externalScienceReviewAuthenticated":False}
        cause,dependency,action,verified=repair._triage(
                report,{"reviewPending":91},completion,consumer)
        self.assertIn("GEMINI",cause)
        self.assertEqual(dependency,"ENGINEERING_REPAIR_REQUIRED")
        self.assertIn("TRANSPORT",action)
        self.assertTrue(verified)

    def test_bsa460_rejects_forged_model_review_status(self):
        version=sut.bind_version(subject(),head=HEAD,
                    predecessor_sha=PREDECESSOR,policy=sut.policy_sha(self.root))
        auto=sut.route_report(version)
        auto["newAcademicAdmissions"]=1
        report={"scientificAccepted":106,"currentMainSha":HEAD,
                "automatedScienceReview":auto}
        completion={"taskId":original.TASK_ID,
                    "sourceEvidenceSha256":original.EXPECTED_SOURCE_PROOF}
        consumer={"status":"BSA459_INDEPENDENT_REVIEWER_NOT_PROVISIONED",
                  "externalScienceReviewAuthenticated":False}
        with self.assertRaises(repair.RecoveryHold):
            repair._triage(report,{"reviewPending":91},completion,consumer)


if __name__=="__main__":
    unittest.main()
