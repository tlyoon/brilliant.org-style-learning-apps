"""Explanation equivalence, signed V36 binding and owner readback for A83."""
from contextlib import redirect_stdout
from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
from io import StringIO
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import patch

from app_generator.runtime import v3_classification_prompt_meaning_academic_admission as binding
from app_generator.runtime import v3_first_academic_proof_admission as first
from app_generator.runtime import v3_incremental_signed_science_progress as progress
from app_generator.runtime import v3_momentum_magnitude_ranking_explanation_meaning_academic_admission as admission
from app_generator.runtime import v3_momentum_magnitude_ranking_prompt_meaning_academic_admission as predecessor
from app_generator.runtime import v3_post_v35_semantic_task_dispatch as dispatch
from app_generator.validation import section91_momentum_magnitude_ranking_explanation_meaning_proof as science
from app_generator.validation import section91_momentum_magnitude_ranking_explanation_proof as source_science
from app_generator.validation import section91_semantic_task_executor as executor
from app_generator.validation.malay_conservation_lexicon import ROOTS, _replace_in_malay
from scripts import auto_advance_bosla_academic_frontier as cli
from scripts import show_bosla_long_horizon as horizon
from scripts.check_regression_contract import _automatic_remedy_errors

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = {"gitHead": "a" * 40, "proposalSha256": "b" * 64}
CURRENT = {"gitHead": "c" * 40, "proposalSha256": "d" * 64}
INDEX = science._POSITION - 1


def _locales_sha(surface):
    return {locale: sha256(sentence.encode("utf8")).hexdigest() for locale, sentence in surface.items()}


