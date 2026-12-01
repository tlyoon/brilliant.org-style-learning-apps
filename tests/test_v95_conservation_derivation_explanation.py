"""A40 physics, exact candidate binding, and isolated admission fault tests."""
from copy import deepcopy
from fractions import Fraction as F
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import patch

from app_generator.runtime import v3_conservation_derivation_explanation_academic_admission as a
from app_generator.runtime import v3_contrast_explanation_academic_admission as predecessor
from app_generator.runtime import v3_momentum_properties_explanation_academic_admission as isolated
from app_generator.validation import section91_conservation_derivation_explanation_proof as p
from app_generator.validation.full_semantic_proof_queue import plan_full_semantic_proofs
from app_generator.validation.malay_conservation_lexicon import ROOTS, _replace_in_malay

PACKAGE = Path("content/chapter-9/section-9-1/package.json")
ORIGIN = {"gitHead": "a" * 40, "proposalSha256": "b" * 64}
CURRENT = {"gitHead": "c" * 40, "proposalSha256": "d" * 64}


def _revised_candidate() -> bytes:
    package = json.loads(PACKAGE.read_bytes())
    revised = _replace_in_malay(package, "", [], {root: 0 for root, _, _ in ROOTS})
    return (json.dumps(revised, ensure_ascii=False, indent=2) + "\n").encode("utf8")


def _canonical_task(package: dict) -> dict:
    tasks = plan_full_semantic_proofs(package=package, source_sha256=a._SOURCE_SHA)["tasks"]
    task, = (row for row in tasks if row["activityId"] == p._ACTIVITY
             and row["kind"] == p._KIND and row["surfacePath"] == p._SURFACE)
    return task


