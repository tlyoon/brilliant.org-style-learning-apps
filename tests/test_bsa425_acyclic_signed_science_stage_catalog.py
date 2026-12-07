"""BSA425: allow authenticated future A107+ without a circular CI/test rewrite.

Catalog entries are reviewed source-code verifier BINDINGS, never academic
evidence; only a separate private HMAC frontier can make one active.
"""
from __future__ import annotations

import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from types import SimpleNamespace

from app_generator.runtime.v3_reviewed_signed_science_stage_catalog import (
    reviewed_extension_entries, prove_catalog_is_acyclic,
    ScienceCatalogHold, CATALOG,
    LATEST_LEGACY_STAGE,
)
from app_generator.runtime import v3_incremental_signed_science_progress as progress
from scripts import bosla_bsa411_unsigned_science_preflight as preflight


SOURCE="cdbea066436ace273b94aedc2eb1b22f94d0fd5b0b3f810d6bfc27469a5e7b50"
CANDIDATE="454715ec1a3e23ce19099d4f1ed56babb1de3c8561473b9072c6e01ffbae9c38"
HEAD="a"*40


def binding(count:int,**changes)->dict:
    data={
        "acceptedCount":count,
        "canonicalTaskId":f"{count:064x}",
        "module":f"app_generator.runtime.v3_future_a{count}_academic_admission",
        "frontierAttribute":"FRONTIER",
        "verifierFunction":f"verify_future_a{count}",
        "sourceSha256":SOURCE,
        "candidateSha256":CANDIDATE,
        "status":"REVIEWED_SOURCE_HMAC_VERIFIER_ONLY",
    }
    data.update(changes)
    return data


