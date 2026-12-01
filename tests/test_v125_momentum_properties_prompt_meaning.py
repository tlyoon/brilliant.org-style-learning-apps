"""A73 proof, signed partition, and restart regressions with read-only owner reproof."""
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
from app_generator.runtime import v3_dimension_match_explanation_meaning_academic_admission as predecessor
from app_generator.runtime import v3_first_academic_proof_admission as first
from app_generator.runtime import v3_incremental_signed_science_progress as progress
from app_generator.runtime import v3_momentum_properties_prompt_meaning_academic_admission as admission
from app_generator.runtime import v3_post_v35_semantic_task_dispatch as dispatch
from app_generator.validation import section91_momentum_properties_prompt_meaning_proof as science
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


class MomentumPropertiesPromptMeaning(TestCase):
    @staticmethod
    def encode(package):
        return (json.dumps(package, ensure_ascii=False, indent=2) + "\n").encode("utf8")

    def setUp(self):
        self.private = Path(self.enterContext(TemporaryDirectory(dir=ROOT)))
        self.source = self.private / "synthetic-source-identity.bin"
        self.source.write_bytes(b"synthetic source identity only")
        self.source_sha = sha256(self.source.read_bytes()).hexdigest()
        draft = json.loads((ROOT / "content/chapter-9/section-9-1/package.json").read_bytes())
        self.package = _replace_in_malay(draft, "", [], dict.fromkeys((root for root, _, _ in ROOTS), 0))
        self.raw = self.encode(self.package)
        self.assertEqual(sha256(self.raw).hexdigest(), science._CANDIDATE_SHA)
        self.candidate = self.private / "candidate.json"
        self.candidate.write_bytes(self.raw)
        self.anchor = {"activityId": science._ACTIVITY, "physicalPage": 1, "passageSha256": "e" * 64,
                       "uniquePagePassageLocated": True}
        self.frontier = self.private / "long-horizon-development" / admission._FRONTIER
        for module in (science, admission, binding, first, dispatch, executor):
            self.enterContext(patch.object(module, "_SOURCE_SHA", self.source_sha))
        self.enterContext(patch.object(science, "_source_axioms", return_value=dict.fromkeys(science._PREMISES, 1)))
        self.enterContext(patch.object(science, "extract_pages", return_value=("", "", "")))
        self.enterContext(patch.object(science, "_source_activity_anchors", return_value=[self.anchor]))

    def prove(self):
        return science.independently_prove_momentum_properties_prompt_meaning(
            source_pdf=self.source, candidate_path=self.candidate,
        )

    def prove_rehashed_mutation(self, package, expected_error):
        raw = self.encode(package)
        self.candidate.write_bytes(raw)
        with (patch.object(science, "_CANDIDATE_SHA", sha256(raw).hexdigest()),
              self.assertRaisesRegex(ValueError, expected_error)):
            self.prove()

    def test_complete_locales_and_exact_vector_scaling_and_collision(self):
        proof = self.prove()
        self.assertEqual((proof["kind"], proof["surfacePath"]), (science._KIND, "prompt"))
        for locale in science.LANGS:
            self.assertEqual(proof["localeMeanings"][locale], {
                "select": True, "allStatements": True, "accurateStatements": True,
                "coversPropertiesAndDefinitions": True, "quantity": "linearMomentum",
            })
            self.assertEqual(proof["localeSelections"][locale]["derivedSelections"],
                             ["item-vector-dir", "item-dimensions-unit"])
            self.assertNotIn(self.package["activities"][POSITION]["prompt"][locale], json.dumps(proof, ensure_ascii=False))
        vectors = proof["exactModels"]
        self.assertEqual(vectors["momentum"], ["15/4", "-45/8"])
        self.assertEqual(vectors["reversedMomentum"], ["-15/4", "45/8"])
        self.assertEqual(vectors["rotatedMomentum"], ["45/8", "15/4"])
        self.assertEqual(vectors["restMomentum"], ["0", "0"])
        self.assertEqual(vectors["dimensionExponentsMLT"], [1, 1, -1])
        total = [F(a) + F(b) for a, b in zip(vectors["collisionProjectileMomentum"], vectors["collisionTargetMomentum"])]
        self.assertEqual(total, list(map(F, vectors["momentum"])))
        self.assertEqual(F(vectors["kineticEnergyLoss"]), F(4095, 928))
        self.assertFalse(proof["academicTaskAccepted"])

    def test_rehashed_prompt_scope_polarity_and_coverage_are_rejected(self):
        for locale, before, after in (("en", "Select all", "Select one"),
                                      ("ms", "dengan tepat", "dengan tidak tepat"),
                                      ("zh", "性质和定义", "性质或定义")):
            with self.subTest(locale=locale):
                package = deepcopy(self.package)
                prompt = package["activities"][POSITION]["prompt"]
                self.assertIn(before, prompt[locale])
                prompt[locale] = prompt[locale].replace(before, after)
                self.prove_rehashed_mutation(package, "PROMPT_MEANING_DISAGREES_WITH_SELECT_ALL")

    def test_rehashed_selection_translation_and_answer_key_are_rejected(self):
        package = deepcopy(self.package)
        items = package["activities"][POSITION]["interaction"]["items"]
        vector, scalar = items[0]["label"], items[2]["label"]
        vector["zh"], scalar["zh"] = scalar["zh"], vector["zh"]
        self.prove_rehashed_mutation(package, "SELECTION_STATEMENT_MEANING_DISAGREES_ACROSS_LOCALES")
        package = deepcopy(self.package)
        package["activities"][POSITION]["interaction"]["correctSelections"].append("item-transform-claim")
        self.prove_rehashed_mutation(package, "SELECTION_KEY_DISAGREES_WITH_SOURCE_PHYSICS")

    def test_missing_source_premise_wrong_vector_and_source_drift_are_rejected(self):
        with (patch.object(science, "_source_axioms", return_value=dict.fromkeys(science._PREMISES[:-1], 1)),
              self.assertRaisesRegex(ValueError, "ORIGINAL_MOMENTUM_PROPERTIES_PREMISES_MISSING")):
            self.prove()
        with (patch.object(science, "_momentum", side_effect=lambda mass, v: (mass * abs(v[0]), mass * abs(v[1]))),
              self.assertRaisesRegex(ValueError, "VECTOR_DIRECTION_AND_MAGNITUDE_NOT_DERIVED")):
            self.prove()

        def change_source(path):
            path.write_bytes(b"changed synthetic identity")
            return ("", "", "")

        with (patch.object(science, "extract_pages", side_effect=change_source),
              self.assertRaisesRegex(ValueError, "SOURCE_CHANGED_DURING_EXTRACTION")):
            self.prove()
        with self.assertRaisesRegex(ValueError, "EXACT_SERWAY_AND_V20_REQUIRED"):
            self.prove()

    def install_signed_partition(self, ready, *, substitute):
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
            prompt, = (row for row in rows if row["taskId"] == self.task_id)
            scientific, = (row for row in rows if row["taskId"] == self.scientific_id)
            self.assertNotIn("surfacePath", prompt)
            self.assertEqual(prompt["surfaceSha256"], scientific["surfaceSha256"])
            if substitute:
                prompt["taskId"] = scientific["taskId"]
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

    def prepare_signed_inputs(self, *, wrong_origin=False, wrong_current=False):
        (self.private / first._SOURCE_BINDING).write_text(json.dumps({"sourcePdf": str(self.source)}), encoding="utf8")
        tasks = science.plan_full_semantic_proofs(package=self.package, source_sha256=self.source_sha)["tasks"]
        prompts = {row["kind"]: row["taskId"] for row in tasks
                   if row["activityId"] == science._ACTIVITY and row["surfacePath"] == "prompt"}
        self.task_id = prompts[science._KIND]
        self.scientific_id = prompts["COMPLETE_SCIENTIFIC_MEANING"]
        a1 = next(row["taskId"] for row in tasks if row["activityId"] == "act-mcq-01-vector-nature"
                  and row["kind"] == "MCQ_DISTRACTOR_SCIENCE")
        self.enterContext(patch.object(first, "_ID", a1))
        folder, self.origin, audit = self.install_signed_partition(ORIGIN, substitute=wrong_origin)
        _, self.current, _ = self.install_signed_partition(CURRENT, substitute=wrong_current)
        self.receipt = folder / admission._RECEIPT
        self.ready = self.origin
        for module in (admission, first, progress):
            self.enterContext(patch.object(module, "read_long_horizon_development", side_effect=lambda _: self.ready))
        self.prior = {
            "status": "SYNTHETIC_A72_REVERIFIED", "acceptedAcademicTaskIds": [f"{i:064x}" for i in range(71)],
            "independentlyAcceptedAcademicTasks": 71, "fullAcademicTasksStillOpen": 358,
            "dimensionMatchExplanationMeaningReceiptSha256": "f" * 64, "completeAcademicProofGatesStillOpen": 90,
            "fullAcademicActivityPASS": 0, "publicationAuthorized": False, "newProviderCalls": 0,
        }
        self.enterContext(patch.object(admission, "verify_dimension_match_explanation_meaning_across_git_heads",
                                      side_effect=self.verify_predecessor))
        self.enterContext(patch.object(admission, "verify_registry_audit", return_value={
            "gitHead": ORIGIN["gitHead"], "independentlyAcceptedAcademicTasks": 2,
            "signedV36Sha256": self.origin["signedV36ReceiptSha256"], "registryReceiptSha256": audit["integritySha256"],
        }))

    def verify_predecessor(self, *, private):
        self.assertEqual(private, self.private)
        return {**self.prior, "currentGitHead": self.ready["gitHead"]}

    def test_signed_scientific_prompt_row_cannot_substitute_for_equivalence(self):
        self.prepare_signed_inputs(wrong_origin=True)
        with self.assertRaisesRegex(ValueError, "V36_MOMENTUM_PROPERTIES_PROMPT_MEANING_TASK_NOT_REPROVEN"):
            admission.admit_momentum_properties_prompt_meaning(private=self.private)
        self.assertFalse(self.receipt.exists())
        self.assertFalse(self.frontier.exists())

    def test_a72_required_and_interrupted_a73_admission_replays_read_only(self):
        self.prepare_signed_inputs()
        with (patch.dict(self.prior, {"dimensionMatchExplanationMeaningReceiptSha256": ""}),
              self.assertRaisesRegex(ValueError, "SIGNED_A72_PREDECESSOR_RECEIPT_REQUIRED")):
            admission.admit_momentum_properties_prompt_meaning(private=self.private)
        self.assertFalse(self.receipt.exists())
        write = admission._v6_checkpoint

        def interrupt(path, body):
            if path == self.frontier:
                raise OSError("interrupted before A73 frontier")
            return write(path, body)

        with (patch.object(admission, "_v6_checkpoint", side_effect=interrupt),
              self.assertRaisesRegex(OSError, "interrupted before A73 frontier")):
            admission.admit_momentum_properties_prompt_meaning(private=self.private)
        original = self.receipt.read_bytes()
        self.assertFalse(self.frontier.exists())
        accepted = admission.admit_momentum_properties_prompt_meaning(private=self.private)
        self.assertEqual(accepted["acceptedAcademicTaskIds"], [*self.prior["acceptedAcademicTaskIds"], self.task_id])
        self.assertEqual((accepted["independentlyAcceptedAcademicTasks"], accepted["fullAcademicTasksStillOpen"]), (72, 357))
        self.assertEqual(accepted["completeAcademicProofGatesStillOpen"], 90)
        self.assertFalse(accepted["publicationAuthorized"])
        self.ready = self.current
        with (patch.object(admission, "_v6_checkpoint", side_effect=AssertionError("unexpected write")),
              patch.object(admission, "_original_proof", wraps=admission._original_proof) as prove):
            carried = admission.admit_momentum_properties_prompt_meaning(private=self.private)
        self.assertTrue(carried["carriedAcrossGitHead"])
        self.assertEqual([(call.kwargs["ready"], call.kwargs["historical"]) for call in prove.call_args_list],
                         [(ORIGIN, True), (CURRENT, False)])
        self.assertEqual(self.receipt.read_bytes(), original)

    def test_current_head_row_fault_quarantines_a73_and_preserves_a72(self):
        self.prepare_signed_inputs(wrong_current=True)
        admission.admit_momentum_properties_prompt_meaning(private=self.private)
        self.frontier.with_name(predecessor._FRONTIER).touch()
        self.ready = self.current
        with patch.object(predecessor, "verify_dimension_match_explanation_meaning_across_git_heads",
                          side_effect=self.verify_predecessor):
            result = progress.reconcile_independent_science(
                private=self.private, state={}, head=CURRENT["gitHead"], now="2026-11-30T00:00:00+00:00", cycle=1,
            )
        self.assertEqual((result["acceptedCount"], result["pendingCount"]), (71, 358))
        self.assertEqual(result["higherFrontiersQuarantined"], [{"count": 72, "class": "ValueError"}])

    def test_rehashed_receipt_cannot_change_the_derived_model(self):
        self.prepare_signed_inputs()
        admission.admit_momentum_properties_prompt_meaning(private=self.private)
        body = json.loads(self.receipt.read_bytes())
        del body["integritySha256"]
        body["newMeaningProof"]["exactModelsSha256"] = "0" * 64
        self.receipt.unlink()
        admission._v6_checkpoint(self.receipt, body)
        with self.assertRaisesRegex(ValueError, "SIGNED_MOMENTUM_PROPERTIES_PROMPT_MEANING_CHANGED"):
            admission.verify_momentum_properties_prompt_meaning_across_git_heads(private=self.private)

    def test_cli_requires_independent_a73_and_horizon_requires_a72(self):
        self.prepare_signed_inputs()
        claim = {"currentGitHead": ORIGIN["gitHead"], "academicProofTasksAccepted": 72, "fullAcademicProofTasksStillOpen": 357}
        with (patch.dict(os.environ, {"LOCALAPPDATA": str(self.private)}),
              patch.object(cli, "advance_all_eligible_academic_actions", return_value=claim),
              patch("app_generator.runtime.v3_long_horizon_development.read_long_horizon_development", return_value=self.origin),
              patch.object(cli, "verify_momentum_properties_prompt_meaning_across_git_heads",
                           side_effect=lambda **_: admission.verify_momentum_properties_prompt_meaning_across_git_heads(
                               private=self.private,
                           )),
              redirect_stdout(StringIO()) as output):
            self.assertEqual(cli.main([]), 2)
            self.assertFalse(json.loads(output.getvalue())["academicAcceptanceAdvanced"])
            accepted = admission.admit_momentum_properties_prompt_meaning(private=self.private)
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
              patch.object(horizon, "verify_momentum_properties_prompt_meaning_across_git_heads", return_value=accepted),
              redirect_stdout(StringIO()) as output):
            self.assertEqual(horizon.main(), 2)
        self.assertEqual(json.loads(output.getvalue())["status"], "BOSLA_MOMENTUM_PROPERTIES_PROMPT_MEANING_FRONTIER_UNTRUSTED")

    def test_active_recovery_registry_connects_a73_to_executable_checks(self):
        incident = "BSA-20261130-362"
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
            "Original Serway and signed twelfth V36 partition are owner-only")
class OwnerMomentumPropertiesPromptMeaning(TestCase):
    def test_original_serway_and_signed_twelfth_partition_reprove_properties_prompt(self):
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
