"""Falsification, signed restart and original-source readback for A76."""
from contextlib import redirect_stdout
from copy import deepcopy
from fractions import Fraction as F
from hashlib import sha256
from io import StringIO
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import patch

from app_generator.runtime import v3_classification_prompt_meaning_academic_admission as binding
from app_generator.runtime import v3_contrast_answer_logic_meaning_academic_admission as admission
from app_generator.runtime import v3_contrast_prompt_meaning_academic_admission as predecessor
from app_generator.runtime import v3_first_academic_proof_admission as first
from app_generator.runtime import v3_incremental_signed_science_progress as progress
from app_generator.runtime import v3_post_v35_semantic_task_dispatch as dispatch
from app_generator.validation import section91_contrast_answer_logic_meaning_proof as science
from app_generator.validation import section91_contrast_prompt_meaning_proof as prompt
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
INDEX = science._POSITION - 1


def _encode(package):
    return (json.dumps(package, ensure_ascii=False, indent=2) + "\n").encode("utf8")


class ContrastAnswerLogicMeaning(TestCase):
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
        for module in (science, prompt, admission, binding, first, dispatch, executor):
            self.enterContext(patch.object(module, "_SOURCE_SHA", self.source_sha))
        self.enterContext(patch.object(prompt, "_source_axioms", return_value=dict.fromkeys(prompt._PREMISES, 1)))
        self.enterContext(patch.object(prompt, "extract_pages", return_value=("", "", "")))
        self.enterContext(patch.object(prompt, "_source_activity_anchors", return_value=[self.anchor]))

    def prove(self):
        return science.independently_prove_contrast_answer_logic_meaning(
            source_pdf=self.source, candidate_path=self.candidate)

    def test_complete_locales_and_exact_momentum_energy_distinctions(self):
        proof = self.prove()
        self.assertEqual((proof["kind"], proof["surfacePath"]), (science._KIND, "answerLogic"))
        self.assertEqual(proof["localeMeanings"], dict.fromkeys(("en", "ms", "zh"), proof["derivedMeaning"]))
        self.assertTrue(proof["derivedMeaning"]["oppositeCancellationIsPossible"])
        self.assertFalse(proof["derivedMeaning"]["momentumCanConvert"])
        self.assertFalse(proof["academicTaskAccepted"])
        kinematics = proof["exactModels"]["kinematics"]
        self.assertEqual(kinematics["momentum"], ["6/5", "8/5"])
        self.assertEqual(kinematics["turnedMomentum"], ["-8/5", "6/5"])
        self.assertEqual(kinematics["kineticEnergy"], "1")
        self.assertEqual(kinematics["turnedKineticEnergy"], "1")
        self.assertEqual(kinematics["doubledSpeedKineticEnergy"], "4")
        pairs = kinematics["pairs"]
        self.assertEqual(pairs["sameSpeed"]["totalMomentum"], ["-6/5", "-8/5"])
        self.assertEqual(pairs["matchedMomentum"]["totalMomentum"], ["0", "0"])
        self.assertEqual(pairs["matchedMomentum"]["totalKineticEnergy"], "3/2")
        self.assertEqual(pairs["atRest"]["totalKineticEnergy"], "1")
        model = proof["exactModels"]["conversion"]
        loss = F(model["kineticEnergyBefore"]) - F(model["kineticEnergyAtCommonVelocity"])
        self.assertEqual(loss, F(15, 4))
        self.assertEqual(loss, F(model["springPotentialEnergyGain"]))
        self.assertEqual(loss, F(model["inelasticInternalEnergyGain"]))
        self.assertEqual(model["totalMomentumBefore"], model["totalMomentumAfterSticking"])
        for sentence in self.package["activities"][INDEX]["answerLogic"].values():
            self.assertNotIn(sentence, json.dumps(proof, ensure_ascii=False))

    def reject_rehashed(self, package, error):
        raw = _encode(package)
        self.candidate.write_bytes(raw)
        altered_sha = sha256(raw).hexdigest()
        with (patch.object(science, "_CANDIDATE_SHA", altered_sha),
              patch.object(prompt, "_CANDIDATE_SHA", altered_sha),
              self.assertRaisesRegex(ValueError, error)):
            self.prove()

    def test_rehashed_formula_polarity_direction_and_scope_drift_are_rejected(self):
        for locale, before, after in (
            ("en", "m v", "m + v"), ("en", "(1/2)", "(1/1)"),
            ("en", "allowing", "requiring"), ("en", "potential or", "potential and"),
            ("ms", "v^2", "v^1"), ("ms", "keupayaan atau haba", "keupayaan dan haba"),
            ("ms", "bukan negatif", "negatif"), ("zh", "同向", "反向"),
            ("zh", "不会转化", "会转化"), ("zh", "可以在", "不可以在"),
        ):
            with self.subTest(locale=locale, change=before):
                package = deepcopy(self.package)
                surface = package["activities"][INDEX]["answerLogic"]
                self.assertIn(before, surface[locale])
                surface[locale] = surface[locale].replace(before, after, 1)
                self.reject_rehashed(package, "ANSWER_LOGIC_MEANING_DISAGREES_WITH_SERWAY_PHYSICS")
        package = deepcopy(self.package)
        del package["activities"][INDEX]["answerLogic"]["ms"]
        self.reject_rehashed(package, "COMPLETE_CONTRAST_ANSWER_LOGIC_LOCALES_REQUIRED")

    def test_missing_source_premise_and_false_models_are_rejected(self):
        with (patch.object(prompt, "_source_axioms", return_value=dict.fromkeys(prompt._PREMISES[:-1], 1)),
              self.assertRaisesRegex(ValueError, "ORIGINAL_CONTRAST_PREMISES_MISSING")):
            self.prove()
        particle = science._particle

        def wrong_quadratic_scaling(mass, velocity):
            momentum, energy = particle(mass, velocity)
            return momentum, energy / 2 if velocity == (F(6, 5), F(8, 5)) else energy

        with (patch.object(science, "_particle", side_effect=wrong_quadratic_scaling),
              self.assertRaisesRegex(ValueError, "VECTOR_AND_QUADRATIC_SCALAR_MODELS_NOT_DERIVED")):
            self.prove()
        original_conversion = self.prove()["exactModels"]["conversion"]
        for bad_model in (
            {"totalMomentumAfterSticking": ["0", "0"]},
            {"inelasticInternalEnergyGain": "0"},
            {"particleMomentumAtMaximumCompression": original_conversion["particleMomentumAtZeroSpringForce"]},
        ):
            with (self.subTest(bad_model=bad_model),
                  patch.object(prompt, "_conversion_model", return_value={**original_conversion, **bad_model}),
                  self.assertRaisesRegex(ValueError, "ENERGY_CONVERSION_AND_MOMENTUM_CONSERVATION_NOT_DERIVED"
                                         "|ENERGY_CONVERSION_AND_MOMENTUM_TRANSFER_NOT_DERIVED")):
                self.prove()

    def test_source_is_rechecked_after_extraction_and_before_witness(self):
        def change_source(_):
            self.source.write_bytes(b"substituted source identity")
            return ("", "", "")

        with (patch.object(prompt, "extract_pages", side_effect=change_source),
              self.assertRaisesRegex(ValueError, "SOURCE_CHANGED_DURING_EXTRACTION")):
            self.prove()
        self.source.write_bytes(b"synthetic source identity only")
        derive = science._exact_kinematics

        def after_source_proof():
            change_source(self.source)
            return derive()

        with (patch.object(science, "_exact_kinematics", side_effect=after_source_proof),
              self.assertRaisesRegex(ValueError, "SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")):
            self.prove()

    def _signed_v36(self, ready, *, substitute):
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
            science_row, = (entry for entry in rows if entry["taskId"] == self.science_id)
            self.assertNotIn("surfacePath", row)
            self.assertEqual(row["surfaceSha256"], science_row["surfaceSha256"])
            if substitute:
                row["kind"] = science_row["kind"]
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
        return folder / admission._RECEIPT, checkpoint, audit

    def _prepare_admission(self, *, wrong_origin=False, wrong_current=False):
        tasks = science.plan_full_semantic_proofs(package=self.package, source_sha256=self.source_sha)["tasks"]
        rows = {row["kind"]: row["taskId"] for row in tasks
                if row["activityId"] == science._ACTIVITY and row["surfacePath"] == science._SURFACE}
        self.task_id, self.science_id = rows[science._KIND], rows["COMPLETE_SCIENTIFIC_MEANING"]
        a1 = next(row["taskId"] for row in tasks if row["activityId"] == "act-mcq-01-vector-nature"
                  and row["kind"] == "MCQ_DISTRACTOR_SCIENCE")
        self.enterContext(patch.object(first, "_ID", a1))
        (self.private / first._SOURCE_BINDING).write_text(json.dumps({"sourcePdf": str(self.source)}), encoding="utf8")
        self.receipt, self.origin, audit = self._signed_v36(ORIGIN, substitute=wrong_origin)
        _, self.current, _ = self._signed_v36(CURRENT, substitute=wrong_current)
        self.ready = self.origin
        for module in (admission, first, progress):
            self.enterContext(patch.object(module, "read_long_horizon_development", side_effect=lambda _: self.ready))
        self.prior = {
            "status": "SYNTHETIC_A75_REVERIFIED", "acceptedAcademicTaskIds": [f"{i:064x}" for i in range(74)],
            "independentlyAcceptedAcademicTasks": 74, "fullAcademicTasksStillOpen": 355,
            "contrastPromptMeaningReceiptSha256": "f" * 64, "completeAcademicProofGatesStillOpen": 90,
            "fullAcademicActivityPASS": 0, "publicationAuthorized": False, "newProviderCalls": 0,
        }
        self.enterContext(patch.object(admission, "verify_contrast_prompt_meaning_across_git_heads",
                                      side_effect=self._verify_predecessor))
        self.enterContext(patch.object(admission, "verify_registry_audit", return_value={
            "gitHead": ORIGIN["gitHead"], "independentlyAcceptedAcademicTasks": 2,
            "signedV36Sha256": self.origin["signedV36ReceiptSha256"], "registryReceiptSha256": audit["integritySha256"],
        }))

    def _verify_predecessor(self, *, private):
        self.assertEqual(private, self.private)
        return {**self.prior, "currentGitHead": self.ready["gitHead"]}

    def test_signed_answer_logic_science_kind_cannot_substitute_for_equivalence(self):
        self._prepare_admission(wrong_origin=True)
        with self.assertRaisesRegex(ValueError, "V36_CONTRAST_ANSWER_LOGIC_MEANING_TASK_NOT_REPROVEN"):
            admission.admit_contrast_answer_logic_meaning(private=self.private)
        self.assertFalse(self.receipt.exists())
        self.assertFalse(self.frontier.exists())

    def test_a75_required_and_interrupted_a76_admission_restarts_across_heads_read_only(self):
        self._prepare_admission()
        with (patch.dict(self.prior, {"contrastPromptMeaningReceiptSha256": ""}),
              self.assertRaisesRegex(ValueError, "SIGNED_A75_PREDECESSOR_RECEIPT_REQUIRED")):
            admission.admit_contrast_answer_logic_meaning(private=self.private)
        self.assertFalse(self.receipt.exists())
        write = admission._v6_checkpoint

        def interrupted(path, body):
            if path == self.frontier:
                raise OSError("interrupted before frontier")
            return write(path, body)

        with (patch.object(admission, "_v6_checkpoint", side_effect=interrupted),
              self.assertRaisesRegex(OSError, "interrupted before frontier")):
            admission.admit_contrast_answer_logic_meaning(private=self.private)
        original = self.receipt.read_bytes()
        self.assertFalse(self.frontier.exists())
        accepted = admission.admit_contrast_answer_logic_meaning(private=self.private)
        self.assertEqual(accepted["acceptedAcademicTaskIds"], [*self.prior["acceptedAcademicTaskIds"], self.task_id])
        self.assertEqual((accepted["independentlyAcceptedAcademicTasks"], accepted["fullAcademicTasksStillOpen"]),
                         (75, 354))
        self.assertEqual(accepted["completeAcademicProofGatesStillOpen"], 90)
        self.ready = self.current
        with (patch.object(admission, "_v6_checkpoint", side_effect=AssertionError("unexpected write")),
              patch.object(admission, "_original_proof", wraps=admission._original_proof) as prove):
            carried = admission.admit_contrast_answer_logic_meaning(private=self.private)
        self.assertTrue(carried["carriedAcrossGitHead"])
        self.assertEqual([(call.kwargs["ready"], call.kwargs["historical"]) for call in prove.call_args_list],
                         [(ORIGIN, True), (CURRENT, False)])
        self.assertEqual(self.receipt.read_bytes(), original)

    def test_rehashed_current_row_fault_quarantines_a76_and_reopens_a75(self):
        self._prepare_admission(wrong_current=True)
        admission.admit_contrast_answer_logic_meaning(private=self.private)
        self.frontier.with_name(predecessor._FRONTIER).touch()
        self.ready = self.current
        with patch.object(predecessor, "verify_contrast_prompt_meaning_across_git_heads",
                          side_effect=self._verify_predecessor):
            result = progress.reconcile_independent_science(
                private=self.private, state={}, head=CURRENT["gitHead"], now="2026-12-01T00:00:00+08:00", cycle=1)
        self.assertEqual((result["acceptedCount"], result["pendingCount"]), (74, 355))
        self.assertEqual(result["higherFrontiersQuarantined"], [{"count": 75, "class": "ValueError"}])

    def test_rehashed_receipt_cannot_change_the_derived_model(self):
        self._prepare_admission()
        admission.admit_contrast_answer_logic_meaning(private=self.private)
        body = json.loads(self.receipt.read_bytes())
        del body["integritySha256"]
        body["newMeaningProof"]["exactModelsSha256"] = "0" * 64
        self.receipt.unlink()
        admission._v6_checkpoint(self.receipt, body)
        with self.assertRaisesRegex(ValueError, "SIGNED_CONTRAST_ANSWER_LOGIC_MEANING_CHANGED"):
            admission.verify_contrast_answer_logic_meaning_across_git_heads(private=self.private)

    def test_cli_requires_independent_a76_and_horizon_requires_a75(self):
        self._prepare_admission()
        claim = {"currentGitHead": ORIGIN["gitHead"], "academicProofTasksAccepted": 75, "fullAcademicProofTasksStillOpen": 354}
        with (patch.dict(os.environ, {"LOCALAPPDATA": str(self.private)}),
              patch.object(cli, "advance_all_eligible_academic_actions", return_value=claim),
              patch("app_generator.runtime.v3_long_horizon_development.read_long_horizon_development", return_value=self.origin),
              patch.object(cli, "verify_contrast_answer_logic_meaning_across_git_heads",
                           side_effect=lambda **_: admission.verify_contrast_answer_logic_meaning_across_git_heads(
                               private=self.private)),
              redirect_stdout(StringIO()) as output):
            self.assertEqual(cli.main([]), 2)
            self.assertFalse(json.loads(output.getvalue())["academicAcceptanceAdvanced"])
            accepted = admission.admit_contrast_answer_logic_meaning(private=self.private)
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
              patch.object(horizon, "verify_contrast_answer_logic_meaning_across_git_heads", return_value=accepted),
              redirect_stdout(StringIO()) as output):
            self.assertEqual(horizon.main(), 2)
        self.assertEqual(json.loads(output.getvalue())["status"],
                         "BOSLA_CONTRAST_ANSWER_LOGIC_MEANING_FRONTIER_UNTRUSTED")


