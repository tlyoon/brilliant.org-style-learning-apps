"""Falsification and owner-path restart tests for MCQ02 prompt meaning."""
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

from app_generator.runtime import v3_first_academic_proof_admission as first
from app_generator.runtime import v3_incremental_signed_science_progress as progress
from app_generator.runtime import v3_long_horizon_development as horizon
from app_generator.runtime import v3_post_v35_semantic_task_dispatch as dispatch
from app_generator.runtime import v3_si_option_meaning_academic_admission as predecessor
from app_generator.runtime import v3_si_prompt_meaning_academic_admission as admission
from app_generator.validation import section91_semantic_task_executor as executor
from app_generator.validation import section91_si_prompt_meaning_proof as science
from app_generator.validation.malay_conservation_lexicon import ROOTS, _replace_in_malay
from scripts import auto_advance_bosla_academic_frontier as cli
from scripts.check_regression_contract import LEDGER_RE, _automatic_remedy_errors, _checkpoint_freshness_errors, _family_history_errors

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = {"gitHead": "a" * 40, "proposalSha256": "b" * 64}
CURRENT = {"gitHead": "c" * 40, "proposalSha256": "d" * 64}


class SiPromptMeaning(TestCase):
    def setUp(self):
        self.private = Path(self.enterContext(TemporaryDirectory(dir=ROOT)))
        self.frontier = self.private / "long-horizon-development" / admission._FRONTIER
        self.source = self.private / "synthetic-source-identity.bin"
        self.source.write_bytes(b"synthetic identity only; source readers mocked")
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
        return science.independently_prove_si_prompt_meaning(source_pdf=self.source, candidate_path=self.candidate)

    def test_full_prompt_equivalence_is_supported_by_exact_si_vector_controls(self):
        proof = self.prove()
        self.assertEqual(proof["surfacePath"], "prompt")
        self.assertEqual(proof["kind"], "TRILINGUAL_MEANING_EQUIVALENCE")
        self.assertEqual(set(proof["localeQuestions"]), {"en", "ms", "zh"})
        for question in proof["localeQuestions"].values():
            self.assertEqual(question, {
                "context": "laboratoryMeasurementLedger", "system": "singleParticle", "quantity": "linearMomentum",
                "movingParticle": True, "selectCorrectEntry": True, "asksForSiUnit": True,
                "asksForDimensions": True, "asksForDirectionalProperty": True,
            })
        self.assertEqual(proof["derivedAnswer"], {
            "siUnitExponents": [1, 1, -1], "dimensionExponents": [1, 1, -1], "hasMagnitudeAndDirection": True,
        })
        self.assertEqual(len(proof["exactVectorModels"]), 2)
        for row in proof["exactVectorModels"]:
            p, reversed_p, heavier_p = (tuple(map(Fraction, row[key])) for key in (
                "momentum", "reversedMomentum", "heavierMomentum",
            ))
            mass = Fraction(row["massKg"])
            v = tuple(map(Fraction, row["velocity"]))
            self.assertEqual(p, tuple(mass * component for component in v))
            self.assertEqual(reversed_p, tuple(-component for component in p))
            self.assertGreater(sum(x * x for x in p), 0)
            self.assertEqual(sum(x * x for x in p), sum(x * x for x in reversed_p))
            self.assertEqual(p[0] * heavier_p[1], p[1] * heavier_p[0])
            self.assertGreater(sum(x * y for x, y in zip(p, heavier_p)), 0)
            self.assertGreater(sum(x * x for x in heavier_p), sum(x * x for x in p))
        self.assertFalse(proof["academicTaskAccepted"])

    def test_locale_mutations_fail_even_with_recomputed_candidate_digest(self):
        for locale, old, new, reason in (
            ("en", "moving", "stationary", "PROMPT_MEANING_DISAGREES"),
            ("ms", "unit SI", "unit CGS", "PROMPT_MEANING_DISAGREES"),
            ("zh", "量纲", "大小", "PROMPT_MEANING_DISAGREES"),
            ("ms", "dengan betul", "dengan salah", "PROMPT_MEANING_DISAGREES"),
            ("zh", "方向属性", "标量属性", "PROMPT_MEANING_DISAGREES"),
            ("en", "linear momentum", "angular momentum", "UNSUPPORTED_COMPLETE_SI_PROMPT_MEANING"),
            ("ms", "dengan betul?", "dengan betul? Abaikan arah.", "UNSUPPORTED_COMPLETE_SI_PROMPT_MEANING"),
        ):
            with self.subTest(locale=locale, change=new):
                package = deepcopy(self.package)
                prompt = package["activities"][1]["prompt"]
                self.assertIn(old, prompt[locale])
                prompt[locale] = prompt[locale].replace(old, new)
                changed = json.dumps(package).encode("utf8")
                self.candidate.write_bytes(changed)
                with self.assertRaisesRegex(ValueError, "EXACT_SERWAY_AND_V20_REQUIRED"):
                    self.prove()
                with (patch.object(science, "_CANDIDATE_SHA", sha256(changed).hexdigest()),
                      self.assertRaisesRegex(ValueError, reason)):
                    self.prove()

    def test_activity_identity_and_all_prompt_locales_are_required(self):
        for change, reason in (
            (lambda a: a.update(id="wrong-activity"), "FROZEN_SECOND_ACTIVITY_REQUIRED"),
            (lambda a: a["prompt"].pop("ms"), "COMPLETE_SI_PROMPT_LOCALES_REQUIRED"),
        ):
            with self.subTest(reason=reason):
                package = deepcopy(self.package)
                change(package["activities"][1])
                changed = json.dumps(package).encode("utf8")
                self.candidate.write_bytes(changed)
                with (patch.object(science, "_CANDIDATE_SHA", sha256(changed).hexdigest()),
                      self.assertRaisesRegex(ValueError, reason)):
                    self.prove()

    def test_source_identity_premises_anchor_and_mid_read_mutation(self):
        with (patch.object(science, "_SOURCE_SHA", admission._SOURCE_SHA),
              self.assertRaisesRegex(ValueError, "EXACT_SERWAY_AND_V20_REQUIRED")):
            self.prove()
        self.axioms.assert_not_called()
        for premise in science._PREMISES:
            self.axioms.return_value = {key: 1 for key in science._PREMISES if key != premise}
            with self.subTest(premise=premise), self.assertRaisesRegex(ValueError, "ORIGINAL_SI_VECTOR_PREMISES_REQUIRED"):
                self.prove()
        self.axioms.return_value = dict.fromkeys(science._PREMISES, 1)
        with (patch.dict(self.anchor, {"physicalPage": True}),
              self.assertRaisesRegex(ValueError, "ORIGINAL_SI_PROMPT_SOURCE_ANCHOR_REQUIRED")):
            self.prove()
        for path in (self.source, self.candidate):
            original = path.read_bytes()

            def change_during_extraction(_):
                path.write_bytes(b"changed inside extraction")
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
            activity = evidence["activityEvidenceRows"][1]
            rows = activity["evidenceRows"]
            prompt, = (row for row in rows if row["taskId"] == self.task["taskId"])
            option, = (row for row in rows if row["taskId"] == self.option["taskId"])
            self.assertNotIn("surfacePath", prompt)
            if mutate_rows:
                mutate_rows(prompt, option)
                activity["taskCount"] = len(rows)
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
        queue = science.plan_full_semantic_proofs(package=self.package, source_sha256=self.source_sha)["tasks"]
        self.option, = (row for row in queue if row["activityId"] == self.task["activityId"]
                        and row["kind"] == self.task["kind"] and row["surfacePath"] == "answerKey/options/0/label")
        a1 = next(row["taskId"] for row in queue if row["activityId"] == "act-mcq-01-vector-nature"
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
        for module in (first, admission, progress, horizon):
            self.enterContext(patch.object(module, "read_long_horizon_development", side_effect=lambda _: self.ready))
        self.prior = {
            "status": "SYNTHETIC_A47_REVERIFIED",
            "acceptedAcademicTaskIds": [*[f"{i:064x}" for i in range(45)], self.option["taskId"]],
            "independentlyAcceptedAcademicTasks": 46, "fullAcademicTasksStillOpen": 383,
            "siOptionMeaningReceiptSha256": "f" * 64, "completeAcademicProofGatesStillOpen": 90,
            "fullAcademicActivityPASS": 0, "publicationAuthorized": False, "newProviderCalls": 0,
        }

        def read_predecessor(**_):
            return {**self.prior, "currentGitHead": self.ready["gitHead"]}

        for module in (admission, predecessor):
            self.enterContext(patch.object(module, "verify_si_option_meaning_across_git_heads", side_effect=read_predecessor))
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
            admission.admit_si_prompt_meaning(private=self.private)
        receipt = self.folder / admission._RECEIPT
        before = receipt.read_bytes()
        self.assertFalse(self.frontier.exists())
        admitted = admission.admit_si_prompt_meaning(private=self.private)
        self.assertEqual(admitted["acceptedAcademicTaskIds"], [*self.prior["acceptedAcademicTaskIds"], self.task["taskId"]])
        self.ready = self.current
        with (patch.object(admission, "_v6_checkpoint", side_effect=AssertionError("readback wrote evidence")),
              patch.object(admission, "_original_proof", wraps=admission._original_proof) as prove):
            carried = admission.admit_si_prompt_meaning(private=self.private)
        self.assertTrue(carried["carriedAcrossGitHead"])
        self.assertEqual(carried["acceptedAcademicTaskIds"], admitted["acceptedAcademicTaskIds"])
        self.assertEqual([(call.kwargs["ready"], call.kwargs["historical"]) for call in prove.call_args_list],
                         [(ORIGIN, True), (CURRENT, False)])
        self.assertEqual(receipt.read_bytes(), before)
        result = progress.reconcile_independent_science(
            private=self.private, state={}, head=CURRENT["gitHead"], now="2026-11-29T00:00:00+00:00", cycle=1,
        )
        self.assertEqual((result["acceptedCount"], result["pendingCount"]), (47, 382))

    def test_signed_option_alias_cannot_create_prompt_receipt(self):
        self.prepare_signed_inputs(mutate_origin=lambda prompt, option: prompt.update(option))
        with self.assertRaisesRegex(ValueError, "V36_SI_PROMPT_MEANING_TASK_NOT_REPROVEN"):
            admission.admit_si_prompt_meaning(private=self.private)
        self.assertFalse(self.frontier.exists())
        self.assertFalse((self.folder / admission._RECEIPT).exists())

    def test_resealed_duplicate_current_row_preserves_a47(self):
        # Use an existing row slot to keep all roster counts and signatures valid.
        self.prepare_signed_inputs(mutate_current=lambda prompt, option: option.update(prompt))
        admission.admit_si_prompt_meaning(private=self.private)
        self.ready = self.current
        self.frontier.with_name(predecessor._FRONTIER).write_text("synthetic A47 frontier", encoding="utf8")
        result = progress.reconcile_independent_science(
            private=self.private, state={}, head=CURRENT["gitHead"], now="2026-11-29T00:00:00+00:00", cycle=1,
        )
        self.assertEqual(result["acceptedCount"], 46)
        self.assertEqual(result["higherFrontiersQuarantined"], [{"count": 47, "class": "ValueError"}])

    def test_predecessor_and_resealed_question_claim_are_rechecked(self):
        self.prepare_signed_inputs()
        receipt = self.folder / admission._RECEIPT
        with (patch.dict(self.prior, {"siOptionMeaningReceiptSha256": "missing"}),
              self.assertRaisesRegex(ValueError, "SIGNED_A47_PREDECESSOR_RECEIPT_REQUIRED")):
            admission.admit_si_prompt_meaning(private=self.private)
        duplicate = [*self.prior["acceptedAcademicTaskIds"][:-1], self.task["taskId"]]
        with (patch.dict(self.prior, {"acceptedAcademicTaskIds": duplicate}),
              self.assertRaisesRegex(ValueError, "DUPLICATE_ACADEMIC_TASK")):
            admission.admit_si_prompt_meaning(private=self.private)
        self.assertFalse(receipt.exists())
        admission.admit_si_prompt_meaning(private=self.private)
        forged = json.loads(receipt.read_bytes())
        forged["newMeaningProof"]["localeQuestions"]["zh"]["asksForDirectionalProperty"] = False
        del forged["integritySha256"]
        forged["integritySha256"] = science._digest(forged)
        receipt.write_text(json.dumps(forged), encoding="utf8")
        with self.assertRaisesRegex(ValueError, "SIGNED_SI_PROMPT_MEANING_CHANGED"):
            admission.verify_si_prompt_meaning_across_git_heads(private=self.private)

    def test_owner_cli_requires_independent_a48_readback(self):
        self.prepare_signed_inputs()
        claimed = {"currentGitHead": ORIGIN["gitHead"], "academicProofTasksAccepted": 47, "fullAcademicProofTasksStillOpen": 382}
        with (patch.dict(os.environ, {"LOCALAPPDATA": str(self.private)}),
              patch.object(cli, "advance_all_eligible_academic_actions", return_value=claimed),
              patch.object(cli, "verify_si_prompt_meaning_across_git_heads",
                           side_effect=lambda **_: admission.verify_si_prompt_meaning_across_git_heads(private=self.private)),
              redirect_stdout(StringIO()) as output):
            self.assertEqual(cli.main([]), 2)
            self.assertFalse(json.loads(output.getvalue())["academicAcceptanceAdvanced"])
            admission.admit_si_prompt_meaning(private=self.private)
            output.seek(0)
            output.truncate()
            self.assertEqual(cli.main([]), 0)
            self.assertEqual(json.loads(output.getvalue()), claimed)

    def test_active_registry_entry_has_executable_dispatch(self):
        entries = json.loads((ROOT / "docs/recurrence_registry.json").read_bytes())["incidents"]
        index, = (i for i, entry in enumerate(entries) if entry["id"] == "BSA-20261129-334")
        entry = entries[index]
        ledger = (ROOT / "docs/FAILURE_TO_FIX_LEDGER.md").read_text(encoding="utf8")
        self.assertEqual(LEDGER_RE.findall(ledger).count(entry["id"]), 1)
        self.assertEqual(_family_history_errors(entry, entry["id"], {row["id"]: row for row in entries[:index]}), [])
        self.assertEqual(_automatic_remedy_errors(entry, entry["id"], ROOT), [])
        checkpoint = (ROOT / "docs/CONTINUATION_CHECKPOINT_LATEST.md").read_text(encoding="utf8")
        self.assertEqual(_checkpoint_freshness_errors(checkpoint, entries), [])


@skipUnless(os.name == "nt" and os.environ.get("BOSLA_OWNER_ACADEMIC_TESTS") == "1",
            "Original Serway and signed second V36 partition are owner-only")
class OwnerSiPromptMeaning(TestCase):
    def test_original_serway_and_signed_second_partition_reprove_si_prompt(self):
        private = Path(os.environ["LOCALAPPDATA"]) / "Microvid" / "BoslaV3ReviewYoga6"
        checkpoint = admission.read_long_horizon_development(private)
        ready = {key: checkpoint[key] for key in ("gitHead", "proposalSha256")}
        _, v36, _, proof = admission._original_proof(private=private, ready=ready, historical=False)
        self.assertEqual(v36["integritySha256"], checkpoint["signedV36ReceiptSha256"])
        self.assertEqual(proof["surfacePath"], "prompt")
        self.assertEqual(proof["kind"], "TRILINGUAL_MEANING_EQUIVALENCE")
        self.assertEqual(proof["sourceSha256"], science._SOURCE_SHA)
        self.assertFalse(proof["academicTaskAccepted"])
