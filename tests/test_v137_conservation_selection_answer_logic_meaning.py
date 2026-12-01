"""A85 answer-logic proof against the canonical signed V36 partition."""
import json
import os
from contextlib import redirect_stdout
from copy import deepcopy
from hashlib import sha256
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import patch

from app_generator.runtime import (
    v3_classification_prompt_meaning_academic_admission as binding,
)
from app_generator.runtime import (
    v3_conservation_selection_answer_logic_meaning_academic_admission as admission,
)
from app_generator.runtime import (
    v3_conservation_selection_prompt_meaning_academic_admission as predecessor,
)
from app_generator.runtime import v3_first_academic_proof_admission as first
from app_generator.runtime import v3_incremental_signed_science_progress as progress
from app_generator.runtime import v3_persistent_academic_failure_recovery as recovery
from app_generator.runtime import v3_post_v35_semantic_task_dispatch as dispatch
from app_generator.validation import (
    section91_conservation_selection_answer_logic_meaning_proof as science,
)
from app_generator.validation import (
    section91_conservation_selection_prompt_meaning_proof as prompt_science,
)
from app_generator.validation import section91_semantic_task_executor as executor
from app_generator.validation.malay_conservation_lexicon import ROOTS, _replace_in_malay
from scripts import auto_advance_bosla_academic_frontier as cli
from scripts import show_bosla_long_horizon as horizon
from scripts.check_regression_contract import _automatic_remedy_errors

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = {"gitHead": "a" * 40, "proposalSha256": "b" * 64}
CURRENT = {"gitHead": "c" * 40, "proposalSha256": "d" * 64}
INDEX = science._POSITION - 1


