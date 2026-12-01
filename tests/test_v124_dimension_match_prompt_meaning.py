"""Interactive 02 exact models, V36 row serialization, and read-only owner reproof."""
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

from app_generator.runtime import v3_classification_answer_logic_meaning_academic_admission as previous
from app_generator.runtime import v3_classification_prompt_meaning_academic_admission as partition_binding
from app_generator.runtime import v3_dimension_match_answer_logic_meaning_academic_admission as answer_admission
from app_generator.runtime import v3_dimension_match_explanation_meaning_academic_admission as explanation_admission
from app_generator.runtime import v3_dimension_match_prompt_meaning_academic_admission as admission
from app_generator.runtime import v3_first_academic_proof_admission as first
from app_generator.runtime import v3_incremental_signed_science_progress as progress
from app_generator.runtime import v3_post_v35_semantic_task_dispatch as dispatch
from app_generator.validation import section91_dimension_match_answer_logic_meaning_proof as answer_science
from app_generator.validation import section91_dimension_match_explanation_meaning_proof as explanation_science
from app_generator.validation import section91_dimension_match_prompt_meaning_proof as science
from app_generator.validation import section91_semantic_task_executor as executor
from app_generator.validation.malay_conservation_lexicon import ROOTS, _replace_in_malay
from scripts import auto_advance_bosla_academic_frontier as cli
from scripts import show_bosla_long_horizon as horizon
from scripts.check_regression_contract import (
    LEDGER_RE,
    _automatic_remedy_errors,
    _checkpoint_freshness_errors,
    _family_history_errors,
    _python_has_test,
)

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = {"gitHead": "a" * 40, "proposalSha256": "b" * 64}
CURRENT = {"gitHead": "c" * 40, "proposalSha256": "d" * 64}
POSITION = science._POSITION - 1


