"""A58 mechanics, complete localized labels, and owner admission regressions."""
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

from app_generator.runtime import v3_equal_speed_explanation_meaning_academic_admission as predecessor
from app_generator.runtime import v3_equal_speed_option_meaning_academic_admission as admission
from app_generator.runtime import v3_first_academic_proof_admission as first
from app_generator.runtime import v3_incremental_signed_science_progress as progress
from app_generator.runtime import v3_post_v35_semantic_task_dispatch as dispatch
from app_generator.validation import section91_equal_speed_option_meaning_proof as science
from app_generator.validation import section91_semantic_task_executor as executor
from app_generator.validation.malay_conservation_lexicon import ROOTS, _replace_in_malay
from scripts import auto_advance_bosla_academic_frontier as cli
from scripts import show_bosla_long_horizon as horizon
from scripts.check_regression_contract import (
    LEDGER_RE, _automatic_remedy_errors, _checkpoint_freshness_errors, _family_history_errors, _python_has_test,
)


ROOT = Path(__file__).resolve().parents[1]
ORIGIN = {"gitHead": "a" * 40, "proposalSha256": "b" * 64}
CURRENT = {"gitHead": "c" * 40, "proposalSha256": "d" * 64}
POSITION = science._POSITION - 1
TEST_PAGES = ("Synthetic location one", "Synthetic location two", "Synthetic location three")


