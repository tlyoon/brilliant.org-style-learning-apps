"""Prompt semantics, original-source binding and owner admission for A81."""
from contextlib import redirect_stdout
from copy import deepcopy
from hashlib import sha256
from io import StringIO
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import patch

from app_generator.runtime import v3_classification_prompt_meaning_academic_admission as binding
from app_generator.runtime import v3_signed_momentum_ranking_explanation_meaning_academic_admission as predecessor
from app_generator.runtime import v3_signed_momentum_ranking_prompt_meaning_academic_admission as admission
from app_generator.runtime import v3_first_academic_proof_admission as first
from app_generator.runtime import v3_incremental_signed_science_progress as progress
from app_generator.runtime import v3_post_v35_semantic_task_dispatch as dispatch
from app_generator.validation import section91_signed_momentum_ranking_explanation_proof as source_science
from app_generator.validation import section91_signed_momentum_ranking_prompt_meaning_proof as science
from app_generator.validation import section91_semantic_task_executor as executor
from app_generator.validation.malay_conservation_lexicon import ROOTS, _replace_in_malay
from scripts import auto_advance_bosla_academic_frontier as cli
from scripts import show_bosla_long_horizon as horizon

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = {"gitHead": "a" * 40, "proposalSha256": "b" * 64}
CURRENT = {"gitHead": "c" * 40, "proposalSha256": "d" * 64}
INDEX = science._POSITION - 1


def _encode(package):
    return (json.dumps(package, ensure_ascii=False, indent=2) + "\n").encode("utf8")


