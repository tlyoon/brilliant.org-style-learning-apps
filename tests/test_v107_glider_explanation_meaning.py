"""Falsification and owner-path restart tests for MCQ04 explanation meaning."""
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

from app_generator.runtime import v3_first_academic_proof_admission as first
from app_generator.runtime import v3_incremental_signed_science_progress as progress
from app_generator.runtime import v3_newton_prompt_meaning_academic_admission as predecessor
from app_generator.runtime import v3_glider_explanation_meaning_academic_admission as admission
from app_generator.runtime import v3_post_v35_semantic_task_dispatch as dispatch
from app_generator.validation import section91_glider_explanation_meaning_proof as science
from app_generator.validation import section91_semantic_task_executor as executor
from app_generator.validation.malay_conservation_lexicon import ROOTS, _replace_in_malay
from scripts import auto_advance_bosla_academic_frontier as cli
from scripts.check_regression_contract import (
    LEDGER_RE, _automatic_remedy_errors, _checkpoint_freshness_errors, _family_history_errors, _python_has_test,
)

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = {"gitHead": "a" * 40, "proposalSha256": "b" * 64}
CURRENT = {"gitHead": "c" * 40, "proposalSha256": "d" * 64}


class GliderExplanationMeaning(TestCase):
    def setUp(self):
        self.private = Path(self.enterContext(TemporaryDirectory(dir=ROOT)))
        self.frontier = self.private / "long-horizon-development" / admission._FRONTIER
        self.source = self.private / "synthetic-source-identity.bin"
        self.source.write_bytes(b"test identity only; no textbook content")
        self.source_sha = sha256(self.source.read_bytes()).hexdigest()
        sample = json.loads((ROOT / "content/chapter-9/section-9-1/package.json").read_bytes())
        self.package = _replace_in_malay(sample, "", [], {root: 0 for root, _, _ in ROOTS})
        self.raw = (json.dumps(self.package, ensure_ascii=False, indent=2) + "\n").encode("utf8")
        self.assertEqual(sha256(self.raw).hexdigest(), science._CANDIDATE_SHA)
        self.candidate = self.private / "candidate.json"
        self.candidate.write_bytes(self.raw)
        self.enterContext(patch.object(science, "_SOURCE_SHA", self.source_sha))
        self.axioms = self.enterContext(patch.object(science, "_source_axioms", return_value=dict.fromkeys(science._PREMISES, 1)))
        self.enterContext(patch.object(science, "extract_pages", return_value=("", "", "")))
        self.anchor = {"activityId": science._ACTIVITY, "physicalPage": 1, "passageSha256": "e" * 64,
                       "uniquePagePassageLocated": True}
        self.enterContext(patch.object(science, "_source_activity_anchors", return_value=[self.anchor]))

    def prove(self):
        return science.independently_prove_glider_explanation_meaning(source_pdf=self.source, candidate_path=self.candidate)

    def test_complete_explanation_meaning_and_exact_glider_controls(self):
        proof = self.prove()
        self.assertEqual(proof["surfacePath"], "explanation")
        self.assertEqual(proof["kind"], "TRILINGUAL_MEANING_EQUIVALENCE")
        self.assertEqual(proof["localeMeanings"], dict.fromkeys(("en", "ms", "zh"), proof["derivedMeaning"]))
        self.assertTrue(all(proof["derivedMeaning"].values()))
        models = proof["exactVectorModels"]
        for row in models.values():
            masses = list(map(F, row["masses"]))
            velocities = [tuple(map(F, v)) for v in row["velocities"]]
            momenta = [tuple(mass * x for x in v) for mass, v in zip(masses, velocities)]
            energies = [mass * sum(x**2 for x in v) / 2 for mass, v in zip(masses, velocities)]
            self.assertEqual([tuple(map(F, p)) for p in row["momenta"]], momenta)
            self.assertEqual(tuple(map(F, row["totalMomentum"])), tuple(map(sum, zip(*momenta))))
            self.assertEqual(list(map(F, row["kineticEnergies"])), energies)
            self.assertEqual(F(row["totalKineticEnergy"]), sum(energies))
        for name in ("opposedOblique", "opposedDifferentHeading"):
            row = models[name]
            self.assertEqual(row["totalMomentum"], ["0", "0"])
            self.assertNotIn("0", row["momenta"][0])
            self.assertGreater(F(row["totalKineticEnergy"]), 0)
        self.assertNotEqual(models["unequalMass"]["totalMomentum"], ["0", "0"])
        self.assertEqual(models["oneMoving"]["kineticEnergies"][1], "0")
        self.assertGreater(F(models["oneMoving"]["totalKineticEnergy"]), 0)
        self.assertEqual(models["bothStationary"]["totalKineticEnergy"], "0")
        self.assertFalse(proof["academicTaskAccepted"])

    def test_locale_mutations_fail_even_with_recomputed_candidate_digest(self):
        for locale, before, after in (
            ("en", "cancellation can occur", "cancellation must occur"),
            ("en", "momentum is a vector", "momentum is a scalar"),
            ("en", "sum to a positive", "cancel to a zero"),
            ("ms", "sifar walaupun", "bukan sifar walaupun"),
            ("ms", "sentiasa bukan negatif", "sentiasa negatif"),
            ("ms", "dijumlahkan", "dibatalkan"),
            ("zh", "也可能为零", "也必定为零"),
            ("zh", "动能是标量", "动能是矢量"),
            ("zh", "一个正的总和", "一个零的总和"),
        ):
            with self.subTest(locale=locale, change=after):
                changed = deepcopy(self.package)
                explanation = changed["activities"][3]["explanation"]
                self.assertIn(before, explanation[locale])
                explanation[locale] = explanation[locale].replace(before, after)
                raw = json.dumps(changed).encode("utf8")
                self.candidate.write_bytes(raw)
                with self.assertRaisesRegex(ValueError, "EXACT_SERWAY_AND_V20_REQUIRED"):
                    self.prove()
                with (patch.object(science, "_CANDIDATE_SHA", sha256(raw).hexdigest()),
                      self.assertRaisesRegex(ValueError, "GLIDER_EXPLANATION_DISAGREES_WITH_MOMENTUM_AND_ENERGY")):
                    self.prove()
        self.axioms.assert_not_called()

    def test_activity_identity_and_all_explanation_locales_are_required(self):
        for change, reason in (
            (lambda a: a["explanation"].pop("ms"), "COMPLETE_GLIDER_EXPLANATION_LOCALES_REQUIRED"),
            (lambda a: a["explanation"].update(zh=a["explanation"]["zh"] + "质量无关。"),
             "UNSUPPORTED_COMPLETE_GLIDER_EXPLANATION_MEANING"),
            (lambda a: a["explanation"].update(en=a["explanation"]["en"].split(";")[0]),
             "UNSUPPORTED_COMPLETE_GLIDER_EXPLANATION_MEANING"),
            (lambda a: a.update(id="different-question"), "FROZEN_FOURTH_ACTIVITY_REQUIRED"),
        ):
            with self.subTest(reason=reason):
                changed = deepcopy(self.package)
                change(changed["activities"][3])
                raw = json.dumps(changed).encode("utf8")
                self.candidate.write_bytes(raw)
                with (patch.object(science, "_CANDIDATE_SHA", sha256(raw).hexdigest()),
                      self.assertRaisesRegex(ValueError, reason)):
                    self.prove()

    def test_source_identity_premises_anchor_and_mid_read_mutation(self):
        with (patch.object(science, "_SOURCE_SHA", admission._SOURCE_SHA),
              self.assertRaisesRegex(ValueError, "EXACT_SERWAY_AND_V20_REQUIRED")):
            self.prove()
        self.axioms.assert_not_called()
        for premise in science._PREMISES:
            self.axioms.return_value = {key: 1 for key in science._PREMISES if key != premise}
            with self.subTest(premise=premise), self.assertRaisesRegex(ValueError, "ORIGINAL_MOMENTUM_ENERGY_PREMISES_REQUIRED"):
                self.prove()
        self.axioms.return_value = dict.fromkeys(science._PREMISES, 1)
        with (patch.dict(self.anchor, {"uniquePagePassageLocated": False}),
              self.assertRaisesRegex(ValueError, "ORIGINAL_GLIDER_EXPLANATION_SOURCE_ANCHOR_REQUIRED")):
            self.prove()
        for path in (self.source, self.candidate):
            original = path.read_bytes()

            def change_during_extraction(_):
                path.write_bytes(b"changed during extraction")
                return "", "", ""

            with (self.subTest(file=path.name), patch.object(science, "extract_pages", side_effect=change_during_extraction),
                  self.assertRaisesRegex(ValueError, "SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")):
                self.prove()
            path.write_bytes(original)

    def install_v36(self, ready, mutate_rows):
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
            rows = evidence["activityEvidenceRows"][3]["evidenceRows"]
            meaning, = (row for row in rows if row["taskId"] == self.task["taskId"])
            science_row, = (row for row in rows if row["taskId"] == self.science_task["taskId"])
            self.assertNotIn("surfacePath", meaning)
            if mutate_rows:
                mutate_rows(meaning, science_row)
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

    def prepare_signed_inputs(self, *, mutate_origin=None, mutate_current=None):
        self.task = self.prove()
        (self.private / first._SOURCE_BINDING).write_text(json.dumps({"sourcePdf": str(self.source)}), encoding="utf8")
        tasks = science.plan_full_semantic_proofs(package=self.package, source_sha256=self.source_sha)["tasks"]
        self.science_task, = (row for row in tasks if row["activityId"] == science._ACTIVITY
                                   and row["kind"] == "COMPLETE_SCIENTIFIC_MEANING"
                                   and row["surfacePath"] == "explanation")
        a1 = next(row["taskId"] for row in tasks if row["activityId"] == "act-mcq-01-vector-nature"
                  and row["kind"] == "MCQ_DISTRACTOR_SCIENCE")
        self.enterContext(patch.object(first, "_ID", a1))
        for module in (executor, dispatch, first, admission):
            self.enterContext(patch.object(module, "_SOURCE_SHA", self.source_sha))
        with (patch.object(executor, "_source_axioms", return_value=dict.fromkeys(map(str, range(9)), 1)),
              patch.object(executor, "extract_pages", return_value=("", "", "")),
              patch.object(executor, "_source_activity_anchors", return_value=[self.anchor] * 18)):
            self.folder, self.origin, audit = self.install_v36(ORIGIN, mutate_origin)
            _, self.current, _ = self.install_v36(CURRENT, mutate_current)
        self.ready = self.origin
        for module in (first, admission, progress):
            self.enterContext(patch.object(module, "read_long_horizon_development", side_effect=lambda _: self.ready))
        self.prior = {
            "status": "SYNTHETIC_A51_REVERIFIED",
            "acceptedAcademicTaskIds": [*[f"{i:064x}" for i in range(49)], self.science_task["taskId"]],
            "independentlyAcceptedAcademicTasks": 50, "fullAcademicTasksStillOpen": 379,
            "newtonPromptMeaningReceiptSha256": "f" * 64, "completeAcademicProofGatesStillOpen": 90,
            "fullAcademicActivityPASS": 0, "publicationAuthorized": False, "newProviderCalls": 0,
        }

        def read_predecessor(**_):
            return {**self.prior, "currentGitHead": self.ready["gitHead"]}

        for module in (admission, predecessor):
            self.enterContext(patch.object(module, "verify_newton_prompt_meaning_across_git_heads", side_effect=read_predecessor))
        self.enterContext(patch.object(admission, "verify_registry_audit", return_value={
            "gitHead": ORIGIN["gitHead"], "independentlyAcceptedAcademicTasks": 2,
            "signedV36Sha256": self.origin["signedV36ReceiptSha256"], "registryReceiptSha256": audit["integritySha256"],
        }))

    def test_production_v36_restart_reproves_both_heads_without_writes(self):
        self.prepare_signed_inputs()
        seal = admission._v6_checkpoint

        def interrupt(path, body):
            if path == self.frontier:
                raise OSError("interrupted before frontier write")
            return seal(path, body)

        with (patch.object(admission, "_v6_checkpoint", side_effect=interrupt), self.assertRaises(OSError)):
            admission.admit_glider_explanation_meaning(private=self.private)
        receipt = self.folder / admission._RECEIPT
        before = receipt.read_bytes()
        self.assertFalse(self.frontier.exists())
        admitted = admission.admit_glider_explanation_meaning(private=self.private)
        self.assertEqual(admitted["acceptedAcademicTaskIds"], [*self.prior["acceptedAcademicTaskIds"], self.task["taskId"]])
        self.ready = self.current
        with (patch.object(admission, "_v6_checkpoint", side_effect=AssertionError("readback wrote evidence")),
              patch.object(admission, "_original_proof", wraps=admission._original_proof) as prove):
            carried = admission.admit_glider_explanation_meaning(private=self.private)
        self.assertTrue(carried["carriedAcrossGitHead"])
        self.assertEqual(carried["acceptedAcademicTaskIds"], admitted["acceptedAcademicTaskIds"])
        self.assertEqual([(call.kwargs["ready"], call.kwargs["historical"]) for call in prove.call_args_list],
                         [(ORIGIN, True), (CURRENT, False)])
        self.assertEqual(receipt.read_bytes(), before)
        result = progress.reconcile_independent_science(
            private=self.private, state={}, head=CURRENT["gitHead"], now="2026-11-29T00:00:00+00:00", cycle=1,
        )
        self.assertEqual((result["acceptedCount"], result["pendingCount"]), (51, 378))

    def test_signed_science_alias_cannot_create_explanation_receipt(self):
        def substitute_science(meaning, science_row):
            self.assertEqual(meaning["surfaceSha256"], science_row["surfaceSha256"])
            meaning.update({**science_row, "taskId": meaning["taskId"]})

        self.prepare_signed_inputs(mutate_origin=substitute_science)
        with self.assertRaisesRegex(ValueError, "V36_GLIDER_EXPLANATION_MEANING_TASK_NOT_REPROVEN"):
            admission.admit_glider_explanation_meaning(private=self.private)
        self.assertFalse(self.frontier.exists())
        self.assertFalse((self.folder / admission._RECEIPT).exists())

    def test_resealed_duplicate_current_row_preserves_a51(self):
        self.prepare_signed_inputs(mutate_current=lambda meaning, science_row: science_row.update(meaning))
        admission.admit_glider_explanation_meaning(private=self.private)
        self.ready = self.current
        self.frontier.with_name(predecessor._FRONTIER).write_text("synthetic A51 frontier", encoding="utf8")
        result = progress.reconcile_independent_science(
            private=self.private, state={}, head=CURRENT["gitHead"], now="2026-11-29T00:00:00+00:00", cycle=1,
        )
        self.assertEqual(result["acceptedCount"], 50)
        self.assertEqual(result["higherFrontiersQuarantined"], [{"count": 51, "class": "ValueError"}])

    def test_predecessor_and_resealed_meaning_are_rechecked(self):
        self.prepare_signed_inputs()
        receipt = self.folder / admission._RECEIPT
        with (patch.dict(self.prior, {"newtonPromptMeaningReceiptSha256": "missing"}),
              self.assertRaisesRegex(ValueError, "SIGNED_A51_PREDECESSOR_RECEIPT_REQUIRED")):
            admission.admit_glider_explanation_meaning(private=self.private)
        duplicate = [*self.prior["acceptedAcademicTaskIds"][:-1], self.task["taskId"]]
        with (patch.dict(self.prior, {"acceptedAcademicTaskIds": duplicate}),
              self.assertRaisesRegex(ValueError, "DUPLICATE_ACADEMIC_TASK")):
            admission.admit_glider_explanation_meaning(private=self.private)
        self.assertFalse(receipt.exists())
        admission.admit_glider_explanation_meaning(private=self.private)
        with (patch.dict(self.prior, {"newtonPromptMeaningReceiptSha256": "1" * 64}),
              self.assertRaisesRegex(ValueError, "SIGNED_GLIDER_EXPLANATION_MEANING_CHANGED")):
            admission.verify_glider_explanation_meaning_across_git_heads(private=self.private)
        forged = json.loads(receipt.read_bytes())
        forged["newMeaningProof"]["exactVectorModels"]["opposedOblique"]["totalKineticEnergy"] = "0"
        del forged["integritySha256"]
        forged["integritySha256"] = science._digest(forged)
        receipt.write_text(json.dumps(forged), encoding="utf8")
        with self.assertRaisesRegex(ValueError, "SIGNED_GLIDER_EXPLANATION_MEANING_CHANGED"):
            admission.verify_glider_explanation_meaning_across_git_heads(private=self.private)

    def test_owner_cli_requires_independent_a52_readback(self):
        self.prepare_signed_inputs()
        claimed = {"currentGitHead": ORIGIN["gitHead"], "academicProofTasksAccepted": 51, "fullAcademicProofTasksStillOpen": 378}
        with (patch.dict(os.environ, {"LOCALAPPDATA": str(self.private)}),
              patch.object(cli, "advance_all_eligible_academic_actions", return_value=claimed),
              patch("app_generator.runtime.v3_long_horizon_development.read_long_horizon_development", return_value=self.origin),
              patch.object(cli, "verify_glider_explanation_meaning_across_git_heads",
                           side_effect=lambda **_: admission.verify_glider_explanation_meaning_across_git_heads(private=self.private)),
              redirect_stdout(StringIO()) as output):
            self.assertEqual(cli.main([]), 2)
            self.assertFalse(json.loads(output.getvalue())["academicAcceptanceAdvanced"])
            admission.admit_glider_explanation_meaning(private=self.private)
            output.seek(0)
            output.truncate()
            self.assertEqual(cli.main([]), 0)
            self.assertEqual(json.loads(output.getvalue()), claimed)

    def test_active_registry_entry_has_executable_dispatch(self):
        entries = json.loads((ROOT / "docs/recurrence_registry.json").read_bytes())["incidents"]
        index, = (i for i, entry in enumerate(entries) if entry["id"] == "BSA-20261130-338")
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
            "Original Serway and signed fourth V36 partition are owner-only")
class OwnerGliderExplanationMeaning(TestCase):
    def test_original_serway_and_signed_fourth_partition_reprove_glider_explanation_meaning(self):
        private = Path(os.environ["LOCALAPPDATA"]) / "Microvid" / "BoslaV3ReviewYoga6"
        checkpoint = admission.read_long_horizon_development(private)
        ready = {key: checkpoint[key] for key in ("gitHead", "proposalSha256")}
        _, v36, _, proof = admission._original_proof(private=private, ready=ready, historical=False)
        self.assertEqual(v36["integritySha256"], checkpoint["signedV36ReceiptSha256"])
        self.assertEqual(proof["surfacePath"], "explanation")
        self.assertEqual(proof["kind"], "TRILINGUAL_MEANING_EQUIVALENCE")
        self.assertEqual(proof["sourceSha256"], science._SOURCE_SHA)
        self.assertFalse(proof["academicTaskAccepted"])