class ReviewedScienceCatalog(TestCase):
    def catalog(self,items):
        self.tmp=TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root=Path(self.tmp.name)
        file=root/CATALOG
        file.parent.mkdir(parents=True)
        file.write_text(json.dumps({
            "schemaVersion":1,
            "historicalLatestSigned":106,
            "extensions":items,
        }),encoding="utf8")
        seen=set()
        for item in items:
            module=item["module"]
            name=module.rsplit(".",1)[-1]
            attr=item["frontierAttribute"]
            method=item["verifierFunction"]
            if (not module.startswith("app_generator.runtime.v3_")
                    or not module.endswith("_academic_admission")
                    or name in seen
                    or not re.fullmatch(r"[_A-Za-z][_A-Za-z0-9]*",attr)
                    or not re.fullmatch(r"[_A-Za-z][_A-Za-z0-9]*",method)):
                continue
            seen.add(name)
            path=root/"app_generator"/"runtime"/(name+".py")
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text(
                attr+"='SIGNED_FUTURE_FRONTIER.json'\n"
                +"def "+method+"(*,private):\n"
                +"    raise ValueError('SIGNED_HMAC_REQUIRED')\n",
                encoding="utf8")
        return root

    def test_existing_protected_repo_has_empty_unadmitted_extension(self):
        self.assertEqual(LATEST_LEGACY_STAGE,106)
        self.assertEqual(reviewed_extension_entries(),())
        historical=[x for x in progress.STAGES if x[0]<=106]
        self.assertEqual(historical[0][0],106)
        evidence=prove_catalog_is_acyclic()
        self.assertEqual(evidence["reviewedFutureVerifierBindings"],0)
        self.assertEqual(evidence["newAcademicAdmissions"],0)
        self.assertFalse(evidence["publicationAuthorized"])

    def test_source_reviewed_107_then_108_is_newest_first(self):
        root=self.catalog([binding(107),binding(108)])
        stages=reviewed_extension_entries(root=root)
        self.assertEqual([row[0] for row in stages],[108,107])
        self.assertEqual(stages[0][3],"verify_future_a108")
        self.assertNotIn(106,[row[0] for row in stages])
        self.assertEqual(stages[-1][1],
                         "app_generator.runtime.v3_future_a107_academic_admission")

    def test_all_323_future_stages_fit_through_final_429(self):
        # Prevent an arbitrary low registry-byte or item count from
        # becoming the next long-horizon blocker after real progress.
        root=self.catalog([binding(i) for i in range(107,430)])
        rows=reviewed_extension_entries(root=root)
        self.assertEqual(len(rows),323)
        self.assertEqual([rows[0][0],rows[-1][0]],[429,107])

    def test_cannot_skip_future_107_or_overwrite_historical_106(self):
        for nums in ([108],[106],[105],[107,109],[108,107]):
            with self.subTest(nums=nums):
                root=self.catalog([binding(n) for n in nums])
                with self.assertRaisesRegex(ScienceCatalogHold,"UNSAFE_STAGE_COUNT"):
                    reviewed_extension_entries(root=root)

    def test_cannot_duplicate_source_task_or_module(self):
        for conflict in (
            binding(108,canonicalTaskId=f"{107:064x}"),
            binding(108,module=binding(107)["module"]),
        ):
            with self.subTest(conflict=conflict):
                root=self.catalog([binding(107),conflict])
                with self.assertRaisesRegex(ScienceCatalogHold,"UNSAFE_STAGE"):
                    reviewed_extension_entries(root=root)

    def test_cannot_import_self_reference_or_untrusted_module(self):
        bads=(
            "app_generator.runtime.v3_incremental_signed_science_progress",
            "scripts.bosla_bsa400_continuation_supervisor",
            "app_generator.runtime.__init__",
            "../evil",
            "app_generator.runtime.v3_future_a107_academic_admission.__globals__",
        )
        for bad in bads:
            with self.subTest(bad=bad):
                root=self.catalog([binding(107,module=bad)])
                with self.assertRaisesRegex(ScienceCatalogHold,"UNSAFE_STAGE"):
                    reviewed_extension_entries(root=root)

    def test_wrong_original_source_or_candidate_hash_never_registered(self):
        for changed in ({"sourceSha256":"f"*64},
                        {"candidateSha256":"f"*64},
                        {"status":"ACADEMIC_PASS"},
                        {"verifierFunction":"admit_unreviewed"},
                        {"frontierAttribute":"../journal"}):
            with self.subTest(changed=changed):
                root=self.catalog([binding(107,**changed)])
                with self.assertRaisesRegex(ScienceCatalogHold,"UNSAFE_STAGE"):
                    reviewed_extension_entries(root=root)

    def test_wrong_schema_or_self_pinned_json_keys_not_allowed(self):
        for changed in ({"schemaVersion":2},
                        {"historicalLatestSigned":105},
                        {"catalogSha256":"f"*64}):
            root=self.catalog([])
            p=root/CATALOG
            data=json.loads(p.read_text(encoding="utf8"))
            data.update(changed)
            p.write_text(json.dumps(data),encoding="utf8")
            with self.subTest(changed=changed):
                with self.assertRaises(ScienceCatalogHold):
                    reviewed_extension_entries(root=root)

    def test_unsigned_future_stage_is_skipped_not_accepted(self):
        with TemporaryDirectory() as tmp:
            private=Path(tmp)
            d=private/"long-horizon-development"
            d.mkdir()
            (d/"real106").write_text("present",encoding="utf8")
            stage={
                "acceptedAcademicTaskIds":[f"{i:064x}" for i in range(105)]
                    + [f"{106:064x}"],
                "currentGitHead":HEAD,
                "independentlyAcceptedAcademicTasks":106,
                "fullAcademicTasksStillOpen":323,
                "status":"SOURCE_HMAC_REVERIFIED",
                "fullAcademicActivityPASS":0,
                "completeAcademicProofGatesStillOpen":90,
                "newProviderCalls":0,
                "publicationAuthorized":False,
            }
            future=SimpleNamespace(FRONTIER="absent107",
                                   verify_future_a107=lambda **kwargs:None)
            old=SimpleNamespace(FRONTIER="real106",
                                verify_answer_logic_academic_admission=lambda **kw:stage)
            fake_catalog=[
                (107,"future","FRONTIER","verify_future_a107"),
                (106,"old","FRONTIER","verify_answer_logic_academic_admission"),
            ]
            def resolve(mod):
                return {"future":future,"old":old}[mod]
            with patch.object(preflight,"current_stage_catalog",return_value=fake_catalog),\
                 patch.object(preflight,"read_long_horizon_development",
                              return_value={"gitHead":HEAD}),\
                 patch.object(preflight,"import_module",side_effect=resolve):
                result=preflight.independently_reopen_latest_signed_stage(private)
            self.assertEqual(result["verifiedCount"],106)
            self.assertEqual(len(result["stage"]["acceptedAcademicTaskIds"]),106)

    def test_corrupted_future_hmac_is_hold_not_silent_downgrade(self):
        with TemporaryDirectory() as tmp:
            private=Path(tmp)
            d=private/"long-horizon-development";d.mkdir()
            (d/"signed107").write_text("malformed",encoding="utf8")
            future=SimpleNamespace(FRONTIER="signed107",
                                   verify_future_a107=lambda **kw:
                                       (_ for _ in ()).throw(ValueError("BAD_HMAC_107")))
            with patch.object(preflight,"current_stage_catalog",return_value=[
                    (107,"future","FRONTIER","verify_future_a107"),
                    (106,"previous","FRONTIER","verify_old")]),\
                 patch.object(preflight,"read_long_horizon_development",
                              return_value={"gitHead":HEAD}),\
                 patch.object(preflight,"import_module",return_value=future):
                with self.assertRaisesRegex(ValueError,"BAD_HMAC_107"):
                    preflight.independently_reopen_latest_signed_stage(private)

    def test_malformed_future_catalog_cannot_deadlock_module_import(self):
        # MicroGen-style source/runtime bootstrap trap: an invalid future
        # catalog must hold its own academic lane, not make the historical
        # immutable STAGES definition unavailable at import time.
        with patch.object(progress,"reviewed_extension_entries",
                          side_effect=ScienceCatalogHold(
                              "BSA425_REVIEWED_REGISTRY_INVALID_JSON")):
            historical = [row for row in progress.STAGES if row[0] <= 106]
            self.assertEqual(historical[0][0],106)
            self.assertTrue(callable(progress.validate_independent_stage))
            with self.assertRaisesRegex(ScienceCatalogHold,
                                        "REVIEWED_REGISTRY_INVALID_JSON"):
                progress.current_stage_catalog()

    def test_live_worker_rereads_reviewer_catalog_without_restart(self):
        # Source-controlled catalog is re-read by the old controller
        # whenever the protected Git checkout advances. A registered new
        # verifier is still NOT an academic signature.
        future=(107,"app_generator.runtime.v3_future_a107_academic_admission",
                "FRONTIER","verify_future_a107")
        with patch.object(progress,"reviewed_extension_entries",
                          return_value=(future,)):
            first=progress.current_stage_catalog()
            self.assertEqual([x[0] for x in first[:3]],[107,106,105])
            second=preflight.current_stage_catalog()
            self.assertEqual([x[0] for x in second[:3]],[107,106,105])
        self.assertEqual(progress.current_stage_catalog()[0][0],106)

    def test_no_positional_stage_assertion_in_repo_tests(self):
        root=Path(__file__).resolve().parents[1]/"tests"
        # New academic admissions must not break CI merely because STAGES
        # gained a validated new entry. Historical tests use a <=105/106
        # slice instead of absolute current-head positions.
        pat=re.compile(r"\b(?:stages|progress|science)\.STAGES\[\s*\d")
        hits=[]
        for file in root.glob("test_*.py"):
            for line_number,line in enumerate(
                file.read_text(encoding="utf8").splitlines(),1):
                if pat.search(line) and not line.lstrip().startswith("#"):
                    hits.append(f"{file.name}:{line_number}")
        self.assertEqual(hits,[],f"BSA425_RECURRENT_HARDCODED_STAGE_INDICES: {hits}")