class MomentumMagnitudeRankingExplanationMeaning(TestCase):
    def setUp(self):
        self.private = Path(self.enterContext(TemporaryDirectory(dir=ROOT)))
        self.source = self.private / "synthetic-source-identity.bin"
        self.source.write_bytes(b"synthetic source identity only")
        self.source_sha = sha256(self.source.read_bytes()).hexdigest()
        draft = json.loads((ROOT / "content/chapter-9/section-9-1/package.json").read_bytes())
        self.package = _replace_in_malay(draft, "", [], dict.fromkeys((root for root, _, _ in ROOTS), 0))
        self.candidate = self.private / "candidate.json"
        self.assertEqual(self._save_candidate(self.package), science._CANDIDATE_SHA)
        self.frontier = self.private / "long-horizon-development" / admission._FRONTIER
        self.anchor = {"activityId": science._ACTIVITY, "physicalPage": 1, "passageSha256": "e" * 64,
                       "uniquePagePassageLocated": True}
        for module in (admission, binding, first, dispatch, executor, source_science, science):
            self.enterContext(patch.object(module, "_SOURCE_SHA", self.source_sha))
        self.enterContext(patch.object(source_science, "_source_axioms",
                                      return_value=dict.fromkeys(source_science._SOURCE_PREMISES, 1)))
        self.enterContext(patch.object(source_science, "extract_pages", return_value=("", "", "")))
        self.enterContext(patch.object(source_science, "_source_activity_anchors", return_value=[self.anchor]))

    def _save_candidate(self, package):
        raw = (json.dumps(package, ensure_ascii=False, indent=2) + "\n").encode("utf8")
        self.candidate.write_bytes(raw)
        return sha256(raw).hexdigest()

    def prove(self):
        return science.independently_prove_momentum_magnitude_ranking_explanation_meaning(
            source_pdf=self.source, candidate_path=self.candidate,
        )

    def test_complete_explanation_derives_the_same_magnitude_laws_in_each_locale(self):
        proof = self.prove()
        self.assertEqual((proof["kind"], proof["surfacePath"]), (science._KIND, "explanation"))
        meaning = proof["derivedMeaning"]
        self.assertEqual(proof["localeMeanings"], dict.fromkeys(("en", "ms", "zh"), meaning))
        self.assertEqual(meaning["magnitudeRootFormula"], ["sqrt", 2, "m", "K"])
        self.assertEqual(meaning["kineticEnergyCoefficient"], "1/2")
        self.assertFalse(meaning["equalEnergyImpliesEqualMagnitude"])
        self.assertFalse(meaning["higherSpeedFullyCompensatesForLowerMass"])
        self.assertFalse(proof["academicTaskAccepted"])
        encoded = json.dumps(proof, ensure_ascii=False)
        for sentence in self.package["activities"][INDEX]["explanation"].values():
            self.assertNotIn(sentence, encoded)

    def test_exact_speed_gain_does_not_offset_mass_loss_and_reversal_preserves_magnitude(self):
        models = self.prove()["exactModels"]
        self.assertEqual(len(models["adjacentMassComparisons"]), 2)
        for comparisons in models["adjacentMassComparisons"]:
            self.assertEqual(len(comparisons), 2)
            for pair, ratio in zip(comparisons, (Fraction(1, 2), Fraction(1, 5)), strict=True):
                self.assertEqual(Fraction(pair["lighterToHeavierMassRatio"]), ratio)
                self.assertEqual(Fraction(pair["lighterToHeavierSpeedRatioSquared"]), 1 / ratio)
                self.assertEqual(Fraction(pair["lighterToHeavierMagnitudeRatioSquared"]), ratio)
        fixed = models["fixedMassMotions"]
        self.assertEqual(fixed["base"], {"xMomentum": "2", "kineticEnergy": "2/3"})
        self.assertEqual(fixed["doubleSpeed"], {"xMomentum": "4", "kineticEnergy": "8/3"})
        self.assertEqual(fixed["reverse"], {"xMomentum": "-2", "kineticEnergy": "2/3"})
        self.assertEqual(fixed["rest"], {"xMomentum": "0", "kineticEnergy": "0"})
        self.assertIn("K yang serupa", self.package["activities"][INDEX]["answerLogic"]["ms"])
        near = models["similarEnergyControl"]
        heavy, light = list(zip(map(Fraction, near["masses"]), map(Fraction, near["energies"]), strict=True))
        self.assertGreater(heavy[0], light[0])
        self.assertLess(2 * heavy[0] * heavy[1], 2 * light[0] * light[1])

    def test_rehashed_explanations_with_altered_claims_fail_in_every_language(self):
        mutations = (
            ("en", "misconception", "conclusion"),
            ("en", "K = 0.5", "K = 1"),
            ("en", "scales linearly", "scales quadratically"),
            ("en", "p = m v", "p = v / m"),
            ("ms", "tidak mengimbangi", "mengimbangi"),
            ("ms", "lebih pantas", "lebih perlahan"),
            ("ms", "tenaga kinetik dimalarkan", "laju dimalarkan"),
            ("zh", "速率的平方", "速率"),
            ("zh", "v^2", "v^1"),
            ("zh", "sqrt(2mK)", "sqrt(1mK)"),
            ("zh", "sqrt(2mK)", "sqrt(2mv)"),
            ("zh", "更大的动量", "更小的动量"),
        )
        for locale, before, after in mutations:
            with self.subTest(locale=locale, before=before):
                package = deepcopy(self.package)
                surface = package["activities"][INDEX]["explanation"]
                self.assertIn(before, surface[locale])
                surface[locale] = surface[locale].replace(before, after, 1)
                candidate_sha = self._save_candidate(package)
                with (patch.object(science, "_CANDIDATE_SHA", candidate_sha),
                      patch.object(source_science, "_CANDIDATE_SHA", candidate_sha),
                      patch.object(source_science, "_EXPLANATION", _locales_sha(surface)),
                      self.assertRaisesRegex(ValueError, "EXPLANATION_MEANING_DISAGREES")):
                    self.prove()

    def test_missing_locale_trailing_claim_and_signed_rank_context_are_rejected(self):
        activity = deepcopy(self.package["activities"][INDEX])
        explanation = activity["explanation"]
        with self.assertRaisesRegex(ValueError, "EXPLANATION_LOCALES_REQUIRED"):
            science._interpret_explanation({key: explanation[key] for key in ("en", "ms")})
        explanation["zh"] += "也可以按速率排序。"
        with self.assertRaisesRegex(ValueError, "UNSUPPORTED_COMPLETE_MAGNITUDE_RANKING_EXPLANATION"):
            science._interpret_explanation(explanation)
        package = deepcopy(self.package)
        prompt = package["activities"][INDEX]["prompt"]
        prompt["en"] = prompt["en"].replace("magnitude", "x-component")
        candidate_sha = self._save_candidate(package)
        with (patch.object(science, "_CANDIDATE_SHA", candidate_sha),
              self.assertRaisesRegex(ValueError, "POSITIVE_COMMON_ENERGY_AND_MAGNITUDE_CONTEXT_REQUIRED")):
            self.prove()

    def test_missing_source_premise_and_rehashed_physics_fault_fail(self):
        with (patch.object(source_science, "_source_axioms", return_value={}),
              self.assertRaisesRegex(ValueError, "ORIGINAL_MOMENTUM_AND_ENERGY_PREMISES_MISSING")):
            self.prove()
        physics = source_science._physics()
        heavy = physics["momentumMagnitudeOrder"][0]
        physics["models"][0]["speedSquaredByItem"][heavy] = "0"
        with (patch.object(source_science, "_physics", return_value=physics),
              self.assertRaisesRegex(ValueError, "EQUAL_ENERGY_MAGNITUDE_ORDER_NOT_DERIVED")):
            self.prove()

    def test_source_digest_is_rechecked_after_derivation(self):
        derive = science._derive_meaning

        def derive_then_replace(**kwargs):
            result = derive(**kwargs)
            self.source.write_bytes(b"altered synthetic source")
            return result

        with (patch.object(science, "_derive_meaning", side_effect=derive_then_replace),
              self.assertRaisesRegex(ValueError, "SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")):
            self.prove()

    def _signed_v36(self, ready, *, substitute_kind):
        folder = self.private / "owner-five-stage-completion" / ready["gitHead"] / ready["proposalSha256"]
        folder.mkdir(parents=True)
        (folder / dispatch._CANDIDATE).write_bytes(self.candidate.read_bytes())
        v35 = admission._v6_checkpoint(folder / dispatch._V35, {
            **ready, "status": dispatch._STATUS35, "sourceSha256": self.source_sha,
            "revisedCandidateSha256": science._CANDIDATE_SHA, "trilingualPromptRoleCuesChecked": 27,
            "trilingualFirstItemRoleCuesChecked": 27, "fullAcademicPASS": 0, "publicationAuthorized": False,
        })

        def audited_rows(**kwargs):
            evidence = executor.audit_semantic_backlog(**kwargs)
            rows = evidence["activityEvidenceRows"][INDEX]["evidenceRows"]
            row, = (entry for entry in rows if entry["taskId"] == self.task_id)
            self.assertNotIn("surfacePath", row)
            if substitute_kind:
                alias_id = self.task_by_surface[substitute_kind]
                alias, = (entry for entry in rows if entry["taskId"] == alias_id)
                if substitute_kind == ("COMPLETE_SCIENTIFIC_MEANING", "explanation"):
                    self.assertEqual(alias["surfaceSha256"], row["surfaceSha256"])
                row.update(alias, taskId=self.task_id)
                evidence["activityEvidenceRowsSha256"] = science._digest(evidence["activityEvidenceRows"])
            return evidence

        with (patch.object(dispatch, "_preflight", return_value=(folder, None, None, None, None)),
              patch.object(dispatch, "audit_semantic_backlog", side_effect=audited_rows),
              patch.object(executor, "_source_axioms", return_value=dict.fromkeys(map(str, range(9)), 1)),
              patch.object(executor, "extract_pages", return_value=()),
              patch.object(executor, "_source_activity_anchors", return_value=[self.anchor] * 18)):
            v36 = dispatch.run_post_v35_semantic_task_dispatch(ROOT, self.private, ready, {}, {}, {}, v35)

        checkpoint = {
            **ready, "sourceSha256": self.source_sha, "candidateSha256": science._CANDIDATE_SHA,
            "academicAcceptedProofTaskCount": 0, "fullSemanticProofTasksStillOpen": 429,
            "completeAcademicProofGatesStillOpen": 90, "signedV36ReceiptSha256": v36["integritySha256"],
        }
        event = self.frontier.parent / ready["gitHead"] / ready["proposalSha256"] / first._EVENT
        event.parent.mkdir(parents=True)
        admission._v6_checkpoint(event, checkpoint)
        return folder / admission._RECEIPT, checkpoint

    def _prepare_admission(self, *, origin_substitute=None, current_substitute=None):
        tasks = science.plan_full_semantic_proofs(package=self.package, source_sha256=self.source_sha)["tasks"]
        self.task_by_surface = {(row["kind"], row["surfacePath"]): row["taskId"] for row in tasks
                                if row["activityId"] == science._ACTIVITY}
        self.task_id = self.task_by_surface[science._KIND, science._SURFACE]
        a1 = next(row["taskId"] for row in tasks if row["activityId"] == "act-mcq-01-vector-nature"
                  and row["kind"] == "MCQ_DISTRACTOR_SCIENCE")
        self.enterContext(patch.object(first, "_ID", a1))
        (self.private / first._SOURCE_BINDING).write_text(json.dumps({"sourcePdf": str(self.source)}), encoding="utf8")
        self.receipt, self.origin = self._signed_v36(ORIGIN, substitute_kind=origin_substitute)
        _, self.current = self._signed_v36(CURRENT, substitute_kind=current_substitute)
        self.ready = self.origin
        for module in (admission, first, progress):
            self.enterContext(patch.object(module, "read_long_horizon_development", side_effect=lambda _: self.ready))
        self.prior = {
            "status": "SYNTHETIC_A82_REVERIFIED",
            "acceptedAcademicTaskIds": [f"{i:064x}" for i in range(80)] + [self.task_by_surface[science._KIND, "prompt"]],
            "independentlyAcceptedAcademicTasks": 81, "fullAcademicTasksStillOpen": 348,
            "momentumMagnitudeRankingPromptMeaningReceiptSha256": "f" * 64,
            "completeAcademicProofGatesStillOpen": 90, "fullAcademicActivityPASS": 0,
            "publicationAuthorized": False, "newProviderCalls": 0,
        }
        self.enterContext(patch.object(admission, "verify_momentum_magnitude_ranking_prompt_meaning_across_git_heads",
                                      side_effect=self._verify_predecessor))
        audit = admission._v6_checkpoint(self.receipt.with_name(admission._REGISTRY_RECEIPT), {
            **ORIGIN, "status": admission._REGISTRY_STATUS, "publicationAuthorized": False,
            "independentlyPreviouslyAcceptedAcademicTasks": 2,
            "sourceBoundRegistryAudit": {"signedV36Sha256": self.origin["signedV36ReceiptSha256"]},
        })
        self.enterContext(patch.object(admission, "verify_registry_audit", return_value={
            "gitHead": ORIGIN["gitHead"], "independentlyAcceptedAcademicTasks": 2,
            "signedV36Sha256": self.origin["signedV36ReceiptSha256"], "registryReceiptSha256": audit["integritySha256"],
        }))

    def _verify_predecessor(self, *, private):
        self.assertEqual(private, self.private)
        return {**self.prior, "currentGitHead": self.ready["gitHead"]}

    def test_signed_same_surface_science_row_cannot_substitute_for_explanation_equivalence(self):
        self._prepare_admission(origin_substitute=("COMPLETE_SCIENTIFIC_MEANING", "explanation"))
        with self.assertRaisesRegex(ValueError, "V36_MOMENTUM_MAGNITUDE_RANKING_EXPLANATION_MEANING_TASK_NOT_REPROVEN"):
            admission.admit_momentum_magnitude_ranking_explanation_meaning(private=self.private)
        self.assertFalse(self.receipt.exists())
        self.assertFalse(self.frontier.exists())

    def test_a82_is_required_and_interrupted_a83_restarts_with_cross_head_readback(self):
        self._prepare_admission()
        with (patch.dict(self.prior, {"momentumMagnitudeRankingPromptMeaningReceiptSha256": ""}),
              self.assertRaisesRegex(ValueError, "SIGNED_A82_PREDECESSOR_RECEIPT_REQUIRED")):
            admission.admit_momentum_magnitude_ranking_explanation_meaning(private=self.private)
        self.assertFalse(self.receipt.exists())
        write = admission._v6_checkpoint

        def interrupted(path, body):
            if path == self.frontier:
                raise OSError("interrupted before frontier")
            return write(path, body)

        with (patch.object(admission, "_v6_checkpoint", side_effect=interrupted),
              self.assertRaisesRegex(OSError, "interrupted before frontier")):
            admission.admit_momentum_magnitude_ranking_explanation_meaning(private=self.private)
        original = self.receipt.read_bytes()
        self.assertFalse(self.frontier.exists())
        result = admission.admit_momentum_magnitude_ranking_explanation_meaning(private=self.private)
        self.assertEqual(result["acceptedAcademicTaskIds"], [*self.prior["acceptedAcademicTaskIds"], self.task_id])
        self.assertEqual((result["independentlyAcceptedAcademicTasks"], result["fullAcademicTasksStillOpen"]), (82, 347))
        self.assertEqual(result["completeAcademicProofGatesStillOpen"], 90)
        self.assertEqual(result["fullAcademicActivityPASS"], 0)
        self.ready = self.current
        with (patch.object(admission, "_v6_checkpoint", side_effect=AssertionError("unexpected write")),
              patch.object(admission, "_original_proof", wraps=admission._original_proof) as prove):
            carried = admission.admit_momentum_magnitude_ranking_explanation_meaning(private=self.private)
        self.assertTrue(carried["carriedAcrossGitHead"])
        self.assertEqual([(call.kwargs["ready"], call.kwargs["historical"]) for call in prove.call_args_list],
                         [(ORIGIN, True), (CURRENT, False)])
        self.assertEqual(self.receipt.read_bytes(), original)

    def test_rehashed_current_prompt_substitution_quarantines_a83_and_reopens_a82(self):
        self._prepare_admission(current_substitute=(science._KIND, "prompt"))
        admission.admit_momentum_magnitude_ranking_explanation_meaning(private=self.private)
        self.frontier.with_name(predecessor._FRONTIER).touch()
        self.ready = self.current
        with patch.object(predecessor, "verify_momentum_magnitude_ranking_prompt_meaning_across_git_heads",
                          side_effect=self._verify_predecessor):
            result = progress.reconcile_independent_science(
                private=self.private, state={}, head=CURRENT["gitHead"], now="2026-12-01T00:00:00+08:00", cycle=1,
            )
        self.assertEqual((result["acceptedCount"], result["pendingCount"]), (81, 348))
        self.assertEqual(result["higherFrontiersQuarantined"], [{"count": 82, "class": "ValueError"}])

    def test_receipt_rehash_cannot_change_the_derived_root(self):
        self._prepare_admission()
        admission.admit_momentum_magnitude_ranking_explanation_meaning(private=self.private)
        body = json.loads(self.receipt.read_bytes())
        del body["integritySha256"]
        body["newMeaningProof"]["derivedMeaning"]["magnitudeRootFormula"][1] = 1
        self.receipt.unlink()
        admission._v6_checkpoint(self.receipt, body)
        with self.assertRaisesRegex(ValueError, "MOMENTUM_MAGNITUDE_RANKING_EXPLANATION_MEANING_RECEIPT_CHANGED"):
            admission.verify_momentum_magnitude_ranking_explanation_meaning_across_git_heads(private=self.private)

    def test_cli_requires_independent_a83_and_horizon_requires_a82(self):
        self._prepare_admission()
        claim = {"currentGitHead": ORIGIN["gitHead"], "academicProofTasksAccepted": 82, "fullAcademicProofTasksStillOpen": 347}
        with (patch.dict(os.environ, {"LOCALAPPDATA": str(self.private)}),
              patch.object(cli, "advance_all_eligible_academic_actions", return_value=claim),
              patch("app_generator.runtime.v3_long_horizon_development.read_long_horizon_development", return_value=self.origin),
              patch.object(cli, "verify_momentum_magnitude_ranking_explanation_meaning_across_git_heads",
                           side_effect=lambda **_: admission.verify_momentum_magnitude_ranking_explanation_meaning_across_git_heads(
                               private=self.private)),
              redirect_stdout(StringIO()) as output):
            self.assertEqual(cli.main([]), 2)
            self.assertFalse(json.loads(output.getvalue())["academicAcceptanceAdvanced"])
            accepted = admission.admit_momentum_magnitude_ranking_explanation_meaning(private=self.private)
            output.seek(0)
            output.truncate()
            self.assertEqual(cli.main([]), 0)
            self.assertEqual(json.loads(output.getvalue()), claim)

        frontier = self.private / "Microvid" / "BoslaV3ReviewYoga6" / "long-horizon-development" / admission._FRONTIER
        frontier.parent.mkdir(parents=True)
        frontier.write_bytes(self.frontier.read_bytes())
        checkpoint = {
            **self.origin, "consecutiveZeroProofCodeHeads": 0, "nextUnfinishedDevelopmentAction": "TEST",
            "nextActionStatus": "TEST", "sourceFreeRecoveryMayContinue": True,
            "unboundedCodeWritingAgentConfiguredHere": False, "publicationAuthorized": False,
        }
        with (patch.dict(os.environ, {"LOCALAPPDATA": str(self.private)}),
              patch.object(horizon, "read_long_horizon_development", return_value=checkpoint),
              patch.object(horizon, "verify_momentum_magnitude_ranking_explanation_meaning_across_git_heads", return_value=accepted),
              redirect_stdout(StringIO()) as output):
            self.assertEqual(horizon.main(), 2)
        self.assertEqual(json.loads(output.getvalue())["status"],
                         "BOSLA_MOMENTUM_MAGNITUDE_RANKING_EXPLANATION_MEANING_FRONTIER_UNTRUSTED")

    def test_active_registry_entry_has_executable_dispatch(self):
        registry = json.loads((ROOT / "docs/recurrence_registry.json").read_bytes())
        entry, = (row for row in registry["incidents"] if row["id"] == "BSA-20261201-372")
        self.assertEqual(_automatic_remedy_errors(entry, entry["id"], ROOT), [])


