"""Interactive 01 classification prompt semantics, actual V36 row schema and owner restart controls."""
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
    v3_classification_prompt_meaning_academic_admission as admission,
)
from app_generator.runtime import (
    v3_classification_answer_logic_meaning_academic_admission as answer_admission,
)
from app_generator.runtime import v3_first_academic_proof_admission as first
from app_generator.runtime import v3_incremental_signed_science_progress as progress
from app_generator.runtime import v3_post_v35_semantic_task_dispatch as dispatch
from app_generator.runtime import (
    v3_spring_buffer_prompt_meaning_academic_admission as predecessor,
)
from app_generator.validation import (
    section91_classification_prompt_meaning_proof as science,
)
from app_generator.validation import (
    section91_classification_answer_logic_meaning_proof as answer_science,
)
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


class ClassificationPromptMeaning(TestCase):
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
        for module in (science, answer_science, executor, dispatch, first, admission, answer_admission):
            self.enterContext(patch.object(module, "_SOURCE_SHA", self.source_sha))
        self.enterContext(patch.object(science, "_source_axioms", return_value=dict.fromkeys((
            "linear momentum is a vector", "defined to be the product of the mass and velocity",
            "kinetic energy can transform",
        ), 1)))
        self.extract = self.enterContext(patch.object(science, "extract_pages", return_value=("", "", "")))
        self.enterContext(patch.object(science, "_source_activity_anchors", return_value=[self.anchor]))

    def prove(self):
        return science.independently_prove_classification_prompt_meaning(source_pdf=self.source, candidate_path=self.candidate)

    def test_complete_prompt_derives_vector_and_scalar_placements(self):
        proof = self.prove()
        self.assertEqual((proof["kind"], proof["surfacePath"]), (science._KIND, "prompt"))
        self.assertEqual(proof["localeMeanings"], dict.fromkeys(("en", "ms", "zh"), proof["derivedMeaning"]))
        self.assertFalse(proof["academicTaskAccepted"])
        self.assertEqual(proof["derivedPlacements"], {
            "item-v": "target-vector", "item-p": "target-vector", "item-m": "target-scalar", "item-ke": "target-scalar",
        })
        oblique = proof["exactModels"]["oblique"]
        self.assertEqual(oblique["initial"], {
            "item-v": ["3", "4"], "item-p": ["9/2", "6"], "item-m": "3/2", "item-ke": "75/4",
        })
        self.assertEqual(oblique["quarterTurn"]["item-p"], ["-6", "9/2"])
        self.assertEqual(oblique["reverse"]["item-p"], ["-9/2", "-6"])
        self.assertEqual(oblique["quarterTurn"]["item-ke"], "75/4")
        self.assertEqual(oblique["reverse"]["item-ke"], "75/4")
        self.assertEqual(oblique["doubleSpeed"]["item-ke"], "75")
        self.assertEqual(oblique["rest"]["item-p"], ["0", "0"])
        self.assertEqual(oblique["rest"]["item-ke"], "0")
        self.assertEqual(proof["exactModels"]["axis"]["quarterTurn"]["item-p"], ["35/6", "0"])

    def test_rehashed_prompt_changes_are_rejected_in_each_locale(self):
        for locale, before, after in (
            ("en", "Classify", "Compare"), ("en", "each", "some"),
            ("en", "both magnitude and spatial direction", "magnitude only"),
            ("ms", "Kelaskan", "Bandingkan"), ("ms", "setiap", "beberapa"),
            ("ms", "magnitud sahaja", "magnitud dan arah ruang"),
            ("zh", "每个", "部分"), ("zh", "同时具有大小和空间方向", "仅具有大小"),
            ("zh", "仅具有大小", "同时具有大小和空间方向"),
        ):
            with self.subTest(locale=locale, changed=after):
                package = deepcopy(self.package)
                prompt = package["activities"][POSITION]["prompt"]
                self.assertIn(before, prompt[locale])
                prompt[locale] = prompt[locale].replace(before, after)
                raw = self.encode(package)
                self.candidate.write_bytes(raw)
                with self.assertRaisesRegex(ValueError, "EXACT_SERWAY_AND_V20_REQUIRED"):
                    self.prove()
                with (patch.object(science, "_CANDIDATE_SHA", sha256(raw).hexdigest()),
                      self.assertRaisesRegex(ValueError, "PROMPT_MEANING_DISAGREES_WITH_CLASSIFICATION")):
                    self.prove()
        prompt = self.package["activities"][POSITION]["prompt"]
        with self.assertRaisesRegex(ValueError, "LOCALES_REQUIRED"):
            science._parse_meanings({key: prompt[key] for key in ("en", "ms")})
        with self.assertRaisesRegex(ValueError, "UNSUPPORTED_COMPLETE_CLASSIFICATION_PROMPT"):
            science._parse_meanings({**prompt, "en": prompt["en"] + " Omit velocity."})
        self.extract.assert_not_called()

    def test_rotational_faults_and_wrong_placement_fail_closed(self):
        motion = science._motion

        def unsigned_momentum(*args):
            result = motion(*args)
            result["item-p"] = tuple(abs(component) for component in result["item-p"])
            return result

        def directional_energy(*args):
            result = motion(*args)
            result["item-ke"] += result["item-v"][0]
            return result

        def miscalibrated_momentum(*args):
            result = motion(*args)
            result["item-p"] = tuple(2 * component for component in result["item-p"])
            return result

        with (patch.object(science, "_motion", side_effect=unsigned_momentum),
              self.assertRaisesRegex(ValueError, "DIRECTIONAL_CLASSIFICATION_NOT_DERIVED")):
            self.prove()
        with (patch.object(science, "_motion", side_effect=directional_energy),
              self.assertRaisesRegex(ValueError, "SCALAR_CLASSIFICATION_NOT_DERIVED")):
            self.prove()
        with (patch.object(science, "_motion", side_effect=miscalibrated_momentum),
              self.assertRaisesRegex(ValueError, "MOMENTUM_AND_ENERGY_DEFINITIONS_NOT_DERIVED")):
            self.prove()
        package = deepcopy(self.package)
        package["activities"][POSITION]["interaction"]["placements"][0]["targetId"] = "target-scalar"
        raw = self.encode(package)
        self.candidate.write_bytes(raw)
        with (patch.object(science, "_CANDIDATE_SHA", sha256(raw).hexdigest()),
              self.assertRaisesRegex(ValueError, "CLASSIFICATION_ROSTER_OR_PLACEMENT_DISAGREES_WITH_PHYSICS")):
            self.prove()
        self.extract.assert_not_called()

    def test_original_premises_anchor_and_source_or_candidate_drift_fail_closed(self):
        with (patch.object(science, "_source_axioms", return_value={}),
              self.assertRaisesRegex(ValueError, "ORIGINAL_CLASSIFICATION_PREMISES_MISSING")):
            self.prove()
        with (patch.object(science, "_source_activity_anchors", return_value=[{**self.anchor, "physicalPage": 4}]),
              self.assertRaisesRegex(ValueError, "ORIGINAL_CLASSIFICATION_SOURCE_ANCHOR_MISSING")):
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
            return ()

        with (patch.object(science, "extract_pages", side_effect=mutate_source),
              self.assertRaisesRegex(ValueError, "SOURCE_CHANGED_DURING_EXTRACTION")):
            self.prove()
        with self.assertRaisesRegex(ValueError, "EXACT_SERWAY_AND_V20_REQUIRED"):
            self.prove()

    def install_v36(self, ready, mutation):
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
            prompt, = (row for row in rows if row["taskId"] == self.prompt_id)
            other, = (row for row in rows if row["taskId"] == self.other_id)
            science_prompt, = (row for row in rows if row["taskId"] == self.science_prompt_id)
            self.assertNotIn("surfacePath", prompt)
            self.assertEqual(prompt["kind"], other["kind"])
            self.assertEqual(prompt["surfaceSha256"], science_prompt["surfaceSha256"])
            if mutation == "wrong-task":
                prompt["taskId"] = science_prompt["taskId"]
            elif mutation == "wrong-surface":
                prompt["surfaceSha256"] = other["surfaceSha256"]
            elif mutation == "duplicate":
                other.update(prompt)
            elif mutation == "answer-as-science":
                other["taskId"] = self.science_answer_id
            evidence["activityEvidenceRowsSha256"] = science._digest(evidence["activityEvidenceRows"])
            return evidence

        with (patch.object(dispatch, "_preflight", return_value=(folder, None, None, None, None)),
              patch.object(dispatch, "audit_semantic_backlog", side_effect=audited_rows)):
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

    def prepare_signed_inputs(self, *, origin_mutation=None, current_mutation=None):
        self.prompt_id = self.prove()["taskId"]
        (self.private / first._SOURCE_BINDING).write_text(json.dumps({"sourcePdf": str(self.source)}), encoding="utf8")
        tasks = science.plan_full_semantic_proofs(package=self.package, source_sha256=self.source_sha)["tasks"]
        self.other_id, = (row["taskId"] for row in tasks if row["activityId"] == science._ACTIVITY
                           and row["kind"] == science._KIND and row["surfacePath"] == "answerLogic")
        self.science_prompt_id, = (row["taskId"] for row in tasks if row["activityId"] == science._ACTIVITY
                                   and row["kind"] == "COMPLETE_SCIENTIFIC_MEANING" and row["surfacePath"] == "prompt")
        self.science_answer_id, = (row["taskId"] for row in tasks if row["activityId"] == science._ACTIVITY
                                   and row["kind"] == "COMPLETE_SCIENTIFIC_MEANING" and row["surfacePath"] == "answerLogic")
        a67, = (row["taskId"] for row in tasks if row["activityId"] == "act-mcq-09-no-momentum-conversion"
                and row["kind"] == science._KIND and row["surfacePath"] == "prompt")
        a1 = next(row["taskId"] for row in tasks if row["activityId"] == "act-mcq-01-vector-nature"
                  and row["kind"] == "MCQ_DISTRACTOR_SCIENCE")
        self.enterContext(patch.object(first, "_ID", a1))
        with (patch.object(executor, "_source_axioms", return_value=dict.fromkeys(map(str, range(9)), 1)),
              patch.object(executor, "extract_pages", return_value=()),
              patch.object(executor, "_source_activity_anchors", return_value=[self.anchor] * 18)):
            folder, self.origin, audit = self.install_v36(ORIGIN, origin_mutation)
            _, self.current, _ = self.install_v36(CURRENT, current_mutation)
        self.receipt = folder / admission._RECEIPT
        self.ready = self.origin
        for module in (first, admission, answer_admission, progress):
            self.enterContext(patch.object(module, "read_long_horizon_development", side_effect=lambda _: self.ready))
        self.prior = {
            "status": "SYNTHETIC_A67_REVERIFIED",
            "acceptedAcademicTaskIds": [*(f"{i:064x}" for i in range(65)), a67],
            "independentlyAcceptedAcademicTasks": 66, "fullAcademicTasksStillOpen": 363,
            "springBufferPromptMeaningReceiptSha256": "f" * 64, "completeAcademicProofGatesStillOpen": 90,
            "fullAcademicActivityPASS": 0, "publicationAuthorized": False, "newProviderCalls": 0,
        }
        for module in (admission, predecessor):
            self.enterContext(patch.object(module, "verify_spring_buffer_prompt_meaning_across_git_heads",
                                         side_effect=lambda **_: {**self.prior, "currentGitHead": self.ready["gitHead"]}))
        self.enterContext(patch.object(admission, "verify_registry_audit", return_value={
            "gitHead": ORIGIN["gitHead"], "independentlyAcceptedAcademicTasks": 2,
            "signedV36Sha256": self.origin["signedV36ReceiptSha256"], "registryReceiptSha256": audit["integritySha256"],
        }))
        self.enterContext(patch.object(answer_admission, "verify_registry_audit",
                                      side_effect=lambda **kwargs: admission.verify_registry_audit(**kwargs)))

    def reconcile(self):
        return progress.reconcile_independent_science(
            private=self.private, state={}, head=self.ready["gitHead"], now="2026-11-30T00:00:00+00:00", cycle=1,
        )

    def test_rejects_signed_wrong_task_id_even_with_matching_prompt_digest(self):
        self.prepare_signed_inputs(origin_mutation="wrong-task")
        with self.assertRaisesRegex(ValueError, "V36_CLASSIFICATION_PROMPT_MEANING_TASK_NOT_REPROVEN"):
            admission.admit_classification_prompt_meaning(private=self.private)
        self.assertFalse(self.receipt.exists())

    def test_rejects_duplicate_signed_prompt_rows(self):
        self.prepare_signed_inputs(origin_mutation="duplicate")
        with self.assertRaisesRegex(ValueError, "V36_CLASSIFICATION_PROMPT_MEANING_TASK_NOT_REPROVEN"):
            admission.admit_classification_prompt_meaning(private=self.private)
        self.assertFalse(self.receipt.exists())

    def test_interrupted_admission_reuses_exact_receipt_and_readback_checks_both_heads(self):
        self.prepare_signed_inputs()
        write = admission._v6_checkpoint

        def interrupt(path, body):
            if path == self.frontier:
                raise OSError("synthetic interruption before frontier write")
            return write(path, body)

        with (patch.object(admission, "_v6_checkpoint", side_effect=interrupt),
              self.assertRaisesRegex(OSError, "synthetic interruption")):
            admission.admit_classification_prompt_meaning(private=self.private)
        self.assertFalse(self.frontier.exists())
        before = self.receipt.read_bytes()
        self.assertLessEqual(len(before), 12000)
        accepted = admission.admit_classification_prompt_meaning(private=self.private)
        self.assertEqual(accepted["acceptedAcademicTaskIds"], [*self.prior["acceptedAcademicTaskIds"], self.prompt_id])
        self.assertNotIn(self.science_prompt_id, accepted["acceptedAcademicTaskIds"])
        self.assertNotIn(self.other_id, accepted["acceptedAcademicTaskIds"])
        self.ready = self.current
        with (patch.object(admission, "_v6_checkpoint", side_effect=AssertionError("readback wrote a receipt")),
              patch.object(admission, "_original_proof", wraps=admission._original_proof) as prove):
            carried = admission.admit_classification_prompt_meaning(private=self.private)
        self.assertTrue(carried["carriedAcrossGitHead"])
        self.assertEqual([(call.kwargs["ready"], call.kwargs["historical"]) for call in prove.call_args_list],
                         [(ORIGIN, True), (CURRENT, False)])
        self.assertEqual(self.receipt.read_bytes(), before)
        self.assertEqual((self.reconcile()["acceptedCount"], carried["fullAcademicTasksStillOpen"]), (67, 362))

    def test_wrong_surface_in_current_partition_preserves_reverified_a67(self):
        self.prepare_signed_inputs(current_mutation="wrong-surface")
        admission.admit_classification_prompt_meaning(private=self.private)
        self.ready = self.current
        self.frontier.with_name(predecessor._FRONTIER).write_text("synthetic predecessor", encoding="utf8")
        result = self.reconcile()
        self.assertEqual((result["acceptedCount"], result["pendingCount"]), (66, 363))
        self.assertEqual(result["higherFrontiersQuarantined"], [{"count": 67, "class": "ValueError"}])

    def test_resealed_receipt_model_digest_is_rejected(self):
        self.prepare_signed_inputs()
        admission.admit_classification_prompt_meaning(private=self.private)
        forged = json.loads(self.receipt.read_bytes())
        forged["newMeaningProof"]["exactModelsSha256"] = "0" * 64
        del forged["integritySha256"]
        forged["integritySha256"] = science._digest(forged)
        self.receipt.write_text(json.dumps(forged), encoding="utf8")
        with self.assertRaisesRegex(ValueError, "SIGNED_CLASSIFICATION_PROMPT_MEANING_CHANGED"):
            admission.verify_classification_prompt_meaning_across_git_heads(private=self.private)

    def test_cli_requires_readback_and_horizon_rejects_missing_a67(self):
        self.prepare_signed_inputs()
        claim = {"currentGitHead": ORIGIN["gitHead"], "academicProofTasksAccepted": 67, "fullAcademicProofTasksStillOpen": 362}
        with (patch.dict(os.environ, {"LOCALAPPDATA": str(self.private)}),
              patch.object(cli, "advance_all_eligible_academic_actions", return_value=claim),
              patch("app_generator.runtime.v3_long_horizon_development.read_long_horizon_development", return_value=self.origin),
              patch.object(cli, "verify_classification_prompt_meaning_across_git_heads",
                           side_effect=lambda **_: admission.verify_classification_prompt_meaning_across_git_heads(private=self.private)),
              redirect_stdout(StringIO()) as output):
            self.assertEqual(cli.main([]), 2)
            self.assertFalse(json.loads(output.getvalue())["academicAcceptanceAdvanced"])
            with (patch.dict(self.prior, {"springBufferPromptMeaningReceiptSha256": ""}),
                  self.assertRaisesRegex(ValueError, "SIGNED_A67_PREDECESSOR_RECEIPT_REQUIRED")):
                admission.admit_classification_prompt_meaning(private=self.private)
            accepted = admission.admit_classification_prompt_meaning(private=self.private)
            output.seek(0)
            output.truncate()
            self.assertEqual(cli.main([]), 0)
            self.assertEqual(json.loads(output.getvalue()), claim)

        path = self.private / "Microvid" / "BoslaV3ReviewYoga6" / "long-horizon-development" / admission._FRONTIER
        path.parent.mkdir(parents=True)
        path.write_bytes(self.frontier.read_bytes())
        checkpoint = {
            **self.origin, "consecutiveZeroProofCodeHeads": 0, "nextUnfinishedDevelopmentAction": "TEST",
            "nextActionStatus": "TEST", "sourceFreeRecoveryMayContinue": True,
            "unboundedCodeWritingAgentConfiguredHere": False, "publicationAuthorized": False,
        }
        with (patch.dict(os.environ, {"LOCALAPPDATA": str(self.private)}),
              patch.object(horizon, "read_long_horizon_development", return_value=checkpoint),
              patch.object(horizon, "verify_classification_prompt_meaning_across_git_heads", return_value=accepted),
              redirect_stdout(StringIO()) as output):
            self.assertEqual(horizon.main(), 2)
        self.assertEqual(json.loads(output.getvalue())["status"], "BOSLA_CLASSIFICATION_PROMPT_MEANING_FRONTIER_UNTRUSTED")

    def test_recurrence_contract_covers_normal_dispatch(self):
        entries = json.loads((ROOT / "docs/recurrence_registry.json").read_bytes())["incidents"]
        ledger = (ROOT / "docs/FAILURE_TO_FIX_LEDGER.md").read_text(encoding="utf8")
        for incident_id in ("BSA-20261130-354", "BSA-20261130-355", "BSA-20261130-356"):
            with self.subTest(incident=incident_id):
                index, = (i for i, entry in enumerate(entries) if entry["id"] == incident_id)
                entry = entries[index]
                self.assertEqual(LEDGER_RE.findall(ledger).count(incident_id), 1)
                self.assertEqual(_family_history_errors(entry, incident_id, {row["id"]: row for row in entries[:index]}), [])
                self.assertEqual(_automatic_remedy_errors(entry, incident_id, ROOT), [])
                for case in entry["regressions"]:
                    self.assertTrue(_python_has_test((ROOT / case["path"]).read_text(encoding="utf8"), case["marker"]))
        checkpoint = (ROOT / "docs/CONTINUATION_CHECKPOINT_LATEST.md").read_text(encoding="utf8")
        self.assertEqual(_checkpoint_freshness_errors(checkpoint, entries), [])

    def test_v36_rederives_signed_roster_and_rejects_resigned_changed_task(self):
        self.prepare_signed_inputs(current_mutation="answer-as-science")
        with (patch.object(executor, "_source_axioms", return_value=dict.fromkeys(map(str, range(9)), 1)),
              patch.object(executor, "extract_pages", return_value=()),
              patch.object(executor, "_source_activity_anchors", return_value=[self.anchor] * 18)):
            v36 = dispatch.verify_signed_semantic_dispatch(private=self.private, ready=ORIGIN)
            self.assertEqual(v36["integritySha256"], self.origin["signedV36ReceiptSha256"])
            with self.assertRaisesRegex(ValueError, "SIGNED_ROOT_TASK_EVIDENCE_WRONG"):
                dispatch.verify_signed_semantic_dispatch(private=self.private, ready=CURRENT)

    def prove_answer_logic(self):
        return answer_science.independently_prove_classification_answer_logic_meaning(
            source_pdf=self.source, candidate_path=self.candidate)

    def test_complete_answer_logic_proves_same_direction_in_each_locale(self):
        proof = self.prove_answer_logic()
        self.assertEqual((proof["kind"], proof["surfacePath"]), (science._KIND, "answerLogic"))
        self.assertEqual(proof["localeMeanings"], dict.fromkeys(("en", "ms", "zh"), {
            "operation": "product", "mass": "scalar", "velocity": "vector", "momentum": "vector",
            "direction": "aligned", "velocity_kind": "vector", "scalar_pair": "scalar",
        }))
        self.assertEqual(proof["exactModels"]["alignmentDotProducts"]["oblique"],
                         {"initial": "75/2", "quarterTurn": "75/2", "reverse": "75/2",
                          "doubleSpeed": "150", "rest": "0"})
        self.assertEqual(proof["exactModels"]["alignmentDotProducts"]["axis"]["initial"], "245/12")
        self.assertFalse(proof["academicTaskAccepted"])
        self.assertNotEqual(proof["taskId"], self.prove()["taskId"])
        models = deepcopy(proof["exactModels"]["classification"])
        models["oblique"]["reverse"]["item-p"] = ["9/2", "6"]
        with self.assertRaisesRegex(ValueError, "MOMENTUM_ALIGNMENT_NOT_DERIVED"):
            answer_science._direction_witness(models)

    def test_answer_logic_rejects_rehashed_locale_and_scope_mutations(self):
        for locale, before, after in (
            ("en", "product", "sum"), ("en", "aligned with", "opposite to"),
            ("ms", "searah dengan", "bertentangan dengan"), ("ms", "skalar semata", "vektor semata"),
            ("zh", "方向相同", "方向相反"), ("zh", "纯标量", "纯矢量"),
        ):
            with self.subTest(locale=locale, change=after):
                changed = deepcopy(self.package)
                surface = changed["activities"][POSITION]["answerLogic"]
                self.assertIn(before, surface[locale])
                surface[locale] = surface[locale].replace(before, after)
                raw = self.encode(changed)
                self.candidate.write_bytes(raw)
                with self.assertRaisesRegex(ValueError, "EXACT_V20_REQUIRED"):
                    self.prove_answer_logic()
                digest = sha256(raw).hexdigest()
                with (patch.object(science, "_CANDIDATE_SHA", digest),
                      patch.object(answer_science, "_CANDIDATE_SHA", digest),
                      self.assertRaisesRegex(ValueError, "MEANING_DISAGREES_WITH_CLASSIFICATION")):
                    self.prove_answer_logic()
        surface = self.package["activities"][POSITION]["answerLogic"]
        with self.assertRaisesRegex(ValueError, "LOCALES_REQUIRED"):
            answer_science._interpret({"ms": surface["ms"], "zh": surface["zh"]})
        with self.assertRaisesRegex(ValueError, "UNSUPPORTED_COMPLETE"):
            answer_science._interpret({**surface, "en": surface["en"] + " Except for negative velocity."})

    def test_answer_logic_rejects_signed_science_row_with_same_surface_digest(self):
        self.prepare_signed_inputs(origin_mutation="answer-as-science")
        admission.admit_classification_prompt_meaning(private=self.private)
        with self.assertRaisesRegex(ValueError, "V36_CLASSIFICATION_ANSWER_LOGIC_MEANING_TASK_NOT_REPROVEN"):
            answer_admission.admit_classification_answer_logic_meaning(private=self.private)
        self.assertFalse(self.receipt.with_name(answer_admission._RECEIPT).exists())

    def test_answer_logic_restart_reproves_both_heads_and_preserves_predecessor(self):
        self.prepare_signed_inputs()
        with self.assertRaisesRegex(ValueError, "LONG_HORIZON_MISSING_OR_UNSAFE_STATE"):
            answer_admission.admit_classification_answer_logic_meaning(private=self.private)
        admission.admit_classification_prompt_meaning(private=self.private)
        prior = self.receipt.read_bytes()
        receipt = self.receipt.with_name(answer_admission._RECEIPT)
        frontier = self.frontier.with_name(answer_admission._FRONTIER)
        write = answer_admission._v6_checkpoint

        def interrupt(path, body):
            if path == frontier:
                raise OSError("interrupted before frontier")
            return write(path, body)

        with (patch.object(answer_admission, "_v6_checkpoint", side_effect=interrupt),
              self.assertRaisesRegex(OSError, "before frontier")):
            answer_admission.admit_classification_answer_logic_meaning(private=self.private)
        self.assertFalse(frontier.exists())
        original_receipt = receipt.read_bytes()
        accepted = answer_admission.admit_classification_answer_logic_meaning(private=self.private)
        self.assertEqual(accepted["acceptedAcademicTaskIds"][-2:], [self.prompt_id, self.other_id])
        self.assertNotIn(self.science_answer_id, accepted["acceptedAcademicTaskIds"])
        self.ready = self.current
        with (patch.object(answer_admission, "_v6_checkpoint", side_effect=AssertionError("unexpected write")),
              patch.object(answer_admission, "_original_proof", wraps=answer_admission._original_proof) as prove):
            carried = answer_admission.admit_classification_answer_logic_meaning(private=self.private)
        self.assertTrue(carried["carriedAcrossGitHead"])
        self.assertEqual([call.kwargs["ready"] for call in prove.call_args_list], [ORIGIN, CURRENT])
        self.assertEqual((self.reconcile()["acceptedCount"], carried["fullAcademicTasksStillOpen"]), (68, 361))
        self.assertEqual(receipt.read_bytes(), original_receipt)
        self.assertEqual(self.receipt.read_bytes(), prior)

    def test_answer_logic_current_head_mutation_preserves_verified_a68(self):
        self.prepare_signed_inputs(current_mutation="answer-as-science")
        admission.admit_classification_prompt_meaning(private=self.private)
        answer_admission.admit_classification_answer_logic_meaning(private=self.private)
        self.ready = self.current
        result = self.reconcile()
        self.assertEqual((result["acceptedCount"], result["pendingCount"]), (67, 362))
        self.assertEqual(result["higherFrontiersQuarantined"], [{"count": 68, "class": "ValueError"}])


