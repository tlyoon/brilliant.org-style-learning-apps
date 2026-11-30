"""A41 falsification and restart tests, plus owner-only original-source reproof."""
from copy import deepcopy
from fractions import Fraction as F
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import patch

from app_generator.runtime import v3_incremental_signed_science_progress as progress
from app_generator.runtime import v3_signed_momentum_ranking_explanation_academic_admission as admission
from app_generator.runtime import v3_conservation_derivation_explanation_academic_admission as predecessor
from app_generator.validation import section91_semantic_task_executor as executor
from app_generator.validation import section91_signed_momentum_ranking_explanation_proof as science
from app_generator.validation.full_semantic_proof_queue import plan_full_semantic_proofs
from app_generator.validation.malay_conservation_lexicon import ROOTS, _replace_in_malay
from scripts.check_regression_contract import _automatic_remedy_errors
from scripts import show_bosla_long_horizon as horizon

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "content/chapter-9/section-9-1/package.json"
ORIGIN = {"gitHead": "a" * 40, "proposalSha256": "b" * 64}
CURRENT = {"gitHead": "c" * 40, "proposalSha256": "d" * 64}


def _canonical_task(package: dict, source_sha: str) -> dict:
    queue = plan_full_semantic_proofs(package=package, source_sha256=source_sha)
    task, = (row for row in queue["tasks"] if row["activityId"] == science._ACTIVITY
             and row["kind"] == science._KIND and row["surfacePath"] == science._SURFACE)
    return task