@skipUnless(os.name == "nt" and os.environ.get("BOSLA_OWNER_ACADEMIC_TESTS") == "1",
            "Original Serway and signed sixteenth V36 partition are owner-only")
class OwnerMomentumMagnitudeRankingExplanationMeaning(TestCase):
    def test_original_serway_and_signed_sixteenth_partition_reprove_ranking_explanation_meaning(self):
        private = Path(os.environ["LOCALAPPDATA"]) / "Microvid" / "BoslaV3ReviewYoga6"
        checkpoint = admission.read_long_horizon_development(private)
        ready = {key: checkpoint[key] for key in ("gitHead", "proposalSha256")}
        try:
            _, v36, partition, proof = admission._original_proof(private=private, ready=ready, historical=False)
        except PermissionError:
            raise AssertionError("Permission denied while reopening original owner proof inputs") from None
        self.assertEqual(v36["integritySha256"], checkpoint["signedV36ReceiptSha256"])
        self.assertEqual((proof["sourceSha256"], proof["candidateSha256"]), (science._SOURCE_SHA, science._CANDIDATE_SHA))
        self.assertEqual((proof["kind"], proof["surfacePath"]), (science._KIND, science._SURFACE))
        self.assertFalse(proof["academicTaskAccepted"])
        row, = (row for row in partition["activity"]["evidenceRows"] if row["taskId"] == proof["taskId"])
        self.assertEqual(row["surfaceSha256"], proof["surfaceSha256"])

    def test_frozen_owner_candidate_matches_signed_a83_equivalence_row(self):
        private = Path(os.environ["LOCALAPPDATA"]) / "Microvid" / "BoslaV3ReviewYoga6"
        checkpoint = admission.read_long_horizon_development(private)
        ready = {key: checkpoint[key] for key in ("gitHead", "proposalSha256")}
        folder, v36, _, _, candidate = first._bound_inputs(private, ready)
        raw = candidate.read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), science._CANDIDATE_SHA)
        partition = admission._signed(folder, f"{dispatch._PREFIX}{science._POSITION:02}.json", ready)
        self.assertEqual(v36["integritySha256"], checkpoint["signedV36ReceiptSha256"])
        self.assertEqual(v36["signedPartitionHashes"][INDEX]["signedEvidenceSha256"], partition["integritySha256"])
        package = json.loads(raw)
        queue = science.plan_full_semantic_proofs(package=package, source_sha256=science._SOURCE_SHA)
        task, = (task for task in queue["tasks"] if task["activityId"] == science._ACTIVITY
                 and task["kind"] == science._KIND and task["surfacePath"] == science._SURFACE)
        row, = (row for row in partition["activity"]["evidenceRows"] if row["taskId"] == task["taskId"])
        self.assertEqual(row["kind"], task["kind"])
        self.assertEqual(row["surfaceSha256"], task["surfaceSha256"])
        self.assertEqual(row["status"], "BOUNDED_SUPPORT_ONLY_REVIEW_REQUIRED")