@skipUnless(os.name == "nt" and os.environ.get("BOSLA_OWNER_ACADEMIC_TESTS") == "1",
            "Original Serway and signed tenth V36 partition are owner-only")
class OwnerClassificationPromptMeaning(TestCase):
    def test_original_serway_and_signed_tenth_partition_reprove_classification_answer_logic(self):
        private = Path(os.environ["LOCALAPPDATA"]) / "Microvid" / "BoslaV3ReviewYoga6"
        state = answer_admission.read_long_horizon_development(private)
        ready = {key: state[key] for key in ("gitHead", "proposalSha256")}
        _, v36, partition, proof = answer_admission._original_proof(private=private, ready=ready, historical=False)
        self.assertEqual(v36["integritySha256"], state["signedV36ReceiptSha256"])
        self.assertEqual((proof["sourceSha256"], proof["candidateSha256"]),
                         (answer_science._SOURCE_SHA, answer_science._CANDIDATE_SHA))
        self.assertEqual((proof["kind"], proof["surfacePath"]), (science._KIND, "answerLogic"))
        self.assertFalse(proof["academicTaskAccepted"])
        row, = (row for row in partition["activity"]["evidenceRows"] if row["taskId"] == proof["taskId"])
        self.assertEqual(row["surfaceSha256"], proof["surfaceSha256"])

    def test_original_serway_and_signed_tenth_partition_reprove_classification_prompt_meaning(self):
        private = Path(os.environ["LOCALAPPDATA"]) / "Microvid" / "BoslaV3ReviewYoga6"
        checkpoint = admission.read_long_horizon_development(private)
        ready = {key: checkpoint[key] for key in ("gitHead", "proposalSha256")}
        _, v36, partition, proof = admission._original_proof(private=private, ready=ready, historical=False)
        self.assertEqual(v36["integritySha256"], checkpoint["signedV36ReceiptSha256"])
        self.assertEqual((proof["sourceSha256"], proof["candidateSha256"]), (science._SOURCE_SHA, science._CANDIDATE_SHA))
        self.assertEqual((proof["kind"], proof["surfacePath"]), (science._KIND, "prompt"))
        self.assertEqual(proof["localeMeanings"], dict.fromkeys(("en", "ms", "zh"), proof["derivedMeaning"]))
        self.assertFalse(proof["academicTaskAccepted"])
        row, = (row for row in partition["activity"]["evidenceRows"] if row["taskId"] == proof["taskId"])
        self.assertNotIn("surfacePath", row)