class ConservationDerivation(TestCase):
    def setUp(self):
        self.private = Path(self.enterContext(TemporaryDirectory()))
        self.source = self.private / "source.pdf"
        self.source.write_bytes(b"test-only byte sentinel; no PDF or passages")
        self.source_sha = sha256(self.source.read_bytes()).hexdigest()
        self.candidate = self.private / "candidate.json"
        self.candidate.write_bytes(_revised_candidate())
        self.assertEqual(sha256(self.candidate.read_bytes()).hexdigest(), a._CANDIDATE_SHA)
        self.enterContext(patch.object(p, "_SOURCE_SHA", self.source_sha))
        self.axioms = self.enterContext(patch.object(p, "_source_axioms", return_value=p._PREMISES.copy()))
        self.extract = self.enterContext(patch.object(p, "extract_pages", return_value=("", "", "")))
        self.anchor = self.enterContext(patch.object(p, "_source_activity_anchors", return_value=[{
            "activityId": p._ACTIVITY, "uniquePagePassageLocated": True,
            "physicalPage": 2, "passageSha256": "e" * 64,
        }]))
        self.prove = lambda: p.independently_prove_conservation_derivation_explanation(
            source_pdf=self.source, candidate_path=self.candidate,
        )

    def test_exact_isolated_models_and_falsification(self):
        proof = self.prove()
        self.assertFalse(proof["academicTaskAccepted"])
        p.independently_check_conservation_derivation_witness(proof)
        physics = proof["physics"]
        self.assertEqual(physics["generalVectorRate"]["systemRate"], [0, 1, 1])
        first, second = physics["isolatedModels"]
        self.assertEqual(first["systemMomentumAfter"], ["-13", "24"])
        self.assertEqual(first["particleMomentumChanges"], [["3/2", "-1"], ["-3/2", "1"]])
        self.assertEqual(second["particleMomentumChanges"], [["-3/8", "5/4"], ["3/8", "-5/4"]])
        self.assertEqual(physics["zeroInteractionControl"]["particleMomentumChanges"], [["0", "0"], ["0", "0"]])
        self.assertEqual(physics["externalForceCountermodel"]["systemMomentumAfter"], ["-12", "47/2"])
        bogus = deepcopy(proof)
        bogus["physics"]["isolatedModels"][0]["particleMomentumChanges"][1][0] = "3/2"
        del bogus["witnessSha256"]
        bogus["witnessSha256"] = p._digest(bogus)
        with self.assertRaisesRegex(ValueError, "UNTRUSTED_CONSERVATION_DERIVATION_WITNESS"):
            p.independently_check_conservation_derivation_witness(bogus)
        with self.assertRaisesRegex(ValueError, "EXACT_MASSES_TIME"):
            zero = (F(0), F(0))
            p._evolve((F(-1), F(1)), (zero, zero), zero, (zero, zero), F(1))

    def test_exact_revised_locale_and_canonical_row(self):
        proof = self.prove()
        revised = _canonical_task(json.loads(self.candidate.read_bytes()))
        self.assertNotEqual(revised["taskId"], _canonical_task(json.loads(PACKAGE.read_bytes()))["taskId"])
        self.assertEqual(proof["surfaceSha256"], revised["surfaceSha256"])
        for locale in ("en", "ms", "zh"):
            with self.subTest(locale=locale):
                package = json.loads(_revised_candidate())
                package["activities"][13]["explanation"][locale] += " altered"
                raw = json.dumps(package).encode()
                self.candidate.write_bytes(raw)
                # Deliberately update the fixture byte pin to target the locale gate.
                with (patch.object(p, "_CANDIDATE_SHA", sha256(raw).hexdigest()),
                      self.assertRaisesRegex(ValueError, "FROZEN_EXPLANATION_OR_PROMPT_CHANGED")):
                    self.prove()

    def test_original_source_required_before_and_after_extraction(self):
        with patch.object(p, "_SOURCE_SHA", a._SOURCE_SHA):
            with self.assertRaisesRegex(ValueError, "SOURCE_BINDING_MISMATCH"):
                self.prove()
            self.extract.assert_not_called()

        self.axioms.return_value = {}
        with self.assertRaisesRegex(ValueError, "ORIGINAL_NEWTON_CONSERVATION_PREMISES_MISSING"):
            self.prove()
        self.axioms.return_value = p._PREMISES

        def mutate_source(_):
            self.source.write_bytes(b"source changed during extraction")
            return ("", "", "")

        self.extract.side_effect = mutate_source
        with self.assertRaisesRegex(ValueError, "SOURCE_DOCUMENT_CHANGED_DURING_PROOF"):
            self.prove()

    def _install_signed_fixture(self, ready: dict, *, wrong_row: bool = False) -> tuple[Path, dict]:
        folder = self.private / "owner-five-stage-completion" / ready["gitHead"] / ready["proposalSha256"]
        folder.mkdir(parents=True)
        task = _canonical_task(json.loads(self.candidate.read_bytes()))
        row = {"taskId": task["taskId"], "kind": task["kind"],
               "surfaceSha256": "0" * 64 if wrong_row else task["surfaceSha256"],
               "status": "BOUNDED_SUPPORT_ONLY_REVIEW_REQUIRED"}
        part = a._v6_checkpoint(folder / "V36_PARTITION_14.json", {
            **ready, "status": "V36_PRIVATE_BOUNDED_ACTIVITY_TASK_EVIDENCE_NOT_ACADEMIC_PASS",
            "sourceV35ReceiptSha256": "6" * 64, "sourceSha256": a._SOURCE_SHA,
            "candidateSha256": a._CANDIDATE_SHA, "academicPASS": 0, "publicationAuthorized": False,
            "activity": {"activityId": p._ACTIVITY, "activitySha256": task["activitySha256"],
                         "evidenceRows": [row], "taskCount": 1, "completeAcademicPASS": False},
        })
        index = [{} for _ in range(18)]
        index[13] = {"activityId": p._ACTIVITY, "taskCount": 1, "signedEvidenceSha256": part["integritySha256"]}
        v36 = {"integritySha256": ready["proposalSha256"], "signedPartitionHashes": index,
               "sourceV35ReceiptSha256": part["sourceV35ReceiptSha256"]}
        audit = a._v6_checkpoint(folder / a._REGISTRY_RECEIPT, {
            **ready, "status": a._REGISTRY_STATUS, "publicationAuthorized": False,
            "independentlyPreviouslyAcceptedAcademicTasks": 2,
            "sourceBoundRegistryAudit": {"signedV36Sha256": v36["integritySha256"]},
        })
        self.bundles[ready["gitHead"]] = (folder, v36, None, self.source, self.candidate)
        return folder, {
            "gitHead": ready["gitHead"], "independentlyAcceptedAcademicTasks": 2,
            "signedV36Sha256": v36["integritySha256"], "registryReceiptSha256": audit["integritySha256"],
        }

    def _admission_fixture(self, *, wrong_row=False):
        self.bundles = {}
        self.enterContext(patch.object(a, "_SOURCE_SHA", self.source_sha))
        self.folder, audit = self._install_signed_fixture(ORIGIN, wrong_row=wrong_row)
        self._install_signed_fixture(CURRENT)
        self.ready = ORIGIN
        self.prior_ids = [f"{i:064x}" for i in range(38)]
        self.frontier = self.private / "long-horizon-development" / a._FRONTIER
        self.frontier.parent.mkdir()
        self.bound_inputs = self.enterContext(patch.object(a, "_bound_inputs",
            side_effect=lambda private, ready, *, allow_historical: self.bundles[ready["gitHead"]]))
        self.enterContext(patch.object(a, "read_long_horizon_development", side_effect=lambda _: {
            **self.ready, "sourceSha256": a._SOURCE_SHA, "candidateSha256": a._CANDIDATE_SHA,
        }))
        self.enterContext(patch.object(a, "verify_registry_audit", return_value=audit))
        self.prior = self.enterContext(patch.object(a, "verify_contrast_explanation_across_git_heads",
            side_effect=lambda *, private: {"currentGitHead": self.ready["gitHead"],
                "independentlyAcceptedAcademicTasks": 38, "fullAcademicTasksStillOpen": 391,
                "acceptedAcademicTaskIds": self.prior_ids, "completeAcademicProofGatesStillOpen": 90,
                "fullAcademicActivityPASS": 0, "publicationAuthorized": False,
                "contrastExplanationReceiptSha256": "f" * 64}))

    def test_signed_partition_mismatch_never_creates_receipt(self):
        self._admission_fixture(wrong_row=True)
        with self.assertRaisesRegex(ValueError, "SIGNED_CONSERVATION_EXPLANATION_TASK_NOT_REPROVEN"):
            a.admit_conservation_derivation_explanation(private=self.private)
        self.assertFalse((self.folder / a._RECEIPT).exists())
        self.assertFalse(self.frontier.exists())

    def test_a39_misclassification_blocks_admission_and_leaves_receipts_intact(self):
        frontier = self.private / "long-horizon-development" / isolated._FRONTIER
        frontier.parent.mkdir()
        historical_bytes = b"synthetic untouched historical receipt sentinel"
        frontier.write_bytes(historical_bytes)
        with (self.assertRaisesRegex(ValueError, isolated._ISOLATION_REASON),
              patch.object(isolated, "_v6_checkpoint") as seal):
            isolated.admit_momentum_properties_explanation(private=self.private)
        seal.assert_not_called()
        with self.assertRaisesRegex(ValueError, isolated._ISOLATION_REASON):
            isolated.verify_momentum_properties_explanation_across_git_heads(private=self.private)
        self.assertEqual(frontier.read_bytes(), historical_bytes)

    def test_restart_reopens_origin_and_current_without_resigning(self):
        self._admission_fixture()
        with patch.object(a, "_write_latest", side_effect=OSError("simulated interrupted frontier write")):
            with self.assertRaises(OSError):
                a.admit_conservation_derivation_explanation(private=self.private)
        self.assertFalse(self.frontier.exists())
        receipt_path = self.folder / a._RECEIPT
        receipt_bytes = receipt_path.read_bytes()
        admitted = a.admit_conservation_derivation_explanation(private=self.private)
        self.assertEqual(admitted["independentlyAcceptedAcademicTasks"], 39)
        self.assertEqual(admitted["completeAcademicProofGatesStillOpen"], 90)
        self.assertEqual(len(set(admitted["acceptedAcademicTaskIds"])), 39)
        self.ready = CURRENT
        self.bound_inputs.reset_mock()
        self.prior.reset_mock()
        self.assertTrue(a.admit_conservation_derivation_explanation(private=self.private)["carriedAcrossGitHead"])
        self.assertEqual([(call.args[1], call.kwargs["allow_historical"]) for call in self.bound_inputs.call_args_list],
                         [(ORIGIN, True), (CURRENT, False)])
        self.prior.assert_called_once_with(private=self.private)
        self.assertEqual(receipt_bytes, receipt_path.read_bytes())
        self.assertFalse((self.bundles[CURRENT["gitHead"]][0] / a._RECEIPT).exists())

        # Current source evidence differs while the original receipt still matches.
        self.anchor.side_effect = [self.anchor.return_value,
                                   [{**self.anchor.return_value[0], "passageSha256": "a" * 64}]]
        with self.assertRaisesRegex(ValueError, "CHANGED_ACROSS_CODE_HEADS"):
            a.verify_conservation_derivation_explanation_across_git_heads(private=self.private)

    def test_resealed_model_claim_or_duplicate_is_rejected(self):
        self._admission_fixture()
        proof = self.prove()
        self.prior_ids[-1] = proof["taskId"]
        with self.assertRaisesRegex(ValueError, "DUPLICATE_ACADEMIC_TASK"):
            a.admit_conservation_derivation_explanation(private=self.private)
        self.prior_ids[-1] = f"{37:064x}"
        a.admit_conservation_derivation_explanation(private=self.private)
        receipt_path = self.folder / a._RECEIPT
        receipt = json.loads(receipt_path.read_text("utf8"))
        del receipt["integritySha256"]
        receipt["newScientificProof"]["academicTaskAccepted"] = True
        receipt["integritySha256"] = p._digest(receipt)
        receipt_path.write_text(json.dumps(receipt), encoding="utf8")
        with self.assertRaisesRegex(ValueError, "CONSERVATION_EXPLANATION_RECEIPT_TAMPERED"):
            a.verify_conservation_derivation_explanation_across_git_heads(private=self.private)

    def test_predecessor_checks_prior_chain_once_per_read(self):
        task_id = "8" * 64
        model = {"taskId": task_id}
        ids = [f"{i:064x}" for i in range(37)]
        checkpoint = {**CURRENT, "sourceSha256": predecessor._SOURCE_SHA,
                      "candidateSha256": predecessor._CANDIDATE_SHA,
                      "fullAcademicTasksStillOpen": 391, "completeAcademicProofGatesStillOpen": 90,
                      "fullAcademicActivityPASS": 0, "publicationAuthorized": False}
        frontier = {**checkpoint, **ORIGIN, "status": predecessor._FRONTIER_STATUS,
                    "cumulativeAcademicTasksAccepted": 38, "newAcceptedTaskId": task_id,
                    "previousAcademicTaskIds": ids, "newScientificReceiptSha256": "receipt"}
        audit = {"integritySha256": "audit", "independentlyPreviouslyAcceptedAcademicTasks": 2,
                 "sourceBoundRegistryAudit": {"acceptedMcqDistractorTaskCount": 2}}
        receipt = {**checkpoint, **ORIGIN, "status": predecessor._STATUS, "integritySha256": "receipt",
                   "signedRegistryAuditSha256": "audit", "signedV36Sha256": "v36",
                   "thirteenthSignedV36PartitionSha256": "part", "previousAcademicTaskIds": ids,
                   "previousContrastExplanationReceiptSha256": "prior", "newScientificProof": model,
                   "newIndependentlyAdmittedAcademicTasks": 1, "totalAcademicTaskAcceptances": 38,
                   "newProviderCalls": 0}
        with (patch.object(predecessor, "read_long_horizon_development", return_value=checkpoint),
              patch.object(predecessor, "_read_signed", return_value=frontier),
              patch.object(predecessor, "_signed", side_effect=[receipt, audit]),
              patch.object(predecessor, "_original_proof", return_value=(
                  {"integritySha256": "v36"}, {"integritySha256": "part"}, model)) as proof,
              patch.object(predecessor, "_prior", return_value={
                  "acceptedAcademicTaskIds": ids, "dimensionExplanationReceiptSha256": "prior"}) as prior):
            verified = predecessor.verify_contrast_explanation_across_git_heads(private=self.private)
        self.assertEqual(verified["acceptedAcademicTaskIds"], [*ids, task_id])
        self.assertEqual(proof.call_count, 2)
        prior.assert_called_once_with(self.private)


@skipUnless(os.name == "nt" and os.environ.get("BOSLA_OWNER_ACADEMIC_TESTS") == "1",
            "Original selected Serway PDF and signed V36 are owner-only")
class OwnerConservationDerivation(TestCase):
    def test_original_serway_and_signed_fourteenth_partition(self):
        private = Path(os.environ["LOCALAPPDATA"]) / "Microvid" / "BoslaV3ReviewYoga6"
        checkpoint = a.read_long_horizon_development(private)
        ready = {key: checkpoint[key] for key in ("gitHead", "proposalSha256")}
        _, _, _, proof = a._original_proof(private=private, ready=ready, historical=False)
        p.independently_check_conservation_derivation_witness(proof)
        self.assertFalse(proof["academicTaskAccepted"])