class DimensionMatchPromptMeaning(TestCase):
    @staticmethod
    def encode(package):
        return (json.dumps(package, ensure_ascii=False, indent=2) + "\n").encode("utf8")

    def setUp(self):
        self.private = Path(self.enterContext(TemporaryDirectory(dir=ROOT)))
        self.frontier = self.private / "long-horizon-development" / admission._FRONTIER
        self.source = self.private / "synthetic-identity.bin"
        self.source.write_bytes(b"synthetic identity only")
        self.source_sha = sha256(self.source.read_bytes()).hexdigest()
        draft = json.loads((ROOT / "content/chapter-9/section-9-1/package.json").read_bytes())
        self.package = _replace_in_malay(draft, "", [], dict.fromkeys((root for root, _, _ in ROOTS), 0))
        self.raw = self.encode(self.package)
        self.assertEqual(sha256(self.raw).hexdigest(), science._CANDIDATE_SHA)
        self.candidate = self.private / "candidate.json"
        self.candidate.write_bytes(self.raw)
        self.anchor = {"activityId": science._ACTIVITY, "physicalPage": 1, "passageSha256": "e" * 64,
                       "uniquePagePassageLocated": True}
        self.axioms = dict.fromkeys(science._PREMISES, 1)
        for module in (science, answer_science, executor, dispatch, first, admission, answer_admission, partition_binding):
            self.enterContext(patch.object(module, "_SOURCE_SHA", self.source_sha))
        self.enterContext(patch.object(science, "_source_axioms", return_value=self.axioms))
        self.enterContext(patch.object(science, "extract_pages", return_value=("", "", "")))
        self.enterContext(patch.object(science, "_source_activity_anchors", return_value=[self.anchor]))
        self.enterContext(patch.object(explanation_science, "_SOURCE_SHA", self.source_sha))
        self.enterContext(patch.object(explanation_admission, "_SOURCE_SHA", self.source_sha))

    def prove(self):
        return science.independently_prove_dimension_match_prompt_meaning(
            source_pdf=self.source, candidate_path=self.candidate,
        )

    def prove_answer_logic(self):
        return answer_science.independently_prove_dimension_match_answer_logic_meaning(
            source_pdf=self.source, candidate_path=self.candidate,
        )

    def prove_explanation(self):
        return explanation_science.independently_prove_dimension_match_explanation_meaning(
            source_pdf=self.source, candidate_path=self.candidate,
        )

    def test_explanation_derives_vector_force_and_si_meaning_in_all_locales(self):
        proof = self.prove_explanation()
        self.assertEqual((proof["kind"], proof["surfacePath"]), (science._KIND, "explanation"))
        self.assertEqual(proof["localeMeanings"], dict.fromkeys(("en", "ms", "zh"), {
            "netForceOnParticle": True, "instantaneousMomentumRate": True, "forceLaw": "dp/dt",
            "forceChangesMomentum": True, "timeQuotientChangesMeaningAndUnits": True,
            "momentumUnit": "kg·m/s", "timeQuotientUnit": "kg·m/s²", "namedUnit": "N",
        }))
        changing = proof["exactModels"]["acceleratingParticle"]
        self.assertEqual(changing["netForce"], ["0", "-2"])
        self.assertEqual(changing["intervalAverageForce"], ["1/4", "-11/4"])
        self.assertEqual(changing["momentumPerTime"], ["2", "0"])
        coasting = proof["exactModels"]["coastingParticle"]
        self.assertEqual(coasting["netForce"], ["0", "0"])
        self.assertEqual(coasting["momentumPerTime"], ["-3", "3/2"])
        self.assertEqual(coasting["momentumPerShiftedTime"], ["-9/5", "9/10"])
        self.assertFalse(proof["academicTaskAccepted"])
        for passage in self.package["activities"][POSITION]["explanation"].values():
            self.assertNotIn(passage, json.dumps(proof, ensure_ascii=False))

    def test_explanation_rejects_rehashed_changes_to_each_locale(self):
        for locale, before, after in (
            ("en", "net force acting", "force acting"),
            ("en", "time rate of change", "time quotient"),
            ("ms", "dp/dt", "p/t"),
            ("ms", "mengubah makna", "mengekalkan makna"),
            ("zh", "变为 kg·m/s²", "变为 kg·m/s"),
            ("zh", "（牛顿）", "（焦耳）"),
        ):
            with self.subTest(locale=locale, after=after):
                package = deepcopy(self.package)
                surface = package["activities"][POSITION]["explanation"]
                self.assertIn(before, surface[locale])
                surface[locale] = surface[locale].replace(before, after)
                raw = self.encode(package)
                self.candidate.write_bytes(raw)
                pin = sha256(raw).hexdigest()
                with (patch.object(explanation_science, "_CANDIDATE_SHA", pin),
                      patch.object(science, "_CANDIDATE_SHA", pin),
                      self.assertRaisesRegex(ValueError, "EXPLANATION_MEANING_DISAGREES_WITH_MOMENTUM_LAW")):
                    self.prove_explanation()

    def test_explanation_rejects_force_fault_and_source_drift(self):
        with (patch.object(explanation_science, "_force", return_value=(0, 0)),
              self.assertRaisesRegex(ValueError, "VECTOR_MOMENTUM_RATE_OR_IMPULSE_NOT_REDERIVED")):
            self.prove_explanation()
        with (patch.object(science, "_source_axioms", return_value={}),
              self.assertRaisesRegex(ValueError, "ORIGINAL_DIMENSION_PREMISES_MISSING")):
            self.prove_explanation()

        def mutate_source(path):
            path.write_bytes(b"changed synthetic identity")
            return ("", "", "")

        with (patch.object(science, "extract_pages", side_effect=mutate_source),
              self.assertRaisesRegex(ValueError, "SOURCE_CHANGED_DURING_EXTRACTION")):
            self.prove_explanation()

    def test_answer_logic_rederives_all_locale_laws_and_exact_rate_controls(self):
        proof = self.prove_answer_logic()
        prompt = self.prove()
        self.assertEqual((proof["kind"], proof["surfacePath"]), (science._KIND, "answerLogic"))
        self.assertNotEqual(proof["taskId"], prompt["taskId"])
        self.assertEqual(proof["localeMeanings"], dict.fromkeys(("en", "ms", "zh"), {
            "product": True, "mass_dimension": True, "force_law": "dp/dt", "velocity_law": "dr/dt",
            "momentum_dimension": "ML/T", "force_dimension": "ML/T²", "velocity_dimension": "L/T",
            "momentum_unit": "kg·m/s", "force_unit": "N", "velocity_unit": "m/s",
        }))
        constant, varying = proof["exactModels"]["differentialControls"]
        self.assertEqual(constant["positionRate"], "17/4")
        self.assertEqual(constant["momentumRate"], "5")
        self.assertEqual(constant["momentumPerTime"], "17")
        self.assertEqual(varying["initialMomentum"], "-5")
        self.assertEqual(varying["initialMomentumRate"], "0")
        self.assertEqual(varying["momentumRate"], "15")
        self.assertEqual(varying["oneSecondAverageMomentumRate"], "20")
        self.assertFalse(proof["academicTaskAccepted"])
        self.assertNotIn(self.package["activities"][POSITION]["answerLogic"]["en"], json.dumps(proof))

    def test_answer_logic_rejects_rehashed_locale_meaning_mutations(self):
        for locale, before, after in (
            ("en", "dp/dt", "p/t"), ("ms", "jisim darab halaju", "jisim tambah halaju"),
            ("zh", "dr/dt", "r/t"), ("ms", "unit N", "unit kg·m/s"),
            ("en", "dimensions ML/T²", "dimensions ML/T"), ("zh", "质量乘以长度", "长度"),
        ):
            with self.subTest(locale=locale, after=after):
                package = deepcopy(self.package)
                surface = package["activities"][POSITION]["answerLogic"]
                self.assertIn(before, surface[locale])
                surface[locale] = surface[locale].replace(before, after)
                raw = self.encode(package)
                self.candidate.write_bytes(raw)
                pin = sha256(raw).hexdigest()
                with (patch.object(answer_science, "_CANDIDATE_SHA", pin),
                      patch.object(science, "_CANDIDATE_SHA", pin),
                      self.assertRaisesRegex(ValueError, "ANSWER_LOGIC_MEANING_DISAGREES_WITH_MOTION_LAWS")):
                    self.prove_answer_logic()

    def test_answer_logic_rejects_incorrect_derivative_and_source_drift(self):
        with (patch.object(answer_science, "_derivative", side_effect=lambda coefficients: coefficients[1:]),
              self.assertRaisesRegex(ValueError, "DIFFERENTIAL_LAWS_NOT_REDERIVED")):
            self.prove_answer_logic()

        def mutate_source(path):
            path.write_bytes(b"changed synthetic identity")
            return ("", "", "")

        with (patch.object(science, "extract_pages", side_effect=mutate_source),
              self.assertRaisesRegex(ValueError, "SOURCE_CHANGED_DURING_EXTRACTION")):
            self.prove_answer_logic()

    def test_complete_prompt_derives_language_independent_dimension_matches(self):
        proof = self.prove()
        self.assertEqual((proof["kind"], proof["surfacePath"]), (science._KIND, "prompt"))
        self.assertEqual(proof["localeMeanings"], dict.fromkeys(("en", "ms", "zh"), {
            "match": True, "eachQuantity": True, "requiresBothDefinitionAndBaseSIDimensions": True,
        }))
        self.assertEqual(proof["dimensionExponents"], {
            "item-linear-momentum": [1, 1, -1], "item-net-force": [1, 1, -2], "item-velocity": [0, 1, -1],
        })
        self.assertEqual(proof["placementsByLocale"], dict.fromkeys(("en", "ms", "zh"), {
            "item-linear-momentum": "target-desc-momentum",
            "item-net-force": "target-desc-force",
            "item-velocity": "target-desc-velocity",
        }))
        constant, varying = proof["exactModels"]
        self.assertEqual(constant["evaluated"], {
            "item-velocity": "17/4", "item-linear-momentum": "17/2", "item-net-force": "5",
        })
        self.assertEqual(varying["initial"]["item-net-force"], "0")
        self.assertEqual(varying["evaluated"]["item-net-force"], "15")
        self.assertEqual(varying["rescaled"]["item-net-force"], "315/32")
        self.assertFalse(proof["academicTaskAccepted"])

    def test_rehashed_prompt_and_context_mutations_fail_closed(self):
        for locale, before, after in (("en", "each", "some"), ("ms", "definisi fizikal dan", "definisi fizikal atau"),
                                      ("zh", "匹配", "比较")):
            with self.subTest(locale=locale):
                package = deepcopy(self.package)
                prompt = package["activities"][POSITION]["prompt"]
                self.assertIn(before, prompt[locale])
                prompt[locale] = prompt[locale].replace(before, after)
                raw = self.encode(package)
                self.candidate.write_bytes(raw)
                with self.assertRaisesRegex(ValueError, "EXACT_SERWAY_AND_V20_REQUIRED"):
                    self.prove()
                with (patch.object(science, "_CANDIDATE_SHA", sha256(raw).hexdigest()),
                      self.assertRaisesRegex(ValueError, "PROMPT_MEANING_DISAGREES")):
                    self.prove()
        prompt = self.package["activities"][POSITION]["prompt"]
        with self.assertRaisesRegex(ValueError, "LOCALES_REQUIRED"):
            science._interpret_prompt({"en": prompt["en"], "ms": prompt["ms"]})
        with self.assertRaisesRegex(ValueError, "UNSUPPORTED_COMPLETE"):
            science._interpret_prompt({**prompt, "en": prompt["en"] + " Skip force."})

        interaction = self.package["activities"][POSITION]["interaction"]
        signatures = science._dimension_signatures()
        for locale, before, after in (
            ("en", "ML/T²", "ML/T"), ("ms", "kg·m/s²", "kg·m/s"),
            ("zh", "线动量对时间的变化率", "位置对时间的变化率"),
        ):
            with self.subTest(locale=locale):
                changed = deepcopy(interaction)
                force = next(row["label"] for row in changed["targets"] if row["id"] == "target-desc-force")
                self.assertIn(before, force[locale])
                force[locale] = force[locale].replace(before, after)
                with self.assertRaisesRegex(ValueError, "TARGET_DISAGREES_WITH_DERIVATION"):
                    science._match_interaction(changed, signatures)
        changed = deepcopy(interaction)
        changed["placements"][0]["targetId"] = "target-desc-force"
        with self.assertRaisesRegex(ValueError, "PLACEMENTS_DISAGREE"):
            science._match_interaction(changed, signatures)

    def test_source_and_dimension_rate_faults_fail_closed(self):
        signatures = science._dimension_signatures()
        signatures["item-net-force"] = ("momentumRate", [1, 1, -1], "N")
        with self.assertRaisesRegex(ValueError, "DIMENSIONAL_SCALING_NOT_DERIVED"):
            science._exact_models(signatures)
        with (patch.object(science, "_source_axioms", return_value={}),
              self.assertRaisesRegex(ValueError, "ORIGINAL_DIMENSION_PREMISES_MISSING")):
            self.prove()
        with (patch.object(science, "_source_activity_anchors", return_value=[{**self.anchor, "physicalPage": 4}]),
              self.assertRaisesRegex(ValueError, "ORIGINAL_DIMENSION_SOURCE_ANCHOR_MISSING")):
            self.prove()

        def mutate_candidate(_):
            self.candidate.write_bytes(self.raw + b" ")
            return ("", "", "")

        with (patch.object(science, "extract_pages", side_effect=mutate_candidate),
              self.assertRaisesRegex(ValueError, "SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")):
            self.prove()
        self.candidate.write_bytes(self.raw)

        def mutate_source(path):
            path.write_bytes(b"changed synthetic identity")
            return ("", "", "")

        with (patch.object(science, "extract_pages", side_effect=mutate_source),
              self.assertRaisesRegex(ValueError, "SOURCE_CHANGED_DURING_EXTRACTION")):
            self.prove()
        with self.assertRaisesRegex(ValueError, "EXACT_SERWAY_AND_V20_REQUIRED"):
            self.prove()

    def install_v36(self, ready, *, substitute=False):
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
            rows = evidence["activityEvidenceRows"][POSITION]["evidenceRows"]
            meaning, = (row for row in rows if row["taskId"] == self.task_id)
            scientific, = (row for row in rows if row["taskId"] == self.scientific_id)
            self.assertNotIn("surfacePath", meaning)
            self.assertEqual(meaning["surfaceSha256"], scientific["surfaceSha256"])
            if substitute:
                meaning["taskId"] = scientific["taskId"]
                evidence["activityEvidenceRowsSha256"] = science._digest(evidence["activityEvidenceRows"])
            return evidence

        with (patch.object(dispatch, "_preflight", return_value=(folder, None, None, None, None)),
              patch.object(dispatch, "audit_semantic_backlog", side_effect=audited_rows),
              patch.object(executor, "_source_axioms", return_value=dict.fromkeys(map(str, range(9)), 1)),
              patch.object(executor, "extract_pages", return_value=()),
              patch.object(executor, "_source_activity_anchors", return_value=[self.anchor] * 18)):
            v36 = dispatch.run_post_v35_semantic_task_dispatch(ROOT, self.private, ready, {}, {}, {}, v35)
        audit = admission._v6_checkpoint(folder / admission._REGISTRY_RECEIPT, {
            **ready, "status": admission._REGISTRY_STATUS, "publicationAuthorized": False,
            "independentlyPreviouslyAcceptedAcademicTasks": 2,
            "sourceBoundRegistryAudit": {"signedV36Sha256": v36["integritySha256"]},
        })
        checkpoint = {
            **ready, "sourceSha256": self.source_sha, "candidateSha256": science._CANDIDATE_SHA,
            "academicAcceptedProofTaskCount": 0, "fullSemanticProofTasksStillOpen": 429,
            "completeAcademicProofGatesStillOpen": 90, "signedV36ReceiptSha256": v36["integritySha256"],
        }
        event = self.frontier.parent / ready["gitHead"] / ready["proposalSha256"] / first._EVENT
        event.parent.mkdir(parents=True)
        admission._v6_checkpoint(event, checkpoint)
        return folder, checkpoint, audit

    def prepare_signed_inputs(self, *, surface="prompt", origin_substitution=False, current_substitution=False):
        (self.private / first._SOURCE_BINDING).write_text(json.dumps({"sourcePdf": str(self.source)}), encoding="utf8")
        tasks = science.plan_full_semantic_proofs(package=self.package, source_sha256=self.source_sha)["tasks"]
        self.task_id, = (row["taskId"] for row in tasks if row["activityId"] == science._ACTIVITY
                         and row["kind"] == science._KIND and row["surfacePath"] == surface)
        self.scientific_id, = (row["taskId"] for row in tasks if row["activityId"] == science._ACTIVITY
                               and row["kind"] == "COMPLETE_SCIENTIFIC_MEANING" and row["surfacePath"] == surface)
        a1 = next(row["taskId"] for row in tasks if row["activityId"] == "act-mcq-01-vector-nature"
                  and row["kind"] == "MCQ_DISTRACTOR_SCIENCE")
        self.enterContext(patch.object(first, "_ID", a1))
        folder, self.origin, audit = self.install_v36(ORIGIN, substitute=origin_substitution)
        _, self.current, _ = self.install_v36(CURRENT, substitute=current_substitution)
        self.receipt = folder / admission._RECEIPT
        self.ready = self.origin
        for module in (admission, first, progress):
            self.enterContext(patch.object(module, "read_long_horizon_development", side_effect=lambda _: self.ready))
        self.prior = {
            "status": "SYNTHETIC_A69_REVERIFIED", "acceptedAcademicTaskIds": [f"{i:064x}" for i in range(68)],
            "independentlyAcceptedAcademicTasks": 68, "fullAcademicTasksStillOpen": 361,
            "classificationAnswerLogicMeaningReceiptSha256": "f" * 64, "completeAcademicProofGatesStillOpen": 90,
            "fullAcademicActivityPASS": 0, "publicationAuthorized": False, "newProviderCalls": 0,
        }
        self.enterContext(patch.object(admission, "verify_classification_answer_logic_meaning_across_git_heads",
                                      side_effect=self.verify_predecessor))
        self.enterContext(patch.object(admission, "verify_registry_audit", return_value={
            "gitHead": ORIGIN["gitHead"], "independentlyAcceptedAcademicTasks": 2,
            "signedV36Sha256": self.origin["signedV36ReceiptSha256"], "registryReceiptSha256": audit["integritySha256"],
        }))

    def verify_predecessor(self, *, private):
        self.assertEqual(private, self.private)
        return {**self.prior, "currentGitHead": self.ready["gitHead"]}

    def test_signed_science_row_with_same_surface_is_rejected(self):
        self.prepare_signed_inputs(origin_substitution=True)
        with self.assertRaisesRegex(ValueError, "V36_DIMENSION_MATCH_PROMPT_MEANING_TASK_NOT_REPROVEN"):
            admission.admit_dimension_match_prompt_meaning(private=self.private)
        self.assertFalse(self.receipt.exists())
        self.assertFalse(self.frontier.exists())

    def test_missing_predecessor_and_interrupted_admission_are_restart_safe(self):
        self.prepare_signed_inputs()
        with (patch.object(admission, "verify_classification_answer_logic_meaning_across_git_heads", return_value={}),
              self.assertRaisesRegex(ValueError, "SCIENCE_FRONTIER_NOT_INDEPENDENT")):
            admission.admit_dimension_match_prompt_meaning(private=self.private)
        self.assertFalse(self.receipt.exists())
        write = admission._v6_checkpoint

        def interrupt(path, body):
            if path == self.frontier:
                raise OSError("interrupted before frontier")
            return write(path, body)

        with (patch.object(admission, "_v6_checkpoint", side_effect=interrupt),
              self.assertRaisesRegex(OSError, "interrupted before frontier")):
            admission.admit_dimension_match_prompt_meaning(private=self.private)
        original = self.receipt.read_bytes()
        self.assertFalse(self.frontier.exists())
        accepted = admission.admit_dimension_match_prompt_meaning(private=self.private)
        self.assertEqual(accepted["acceptedAcademicTaskIds"], [*self.prior["acceptedAcademicTaskIds"], self.task_id])
        self.assertNotIn(self.scientific_id, accepted["acceptedAcademicTaskIds"])
        self.assertEqual((accepted["independentlyAcceptedAcademicTasks"], accepted["fullAcademicTasksStillOpen"]), (69, 360))
        self.ready = self.current
        with (patch.object(admission, "_v6_checkpoint", side_effect=AssertionError("unexpected write")),
              patch.object(admission, "_original_proof", wraps=admission._original_proof) as prove):
            carried = admission.admit_dimension_match_prompt_meaning(private=self.private)
        self.assertTrue(carried["carriedAcrossGitHead"])
        self.assertEqual([(call.kwargs["ready"], call.kwargs["historical"]) for call in prove.call_args_list],
                         [(ORIGIN, True), (CURRENT, False)])
        self.assertEqual(self.receipt.read_bytes(), original)

    def test_current_head_substitution_quarantines_only_a70(self):
        self.prepare_signed_inputs(current_substitution=True)
        admission.admit_dimension_match_prompt_meaning(private=self.private)
        self.frontier.with_name(previous._FRONTIER).touch()
        self.ready = self.current
        with patch.object(previous, "verify_classification_answer_logic_meaning_across_git_heads",
                          side_effect=self.verify_predecessor):
            result = progress.reconcile_independent_science(
                private=self.private, state={}, head=CURRENT["gitHead"], now="2026-11-30T00:00:00+00:00", cycle=1,
            )
        self.assertEqual((result["acceptedCount"], result["pendingCount"]), (68, 361))
        self.assertEqual(result["higherFrontiersQuarantined"], [{"count": 69, "class": "ValueError"}])

    def prepare_answer_logic_inputs(self, **kwargs):
        self.prepare_signed_inputs(surface=kwargs.pop("surface", "answerLogic"), **kwargs)
        self.answer_receipt = self.receipt.with_name(answer_admission._RECEIPT)
        self.answer_frontier = self.frontier.with_name(answer_admission._FRONTIER)
        self.enterContext(patch.object(answer_admission, "read_long_horizon_development",
                                       side_effect=lambda _: self.ready))
        self.enterContext(patch.object(answer_admission, "verify_registry_audit", admission.verify_registry_audit))

    def prepare_explanation_inputs(self, **kwargs):
        self.prepare_answer_logic_inputs(surface="explanation", **kwargs)
        self.explanation_receipt = self.receipt.with_name(explanation_admission._RECEIPT)
        self.explanation_frontier = self.frontier.with_name(explanation_admission._FRONTIER)
        self.enterContext(patch.object(explanation_admission, "read_long_horizon_development",
                                       side_effect=lambda _: self.ready))
        self.enterContext(patch.object(explanation_admission, "verify_registry_audit", admission.verify_registry_audit))

    def test_explanation_rejects_substituted_scientific_row(self):
        self.prepare_explanation_inputs(origin_substitution=True)
        admission.admit_dimension_match_prompt_meaning(private=self.private)
        answer_admission.admit_dimension_match_answer_logic_meaning(private=self.private)
        with self.assertRaisesRegex(ValueError, "V36_DIMENSION_MATCH_EXPLANATION_MEANING_TASK_NOT_REPROVEN"):
            explanation_admission.admit_dimension_match_explanation_meaning(private=self.private)
        self.assertFalse(self.explanation_receipt.exists())
        self.assertFalse(self.explanation_frontier.exists())

    def test_explanation_requires_a71_and_recovers_interrupted_admission_across_heads(self):
        self.prepare_explanation_inputs()
        admission.admit_dimension_match_prompt_meaning(private=self.private)
        with self.assertRaisesRegex(ValueError, "LONG_HORIZON_MISSING_OR_UNSAFE_STATE"):
            explanation_admission.admit_dimension_match_explanation_meaning(private=self.private)
        self.assertFalse(self.explanation_receipt.exists())
        prior = answer_admission.admit_dimension_match_answer_logic_meaning(private=self.private)
        a71_bytes = self.answer_receipt.read_bytes()
        write = explanation_admission._v6_checkpoint

        def interrupt(path, body):
            if path == self.explanation_frontier:
                raise OSError("interrupted before A72 frontier")
            return write(path, body)

        with (patch.object(explanation_admission, "_v6_checkpoint", side_effect=interrupt),
              self.assertRaisesRegex(OSError, "interrupted before A72 frontier")):
            explanation_admission.admit_dimension_match_explanation_meaning(private=self.private)
        original = self.explanation_receipt.read_bytes()
        self.assertFalse(self.explanation_frontier.exists())
        accepted = explanation_admission.admit_dimension_match_explanation_meaning(private=self.private)
        body = json.loads(original)
        self.assertEqual(body["previousDimensionMatchAnswerLogicMeaningReceiptSha256"],
                         prior["dimensionMatchAnswerLogicMeaningReceiptSha256"])
        self.assertEqual(body["newMeaningProof"]["exactModelsSha256"],
                         science._digest(self.prove_explanation()["exactModels"]))
        self.assertEqual(accepted["acceptedAcademicTaskIds"], [*prior["acceptedAcademicTaskIds"], self.task_id])
        self.assertNotIn(self.scientific_id, accepted["acceptedAcademicTaskIds"])
        self.assertEqual((accepted["independentlyAcceptedAcademicTasks"], accepted["fullAcademicTasksStillOpen"]), (71, 358))

        self.ready = self.current
        with (patch.object(explanation_admission, "_v6_checkpoint", side_effect=AssertionError("unexpected write")),
              patch.object(explanation_admission, "_original_proof", wraps=explanation_admission._original_proof) as prove):
            carried = explanation_admission.admit_dimension_match_explanation_meaning(private=self.private)
        self.assertTrue(carried["carriedAcrossGitHead"])
        self.assertEqual([(call.kwargs["ready"], call.kwargs["historical"]) for call in prove.call_args_list],
                         [(ORIGIN, True), (CURRENT, False)])
        self.assertEqual(self.explanation_receipt.read_bytes(), original)
        self.assertEqual(self.answer_receipt.read_bytes(), a71_bytes)

    def test_explanation_invalid_current_row_preserves_verified_a71(self):
        self.prepare_explanation_inputs(current_substitution=True)
        admission.admit_dimension_match_prompt_meaning(private=self.private)
        answer_admission.admit_dimension_match_answer_logic_meaning(private=self.private)
        explanation_admission.admit_dimension_match_explanation_meaning(private=self.private)
        self.ready = self.current
        result = progress.reconcile_independent_science(
            private=self.private, state={}, head=CURRENT["gitHead"], now="2026-11-30T00:00:00+00:00", cycle=1,
        )
        self.assertEqual((result["acceptedCount"], result["pendingCount"]), (70, 359))
        self.assertEqual(result["higherFrontiersQuarantined"], [{"count": 71, "class": "ValueError"}])

    def test_explanation_cli_requires_readback_and_horizon_requires_a71(self):
        self.prepare_explanation_inputs()
        admission.admit_dimension_match_prompt_meaning(private=self.private)
        answer_admission.admit_dimension_match_answer_logic_meaning(private=self.private)
        claim = {"currentGitHead": ORIGIN["gitHead"], "academicProofTasksAccepted": 71, "fullAcademicProofTasksStillOpen": 358}
        with (patch.dict(os.environ, {"LOCALAPPDATA": str(self.private)}),
              patch.object(cli, "advance_all_eligible_academic_actions", return_value=claim),
              patch("app_generator.runtime.v3_long_horizon_development.read_long_horizon_development", return_value=self.origin),
              patch.object(cli, "verify_dimension_match_explanation_meaning_across_git_heads",
                           side_effect=lambda **_: explanation_admission.verify_dimension_match_explanation_meaning_across_git_heads(
                               private=self.private,
                           )),
              redirect_stdout(StringIO()) as output):
            self.assertEqual(cli.main([]), 2)
            self.assertFalse(json.loads(output.getvalue())["academicAcceptanceAdvanced"])
            accepted = explanation_admission.admit_dimension_match_explanation_meaning(private=self.private)
            output.seek(0)
            output.truncate()
            self.assertEqual(cli.main([]), 0)
            self.assertEqual(json.loads(output.getvalue()), claim)

        frontier = self.private / "Microvid" / "BoslaV3ReviewYoga6" / "long-horizon-development" / explanation_admission._FRONTIER
        frontier.parent.mkdir(parents=True)
        frontier.write_bytes(self.explanation_frontier.read_bytes())
        checkpoint = {
            **self.origin, "consecutiveZeroProofCodeHeads": 0, "nextUnfinishedDevelopmentAction": "TEST",
            "nextActionStatus": "TEST", "sourceFreeRecoveryMayContinue": True,
            "unboundedCodeWritingAgentConfiguredHere": False, "publicationAuthorized": False,
        }
        with (patch.dict(os.environ, {"LOCALAPPDATA": str(self.private)}),
              patch.object(horizon, "read_long_horizon_development", return_value=checkpoint),
              patch.object(horizon, "verify_dimension_match_explanation_meaning_across_git_heads", return_value=accepted),
              redirect_stdout(StringIO()) as output):
            self.assertEqual(horizon.main(), 2)
        self.assertEqual(json.loads(output.getvalue())["status"], "BOSLA_DIMENSION_MATCH_EXPLANATION_MEANING_FRONTIER_UNTRUSTED")

    def test_explanation_rejects_rehashed_receipt_with_wrong_model_digest(self):
        self.prepare_explanation_inputs()
        admission.admit_dimension_match_prompt_meaning(private=self.private)
        answer_admission.admit_dimension_match_answer_logic_meaning(private=self.private)
        explanation_admission.admit_dimension_match_explanation_meaning(private=self.private)
        forged = json.loads(self.explanation_receipt.read_bytes())
        del forged["integritySha256"]
        forged["newMeaningProof"]["exactModelsSha256"] = "0" * 64
        self.explanation_receipt.unlink()
        explanation_admission._v6_checkpoint(self.explanation_receipt, forged)
        with self.assertRaisesRegex(ValueError, "SIGNED_DIMENSION_MATCH_EXPLANATION_MEANING_CHANGED"):
            explanation_admission.verify_dimension_match_explanation_meaning_across_git_heads(private=self.private)

    def test_answer_logic_rejects_same_surface_science_row_in_signed_partition(self):
        self.prepare_answer_logic_inputs(origin_substitution=True)
        admission.admit_dimension_match_prompt_meaning(private=self.private)
        with self.assertRaisesRegex(ValueError, "V36_DIMENSION_MATCH_ANSWER_LOGIC_MEANING_TASK_NOT_REPROVEN"):
            answer_admission.admit_dimension_match_answer_logic_meaning(private=self.private)
        self.assertFalse(self.answer_receipt.exists())
        self.assertFalse(self.answer_frontier.exists())

    def test_answer_logic_requires_a70_and_recovers_interrupted_admission_across_heads(self):
        self.prepare_answer_logic_inputs()
        with self.assertRaisesRegex(ValueError, "LONG_HORIZON_MISSING_OR_UNSAFE_STATE"):
            answer_admission.admit_dimension_match_answer_logic_meaning(private=self.private)
        self.assertFalse(self.answer_receipt.exists())
        prompt = admission.admit_dimension_match_prompt_meaning(private=self.private)
        a70_receipt = self.receipt.read_bytes()
        write = answer_admission._v6_checkpoint

        def interrupt(path, body):
            if path == self.answer_frontier:
                raise OSError("interrupted before A71 frontier")
            return write(path, body)

        with (patch.object(answer_admission, "_v6_checkpoint", side_effect=interrupt),
              self.assertRaisesRegex(OSError, "interrupted before A71 frontier")):
            answer_admission.admit_dimension_match_answer_logic_meaning(private=self.private)
        original = self.answer_receipt.read_bytes()
        self.assertFalse(self.answer_frontier.exists())
        accepted = answer_admission.admit_dimension_match_answer_logic_meaning(private=self.private)
        self.assertEqual(accepted["acceptedAcademicTaskIds"], [*prompt["acceptedAcademicTaskIds"], self.task_id])
        self.assertNotIn(self.scientific_id, accepted["acceptedAcademicTaskIds"])
        self.assertEqual((accepted["independentlyAcceptedAcademicTasks"], accepted["fullAcademicTasksStillOpen"]), (70, 359))
        self.assertEqual(json.loads(original)["previousDimensionMatchPromptMeaningReceiptSha256"],
                         prompt["dimensionMatchPromptMeaningReceiptSha256"])

        self.ready = self.current
        with (patch.object(answer_admission, "_v6_checkpoint", side_effect=AssertionError("unexpected write")),
              patch.object(answer_admission, "_original_proof", wraps=answer_admission._original_proof) as prove):
            carried = answer_admission.admit_dimension_match_answer_logic_meaning(private=self.private)
        self.assertTrue(carried["carriedAcrossGitHead"])
        self.assertEqual([(call.kwargs["ready"], call.kwargs["historical"]) for call in prove.call_args_list],
                         [(ORIGIN, True), (CURRENT, False)])
        self.assertEqual(self.answer_receipt.read_bytes(), original)
        self.assertEqual(self.receipt.read_bytes(), a70_receipt)

    def test_answer_logic_wrong_current_row_preserves_verified_a70(self):
        self.prepare_answer_logic_inputs(current_substitution=True)
        admission.admit_dimension_match_prompt_meaning(private=self.private)
        answer_admission.admit_dimension_match_answer_logic_meaning(private=self.private)
        self.ready = self.current
        result = progress.reconcile_independent_science(
            private=self.private, state={}, head=CURRENT["gitHead"], now="2026-11-30T00:00:00+00:00", cycle=1,
        )
        self.assertEqual((result["acceptedCount"], result["pendingCount"]), (69, 360))
        self.assertEqual(result["higherFrontiersQuarantined"], [{"count": 70, "class": "ValueError"}])

    def test_answer_logic_replay_rejects_receipt_with_rehashed_locale_claim(self):
        self.prepare_answer_logic_inputs()
        admission.admit_dimension_match_prompt_meaning(private=self.private)
        answer_admission.admit_dimension_match_answer_logic_meaning(private=self.private)
        body = json.loads(self.answer_receipt.read_bytes())
        del body["integritySha256"]
        body["newMeaningProof"]["localeMeanings"]["zh"]["force_law"] = "p/t"
        # The envelope is internally consistent, so readback must reject the rederived proof mismatch.
        self.answer_receipt.unlink()
        answer_admission._v6_checkpoint(self.answer_receipt, body)
        with self.assertRaisesRegex(ValueError, "SIGNED_DIMENSION_MATCH_ANSWER_LOGIC_MEANING_CHANGED"):
            answer_admission.verify_dimension_match_answer_logic_meaning_across_git_heads(private=self.private)

    def test_answer_logic_recovery_registry_reaches_the_normal_entrypoints(self):
        incident = "BSA-20261130-360"
        entries = json.loads((ROOT / "docs/recurrence_registry.json").read_bytes())["incidents"]
        index, = (i for i, row in enumerate(entries) if row["id"] == incident)
        entry = entries[index]
        ledger = (ROOT / "docs/FAILURE_TO_FIX_LEDGER.md").read_text(encoding="utf8")
        checkpoint = (ROOT / "docs/CONTINUATION_CHECKPOINT_LATEST.md").read_text(encoding="utf8")
        self.assertEqual(LEDGER_RE.findall(ledger).count(incident), 1)
        self.assertEqual(_family_history_errors(entry, incident, {row["id"]: row for row in entries[:index]}), [])
        self.assertEqual(_automatic_remedy_errors(entry, incident, ROOT), [])
        self.assertEqual(_checkpoint_freshness_errors(checkpoint, entries), [])
        for case in entry["regressions"]:
            self.assertTrue(_python_has_test((ROOT / case["path"]).read_text(encoding="utf8"), case["marker"]))