class SignedMomentumRanking(TestCase):
    def setUp(self):
        self.private = Path(self.enterContext(TemporaryDirectory()))
        self.source = self.private / "source.pdf"
        self.source.write_bytes(b"test-only hash sentinel, no PDF content")
        self.source_sha = sha256(self.source.read_bytes()).hexdigest()
        self.candidate = self.private / "candidate.json"
        package = json.loads(PACKAGE.read_bytes())
        self.revised = _replace_in_malay(package, "", [], {root: 0 for root, _, _ in ROOTS})
        self.raw = (json.dumps(self.revised, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        self.assertEqual(sha256(self.raw).hexdigest(), admission._CANDIDATE_SHA)
        self.candidate.write_bytes(self.raw)
        self.enterContext(patch.object(science, "_SOURCE_SHA", self.source_sha))
        self.axioms = self.enterContext(patch.object(science, "_source_axioms",
            return_value={premise: 1 for premise in science._SOURCE_PREMISES}))
        self.extract = self.enterContext(patch.object(science, "extract_pages", return_value=("", "", "")))
        self.anchor = self.enterContext(patch.object(science, "_source_activity_anchors", return_value=[{
            "activityId": science._ACTIVITY, "uniquePagePassageLocated": True,
            "physicalPage": 2, "passageSha256": "e" * 64,
        }]))

    def prove(self):
        return science.independently_prove_signed_momentum_ranking_explanation(
            source_pdf=self.source, candidate_path=self.candidate,
        )

    def test_exact_signed_order_defeats_magnitude_order(self):
        proof = self.prove()
        science.independently_check_signed_momentum_ranking_witness(proof)
        first, second = proof["physics"]["models"]
        heavy, light, reverse = first["signedOrder"]
        self.assertEqual(first["xMomentumByItem"], {heavy: "8", light: "4", reverse: "-16"})
        self.assertEqual(second["xMomentumByItem"], {heavy: "5", light: "1", reverse: "-2"})
        self.assertEqual(first["magnitudeOrder"][0], reverse)
        self.assertEqual(second["magnitudeOrder"][1], reverse)
        self.assertFalse(proof["academicTaskAccepted"])
        for field in ("physics", "itemLabelLocaleSha256"):
            with self.subTest(field=field):
                forged = self.prove()
                forged[field].clear()
                del forged["witnessSha256"]
                forged["witnessSha256"] = science._digest(forged)
                with self.assertRaisesRegex(ValueError, "UNTRUSTED_SIGNED_MOMENTUM_RANKING_WITNESS"):
                    science.independently_check_signed_momentum_ranking_witness(forged)
        with self.assertRaisesRegex(ValueError, "EQUAL_KINETIC_ENERGY_REQUIRED"):
            science._model((F(8), F(2), F(32)), (F(1), F(1), F(-1)))
        with self.assertRaisesRegex(ValueError, "NONZERO_SIGNED_VELOCITIES_REQUIRED"):
            science._model((F(8), F(2), F(32)), (F(1), F(2), F(1, 2)))
        with self.assertRaisesRegex(ValueError, "STRICT_MASS_ORDER_REQUIRED"):
            science._signed_square(dict.fromkeys(first["signedOrder"], F(1)), F(1))

    def test_exact_revised_candidate_locales_roles_and_order(self):
        proof = self.prove()
        canonical = _canonical_task(self.revised, self.source_sha)
        sample = _canonical_task(json.loads(PACKAGE.read_bytes()), self.source_sha)
        self.assertEqual(proof["taskId"], canonical["taskId"])
        self.assertNotEqual(proof["taskId"], sample["taskId"])
        for field in ("prompt", "explanation", "label", "correctOrder"):
            for locale in (("en", "ms", "zh") if field != "correctOrder" else (None,)):
                with self.subTest(field=field, locale=locale):
                    package = deepcopy(self.revised)
                    activity = package["activities"][science._POSITION - 1]
                    if field == "label":
                        activity["interaction"]["items"][2]["label"][locale] = "altered"
                    elif field == "correctOrder":
                        activity["interaction"][field] = proof["physics"]["models"][0]["magnitudeOrder"]
                    else:
                        activity[field][locale] = "altered"
                    raw = json.dumps(package).encode("utf8")
                    self.candidate.write_bytes(raw)
                    with patch.object(science, "_CANDIDATE_SHA", sha256(raw).hexdigest()):
                        with self.assertRaisesRegex(ValueError, "FROZEN_TRILINGUAL|FROZEN_INTERACTION"):
                            self.prove()

    def test_source_digest_premises_and_extraction_rechecked(self):
        with patch.object(science, "_SOURCE_SHA", admission._SOURCE_SHA):
            with self.assertRaisesRegex(ValueError, "SOURCE_BINDING_MISMATCH"):
                self.prove()
            self.extract.assert_not_called()
        self.axioms.return_value = {}
        with self.assertRaisesRegex(ValueError, "MOMENTUM_AND_ENERGY_PREMISES_MISSING"):
            self.prove()
        self.axioms.return_value = {premise: 1 for premise in science._SOURCE_PREMISES}

        def mutate_source(_):
            self.source.write_bytes(b"different source after extraction")
            return ("", "", "")

        self.extract.side_effect = mutate_source
        with self.assertRaisesRegex(ValueError, "SOURCE_DOCUMENT_CHANGED_DURING_PROOF"):
            self.prove()

    def _install_partition(self, ready, activity, bundles):
        folder = self.private / "owner-five-stage-completion" / ready["gitHead"] / ready["proposalSha256"]
        folder.mkdir(parents=True)
        partition = admission._v6_checkpoint(folder / f"{admission._PREFIX}{science._POSITION:02}.json", {
            **ready, "status": "V36_PRIVATE_BOUNDED_ACTIVITY_TASK_EVIDENCE_NOT_ACADEMIC_PASS",
            "sourceV35ReceiptSha256": "6" * 64, "sourceSha256": self.source_sha,
            "candidateSha256": admission._CANDIDATE_SHA, "academicPASS": 0,
            "publicationAuthorized": False, "activity": activity,
        })
        index = [{} for _ in range(18)]
        index[science._POSITION - 1] = {"activityId": science._ACTIVITY, "taskCount": activity["taskCount"],
                                      "signedEvidenceSha256": partition["integritySha256"]}
        v36 = {"integritySha256": ready["proposalSha256"], "signedPartitionHashes": index,
               "sourceV35ReceiptSha256": partition["sourceV35ReceiptSha256"]}
        audit = admission._v6_checkpoint(folder / admission._REGISTRY_RECEIPT, {
            **ready, "status": admission._REGISTRY_STATUS, "publicationAuthorized": False,
            "independentlyPreviouslyAcceptedAcademicTasks": 2,
            "sourceBoundRegistryAudit": {"signedV36Sha256": v36["integritySha256"]},
        })
        bundles[ready["gitHead"]] = (folder, v36, None, self.source, self.candidate)
        return folder, {"gitHead": ready["gitHead"], "independentlyAcceptedAcademicTasks": 2,
                        "signedV36Sha256": v36["integritySha256"], "registryReceiptSha256": audit["integritySha256"]}

    def _admission_fixture(self, wrong_row=False):
        # Use the normal V36 executor. Its signed row has no surfacePath.
        with (patch.object(executor, "_SOURCE_SHA", self.source_sha),
              patch.object(executor, "_source_axioms", return_value={str(i): 1 for i in range(9)}),
              patch.object(executor, "extract_pages", return_value=("", "", "")),
              patch.object(executor, "_source_activity_anchors", return_value=[
                  {"uniquePagePassageLocated": True} for _ in range(18)])):
            result = executor.audit_semantic_backlog(source_pdf=self.source, candidate_path=self.candidate)
        activity = result["activityEvidenceRows"][science._POSITION - 1]
        task = _canonical_task(self.revised, self.source_sha)
        row, = (row for row in activity["evidenceRows"] if row["taskId"] == task["taskId"])
        self.assertNotIn("surfacePath", row)
        if wrong_row:
            row["surfaceSha256"] = "0" * 64
        bundles = {}
        self.folder, audit = self._install_partition(ORIGIN, activity, bundles)
        self._install_partition(CURRENT, activity, bundles)
        self.ready = ORIGIN
        self.frontier = self.private / "long-horizon-development" / admission._FRONTIER
        self.frontier.parent.mkdir()
        self.ids = [f"{i:064x}" for i in range(39)]
        self.enterContext(patch.object(admission, "_SOURCE_SHA", self.source_sha))
        self.bound = self.enterContext(patch.object(admission, "_bound_inputs", side_effect=
            lambda private, ready, *, allow_historical: bundles[ready["gitHead"]]))
        self.enterContext(patch.object(admission, "verify_registry_audit", return_value=audit))
        self.enterContext(patch.object(admission, "read_long_horizon_development", side_effect=lambda _: {
            **self.ready, "sourceSha256": self.source_sha, "candidateSha256": admission._CANDIDATE_SHA,
        }))
        self.prior = self.enterContext(patch.object(admission, "verify_conservation_derivation_explanation_across_git_heads",
            side_effect=lambda *, private: {"currentGitHead": self.ready["gitHead"],
                "independentlyAcceptedAcademicTasks": 39, "fullAcademicTasksStillOpen": 390,
                "acceptedAcademicTaskIds": self.ids, "conservationDerivationExplanationReceiptSha256": "f" * 64,
                "completeAcademicProofGatesStillOpen": 90, "fullAcademicActivityPASS": 0,
                "publicationAuthorized": False}))

    def test_executor_rows_admit_after_interruption_and_reprove_across_heads(self):
        self._admission_fixture()
        with patch.object(admission, "_write_latest", side_effect=OSError("injected interruption")):
            with self.assertRaisesRegex(OSError, "injected interruption"):
                admission.admit_signed_momentum_ranking_explanation(private=self.private)
        receipt = self.folder / admission._RECEIPT
        sealed = receipt.read_bytes()
        self.assertFalse(self.frontier.exists())
        admitted = admission.admit_signed_momentum_ranking_explanation(private=self.private)
        self.assertEqual(receipt.read_bytes(), sealed)
        self.assertEqual(admitted["acceptedAcademicTaskIds"][:-1], self.ids)
        self.assertEqual(admitted["independentlyAcceptedAcademicTasks"], 40)
        self.assertEqual(admitted["fullAcademicTasksStillOpen"], 389)
        self.ready = CURRENT
        self.bound.reset_mock()
        self.prior.reset_mock()
        carried = admission.admit_signed_momentum_ranking_explanation(private=self.private)
        self.assertTrue(carried["carriedAcrossGitHead"])
        self.assertEqual(carried["acceptedAcademicTaskIds"], admitted["acceptedAcademicTaskIds"])
        self.assertEqual([call.kwargs["allow_historical"] for call in self.bound.call_args_list], [True, False])
        self.prior.assert_called_once_with(private=self.private)
        self.anchor.side_effect = [self.anchor.return_value, [
            {**self.anchor.return_value[0], "passageSha256": "0" * 64},
        ]]
        with self.assertRaisesRegex(ValueError, "CHANGED_ACROSS_CODE_HEADS"):
            admission.verify_signed_momentum_ranking_explanation_across_git_heads(private=self.private)
        self.assertEqual(receipt.read_bytes(), sealed)

    def test_wrong_signed_row_cannot_admit(self):
        self._admission_fixture(wrong_row=True)
        with self.assertRaisesRegex(ValueError, "V36_RANKING_EXPLANATION_TASK_NOT_REPROVEN"):
            admission.admit_signed_momentum_ranking_explanation(private=self.private)
        self.assertFalse(self.frontier.exists())
        self.assertFalse((self.folder / admission._RECEIPT).exists())

    def test_horizon_consumes_actual_a41_verifier_contract_and_checks_a40(self):
        self._admission_fixture()
        admitted = admission.admit_signed_momentum_ranking_explanation(private=self.private)
        predecessor_outcome = {
            "gitHead": ORIGIN["gitHead"], "academicProofTasksAccepted": 39,
            "verifiedAcademicProofTaskIds": self.ids,
        }
        self.assertEqual(horizon._verify_signed_momentum_ranking_for_horizon(self.private, predecessor_outcome),
                         admitted)
        for change, code in (
            ({"gitHead": CURRENT["gitHead"]}, "SCIENCE_FRONTIER_NOT_INDEPENDENT"),
            ({"verifiedAcademicProofTaskIds": list(reversed(self.ids))}, "CANNOT_BYPASS_PREDECESSOR_CHAIN"),
        ):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, code):
                horizon._verify_signed_momentum_ranking_for_horizon(self.private, {**predecessor_outcome, **change})

    def test_failed_a41_preserves_independently_verified_a40(self):
        self._admission_fixture()
        self.frontier.write_text("deliberately corrupt test frontier", encoding="utf8")
        self.frontier.with_name(predecessor._FRONTIER).write_text("test A40", encoding="utf8")
        with (patch.object(progress, "read_long_horizon_development", return_value=ORIGIN),
              patch.object(predecessor, "verify_conservation_derivation_explanation_across_git_heads",
                           return_value={**self.prior(private=self.private), "status": "TEST_REVERIFIED",
                                         "newProviderCalls": 0})):
            result = progress.reconcile_independent_science(private=self.private, state={},
                head=ORIGIN["gitHead"], now="2026-11-29T00:00:00+00:00", cycle=1)
        self.assertEqual(result["acceptedCount"], 39)
        self.assertEqual(result["higherFrontiersQuarantined"], [{"count": 40, "class": "ValueError"}])

    def test_active_registry_entry_has_executable_dispatch(self):
        registry = json.loads((ROOT / "docs/recurrence_registry.json").read_bytes())
        entry, = (row for row in registry["incidents"] if row["id"] == "BSA-20261129-327")
        self.assertEqual(_automatic_remedy_errors(entry, entry["id"], ROOT), [])


@skipUnless(os.name == "nt" and os.environ.get("BOSLA_OWNER_ACADEMIC_TESTS") == "1",
            "Original selected Serway PDF and fifteenth signed V36 partition are owner-only")
class OwnerSignedMomentumRanking(TestCase):
    def test_original_serway_and_signed_fifteenth_partition(self):
        private = Path(os.environ["LOCALAPPDATA"]) / "Microvid" / "BoslaV3ReviewYoga6"
        checkpoint = admission.read_long_horizon_development(private)
        ready = {key: checkpoint[key] for key in ("gitHead", "proposalSha256")}
        _, _, _, proof = admission._original_proof(private=private, ready=ready, historical=False)
        science.independently_check_signed_momentum_ranking_witness(proof)
        self.assertFalse(proof["academicTaskAccepted"])
