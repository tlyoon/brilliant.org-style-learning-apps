"""Prompt equivalence, signed V36 binding and owner readback for A84."""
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
from app_generator.runtime import v3_conservation_selection_prompt_meaning_academic_admission as admission
from app_generator.runtime import v3_momentum_magnitude_ranking_explanation_meaning_academic_admission as predecessor
from app_generator.runtime import v3_persistent_academic_failure_recovery as recovery
from app_generator.runtime import v3_post_v35_semantic_task_dispatch as dispatch
from app_generator.validation import section91_conservation_selection_prompt_meaning_proof as science
from app_generator.validation import section91_semantic_task_executor as executor
from app_generator.validation.malay_conservation_lexicon import ROOTS, _replace_in_malay
from scripts import auto_advance_bosla_academic_frontier as cli
from scripts import show_bosla_long_horizon as horizon
from scripts.check_regression_contract import _automatic_remedy_errors

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = {"gitHead": "a" * 40, "proposalSha256": "b" * 64}
CURRENT = {"gitHead": "c" * 40, "proposalSha256": "d" * 64}
INDEX = science._POSITION - 1


class ConservationSelectionPromptMeaning(TestCase):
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
        for module in (admission, binding, first, dispatch, executor, science):
            self.enterContext(patch.object(module, "_SOURCE_SHA", self.source_sha))
        self.enterContext(patch.object(science, "_source_axioms", return_value=science._PREMISES.copy()))
        self.enterContext(patch.object(science, "extract_pages", return_value=("", "", "")))
        self.enterContext(patch.object(science, "_source_activity_anchors", return_value=[self.anchor]))

    def _save_candidate(self, package):
        raw = (json.dumps(package, ensure_ascii=False, indent=2) + "\n").encode("utf8")
        self.candidate.write_bytes(raw)
        return sha256(raw).hexdigest()

    def prove(self):
        return science.independently_prove_conservation_selection_prompt_meaning(
            source_pdf=self.source, candidate_path=self.candidate,
        )

    def test_full_localized_prompt_derives_all_true_choices(self):
        proof = self.prove()
        self.assertEqual((proof["kind"], proof["surfacePath"]), (science._KIND, "prompt"))
        self.assertEqual(proof["localeMeanings"], dict.fromkeys(("en", "ms", "zh"), proof["derivedMeaning"]))
        self.assertEqual(proof["derivedSelections"], ["item-action-reaction-sum", "item-total-rate-zero"])
        self.assertEqual(proof["derivedSelectionValidity"], {
            "item-action-reaction-sum": True, "item-total-rate-zero": True,
            "item-individual-conserved": False, "item-force-is-momentum": False,
        })
        self.assertFalse(proof["academicTaskAccepted"])
        self.assertEqual(proof["witnessSha256"], science._digest({k: v for k, v in proof.items() if k != "witnessSha256"}))
        encoded = json.dumps(proof, ensure_ascii=False)
        for sentence in self.package["activities"][INDEX]["prompt"].values():
            self.assertNotIn(sentence, encoded)

    def test_exact_vector_impulses_separate_puck_rates_from_the_system_rate(self):
        models = self.prove()["exactModels"]
        isolated = models["isolatedInteraction"]
        self.assertEqual(isolated["particleMomentumChanges"], [["6/5", "-8/5"], ["-6/5", "8/5"]])
        self.assertEqual(isolated["systemMomentumBefore"], ["9", "-12"])
        self.assertEqual(isolated["systemMomentumAfter"], ["9", "-12"])
        self.assertEqual(models["reversedContactControl"]["systemMomentumAfter"], ["-9", "12"])
        self.assertEqual(models["zeroContactControl"]["particleMomentumChanges"], [["0", "0"], ["0", "0"]])
        forced = models["externalForceCountermodel"]
        self.assertEqual(tuple(Fraction(after) - Fraction(before) for before, after in zip(
            forced["systemMomentumBefore"], forced["systemMomentumAfter"], strict=True,
        )), (1, -2))
        self.assertEqual(models["initialPuck1Momentum"], ["0", "0"])
        self.assertEqual(models["momentumDimensionsMLT"], [1, 1, -1])
        self.assertEqual(models["forceDimensionsMLT"], [1, 1, -2])

    def test_rehashed_prompt_scope_polarity_and_quantity_drift_are_rejected(self):
        mutations = (
            ("en", "ALL", "ONE OF THE"), ("en", "correctly", "incorrectly"),
            ("ms", "terpencil", "terbuka"), ("ms", "tanpa geseran", "kasar"),
            ("zh", "所有", "一条"), ("zh", "线动量", "动能"),
        )
        for locale, old, new in mutations:
            with self.subTest(locale=locale, old=old):
                package = deepcopy(self.package)
                prompt = package["activities"][INDEX]["prompt"]
                self.assertIn(old, prompt[locale])
                prompt[locale] = prompt[locale].replace(old, new, 1)
                with (patch.object(science, "_CANDIDATE_SHA", self._save_candidate(package)),
                      self.assertRaisesRegex(ValueError, "PROMPT_MEANING_DISAGREES")):
                    self.prove()

    def test_missing_locale_trailing_prompt_and_changed_choice_meaning_are_rejected(self):
        prompt = self.package["activities"][INDEX]["prompt"]
        with self.assertRaisesRegex(ValueError, "PROMPT_LOCALES_REQUIRED"):
            science._interpret_prompt({key: prompt[key] for key in ("en", "zh")})
        with self.assertRaisesRegex(ValueError, "UNSUPPORTED_COMPLETE_CONSERVATION_SELECTION_PROMPT"):
            science._interpret_prompt({**prompt, "en": prompt["en"] + " Select just one."})
        package = deepcopy(self.package)
        labels = package["activities"][INDEX]["interaction"]["items"][1]["label"]
        labels["ms"] = labels["ms"].replace("adalah sifar", "bukan sifar")
        with (patch.object(science, "_CANDIDATE_SHA", self._save_candidate(package)),
              self.assertRaisesRegex(ValueError, "UNSUPPORTED_COMPLETE_CONSERVATION_SELECTION_CHOICE")):
            self.prove()

    def test_rehashed_selection_key_and_faulted_force_model_are_rejected(self):
        package = deepcopy(self.package)
        package["activities"][INDEX]["interaction"]["correctSelections"].append("item-individual-conserved")
        with (patch.object(science, "_CANDIDATE_SHA", self._save_candidate(package)),
              self.assertRaisesRegex(ValueError, "SELECTION_DISAGREES_WITH_NEWTON_LAWS")):
            self.prove()
        self._save_candidate(self.package)
        rates = science._derive_rate()
        rates["particle2Rate"][0] = 1
        with (patch.object(science, "_derive_rate", return_value=rates),
              self.assertRaisesRegex(ValueError, "INTERNAL_CANCELLATION_OR_EXTERNAL_RATE_NOT_DERIVED")):
            self.prove()

    def test_missing_premise_anchor_and_source_drift_fail_closed(self):
        with (patch.object(science, "_source_axioms", return_value={}),
              self.assertRaisesRegex(ValueError, "ORIGINAL_CONSERVATION_PREMISES_MISSING")):
            self.prove()
        with (patch.dict(self.anchor, {"uniquePagePassageLocated": False}),
              self.assertRaisesRegex(ValueError, "ORIGINAL_SOURCE_ANCHOR_MISSING")):
            self.prove()
        derive = science._derive_selection

        def replace_source_after_extraction():
            self.source.write_bytes(b"changed test source")
            return derive()

        with (patch.object(science, "_derive_selection", side_effect=replace_source_after_extraction),
              self.assertRaisesRegex(ValueError, "SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF") as failure):
            self.prove()
        self.assertEqual(recovery.classify_owner_failure(exit_code=2, log_excerpt=str(failure.exception)),
                         "SOURCE_OR_SIGNATURE_UNTRUSTED")
        with self.assertRaisesRegex(ValueError, "SOURCE_BINDING_MISMATCH"):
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
                    row.update(kind=alias["kind"], evidenceClass=alias["evidenceClass"])
                else:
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
            "status": "SYNTHETIC_A83_REVERIFIED",
            "acceptedAcademicTaskIds": [f"{i:064x}" for i in range(81)] + ["f" * 64],
            "independentlyAcceptedAcademicTasks": 82, "fullAcademicTasksStillOpen": 347,
            "momentumMagnitudeRankingExplanationMeaningReceiptSha256": "f" * 64,
            "completeAcademicProofGatesStillOpen": 90, "fullAcademicActivityPASS": 0,
            "publicationAuthorized": False, "newProviderCalls": 0,
        }
        self.enterContext(patch.object(admission, "verify_momentum_magnitude_ranking_explanation_meaning_across_git_heads",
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

    def test_wrong_evidence_kind_with_canonical_id_and_surface_cannot_substitute(self):
        self._prepare_admission(origin_substitute=("COMPLETE_SCIENTIFIC_MEANING", "explanation"))
        with self.assertRaisesRegex(ValueError, "V36_CONSERVATION_SELECTION_PROMPT_MEANING_TASK_NOT_REPROVEN"):
            admission.admit_conservation_selection_prompt_meaning(private=self.private)
        self.assertFalse(self.receipt.exists())
        self.assertFalse(self.frontier.exists())

    def test_a83_is_required_and_interrupted_a84_restarts_with_cross_head_readback(self):
        self._prepare_admission()
        with (patch.dict(self.prior, {"momentumMagnitudeRankingExplanationMeaningReceiptSha256": ""}),
              self.assertRaisesRegex(ValueError, "SIGNED_A83_RECEIPT_REQUIRED")):
            admission.admit_conservation_selection_prompt_meaning(private=self.private)
        self.assertFalse(self.receipt.exists())
        write = admission._v6_checkpoint

        def interrupted(path, body):
            if path == self.frontier:
                raise OSError("interrupted before frontier")
            return write(path, body)

        with (patch.object(admission, "_v6_checkpoint", side_effect=interrupted),
              self.assertRaisesRegex(OSError, "interrupted before frontier")):
            admission.admit_conservation_selection_prompt_meaning(private=self.private)
        original = self.receipt.read_bytes()
        self.assertFalse(self.frontier.exists())
        result = admission.admit_conservation_selection_prompt_meaning(private=self.private)
        self.assertEqual(result["acceptedAcademicTaskIds"], [*self.prior["acceptedAcademicTaskIds"], self.task_id])
        self.assertEqual((result["independentlyAcceptedAcademicTasks"], result["fullAcademicTasksStillOpen"]), (83, 346))
        self.assertEqual(result["completeAcademicProofGatesStillOpen"], 90)
        self.assertEqual(result["fullAcademicActivityPASS"], 0)
        self.ready = self.current
        with (patch.object(admission, "_v6_checkpoint", side_effect=AssertionError("unexpected write")),
              patch.object(admission, "_original_proof", wraps=admission._original_proof) as prove):
            carried = admission.admit_conservation_selection_prompt_meaning(private=self.private)
        self.assertTrue(carried["carriedAcrossGitHead"])
        self.assertEqual([(call.kwargs["ready"], call.kwargs["historical"]) for call in prove.call_args_list],
                         [(ORIGIN, True), (CURRENT, False)])
        self.assertEqual(self.receipt.read_bytes(), original)

    def test_rehashed_current_answer_logic_substitution_quarantines_a84_and_reopens_a83(self):
        self._prepare_admission(current_substitute=(science._KIND, "answerLogic"))
        admission.admit_conservation_selection_prompt_meaning(private=self.private)
        self.frontier.with_name(predecessor._FRONTIER).touch()
        self.ready = self.current
        with patch.object(predecessor, "verify_momentum_magnitude_ranking_explanation_meaning_across_git_heads",
                          side_effect=self._verify_predecessor):
            result = progress.reconcile_independent_science(
                private=self.private, state={}, head=CURRENT["gitHead"], now="2026-12-01T00:00:00+08:00", cycle=1,
            )
        self.assertEqual((result["acceptedCount"], result["pendingCount"]), (82, 347))
        self.assertEqual(result["higherFrontiersQuarantined"], [{"count": 83, "class": "ValueError"}])

    def test_receipt_rehash_cannot_change_derived_selections(self):
        self._prepare_admission()
        admission.admit_conservation_selection_prompt_meaning(private=self.private)
        body = json.loads(self.receipt.read_bytes())
        del body["integritySha256"]
        body["newMeaningProof"]["derivedSelections"].append("item-individual-conserved")
        self.receipt.unlink()
        admission._v6_checkpoint(self.receipt, body)
        with self.assertRaisesRegex(ValueError, "CONSERVATION_SELECTION_PROMPT_MEANING_RECEIPT_CHANGED"):
            admission.verify_conservation_selection_prompt_meaning_across_git_heads(private=self.private)

    def test_cli_requires_independent_a84_and_horizon_requires_a83(self):
        self._prepare_admission()
        claim = {"currentGitHead": ORIGIN["gitHead"], "academicProofTasksAccepted": 83, "fullAcademicProofTasksStillOpen": 346}
        with (patch.dict(os.environ, {"LOCALAPPDATA": str(self.private)}),
              patch.object(cli, "advance_all_eligible_academic_actions", return_value=claim),
              patch("app_generator.runtime.v3_long_horizon_development.read_long_horizon_development", return_value=self.origin),
              patch.object(cli, "verify_conservation_selection_prompt_meaning_across_git_heads",
                           side_effect=lambda **_: admission.verify_conservation_selection_prompt_meaning_across_git_heads(
                               private=self.private)),
              redirect_stdout(StringIO()) as output):
            self.assertEqual(cli.main([]), 2)
            self.assertFalse(json.loads(output.getvalue())["academicAcceptanceAdvanced"])
            accepted = admission.admit_conservation_selection_prompt_meaning(private=self.private)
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
              patch.object(horizon, "verify_conservation_selection_prompt_meaning_across_git_heads", return_value=accepted),
              redirect_stdout(StringIO()) as output):
            self.assertEqual(horizon.main(), 2)
        self.assertEqual(json.loads(output.getvalue())["status"],
                         "BOSLA_CONSERVATION_SELECTION_PROMPT_MEANING_FRONTIER_UNTRUSTED")

    def test_active_registry_entry_has_executable_dispatch(self):
        registry = json.loads((ROOT / "docs/recurrence_registry.json").read_bytes())
        entry, = (row for row in registry["incidents"] if row["id"] == "BSA-20261201-374")
        self.assertEqual(_automatic_remedy_errors(entry, entry["id"], ROOT), [])


@skipUnless(os.name == "nt" and os.environ.get("BOSLA_OWNER_ACADEMIC_TESTS") == "1",
            "Original Serway and signed seventeenth V36 partition are owner-only")
class OwnerConservationSelectionPromptMeaning(TestCase):
    def test_original_serway_and_signed_seventeenth_partition_reprove_selection_prompt_meaning(self):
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

    def test_frozen_owner_candidate_matches_signed_a84_equivalence_row(self):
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