class EqualSpeedOptionMeaning(TestCase):
    def setUp(self):
        self.private = Path(self.enterContext(TemporaryDirectory(dir=ROOT)))
        self.frontier = self.private / "long-horizon-development" / admission._FRONTIER
        self.source = self.private / "synthetic-identity.bin"
        self.source.write_bytes(b"synthetic identity only")
        self.source_sha = sha256(self.source.read_bytes()).hexdigest()
        draft = json.loads((ROOT / "content/chapter-9/section-9-1/package.json").read_bytes())
        self.package = _replace_in_malay(draft, "", [], dict.fromkeys((root for root, _, _ in ROOTS), 0))
        self.candidate = self.private / "candidate.json"
        self.raw = self.write_candidate(self.package)
        self.assertEqual(sha256(self.raw).hexdigest(), science._CANDIDATE_SHA)
        self.anchor = {"activityId": science._ACTIVITY, "physicalPage": 1, "passageSha256": "e" * 64,
                       "uniquePagePassageLocated": True}
        self.enterContext(patch.object(science, "_SOURCE_SHA", self.source_sha))
        self.axioms = self.enterContext(patch.object(science, "_source_axioms", return_value=dict.fromkeys(science._PREMISES, 1)))
        self.extract = self.enterContext(patch.object(science, "extract_pages", return_value=TEST_PAGES))
        self.enterContext(patch.object(science, "_source_activity_anchors", return_value=[self.anchor]))

    def write_candidate(self, package):
        raw = (json.dumps(package, ensure_ascii=False, indent=2) + "\n").encode("utf8")
        self.candidate.write_bytes(raw)
        return raw

    def prove(self):
        return science.independently_prove_equal_speed_option_meaning(source_pdf=self.source, candidate_path=self.candidate)

    def test_full_labels_and_independent_mass_direction_controls(self):
        proof = self.prove()
        self.assertEqual((proof["kind"], proof["surfacePath"], proof["optionId"]),
                         ("TRILINGUAL_MEANING_EQUIVALENCE", "answerKey/options/0/label", "opt-a"))
        self.assertEqual(proof["localeMeanings"], dict.fromkeys(("en", "ms", "zh"), proof["derivedMeaning"]))
        self.assertTrue(all(proof["derivedMeaning"].values()))
        self.assertFalse(proof["academicTaskAccepted"])
        self.assertEqual(proof["completeAcademicProofGatesStillOpen"], 90)
        models = proof["exactVectorModels"]
        self.assertEqual(len(models["equalSpeedComparisons"]), 2)
        for case in models["equalSpeedComparisons"]:
            heavy, light = map(F, case["masses"])
            speed = F(case["commonSpeed"])
            truck, car = (tuple(map(F, vector)) for vector in case["momentaEastNorth"])
            self.assertEqual((truck, car), ((0, heavy * speed), (light * speed, 0)))
            self.assertEqual(tuple(map(F, case["squaredMagnitudes"])), ((heavy * speed)**2, (light * speed)**2))
            self.assertEqual(F(case["magnitudeGap"]), (heavy - light) * speed)
            self.assertGreater(F(case["magnitudeGap"]), 0)
            self.assertEqual(F(case["dotProduct"]), 0)
            self.assertFalse(case["vectorsEqual"])
        self.assertEqual(models["orthogonalEqualMass"]["magnitudeGap"], "0")
        self.assertFalse(models["orthogonalEqualMass"]["vectorsEqual"])
        self.assertGreater(F(models["parallelUnequalMass"]["dotProduct"]), 0)
        self.assertFalse(models["parallelUnequalMass"]["vectorsEqual"])
        self.assertTrue(models["parallelEqualMass"]["vectorsEqual"])

    def test_scalar_or_direction_fault_cannot_produce_proof(self):
        def ignore_heading(mass, speed, heading):
            return F(0), mass * speed

        with (patch.object(science, "_momentum", side_effect=ignore_heading),
              self.assertRaisesRegex(ValueError, "EQUAL_SPEED_VECTOR_LAW_NOT_DERIVED")):
            self.prove()
        comparison = science._comparison

        def compare_scalars(*args, **kwargs):
            row = comparison(*args, **kwargs)
            return {**row, "vectorsEqual": row["magnitudeGap"] == "0"}

        with (patch.object(science, "_comparison", side_effect=compare_scalars),
              self.assertRaisesRegex(ValueError, "MASS_AND_DIRECTION_CONTROLS_NOT_DERIVED")):
            self.prove()
        self.axioms.assert_not_called()

    def test_rehashed_locale_meaning_mutations_are_rejected(self):
        for locale, original, replacement in (
            ("en", "truck", "car"),
            ("en", "larger mass", "higher speed"),
            ("ms", "lebih besar disebabkan", "lebih kecil disebabkan"),
            ("ms", "arah serenjang", "arah selari"),
            ("zh", "线动量大小", "速率"),
            ("zh", "不可能相等", "可能相等"),
        ):
            with self.subTest(locale=locale, replacement=replacement):
                package = deepcopy(self.package)
                labels = package["activities"][POSITION]["answerKey"]["options"][0]["label"]
                self.assertIn(original, labels[locale])
                labels[locale] = labels[locale].replace(original, replacement, 1)
                raw = self.write_candidate(package)
                with self.assertRaisesRegex(ValueError, "EXACT_SERWAY_AND_V20_REQUIRED"):
                    self.prove()
                with (patch.object(science, "_CANDIDATE_SHA", sha256(raw).hexdigest()),
                      self.assertRaisesRegex(ValueError, "OPTION_DISAGREES_WITH_EQUAL_SPEED_VECTOR_PHYSICS")):
                    self.prove()
        self.axioms.assert_not_called()

    def test_missing_extended_and_wrong_answer_inputs_fail(self):
        package = deepcopy(self.package)
        key = package["activities"][POSITION]["answerKey"]
        labels = key["options"][0]["label"]
        with self.assertRaisesRegex(ValueError, "COMPLETE_EQUAL_SPEED_OPTION_LOCALES_REQUIRED"):
            science._parse_meanings({key: labels[key] for key in ("en", "ms")})
        for altered in ("", labels["zh"] + "附加陈述。", labels["zh"].split("，")[0]):
            with self.assertRaisesRegex(ValueError, "UNSUPPORTED_COMPLETE_EQUAL_SPEED_OPTION_MEANING"):
                science._parse_meanings({**labels, "zh": altered})
        for change in ({"correct": "opt-b"}, {"options": key["options"][::-1]}):
            with patch.dict(key, change):
                raw = self.write_candidate(package)
                with (patch.object(science, "_CANDIDATE_SHA", sha256(raw).hexdigest()),
                      self.assertRaisesRegex(ValueError, "FROZEN_CORRECT_EQUAL_SPEED_OPTION_REQUIRED")):
                    self.prove()

    def test_source_premises_unique_anchor_and_mid_read_tampering(self):
        with (patch.object(science, "_SOURCE_SHA", admission._SOURCE_SHA),
              self.assertRaisesRegex(ValueError, "EXACT_SERWAY_AND_V20_REQUIRED")):
            self.prove()
        self.extract.assert_not_called()
        with (patch.object(science, "_source_axioms", return_value={}),
              self.assertRaisesRegex(ValueError, "ORIGINAL_VECTOR_AND_MASS_VELOCITY_PREMISES_REQUIRED")):
            self.prove()
        for corruption in ({"uniquePagePassageLocated": False}, {"physicalPage": 4}, {"passageSha256": "bad"}):
            with (patch.dict(self.anchor, corruption),
                  self.assertRaisesRegex(ValueError, "ORIGINAL_EQUAL_SPEED_SOURCE_ANCHOR_REQUIRED")):
                self.prove()
        for path in (self.source, self.candidate):
            before = path.read_bytes()

            def change_bytes(_):
                path.write_bytes(b"modified during extraction")
                return TEST_PAGES

            with (self.subTest(path=path.name), patch.object(science, "extract_pages", side_effect=change_bytes),
                  self.assertRaisesRegex(ValueError, "SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")):
                self.prove()
            path.write_bytes(before)

    def install_v36(self, ready, corruption):
        folder = self.private / "owner-five-stage-completion" / ready["gitHead"] / ready["proposalSha256"]
        folder.mkdir(parents=True)
        (folder / dispatch._CANDIDATE).write_bytes(self.raw)
        v35 = admission._v6_checkpoint(folder / dispatch._V35, {
            **ready, "status": dispatch._STATUS35, "sourceSha256": self.source_sha,
            "revisedCandidateSha256": science._CANDIDATE_SHA, "trilingualPromptRoleCuesChecked": 27,
            "trilingualFirstItemRoleCuesChecked": 27, "fullAcademicPASS": 0, "publicationAuthorized": False,
        })

        def build_rows(**kwargs):
            evidence = executor.audit_semantic_backlog(**kwargs)
            rows = evidence["activityEvidenceRows"][POSITION]["evidenceRows"]
            target, = (row for row in rows if row["taskId"] == self.task["taskId"])
            explanation, = (row for row in rows if row["taskId"] == self.explanation_task_id)
            self.assertNotIn("surfacePath", target)
            self.assertEqual(target["kind"], explanation["kind"])
            if corruption == "wrong_surface":
                target.update(surfaceSha256=explanation["surfaceSha256"])
            if corruption == "duplicate":
                explanation.update(target)
            if corruption:
                evidence["activityEvidenceRowsSha256"] = science._digest(evidence["activityEvidenceRows"])
            return evidence

        with (patch.object(dispatch, "_preflight", return_value=(folder, None, None, None, None)),
              patch.object(dispatch, "audit_semantic_backlog", side_effect=build_rows)):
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

    def prepare_signed_inputs(self, *, corrupt_origin=None, corrupt_current=None):
        self.task = self.prove()
        source_binding = {"sourcePdf": str(self.source)}
        (self.private / first._SOURCE_BINDING).write_text(json.dumps(source_binding), encoding="utf8")
        tasks = science.plan_full_semantic_proofs(package=self.package, source_sha256=self.source_sha)["tasks"]
        self.explanation_task_id, = (
            row["taskId"] for row in tasks if row["activityId"] == science._ACTIVITY
            and row["kind"] == science._KIND and row["surfacePath"] == "explanation"
        )
        a1 = next(row["taskId"] for row in tasks if row["activityId"] == "act-mcq-01-vector-nature"
                  and row["kind"] == "MCQ_DISTRACTOR_SCIENCE")
        self.enterContext(patch.object(first, "_ID", a1))
        for module in (executor, dispatch, first, admission):
            self.enterContext(patch.object(module, "_SOURCE_SHA", self.source_sha))
        with (patch.object(executor, "_source_axioms", return_value=dict.fromkeys(map(str, range(9)), 1)),
              patch.object(executor, "extract_pages", return_value=TEST_PAGES),
              patch.object(executor, "_source_activity_anchors", return_value=[self.anchor] * 18)):
            self.folder, self.origin, audit = self.install_v36(ORIGIN, corrupt_origin)
            _, self.current, _ = self.install_v36(CURRENT, corrupt_current)
        self.ready = self.origin
        for module in (first, admission, progress):
            self.enterContext(patch.object(module, "read_long_horizon_development", side_effect=lambda _: self.ready))
        self.prior = {
            "status": "SYNTHETIC_A57_REVERIFIED",
            "acceptedAcademicTaskIds": [*[f"{i:064x}" for i in range(55)], self.explanation_task_id],
            "independentlyAcceptedAcademicTasks": 56, "fullAcademicTasksStillOpen": 373,
            "equalSpeedExplanationMeaningReceiptSha256": "f" * 64, "completeAcademicProofGatesStillOpen": 90,
            "fullAcademicActivityPASS": 0, "publicationAuthorized": False, "newProviderCalls": 0,
        }
        for module in (admission, predecessor):
            self.enterContext(patch.object(
                module, "verify_equal_speed_explanation_meaning_across_git_heads",
                side_effect=lambda **_: {**self.prior, "currentGitHead": self.ready["gitHead"]},
            ))
        self.enterContext(patch.object(admission, "verify_registry_audit", return_value={
            "gitHead": ORIGIN["gitHead"], "independentlyAcceptedAcademicTasks": 2,
            "signedV36Sha256": self.origin["signedV36ReceiptSha256"], "registryReceiptSha256": audit["integritySha256"],
        }))

    def reconcile(self):
        return progress.reconcile_independent_science(
            private=self.private, state={}, head=CURRENT["gitHead"], now="2026-11-30T00:00:00+00:00", cycle=1,
        )

    def test_production_v36_restart_reproves_origin_and_current(self):
        self.prepare_signed_inputs()
        receipt = self.folder / admission._RECEIPT
        write = admission._v6_checkpoint

        def interrupt(path, body):
            if path == self.frontier:
                raise OSError("test interruption")
            return write(path, body)

        with (patch.object(admission, "_v6_checkpoint", side_effect=interrupt), self.assertRaises(OSError)):
            admission.admit_equal_speed_option_meaning(private=self.private)
        before = receipt.read_bytes()
        self.assertFalse(self.frontier.exists())
        accepted = admission.admit_equal_speed_option_meaning(private=self.private)
        self.assertEqual(accepted["acceptedAcademicTaskIds"], [*self.prior["acceptedAcademicTaskIds"], self.task["taskId"]])
        self.ready = self.current
        with (patch.object(admission, "_v6_checkpoint", side_effect=AssertionError("readback wrote evidence")),
              patch.object(admission, "_original_proof", wraps=admission._original_proof) as prove):
            carried = admission.admit_equal_speed_option_meaning(private=self.private)
        self.assertTrue(carried["carriedAcrossGitHead"])
        self.assertEqual(carried["acceptedAcademicTaskIds"], accepted["acceptedAcademicTaskIds"])
        self.assertEqual([(call.kwargs["ready"], call.kwargs["historical"]) for call in prove.call_args_list],
                         [(ORIGIN, True), (CURRENT, False)])
        self.assertEqual(receipt.read_bytes(), before)
        result = self.reconcile()
        self.assertEqual((result["acceptedCount"], result["pendingCount"]), (57, 372))

    def test_signed_explanation_surface_cannot_authorize_option(self):
        self.prepare_signed_inputs(corrupt_origin="wrong_surface")
        with self.assertRaisesRegex(ValueError, "V36_EQUAL_SPEED_OPTION_MEANING_TASK_NOT_REPROVEN"):
            admission.admit_equal_speed_option_meaning(private=self.private)
        self.assertFalse((self.folder / admission._RECEIPT).exists())
        self.assertFalse(self.frontier.exists())

    def test_duplicate_current_row_isolates_a58_and_preserves_a57(self):
        self.prepare_signed_inputs(corrupt_current="duplicate")
        admission.admit_equal_speed_option_meaning(private=self.private)
        self.ready = self.current
        self.frontier.with_name(predecessor._FRONTIER).write_text("synthetic predecessor", encoding="utf8")
        result = self.reconcile()
        self.assertEqual((result["acceptedCount"], result["pendingCount"]), (56, 373))
        self.assertEqual(result["higherFrontiersQuarantined"], [{"count": 57, "class": "ValueError"}])

    def test_predecessor_and_resealed_model_digest_are_rechecked(self):
        self.prepare_signed_inputs()
        receipt = self.folder / admission._RECEIPT
        digest_key = "equalSpeedExplanationMeaningReceiptSha256"
        with (patch.dict(self.prior, {digest_key: ""}),
              self.assertRaisesRegex(ValueError, "SIGNED_A57_PREDECESSOR_RECEIPT_REQUIRED")):
            admission.admit_equal_speed_option_meaning(private=self.private)
        self.assertFalse(receipt.exists())
        admission.admit_equal_speed_option_meaning(private=self.private)
        with (patch.dict(self.prior, {digest_key: "1" * 64}),
              self.assertRaisesRegex(ValueError, "SIGNED_EQUAL_SPEED_OPTION_MEANING_CHANGED")):
            admission.verify_equal_speed_option_meaning_across_git_heads(private=self.private)
        forged = json.loads(receipt.read_bytes())
        forged["newMeaningProof"]["exactVectorModelsSha256"] = "0" * 64
        del forged["integritySha256"]
        forged["integritySha256"] = science._digest(forged)
        receipt.write_text(json.dumps(forged), encoding="utf8")
        with self.assertRaisesRegex(ValueError, "SIGNED_EQUAL_SPEED_OPTION_MEANING_CHANGED"):
            admission.verify_equal_speed_option_meaning_across_git_heads(private=self.private)

    def test_owner_cli_requires_independent_a58_readback(self):
        self.prepare_signed_inputs()
        claimed = {"currentGitHead": ORIGIN["gitHead"], "academicProofTasksAccepted": 57, "fullAcademicProofTasksStillOpen": 372}
        with (patch.dict(os.environ, {"LOCALAPPDATA": str(self.private)}),
              patch.object(cli, "advance_all_eligible_academic_actions", return_value=claimed),
              patch("app_generator.runtime.v3_long_horizon_development.read_long_horizon_development", return_value=self.origin),
              patch.object(cli, "verify_equal_speed_option_meaning_across_git_heads",
                           side_effect=lambda **_: admission.verify_equal_speed_option_meaning_across_git_heads(private=self.private)),
              redirect_stdout(StringIO()) as output):
            self.assertEqual(cli.main([]), 2)
            self.assertFalse(json.loads(output.getvalue())["academicAcceptanceAdvanced"])
            admission.admit_equal_speed_option_meaning(private=self.private)
            output.seek(0)
            output.truncate()
            self.assertEqual(cli.main([]), 0)
            self.assertEqual(json.loads(output.getvalue()), claimed)

    def test_horizon_cannot_report_a58_without_its_predecessor_chain(self):
        self.prepare_signed_inputs()
        accepted = admission.admit_equal_speed_option_meaning(private=self.private)
        horizon_private = self.private / "Microvid" / "BoslaV3ReviewYoga6"
        horizon_frontier = horizon_private / "long-horizon-development" / admission._FRONTIER
        horizon_frontier.parent.mkdir(parents=True)
        horizon_frontier.write_bytes(self.frontier.read_bytes())
        checkpoint = {
            **self.origin, "consecutiveZeroProofCodeHeads": 0, "nextUnfinishedDevelopmentAction": "TEST",
            "nextActionStatus": "TEST", "sourceFreeRecoveryMayContinue": True,
            "unboundedCodeWritingAgentConfiguredHere": False, "publicationAuthorized": False,
        }
        with (patch.dict(os.environ, {"LOCALAPPDATA": str(self.private)}),
              patch.object(horizon, "read_long_horizon_development", return_value=checkpoint),
              patch.object(horizon, "verify_equal_speed_option_meaning_across_git_heads", return_value=accepted) as verify,
              redirect_stdout(StringIO()) as output):
            self.assertEqual(horizon.main(), 2)
        verify.assert_called_once_with(private=horizon_private)
        self.assertEqual(json.loads(output.getvalue())["status"], "BOSLA_EQUAL_SPEED_OPTION_MEANING_FRONTIER_UNTRUSTED")

    def test_recurrence_contract_covers_normal_dispatch(self):
        entries = json.loads((ROOT / "docs/recurrence_registry.json").read_bytes())["incidents"]
        index, = (i for i, entry in enumerate(entries) if entry["id"] == "BSA-20261130-344")
        entry = entries[index]
        ledger = (ROOT / "docs/FAILURE_TO_FIX_LEDGER.md").read_text(encoding="utf8")
        self.assertEqual(LEDGER_RE.findall(ledger).count(entry["id"]), 1)
        self.assertEqual(_family_history_errors(entry, entry["id"], {row["id"]: row for row in entries[:index]}), [])
        self.assertEqual(_automatic_remedy_errors(entry, entry["id"], ROOT), [])
        for case in entry["regressions"]:
            with self.subTest(marker=case["marker"]):
                source = (ROOT / case["path"]).read_text(encoding="utf8")
                self.assertTrue(_python_has_test(source, case["marker"]))
        checkpoint = (ROOT / "docs/CONTINUATION_CHECKPOINT_LATEST.md").read_text(encoding="utf8")
        self.assertEqual(_checkpoint_freshness_errors(checkpoint, entries), [])