@skipUnless(os.name == "nt" and os.environ.get("BOSLA_OWNER_ACADEMIC_TESTS") == "1",
            "Original Serway and signed eleventh V36 partition are owner-only")
class OwnerDimensionMatchPromptMeaning(TestCase):
    def test_original_serway_and_signed_eleventh_partition_reprove_dimension_match_explanation(self):
        private = Path(os.environ["LOCALAPPDATA"]) / "Microvid" / "BoslaV3ReviewYoga6"
        checkpoint = explanation_admission.read_long_horizon_development(private)
        ready = {key: checkpoint[key] for key in ("gitHead", "proposalSha256")}
        _, v36, partition, proof = explanation_admission._original_proof(private=private, ready=ready, historical=False)
        self.assertEqual(v36["integritySha256"], checkpoint["signedV36ReceiptSha256"])
        self.assertEqual((proof["sourceSha256"], proof["candidateSha256"]),
                         (explanation_science._SOURCE_SHA, explanation_science._CANDIDATE_SHA))
        self.assertEqual((proof["kind"], proof["surfacePath"]), (explanation_science._KIND, "explanation"))
        self.assertFalse(proof["academicTaskAccepted"])
        row, = (row for row in partition["activity"]["evidenceRows"] if row["taskId"] == proof["taskId"])
        self.assertNotIn("surfacePath", row)
        self.assertEqual(row["surfaceSha256"], proof["surfaceSha256"])

    def test_original_serway_and_signed_eleventh_partition_reprove_dimension_match_answer_logic(self):
        private = Path(os.environ["LOCALAPPDATA"]) / "Microvid" / "BoslaV3ReviewYoga6"
        checkpoint = answer_admission.read_long_horizon_development(private)
        ready = {key: checkpoint[key] for key in ("gitHead", "proposalSha256")}
        _, v36, partition, proof = answer_admission._original_proof(private=private, ready=ready, historical=False)
        self.assertEqual(v36["integritySha256"], checkpoint["signedV36ReceiptSha256"])
        self.assertEqual((proof["sourceSha256"], proof["candidateSha256"]),
                         (answer_science._SOURCE_SHA, answer_science._CANDIDATE_SHA))
        self.assertEqual((proof["kind"], proof["surfacePath"]), (answer_science._KIND, "answerLogic"))
        self.assertFalse(proof["academicTaskAccepted"])
        row, = (row for row in partition["activity"]["evidenceRows"] if row["taskId"] == proof["taskId"])
        self.assertNotIn("surfacePath", row)
        self.assertEqual(row["surfaceSha256"], proof["surfaceSha256"])

    def test_original_serway_and_signed_eleventh_partition_reprove_dimension_match_prompt(self):
        private = Path(os.environ["LOCALAPPDATA"]) / "Microvid" / "BoslaV3ReviewYoga6"
        checkpoint = admission.read_long_horizon_development(private)
        ready = {key: checkpoint[key] for key in ("gitHead", "proposalSha256")}
        _, v36, partition, proof = admission._original_proof(private=private, ready=ready, historical=False)
        self.assertEqual(v36["integritySha256"], checkpoint["signedV36ReceiptSha256"])
        self.assertEqual((proof["sourceSha256"], proof["candidateSha256"]), (science._SOURCE_SHA, science._CANDIDATE_SHA))
        self.assertEqual((proof["kind"], proof["surfacePath"]), (science._KIND, "prompt"))
        self.assertFalse(proof["academicTaskAccepted"])
        row, = (row for row in partition["activity"]["evidenceRows"] if row["taskId"] == proof["taskId"])
        self.assertNotIn("surfacePath", row)
        self.assertEqual(row["surfaceSha256"], proof["surfaceSha256"])