class SignedMomentumRankingPromptMeaning(TestCase):
    def setUp(self):
        self.private = Path(self.enterContext(TemporaryDirectory(dir=ROOT)))
        self.source = self.private / "synthetic-source-identity.bin"
        self.source.write_bytes(b"synthetic source identity only")
        self.source_sha = sha256(self.source.read_bytes()).hexdigest()
        draft = json.loads((ROOT / "content/chapter-9/section-9-1/package.json").read_bytes())
        self.package = _replace_in_malay(draft, "", [], dict.fromkeys((root for root, _, _ in ROOTS), 0))
        self.raw = _encode(self.package)
        self.assertEqual(sha256(self.raw).hexdigest(), science._CANDIDATE_SHA)
        self.candidate = self.private / "candidate.json"
        self.candidate.write_bytes(self.raw)
        self.frontier = self.private / "long-horizon-development" / admission._FRONTIER
        self.anchor = {"activityId": science._ACTIVITY, "physicalPage": 1, "passageSha256": "e" * 64,
                       "uniquePagePassageLocated": True}
        for module in (science, source_science, admission, binding, first, dispatch, executor):
            self.enterContext(patch.object(module, "_SOURCE_SHA", self.source_sha))
        self.enterContext(patch.object(source_science, "_source_axioms", return_value=dict.fromkeys(source_science._SOURCE_PREMISES, 1)))
        self.enterContext(patch.object(source_science, "extract_pages", return_value=("", "", "")))
        self.enterContext(patch.object(source_science, "_source_activity_anchors", return_value=[self.anchor]))

    def prove(self):
        return science.independently_prove_signed_momentum_ranking_prompt_meaning(
            source_pdf=self.source, candidate_path=self.candidate)

    def _write_altered_candidate(self, package):
        raw = _encode(package)
        self.candidate.write_bytes(raw)
        return sha256(raw).hexdigest()

    def test_complete_prompt_and_labels_derive_signed_order_at_equal_energy(self):
        proof = self.prove()
        self.assertEqual((proof["kind"], proof["surfacePath"]), (science._KIND, "prompt"))
        meaning = proof["derivedMeaning"]
        self.assertEqual(proof["localeMeanings"], dict.fromkeys(("en", "ms", "zh"), meaning))
        self.assertEqual(meaning["commonQuantity"], "kineticEnergy")
        self.assertEqual(meaning["rankingQuantity"], "signedLinearMomentumComponent")
        self.assertEqual((meaning["trackAxis"], meaning["rankingAxisSign"]), ("x", 1))
        heavy, light, reverse = proof["derivedOrder"]
        self.assertEqual(proof["derivedOrder"], ["item-heavy-forward", "item-light-forward", "item-heavy-reverse"])
        self.assertEqual(proof["localeItemMeanings"]["ms"][reverse], {"massRole": "heavy", "direction": -1})
        controls = proof["exactModels"]["controls"]
        self.assertEqual([model["magnitudeOrder"] for model in controls], [[reverse, heavy, light], [heavy, reverse, light]])
        self.assertEqual([model["oppositeAxisOrder"] for model in controls], [[reverse, light, heavy]] * 2)
        self.assertFalse(proof["academicTaskAccepted"])
        for prompt in self.package["activities"][INDEX]["prompt"].values():
            self.assertNotIn(prompt, json.dumps(proof, ensure_ascii=False))

    def test_rehashed_prompt_meaning_changes_are_rejected_in_each_locale(self):
        for locale, original, changed in (
            ("en", "same kinetic energy", "same speed"),
            ("en", "the x-axis", "the y-axis"),
            ("ms", "komponen momentum", "magnitud momentum"),
            ("ms", "tanpa geseran", "kasar"),
            ("zh", "沿正 x 轴方向", "沿负 x 轴方向"),
            ("zh", "从大到小（从最正到最负）", "从小到大（从最负到最正）"),
        ):
            with self.subTest(locale=locale, original=original):
                package = deepcopy(self.package)
                surface = package["activities"][INDEX]["prompt"]
                self.assertIn(original, surface[locale])
                surface[locale] = surface[locale].replace(original, changed, 1)
                changed_sha = self._write_altered_candidate(package)
                hashes = {key: sha256(sentence.encode("utf8")).hexdigest() for key, sentence in surface.items()}
                with (patch.object(science, "_CANDIDATE_SHA", changed_sha),
                      patch.object(source_science, "_CANDIDATE_SHA", changed_sha),
                      patch.object(source_science, "_PROMPT", hashes),
                      self.assertRaisesRegex(ValueError, "PROMPT_MEANING_DISAGREES_WITH_SERWAY_SIGNED_RANKING")):
                    self.prove()

    def test_glider_label_meaning_is_checked_beyond_byte_binding(self):
        package = deepcopy(self.package)
        items = package["activities"][INDEX]["interaction"]["items"]
        items[0]["label"]["zh"] = items[0]["label"]["zh"].replace("沿正", "沿负")
        changed_sha = self._write_altered_candidate(package)
        hashes = {item["id"]: {key: sha256(text.encode("utf8")).hexdigest()
                              for key, text in item["label"].items()} for item in items}
        with (patch.object(science, "_CANDIDATE_SHA", changed_sha),
              patch.object(source_science, "_CANDIDATE_SHA", changed_sha),
              patch.object(source_science, "_ITEM_LABELS", hashes),
              self.assertRaisesRegex(ValueError, "GLIDER_LABEL_MEANING_DISAGREES_ACROSS_LOCALES")):
            self.prove()

    def test_full_prompts_and_labels_require_all_locales(self):
        activity = deepcopy(self.package["activities"][INDEX])
        surface = activity["prompt"]
        with self.assertRaisesRegex(ValueError, "COMPLETE_RANKING_PROMPT_LOCALES_REQUIRED"):
            science._interpret_prompt({"en": surface["en"], "ms": surface["ms"]})
        surface["zh"] += "也可以按绝对值排序。"
        with self.assertRaisesRegex(ValueError, "UNSUPPORTED_COMPLETE_RANKING_PROMPT"):
            science._interpret_prompt(surface)
        items = activity["interaction"]["items"]
        del items[0]["label"]["en"]
        with self.assertRaisesRegex(ValueError, "COMPLETE_GLIDER_LABEL_LOCALES_REQUIRED"):
            science._interpret_items(items)

    def test_missing_source_premise_and_forged_momenta_fail(self):
        with (patch.object(source_science, "_source_axioms", return_value={}),
              self.assertRaisesRegex(ValueError, "ORIGINAL_MOMENTUM_AND_ENERGY_PREMISES_MISSING")):
            self.prove()
        physics = source_science._physics()
        physics["models"][0]["xMomentumByItem"]["item-heavy-reverse"] = "16"
        with (patch.object(source_science, "_physics", return_value=physics),
              self.assertRaisesRegex(ValueError, "EQUAL_ENERGY_SIGNED_ORDER_NOT_DERIVED")):
            self.prove()

    def test_source_digest_is_rechecked_after_extraction_and_before_witness(self):
        derive = science._derive_order

        def derive_then_replace(**kwargs):
            result = derive(**kwargs)
            self.source.write_bytes(b"changed source identity")
            return result

        with (patch.object(science, "_derive_order", side_effect=derive_then_replace),
              self.assertRaisesRegex(ValueError, "SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")):
            self.prove()

    def _signed_v36(self, ready, *, alias_explanation):
        folder = self.private / "owner-five-stage-completion" / ready["gitHead"] / ready["proposalSha256"]
        folder.mkdir(parents=True)
        (folder / dispatch._CANDIDATE).write_bytes(self.raw)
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
            explanation_row, = (entry for entry in rows if entry["taskId"] == self.explanation_task_id)
            self.assertEqual(row["kind"], explanation_row["kind"])
            self.assertNotEqual(row["surfaceSha256"], explanation_row["surfaceSha256"])
            if alias_explanation:
                row.update(explanation_row, taskId=self.task_id)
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

    def _prepare_admission(self, *, wrong_origin=False, wrong_current=False):
        tasks = science.plan_full_semantic_proofs(package=self.package, source_sha256=self.source_sha)["tasks"]
        task_ids = {row["surfacePath"]: row["taskId"] for row in tasks
                    if row["activityId"] == science._ACTIVITY and row["kind"] == science._KIND}
        self.task_id, self.explanation_task_id = task_ids[science._SURFACE], task_ids["explanation"]
        a1 = next(row["taskId"] for row in tasks if row["activityId"] == "act-mcq-01-vector-nature"
                  and row["kind"] == "MCQ_DISTRACTOR_SCIENCE")
        self.enterContext(patch.object(first, "_ID", a1))
        (self.private / first._SOURCE_BINDING).write_text(json.dumps({"sourcePdf": str(self.source)}), encoding="utf8")
        self.receipt, self.origin = self._signed_v36(ORIGIN, alias_explanation=wrong_origin)
        _, self.current = self._signed_v36(CURRENT, alias_explanation=wrong_current)
        self.ready = self.origin
        for module in (admission, first, progress):
            self.enterContext(patch.object(module, "read_long_horizon_development", side_effect=lambda _: self.ready))
        self.prior = {
            "status": "SYNTHETIC_A80_REVERIFIED", "acceptedAcademicTaskIds": [*(f"{i:064x}" for i in range(78)), self.explanation_task_id],
            "independentlyAcceptedAcademicTasks": 79, "fullAcademicTasksStillOpen": 350,
            "signedMomentumRankingExplanationMeaningReceiptSha256": "f" * 64,
            "completeAcademicProofGatesStillOpen": 90, "fullAcademicActivityPASS": 0,
            "publicationAuthorized": False, "newProviderCalls": 0,
        }
        self.enterContext(patch.object(admission, "verify_signed_momentum_ranking_explanation_meaning_across_git_heads",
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

    def test_signed_explanation_equivalence_row_cannot_substitute_for_prompt(self):
        self._prepare_admission(wrong_origin=True)
        with self.assertRaisesRegex(ValueError, "V36_SIGNED_MOMENTUM_RANKING_PROMPT_MEANING_TASK_NOT_REPROVEN"):
            admission.admit_signed_momentum_ranking_prompt_meaning(private=self.private)
        self.assertFalse(self.receipt.exists())
        self.assertFalse(self.frontier.exists())

    def test_a80_is_required_and_interrupted_a81_restarts_with_cross_head_readback(self):
        self._prepare_admission()
        with (patch.dict(self.prior, {"signedMomentumRankingExplanationMeaningReceiptSha256": ""}),
              self.assertRaisesRegex(ValueError, "SIGNED_A80_PREDECESSOR_RECEIPT_REQUIRED")):
            admission.admit_signed_momentum_ranking_prompt_meaning(private=self.private)
        self.assertFalse(self.receipt.exists())
        write = admission._v6_checkpoint

        def interrupted(path, body):
            if path == self.frontier:
                raise OSError("interrupted before frontier")
            return write(path, body)

        with (patch.object(admission, "_v6_checkpoint", side_effect=interrupted),
              self.assertRaisesRegex(OSError, "interrupted before frontier")):
            admission.admit_signed_momentum_ranking_prompt_meaning(private=self.private)
        original = self.receipt.read_bytes()
        self.assertFalse(self.frontier.exists())
        accepted = admission.admit_signed_momentum_ranking_prompt_meaning(private=self.private)
        self.assertEqual(accepted["acceptedAcademicTaskIds"], [*self.prior["acceptedAcademicTaskIds"], self.task_id])
        self.assertEqual((accepted["independentlyAcceptedAcademicTasks"], accepted["fullAcademicTasksStillOpen"]),
                         (80, 349))
        self.assertEqual(accepted["completeAcademicProofGatesStillOpen"], 90)
        self.ready = self.current
        with (patch.object(admission, "_v6_checkpoint", side_effect=AssertionError("unexpected write")),
              patch.object(admission, "_original_proof", wraps=admission._original_proof) as prove):
            carried = admission.admit_signed_momentum_ranking_prompt_meaning(private=self.private)
        self.assertTrue(carried["carriedAcrossGitHead"])
        self.assertEqual([(call.kwargs["ready"], call.kwargs["historical"]) for call in prove.call_args_list],
                         [(ORIGIN, True), (CURRENT, False)])
        self.assertEqual(self.receipt.read_bytes(), original)

    def test_rehashed_current_row_fault_quarantines_a81_and_reopens_a80(self):
        self._prepare_admission(wrong_current=True)
        admission.admit_signed_momentum_ranking_prompt_meaning(private=self.private)
        self.frontier.with_name(predecessor._FRONTIER).touch()
        self.ready = self.current
        with patch.object(predecessor, "verify_signed_momentum_ranking_explanation_meaning_across_git_heads",
                          side_effect=self._verify_predecessor):
            result = progress.reconcile_independent_science(
                private=self.private, state={}, head=CURRENT["gitHead"], now="2026-12-01T00:00:00+08:00", cycle=1)
        self.assertEqual((result["acceptedCount"], result["pendingCount"]), (79, 350))
        self.assertEqual(result["higherFrontiersQuarantined"], [{"count": 80, "class": "ValueError"}])

    def test_rehashed_receipt_cannot_change_derived_meaning(self):
        self._prepare_admission()
        admission.admit_signed_momentum_ranking_prompt_meaning(private=self.private)
        body = json.loads(self.receipt.read_bytes())
        del body["integritySha256"]
        body["newMeaningProof"]["derivedMeaning"]["rankingAxisSign"] = -1
        self.receipt.unlink()
        admission._v6_checkpoint(self.receipt, body)
        with self.assertRaisesRegex(ValueError, "SIGNED_MOMENTUM_RANKING_PROMPT_MEANING_RECEIPT_CHANGED"):
            admission.verify_signed_momentum_ranking_prompt_meaning_across_git_heads(private=self.private)

    def test_cli_requires_independent_a81_and_horizon_requires_a80(self):
        self._prepare_admission()
        claim = {"currentGitHead": ORIGIN["gitHead"], "academicProofTasksAccepted": 80, "fullAcademicProofTasksStillOpen": 349}
        with (patch.dict(os.environ, {"LOCALAPPDATA": str(self.private)}),
              patch.object(cli, "advance_all_eligible_academic_actions", return_value=claim),
              patch("app_generator.runtime.v3_long_horizon_development.read_long_horizon_development", return_value=self.origin),
              patch.object(cli, "verify_signed_momentum_ranking_prompt_meaning_across_git_heads",
                           side_effect=lambda **_: admission.verify_signed_momentum_ranking_prompt_meaning_across_git_heads(
                               private=self.private)),
              redirect_stdout(StringIO()) as output):
            self.assertEqual(cli.main([]), 2)
            self.assertFalse(json.loads(output.getvalue())["academicAcceptanceAdvanced"])
            accepted = admission.admit_signed_momentum_ranking_prompt_meaning(private=self.private)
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
              patch.object(horizon, "verify_signed_momentum_ranking_prompt_meaning_across_git_heads", return_value=accepted),
              redirect_stdout(StringIO()) as output):
            self.assertEqual(horizon.main(), 2)
        self.assertEqual(json.loads(output.getvalue())["status"],
                         "BOSLA_SIGNED_MOMENTUM_RANKING_PROMPT_MEANING_FRONTIER_UNTRUSTED")


@skipUnless(os.name == "nt" and os.environ.get("BOSLA_OWNER_ACADEMIC_TESTS") == "1",
            "Original Serway and signed fifteenth V36 partition are owner-only")
class OwnerSignedMomentumRankingPromptMeaning(TestCase):
    def test_original_serway_and_signed_fifteenth_partition_reprove_ranking_prompt_meaning(self):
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
        self.assertNotIn("surfacePath", row)
        self.assertEqual(row["surfaceSha256"], proof["surfaceSha256"])

    def test_frozen_owner_candidate_matches_signed_a81_equivalence_row(self):
        private = Path(os.environ["LOCALAPPDATA"]) / "Microvid" / "BoslaV3ReviewYoga6"
        checkpoint = admission.read_long_horizon_development(private)
        ready = {key: checkpoint[key] for key in ("gitHead", "proposalSha256")}
        folder, v36, _, _, candidate = first._bound_inputs(private, ready)
        raw = candidate.read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), science._CANDIDATE_SHA)
        partition = admission._signed(folder, f"{dispatch._PREFIX}{science._POSITION:02}.json", ready)
        self.assertEqual(v36["integritySha256"], checkpoint["signedV36ReceiptSha256"])
        self.assertEqual(v36["signedPartitionHashes"][INDEX]["signedEvidenceSha256"], partition["integritySha256"])
        queue = science.plan_full_semantic_proofs(package=json.loads(raw), source_sha256=science._SOURCE_SHA)
        task, = (task for task in queue["tasks"] if task["activityId"] == science._ACTIVITY
                 and task["kind"] == science._KIND and task["surfacePath"] == science._SURFACE)
        row, = (row for row in partition["activity"]["evidenceRows"] if row["taskId"] == task["taskId"])
        self.assertEqual(row["kind"], task["kind"])
        self.assertEqual(row["surfaceSha256"], task["surfaceSha256"])
        self.assertEqual(row["status"], "BOUNDED_SUPPORT_ONLY_REVIEW_REQUIRED")