class ContrastAnswerLogicRecoveryContract(TestCase):
    def test_active_recovery_registry_connects_a76_to_executable_checks(self):
        incident = "BSA-20261201-365"
        entries = json.loads((ROOT / "docs/recurrence_registry.json").read_bytes())["incidents"]
        index, = (i for i, entry in enumerate(entries) if entry["id"] == incident)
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
            "Original Serway and signed thirteenth V36 partition are owner-only")
class OwnerContrastAnswerLogicMeaning(TestCase):
    def test_original_serway_and_signed_thirteenth_partition_reprove_contrast_answer_logic(self):
        private = Path(os.environ["LOCALAPPDATA"]) / "Microvid" / "BoslaV3ReviewYoga6"
        checkpoint = admission.read_long_horizon_development(private)
        ready = {key: checkpoint[key] for key in ("gitHead", "proposalSha256")}
        _, v36, partition, proof = admission._original_proof(private=private, ready=ready, historical=False)
        self.assertEqual(v36["integritySha256"], checkpoint["signedV36ReceiptSha256"])
        self.assertEqual((proof["sourceSha256"], proof["candidateSha256"]), (science._SOURCE_SHA, science._CANDIDATE_SHA))
        self.assertEqual((proof["kind"], proof["surfacePath"]), (science._KIND, science._SURFACE))
        self.assertFalse(proof["academicTaskAccepted"])
        row, = (row for row in partition["activity"]["evidenceRows"] if row["taskId"] == proof["taskId"])
        self.assertNotIn("surfacePath", row)
        self.assertEqual(row["surfaceSha256"], proof["surfaceSha256"])
