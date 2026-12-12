"""BSA464 fault injection: prior no-human decisions must reach live BSA400."""
from __future__ import annotations

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from app_generator.validation.bsa450_detached_review_admission import admission_subject
from app_generator.validation import bsa464_autonomous_science_review_route as route

ROOT = Path(__file__).resolve().parents[1]
MAIN = "d" * 40


def trusted_subject() -> dict:
    from app_generator.validation import bsa451_live_original_source_review_bridge as prior
    return admission_subject(
        source_sha=prior.SOURCE_SHA, candidate_sha=prior.CANDIDATE_SHA,
        task_id=prior.TASK_ID, evidence_sha=prior.EXPECTED_SOURCE_PROOF,
        source_passage_sha="a" * 64,
        signed_before=106, reviewed_code_head=MAIN)


class BSA464AutonomousReviewTests(unittest.TestCase):
    def setUp(self):
        self.subject = trusted_subject()
        self.roster = {"ownerProvisioned": False,
                       "scienceReviewerPublicKeys": {},
                       "reviewedCodeHead": None}

    def review(self, root: Path = ROOT) -> dict:
        return route.select(
            root=root, subject=self.subject,
            reviewer_roster=self.roster, protected_main=MAIN)

    def test_historical_no_manual_review_route_reachable(self):
        out = self.review()
        self.assertEqual(out["status"], route.STATUS)
        self.assertFalse(out["manualAcademicReviewerRequired"])
        self.assertEqual(out["expectedReviewerRoles"],
                         ["physics_adversary", "multilingual_semantics_adversary"])
        self.assertEqual(out["historicOwnerDecision"], "0024")
        self.assertEqual(out["historicGeminiDecisions"], ["0038", "0039"])
        self.assertEqual(out["nextAuthorizedAction"], route.NEXT_ACTION)
        self.assertEqual(out["subjectTaskId"], self.subject["canonicalTaskId"])
        self.assertNotIn("PROVISION_REAL_HUMAN", str(out))

    def test_no_fake_gemini_qa_or_paid_original_review_or_signing(self):
        out = self.review()
        self.assertEqual(out["actualModelReviewerSessions"], 0)
        self.assertEqual(out["actualIndependentReviewerReceipts"], 0)
        self.assertEqual(out["newModelRequests"], 0)
        self.assertFalse(out["nativePaidApiAuthorizedForA107"])
        self.assertTrue(out["generatedOnlyV3ApiNotSourceReviewForA107"])
        self.assertTrue(out["sourcePdfMustBeIndependentlyChecked"])
        self.assertFalse(out["interactiveDesktopTakeoverAuthorized"])
        self.assertFalse(out["automatedSigningGrantedByThisPlanner"])
        self.assertEqual(out["newAcademicAdmissions"], 0)
        self.assertFalse(out["studentPublicationAuthorized"])

    def test_forged_source_and_task_rejected(self):
        for field, changed in (
            ("sourceSha256", "1" * 64),
            ("candidateSha256", "2" * 64),
            ("canonicalTaskId", "3" * 64),
            ("sourceProofEvidenceSha256", "4" * 64),
            ("originalPdfPassageSha256", "bad"),
            ("signedBefore", 107),
            ("signedBefore", True),
            ("signedAfterRequested", 106),
            ("reviewedCodeHead", "f" * 40),
            ("publicationAuthorized", True),
        ):
            with self.subTest(field=field, changed=changed):
                self.subject[field] = changed
                with self.assertRaisesRegex(route.AutonomousReviewHold,
                                            "UNTRUSTED_ORIGINAL_A107"):
                    self.review()
                self.subject = trusted_subject()

    def test_untrusted_git_head_and_no_reviewer_provenance(self):
        with self.assertRaisesRegex(route.AutonomousReviewHold, "UNTRUSTED_ORIGINAL"):
            route.select(
                root=ROOT, subject=self.subject,
                reviewer_roster=self.roster, protected_main="z" * 40)
        for key in ({"ownerProvisioned": True,
                     "scienceReviewerPublicKeys": {},
                     "reviewedCodeHead": None},
                    {"ownerProvisioned": False,
                     "scienceReviewerPublicKeys": {"fake": "1"*64},
                     "reviewedCodeHead": None}):
            with self.subTest(key=key):
                with self.assertRaisesRegex(route.AutonomousReviewHold, "UNPROVISIONED"):
                    route.select(root=ROOT, subject=self.subject,
                                 reviewer_roster=key, protected_main=MAIN)

    def fixture_policy(self) -> tuple[TemporaryDirectory, Path]:
        temp = TemporaryDirectory()
        root = Path(temp.name)
        for relative in (*route._POLICIES, route._PAID_CHARTER):
            dest = root / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes((ROOT / relative).read_bytes())
        return temp, root

    def test_missing_or_changed_no_human_decision_is_held(self):
        temp, root = self.fixture_policy()
        self.addCleanup(temp.cleanup)
        name = root / "docs/decisions/0024-autonomous-ai-academic-review.md"
        name.unlink()
        with self.assertRaisesRegex(route.AutonomousReviewHold, "MISSING_HISTORICAL"):
            self.review(root)
        name.write_text("fake no human PASS", encoding="utf8")
        with self.assertRaisesRegex(route.AutonomousReviewHold, "HISTORICAL"):
            self.review(root)

    def test_legacy_paid_charter_cannot_authorize_section91_or_dell(self):
        temp, root = self.fixture_policy()
        self.addCleanup(temp.cleanup)
        name = root / route._PAID_CHARTER
        data = json.loads(name.read_text())
        data["allowedSectionsForOriginalReviews"].append("section-9-1")
        name.write_text(json.dumps(data), encoding="utf8")
        with self.assertRaisesRegex(route.AutonomousReviewHold,
                                    "A107_PAID_PROVIDER_NOT_AUTHORIZED"):
            self.review(root)

    def test_not_an_invitation_to_send_or_generate_keys(self):
        from scripts import bosla_bsa461_independent_review_and_author_bridge as bridge
        from scripts import bosla_bsa400_continuation_supervisor as controller
        bridge_source = Path(bridge.__file__).read_text(encoding="utf8")
        controller_source = Path(controller.__file__).read_text(encoding="utf8")
        self.assertIn("auto_review.select(", bridge_source)
        self.assertIn('"automaticScienceReview": automated', bridge_source)
        self.assertIn('"manualAcademicReviewerRequired": False', bridge_source)
        self.assertIn('"nextAction": automated["nextAuthorizedAction"]', bridge_source)
        self.assertIn('"BSA464_AUTOMATED_SCIENCE_REVIEW_TRANSPORT_HELD"',
                      controller_source)
        self.assertIn('automatic["nextAuthorizedAction"]', controller_source)
        # The original signed-review path and its signer boundary survive.
        self.assertIn("authority.prepare_signer(", bridge_source)
        self.assertIn("authority.prepare(", bridge_source)
        self.assertFalse(hasattr(route, "call_gemini"))
        self.assertFalse(hasattr(route, "create_reviewer_private_key"))
        self.assertFalse(hasattr(route, "sign_owner"))


if __name__ == "__main__":
    unittest.main()