@skipUnless(os.name == "nt" and os.environ.get("BOSLA_OWNER_ACADEMIC_TESTS") == "1",
            "Original Serway and signed sixth V36 partition are owner-only")
class OwnerEqualSpeedOptionMeaning(TestCase):
    def test_original_serway_and_signed_sixth_partition_reprove_equal_speed_option_meaning(self):
        private = Path(os.environ["LOCALAPPDATA"]) / "Microvid" / "BoslaV3ReviewYoga6"
        checkpoint = admission.read_long_horizon_development(private)
        ready = {key: checkpoint[key] for key in ("gitHead", "proposalSha256")}
        _, v36, partition, proof = admission._original_proof(private=private, ready=ready, historical=False)
        self.assertEqual(v36["integritySha256"], checkpoint["signedV36ReceiptSha256"])
        self.assertEqual(proof["sourceSha256"], science._SOURCE_SHA)
        self.assertEqual((proof["kind"], proof["surfacePath"]), (science._KIND, science._SURFACE))
        self.assertEqual(proof["optionId"], "opt-a")
        self.assertTrue(all(all(meaning.values()) for meaning in proof["localeMeanings"].values()))
        self.assertFalse(proof["academicTaskAccepted"])
        self.assertEqual(sum(row["taskId"] == proof["taskId"] for row in partition["activity"]["evidenceRows"]), 1)
