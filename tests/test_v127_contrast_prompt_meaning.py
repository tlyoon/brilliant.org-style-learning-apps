"""A75 falsification, restart, signed partition and read-only owner reproof."""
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
from app_generator.runtime import v3_contrast_prompt_meaning_academic_admission as admission
from app_generator.runtime import v3_momentum_properties_answer_logic_meaning_academic_admission as predecessor
from app_generator.runtime import v3_post_v35_semantic_task_dispatch as dispatch
from app_generator.validation import section91_contrast_prompt_meaning_proof as science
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


class ContrastPromptMeaning(TestCase):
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
        for module in (science, admission, binding, first, dispatch, executor):
            self.enterContext(patch.object(module, "_SOURCE_SHA", self.source_sha))
        self.enterContext(patch.object(science, "_source_axioms", return_value=dict.fromkeys(science._PREMISES, 1)))
        self.enterContext(patch.object(science, "extract_pages", return_value=("", "", "")))
        self.enterContext(patch.object(science, "_source_activity_anchors", return_value=[self.anchor]))

    def prove(self):
        return science.independently_prove_contrast_prompt_meaning(
            source_pdf=self.source, candidate_path=self.candidate)

    def test_complete_locales_and_derived_contrast(self):
        proof = self.prove()
        self.assertEqual((proof["kind"], proof["surfacePath"]), (science._KIND, "prompt"))
        expected = {"classify": True, "eachPhysicalCharacteristic": True,
                    "categories": ["target-energy", "target-momentum"]}
        self.assertEqual(proof["localeMeanings"], dict.fromkeys(("en", "ms", "zh"), expected))
        placements = {
            "item-vector-direction": "target-momentum", "item-transforms": "target-energy",
            "item-cancels-opposite": "target-momentum", "item-scalar-nonnegative": "target-energy",
        }
        models = proof["exactModels"]
        self.assertEqual(models["momentum"], ["1", "4/3"])
        self.assertEqual(models["rotatedMomentum"], ["-4/3", "1"])
        self.assertEqual(models["kineticEnergy"], models["rotatedKineticEnergy"])
        self.assertEqual(Fraction(models["restKineticEnergy"]), 0)
        self.assertEqual([Fraction(row["netMomentum"]) for row in models["opposedMotion"]],
                         [0, 0, Fraction(-7, 3)])
        self.assertTrue(all(Fraction(row["totalKineticEnergy"]) > 0 for row in models["opposedMotion"]))
        conversion = models["conversion"]
        loss = Fraction(conversion["kineticEnergyBefore"]) - Fraction(conversion["kineticEnergyAtCommonVelocity"])
        self.assertEqual(loss, Fraction(15, 4))
        self.assertEqual(loss, Fraction(conversion["springPotentialEnergyGain"]))
        self.assertEqual(loss, Fraction(conversion["inelasticInternalEnergyGain"]))
        for locale, interpretation in proof["localePlacements"].items():
            self.assertEqual(interpretation["derivedPlacements"], placements)
            self.assertNotIn(self.package["activities"][INDEX]["prompt"][locale],
                             json.dumps(proof, ensure_ascii=False))
        self.assertFalse(proof["academicTaskAccepted"])

    def reject_rehashed(self, package, error):
        raw = _encode(package)
        self.candidate.write_bytes(raw)
        with (patch.object(science, "_CANDIDATE_SHA", sha256(raw).hexdigest()),
              self.assertRaisesRegex(ValueError, error)):
            self.prove()

    def test_rehashed_scope_operation_and_category_drift_are_rejected(self):
        for locale, before, after in (
            ("en", "each", "some"),
            ("ms", "Kelaskan", "Bandingkan"),
            ("zh", "还是动能", "还是线动量"),
        ):
            with self.subTest(locale=locale):
                package = deepcopy(self.package)
                prompt = package["activities"][INDEX]["prompt"]
                self.assertIn(before, prompt[locale])
                prompt[locale] = prompt[locale].replace(before, after)
                self.reject_rehashed(package, "CONTRAST_PROMPT_MEANING_DISAGREES_WITH_CLASSIFICATION")
        package = deepcopy(self.package)
        del package["activities"][INDEX]["prompt"]["ms"]
        self.reject_rehashed(package, "COMPLETE_CONTRAST_PROMPT_LOCALES_REQUIRED")

    def test_rehashed_cancellation_guarantee_target_translation_and_key_fail(self):
        package = deepcopy(self.package)
        interaction = package["activities"][INDEX]["interaction"]
        label = interaction["items"][2]["label"]
        label["ms"] = label["ms"].replace("Boleh", "Mesti")
        self.reject_rehashed(package, "CONTRAST_STATEMENT_MEANING_DISAGREES_ACROSS_LOCALES")

        package = deepcopy(self.package)
        package["activities"][INDEX]["interaction"]["targets"][0]["label"]["zh"] = "动能"
        self.reject_rehashed(package, "CONTRAST_TARGET_MEANING_CHANGED")

        package = deepcopy(self.package)
        package["activities"][INDEX]["interaction"]["placements"][1]["targetId"] = "target-momentum"
        self.reject_rehashed(package, "CONTRAST_PLACEMENTS_DISAGREE_WITH_SOURCE_PHYSICS")

    def test_missing_source_premise_and_falsified_models_are_rejected(self):
        with (patch.object(science, "_source_axioms", return_value=dict.fromkeys(science._PREMISES[:-1], 1)),
              self.assertRaisesRegex(ValueError, "ORIGINAL_CONTRAST_PREMISES_MISSING")):
            self.prove()
        pairs = science._models()
        with (patch.object(science, "_models", return_value=pairs[:2]),
              self.assertRaisesRegex(ValueError, "EQUAL_AND_UNEQUAL_MASS_CONTROLS_REQUIRED")):
            self.prove()
        pairs[-1]["netMomentum"] = "0"
        with (patch.object(science, "_models", return_value=pairs),
              self.assertRaisesRegex(ValueError, "OPPOSITE_MOTION_CONTRAST_NOT_DERIVED")):
            self.prove()
        conversion = self.prove()["exactModels"]["conversion"]
        conversion["springPotentialEnergyGain"] = "0"
        with (patch.object(science, "_conversion_model", return_value=conversion),
              self.assertRaisesRegex(ValueError, "ENERGY_CONVERSION_AND_MOMENTUM_CONSERVATION_NOT_DERIVED")):
            self.prove()

    def test_source_is_rechecked_after_passage_extraction(self):
        def change_source(_):
            self.source.write_bytes(b"substituted source identity")
            return ("", "", "")

        with (patch.object(science, "extract_pages", side_effect=change_source),
              self.assertRaisesRegex(ValueError, "SOURCE_CHANGED_DURING_EXTRACTION")):
            self.prove()
        with self.assertRaisesRegex(ValueError, "EXACT_SERWAY_AND_V20_REQUIRED"):
            self.prove()

    def _write_signed_inputs(self, ready, *, substitute):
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
            prompt_row, = (row for row in rows if row["taskId"] == self.task_id)
            other, = (row for row in rows if row["taskId"] == self.science_id)
            self.assertNotIn("surfacePath", prompt_row)
            self.assertEqual(prompt_row["surfaceSha256"], other["surfaceSha256"])
            if substitute:
                prompt_row["taskId"] = other["taskId"]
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

    def prepare_admission(self, *, wrong_origin=False, wrong_current=False):
        tasks = science.plan_full_semantic_proofs(package=self.package, source_sha256=self.source_sha)["tasks"]
        rows = {row["kind"]: row["taskId"] for row in tasks
                if row["activityId"] == science._ACTIVITY and row["surfacePath"] == "prompt"}
        self.task_id, self.science_id = rows[science._KIND], rows["COMPLETE_SCIENTIFIC_MEANING"]
        a1 = next(row["taskId"] for row in tasks if row["activityId"] == "act-mcq-01-vector-nature"
                  and row["kind"] == "MCQ_DISTRACTOR_SCIENCE")
        self.enterContext(patch.object(first, "_ID", a1))
        (self.private / first._SOURCE_BINDING).write_text(json.dumps({"sourcePdf": str(self.source)}), encoding="utf8")
        self.receipt, self.origin, audit = self._write_signed_inputs(ORIGIN, substitute=wrong_origin)
        _, self.current, _ = self._write_signed_inputs(CURRENT, substitute=wrong_current)
        self.ready = self.origin
        for module in (admission, first, progress):
            self.enterContext(patch.object(module, "read_long_horizon_development", side_effect=lambda _: self.ready))
        self.prior = {
            "status": "SYNTHETIC_A74_REVERIFIED", "acceptedAcademicTaskIds": [f"{i:064x}" for i in range(73)],
            "independentlyAcceptedAcademicTasks": 73, "fullAcademicTasksStillOpen": 356,
            "momentumPropertiesAnswerLogicMeaningReceiptSha256": "f" * 64, "completeAcademicProofGatesStillOpen": 90,
            "fullAcademicActivityPASS": 0, "publicationAuthorized": False, "newProviderCalls": 0,
        }
        self.enterContext(patch.object(admission, "verify_momentum_properties_answer_logic_meaning_across_git_heads",
                                      side_effect=self.verify_predecessor))
        self.enterContext(patch.object(admission, "verify_registry_audit", return_value={
            "gitHead": ORIGIN["gitHead"], "independentlyAcceptedAcademicTasks": 2,
            "signedV36Sha256": self.origin["signedV36ReceiptSha256"], "registryReceiptSha256": audit["integritySha256"],
        }))

    def verify_predecessor(self, *, private):
        self.assertEqual(private, self.private)
        return {**self.prior, "currentGitHead": self.ready["gitHead"]}

    def test_signed_same_surface_science_row_cannot_substitute_for_equivalence(self):
        self.prepare_admission(wrong_origin=True)
        with self.assertRaisesRegex(ValueError, "V36_CONTRAST_PROMPT_MEANING_TASK_NOT_REPROVEN"):
            admission.admit_contrast_prompt_meaning(private=self.private)
        self.assertFalse(self.receipt.exists())
        self.assertFalse(self.frontier.exists())

    def test_a74_required_and_interrupted_admission_replays_across_heads_read_only(self):
        self.prepare_admission()
        with (patch.dict(self.prior, {"momentumPropertiesAnswerLogicMeaningReceiptSha256": ""}),
              self.assertRaisesRegex(ValueError, "SIGNED_A74_PREDECESSOR_RECEIPT_REQUIRED")):
            admission.admit_contrast_prompt_meaning(private=self.private)
        self.assertFalse(self.receipt.exists())
        write = admission._v6_checkpoint

        def interrupted(path, body):
            if path == self.frontier:
                raise OSError("interrupted before frontier")
            return write(path, body)

        with (patch.object(admission, "_v6_checkpoint", side_effect=interrupted),
              self.assertRaisesRegex(OSError, "interrupted before frontier")):
            admission.admit_contrast_prompt_meaning(private=self.private)
        original = self.receipt.read_bytes()
        self.assertFalse(self.frontier.exists())
        accepted = admission.admit_contrast_prompt_meaning(private=self.private)
        self.assertEqual(accepted["acceptedAcademicTaskIds"], [*self.prior["acceptedAcademicTaskIds"], self.task_id])
        self.assertEqual((accepted["independentlyAcceptedAcademicTasks"], accepted["fullAcademicTasksStillOpen"]), (74, 355))
        self.assertEqual(accepted["completeAcademicProofGatesStillOpen"], 90)
        self.ready = self.current
        with (patch.object(admission, "_v6_checkpoint", side_effect=AssertionError("unexpected write")),
              patch.object(admission, "_original_proof", wraps=admission._original_proof) as prove):
            carried = admission.admit_contrast_prompt_meaning(private=self.private)
        self.assertTrue(carried["carriedAcrossGitHead"])
        self.assertEqual([(call.kwargs["ready"], call.kwargs["historical"]) for call in prove.call_args_list],
                         [(ORIGIN, True), (CURRENT, False)])
        self.assertEqual(self.receipt.read_bytes(), original)

    def test_rehashed_current_row_fault_quarantines_a75_and_preserves_a74(self):
        self.prepare_admission(wrong_current=True)
        admission.admit_contrast_prompt_meaning(private=self.private)
        self.frontier.with_name(predecessor._FRONTIER).touch()
        self.ready = self.current
        with patch.object(predecessor, "verify_momentum_properties_answer_logic_meaning_across_git_heads",
                          side_effect=self.verify_predecessor):
            result = progress.reconcile_independent_science(
                private=self.private, state={}, head=CURRENT["gitHead"], now="2026-11-30T00:00:00+00:00", cycle=1)
        self.assertEqual((result["acceptedCount"], result["pendingCount"]), (73, 356))
        self.assertEqual(result["higherFrontiersQuarantined"], [{"count": 74, "class": "ValueError"}])

    def test_rehashed_receipt_cannot_change_the_derived_model(self):
        self.prepare_admission()
        admission.admit_contrast_prompt_meaning(private=self.private)
        body = json.loads(self.receipt.read_bytes())
        del body["integritySha256"]
        body["newMeaningProof"]["exactModelsSha256"] = "0" * 64
        self.receipt.unlink()
        admission._v6_checkpoint(self.receipt, body)
        with self.assertRaisesRegex(ValueError, "SIGNED_CONTRAST_PROMPT_MEANING_CHANGED"):
            admission.verify_contrast_prompt_meaning_across_git_heads(private=self.private)

    def test_cli_requires_independent_a75_and_horizon_requires_a74(self):
        self.prepare_admission()
        claim = {"currentGitHead": ORIGIN["gitHead"], "academicProofTasksAccepted": 74, "fullAcademicProofTasksStillOpen": 355}
        with (patch.dict(os.environ, {"LOCALAPPDATA": str(self.private)}),
              patch.object(cli, "advance_all_eligible_academic_actions", return_value=claim),
              patch("app_generator.runtime.v3_long_horizon_development.read_long_horizon_development", return_value=self.origin),
              patch.object(cli, "verify_contrast_prompt_meaning_across_git_heads",
                           side_effect=lambda **_: admission.verify_contrast_prompt_meaning_across_git_heads(
                               private=self.private)),
              redirect_stdout(StringIO()) as output):
            self.assertEqual(cli.main([]), 2)
            self.assertFalse(json.loads(output.getvalue())["academicAcceptanceAdvanced"])
            accepted = admission.admit_contrast_prompt_meaning(private=self.private)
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
              patch.object(horizon, "verify_contrast_prompt_meaning_across_git_heads", return_value=accepted),
              redirect_stdout(StringIO()) as output):
            self.assertEqual(horizon.main(), 2)
        self.assertEqual(json.loads(output.getvalue())["status"], "BOSLA_CONTRAST_PROMPT_MEANING_FRONTIER_UNTRUSTED")

    def test_active_recovery_registry_connects_a75_to_executable_checks(self):
        incident = "BSA-20261201-364"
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
class OwnerContrastPromptMeaning(TestCase):
    def test_original_serway_and_signed_thirteenth_partition_reprove_contrast_prompt(self):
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