class ConservationSelectionAnswerLogicMeaning(TestCase):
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
        for module in (admission, binding, first, dispatch, executor, science, prompt_science):
            self.enterContext(patch.object(module, "_SOURCE_SHA", self.source_sha))
        self.enterContext(patch.object(prompt_science, "_source_axioms", return_value=prompt_science._PREMISES.copy()))
        self.enterContext(patch.object(prompt_science, "extract_pages", return_value=("", "", "")))
        self.enterContext(patch.object(prompt_science, "_source_activity_anchors", return_value=[self.anchor]))

    def _save_candidate(self, package):
        raw = (json.dumps(package, ensure_ascii=False, indent=2) + "\n").encode("utf8")
        self.candidate.write_bytes(raw)
        return sha256(raw).hexdigest()

    def prove(self):
        return science.independently_prove_conservation_selection_answer_logic_meaning(
            source_pdf=self.source, candidate_path=self.candidate,
        )

    def test_complete_localized_logic_derives_all_four_claims(self):
        proof = self.prove()
        self.assertEqual((proof["kind"], proof["surfacePath"]), (science._KIND, "answerLogic"))
        self.assertNotEqual(proof["taskId"], proof["contextPromptTaskId"])
        expected = {
            "contactLaw": 3, "contactEquation": ["+", 0],
            "netForceLaw": 2, "netForceFormula": "dp/dt",
            "pairRateEquation": ["+", "d(p1 + p2)/dt", 0],
            "pairMomentumConserved": True, "eachPuckMomentumChangesDuringContact": True,
            "nonzeroNetForceFromPartnerDuringContact": True, "netForceEqualsMomentumValue": False,
        }
        self.assertEqual(proof["localeMeanings"], {locale: expected for locale in ("en", "ms", "zh")})
        self.assertFalse(proof["academicTaskAccepted"])
        self.assertEqual(proof["witnessSha256"], science._digest({k: v for k, v in proof.items() if k != "witnessSha256"}))
        encoded = json.dumps(proof, ensure_ascii=False)
        for sentence in self.package["activities"][INDEX]["answerLogic"].values():
            self.assertNotIn(sentence, encoded)

    def test_variable_contact_separates_force_value_rate_and_total_conservation(self):
        models = self.prove()["exactModels"]
        forward = models["forwardVariableContact"]
        self.assertEqual(forward["puckMomentumBefore"], ["0", "5/2"])
        self.assertEqual(forward["puckMomentumAtTime"], ["39/16", "1/16"])
        self.assertEqual(forward["puckMomentumRatesAtTime"], ["5/4", "-5/4"])
        self.assertEqual(forward["meanPuck1MomentumRate"], "13/8")
        self.assertEqual(models["reverseVariableContact"]["puckMomentumRatesAtTime"], ["-9/4", "9/4"])
        self.assertEqual(models["reverseVariableContact"]["totalMomentumAtTime"], "5/2")
        self.assertEqual(models["externalForceControl"]["totalMomentumAtTime"], "19/4")
        self.assertEqual(models["isolatedCoastingControl"]["particleMomentumChanges"], [["0", "0"], ["0", "0"]])
        self.assertEqual(models["momentumDimensionsMLT"], [1, 1, -1])
        self.assertEqual(models["forceDimensionsMLT"], [1, 1, -2])

    def test_rehashed_localized_law_equation_and_polarity_drift_fail(self):
        mutations = (
            ("en", "third law", "second law"), ("en", "F = dp/dt", "F = p/t"),
            ("en", "momentum is conserved", "momentum is zero"),
            ("ms", "d(p1 + p2)/dt", "d(p1 - p2)/dt"), ("ms", "tidak terpelihara", "terpelihara"),
            ("zh", "非零合力", "零合力"), ("zh", "而非", "以及"),
        )
        for locale, old, new in mutations:
            with self.subTest(locale=locale, old=old):
                package = deepcopy(self.package)
                logic = package["activities"][INDEX]["answerLogic"]
                self.assertIn(old, logic[locale])
                logic[locale] = logic[locale].replace(old, new, 1)
                pinned = self._save_candidate(package)
                with (patch.object(science, "_CANDIDATE_SHA", pinned), patch.object(prompt_science, "_CANDIDATE_SHA", pinned),
                      self.assertRaisesRegex(ValueError, "ANSWER_LOGIC_MEANING_DISAGREES")):
                    self.prove()

    def test_complete_surface_and_unchanged_scenario_required(self):
        package = deepcopy(self.package)
        logic = package["activities"][INDEX]["answerLogic"]
        with self.assertRaisesRegex(ValueError, "ANSWER_LOGIC_LOCALES_REQUIRED"):
            science._interpret({key: logic[key] for key in ("en", "zh")})
        with self.assertRaisesRegex(ValueError, "UNSUPPORTED_COMPLETE_SELECTION_ANSWER_LOGIC"):
            science._interpret({**logic, "en": logic["en"] + " Total momentum is always zero."})
        prompt = package["activities"][INDEX]["prompt"]
        prompt["ms"] = prompt["ms"].replace("terpencil", "terbuka")
        pinned = self._save_candidate(package)
        with (patch.object(science, "_CANDIDATE_SHA", pinned), patch.object(prompt_science, "_CANDIDATE_SHA", pinned),
              self.assertRaisesRegex(ValueError, "PROMPT_MEANING_DISAGREES")):
            self.prove()

    def test_extraction_premises_and_exact_dynamics_cannot_be_substituted(self):
        with (patch.object(prompt_science, "_source_axioms", return_value={}),
              self.assertRaisesRegex(ValueError, "ORIGINAL_CONSERVATION_PREMISES_MISSING")):
            self.prove()
        with (patch.dict(self.anchor, {"uniquePagePassageLocated": False}),
              self.assertRaisesRegex(ValueError, "ORIGINAL_SOURCE_ANCHOR_MISSING")):
            self.prove()
        model = science._model

        def broken_model(*args):
            result = model(*args)
            result["puckMomentumRatesAtTime"][1] = result["puckMomentumRatesAtTime"][0]
            return result

        with (patch.object(science, "_model", side_effect=broken_model),
              self.assertRaisesRegex(ValueError, "INDIVIDUAL_RATE_OR_ISOLATED_PAIR_CONSTANCY_NOT_DERIVED")):
            self.prove()

    def test_source_drift_after_prompt_reproof_fails_closed(self):
        derive = science._derive_meaning

        def replace_source(prompt):
            self.source.write_bytes(b"changed test source")
            return derive(prompt)

        with (patch.object(science, "_derive_meaning", side_effect=replace_source),
              self.assertRaisesRegex(ValueError, "SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF") as failure):
            self.prove()
        self.assertEqual(recovery.classify_owner_failure(exit_code=2, log_excerpt=str(failure.exception)),
                         "SOURCE_OR_SIGNATURE_UNTRUSTED")

    def _signed_v36(self, ready, *, substitute_surface):
        folder = self.private / "owner-five-stage-completion" / ready["gitHead"] / ready["proposalSha256"]
        folder.mkdir(parents=True)
        (folder / dispatch._CANDIDATE).write_bytes(self.candidate.read_bytes())
        v35 = admission._v6_checkpoint(folder / dispatch._V35, {
            **ready, "status": dispatch._STATUS35, "sourceSha256": self.source_sha,
            "revisedCandidateSha256": science._CANDIDATE_SHA, "trilingualPromptRoleCuesChecked": 27,
            "trilingualFirstItemRoleCuesChecked": 27, "fullAcademicPASS": 0, "publicationAuthorized": False,
        })

        def audit(**kwargs):
            evidence = executor.audit_semantic_backlog(**kwargs)
            rows = evidence["activityEvidenceRows"][INDEX]["evidenceRows"]
            if substitute_surface:
                row, = (entry for entry in rows if entry["taskId"] == self.task_id)
                alias, = (entry for entry in rows if entry["taskId"] == self.task_by_surface[substitute_surface])
                row.update(alias, taskId=self.task_id)
                evidence["activityEvidenceRowsSha256"] = science._digest(evidence["activityEvidenceRows"])
            return evidence

        with (patch.object(dispatch, "_preflight", return_value=(folder, None, None, None, None)),
              patch.object(dispatch, "audit_semantic_backlog", side_effect=audit),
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
        self.task_id = self.task_by_surface[(science._KIND, science._SURFACE)]
        self.prompt_id = self.task_by_surface[(science._KIND, "prompt")]
        a1 = next(row["taskId"] for row in tasks if row["activityId"] == "act-mcq-01-vector-nature"
                  and row["kind"] == "MCQ_DISTRACTOR_SCIENCE")
        self.enterContext(patch.object(first, "_ID", a1))
        (self.private / first._SOURCE_BINDING).write_text(json.dumps({"sourcePdf": str(self.source)}), encoding="utf8")
        self.receipt, self.origin = self._signed_v36(ORIGIN, substitute_surface=origin_substitute)
        _, self.current = self._signed_v36(CURRENT, substitute_surface=current_substitute)
        self.ready = self.origin
        for module in (admission, first, progress):
            self.enterContext(patch.object(module, "read_long_horizon_development", side_effect=lambda _: self.ready))
        self.prior = {
            "status": "SYNTHETIC_A84_REVERIFIED",
            "acceptedAcademicTaskIds": [f"{i:064x}" for i in range(82)] + [self.prompt_id],
            "independentlyAcceptedAcademicTasks": 83, "fullAcademicTasksStillOpen": 346,
            "conservationSelectionPromptMeaningReceiptSha256": "f" * 64,
            "completeAcademicProofGatesStillOpen": 90, "fullAcademicActivityPASS": 0,
            "publicationAuthorized": False, "newProviderCalls": 0,
        }
        self.enterContext(patch.object(admission, "verify_conservation_selection_prompt_meaning_across_git_heads",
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

    def test_signed_prompt_alias_cannot_substitute_for_answer_logic(self):
        self._prepare_admission(origin_substitute=(science._KIND, "prompt"))
        with self.assertRaisesRegex(ValueError, "V36_CONSERVATION_SELECTION_ANSWER_LOGIC_MEANING_TASK_NOT_REPROVEN"):
            admission.admit_conservation_selection_answer_logic_meaning(private=self.private)
        self.assertFalse(self.receipt.exists())
        self.assertFalse(self.frontier.exists())

    def test_a84_identity_and_interrupted_restart_with_cross_head_readback(self):
        self._prepare_admission()
        with (patch.dict(self.prior, {"conservationSelectionPromptMeaningReceiptSha256": ""}),
              self.assertRaisesRegex(ValueError, "SIGNED_A84_RECEIPT_REQUIRED")):
            admission.admit_conservation_selection_answer_logic_meaning(private=self.private)
        with (patch.dict(self.prior, {"acceptedAcademicTaskIds": [*self.prior["acceptedAcademicTaskIds"][:-1], "a" * 64]}),
              self.assertRaisesRegex(ValueError, "REPROVEN_PROMPT_DOES_NOT_MATCH_A84")):
            admission.admit_conservation_selection_answer_logic_meaning(private=self.private)
        self.assertFalse(self.receipt.exists())
        write = admission._v6_checkpoint

        def interrupted(path, body):
            if path == self.frontier:
                raise OSError("interrupted before frontier")
            return write(path, body)

        with (patch.object(admission, "_v6_checkpoint", side_effect=interrupted),
              self.assertRaisesRegex(OSError, "interrupted before frontier")):
            admission.admit_conservation_selection_answer_logic_meaning(private=self.private)
        original = self.receipt.read_bytes()
        self.assertFalse(self.frontier.exists())
        result = admission.admit_conservation_selection_answer_logic_meaning(private=self.private)
        self.assertEqual(result["acceptedAcademicTaskIds"], [*self.prior["acceptedAcademicTaskIds"], self.task_id])
        self.assertEqual((result["independentlyAcceptedAcademicTasks"], result["fullAcademicTasksStillOpen"]), (84, 345))
        self.assertEqual(result["completeAcademicProofGatesStillOpen"], 90)
        self.assertEqual(result["fullAcademicActivityPASS"], 0)
        self.ready = self.current
        with (patch.object(admission, "_v6_checkpoint", side_effect=AssertionError("unexpected write")),
              patch.object(admission, "_original_proof", wraps=admission._original_proof) as prove):
            carried = admission.admit_conservation_selection_answer_logic_meaning(private=self.private)
        self.assertTrue(carried["carriedAcrossGitHead"])
        self.assertEqual([(call.kwargs["ready"], call.kwargs["historical"]) for call in prove.call_args_list],
                         [(ORIGIN, True), (CURRENT, False)])
        self.assertEqual(self.receipt.read_bytes(), original)

    def test_current_signed_explanation_substitution_falls_back_to_a84(self):
        self._prepare_admission(current_substitute=(science._KIND, "explanation"))
        admission.admit_conservation_selection_answer_logic_meaning(private=self.private)
        self.frontier.with_name(predecessor._FRONTIER).touch()
        self.ready = self.current
        with patch.object(predecessor, "verify_conservation_selection_prompt_meaning_across_git_heads",
                          side_effect=self._verify_predecessor):
            result = progress.reconcile_independent_science(
                private=self.private, state={}, head=CURRENT["gitHead"], now="2026-12-01T00:00:00+08:00", cycle=1,
            )
        self.assertEqual((result["acceptedCount"], result["pendingCount"]), (83, 346))
        self.assertEqual(result["higherFrontiersQuarantined"], [{"count": 84, "class": "ValueError"}])

    def test_receipt_rehash_cannot_change_derived_force_claim(self):
        self._prepare_admission()
        admission.admit_conservation_selection_answer_logic_meaning(private=self.private)
        body = json.loads(self.receipt.read_bytes())
        del body["integritySha256"]
        body["newMeaningProof"]["derivedMeaning"]["netForceEqualsMomentumValue"] = True
        self.receipt.unlink()
        admission._v6_checkpoint(self.receipt, body)
        with self.assertRaisesRegex(ValueError, "CONSERVATION_SELECTION_ANSWER_LOGIC_MEANING_RECEIPT_CHANGED"):
            admission.verify_conservation_selection_answer_logic_meaning_across_git_heads(private=self.private)

    def test_cli_requires_a85_readback_and_horizon_requires_a84(self):
        self._prepare_admission()
        claim = {"currentGitHead": ORIGIN["gitHead"], "academicProofTasksAccepted": 84, "fullAcademicProofTasksStillOpen": 345}
        with (patch.dict(os.environ, {"LOCALAPPDATA": str(self.private)}),
              patch.object(cli, "advance_all_eligible_academic_actions", return_value=claim),
              patch("app_generator.runtime.v3_long_horizon_development.read_long_horizon_development", return_value=self.origin),
              patch.object(cli, "verify_conservation_selection_answer_logic_meaning_across_git_heads",
                           side_effect=lambda **_: admission.verify_conservation_selection_answer_logic_meaning_across_git_heads(
                               private=self.private)),
              redirect_stdout(StringIO()) as output):
            self.assertEqual(cli.main([]), 2)
            self.assertFalse(json.loads(output.getvalue())["academicAcceptanceAdvanced"])
            accepted = admission.admit_conservation_selection_answer_logic_meaning(private=self.private)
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
              patch.object(horizon, "verify_conservation_selection_answer_logic_meaning_across_git_heads", return_value=accepted),
              redirect_stdout(StringIO()) as output):
            self.assertEqual(horizon.main(), 2)
        self.assertEqual(json.loads(output.getvalue())["status"],
                         "BOSLA_CONSERVATION_SELECTION_ANSWER_LOGIC_MEANING_FRONTIER_UNTRUSTED")

    def test_active_registry_entry_has_executable_dispatch(self):
        registry = json.loads((ROOT / "docs/recurrence_registry.json").read_bytes())
        entry, = (row for row in registry["incidents"] if row["id"] == "BSA-20261201-375")
        self.assertEqual(_automatic_remedy_errors(entry, entry["id"], ROOT), [])


@skipUnless(os.name == "nt" and os.environ.get("BOSLA_OWNER_ACADEMIC_TESTS") == "1",
            "Original Serway and signed seventeenth V36 partition are owner-only")
class OwnerConservationSelectionAnswerLogicMeaning(TestCase):
    def _inputs(self):
        private = Path(os.environ["LOCALAPPDATA"]) / "Microvid" / "BoslaV3ReviewYoga6"
        checkpoint = admission.read_long_horizon_development(private)
        ready = {key: checkpoint[key] for key in ("gitHead", "proposalSha256")}
        return private, checkpoint, ready

    def test_original_serway_and_signed_partition_reprove_a85(self):
        private, checkpoint, ready = self._inputs()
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

    def test_frozen_owner_candidate_matches_signed_a85_equivalence_row(self):
        private, checkpoint, ready = self._inputs()
        folder, v36, _, _, candidate = first._bound_inputs(private, ready)
        raw = candidate.read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), science._CANDIDATE_SHA)
        partition = admission._signed(folder, f"{dispatch._PREFIX}{science._POSITION:02}.json", ready)
        self.assertEqual(v36["integritySha256"], checkpoint["signedV36ReceiptSha256"])
        self.assertEqual(v36["signedPartitionHashes"][INDEX]["signedEvidenceSha256"], partition["integritySha256"])
        package = json.loads(raw)
        task, = (task for task in science.plan_full_semantic_proofs(package=package, source_sha256=science._SOURCE_SHA)["tasks"]
                 if (task["activityId"], task["kind"], task["surfacePath"]) ==
                 (science._ACTIVITY, science._KIND, science._SURFACE))
        row, = (row for row in partition["activity"]["evidenceRows"] if row["taskId"] == task["taskId"])
        self.assertEqual(row["kind"], task["kind"])
        self.assertEqual(row["surfaceSha256"], task["surfaceSha256"])
        self.assertEqual(row["status"], "BOUNDED_SUPPORT_ONLY_REVIEW_REQUIRED")
