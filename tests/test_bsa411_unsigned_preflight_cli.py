"""BSA411 executable read-only master and signed frontier selection regression."""
from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from app_generator.runtime import v3_incremental_signed_science_progress as science
from scripts import bosla_bsa411_unsigned_science_preflight as cli
from scripts import bosla_portable_development_governor as governor

_HEAD="a"*40
_PREVIEW={
    "status":"BSA411_VERIFIED_SIGNED_EXCLUSION_PENDING_SCIENCE_PROOF",
    "signedAcademicCount":104, "pendingAcademicCount":325,
    "newAcademicAdmissions":0,
}


class BSA411NativePreflight(TestCase):
    def test_reopens_exact_highest_actual_stage_and_does_not_admit(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"long-horizon-development").mkdir()
            (root/"long-horizon-development"/"latest").write_text("x")
            stage={"acceptedAcademicTaskIds":["a"*64]*104}
            with (patch.object(cli,"current_stage_catalog",return_value=[(104,"tests","FRONTIER","verify")]),
                  patch.object(cli,"read_long_horizon_development",
                     return_value={"gitHead":_HEAD}),
                  patch.object(cli,"import_module",
                     return_value=SimpleNamespace(
                         FRONTIER="latest",verify=lambda **kwargs: stage)),
                  patch.object(cli,"validate_independent_stage") as guard):
                result=cli.independently_reopen_latest_signed_stage(root)
            self.assertIs(result["stage"],stage)
            self.assertEqual(result["verifiedCount"],104)
            guard.assert_called_once_with(
                result=stage,head=_HEAD,expected_count=104)

    def test_corrupt_highest_signed_frontier_never_downgrades_silently(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"long-horizon-development").mkdir()
            (root/"long-horizon-development"/"latest").write_text("x")
            (root/"long-horizon-development"/"older").write_text("y")
            with (patch.object(cli,"current_stage_catalog",return_value=[
                   (104,"tests","FRONTIER","verify"),
                   (103,"tests","OTHER","older")]),
                  patch.object(cli,"read_long_horizon_development",
                     return_value={"gitHead":_HEAD}),
                  patch.object(cli,"import_module",
                     return_value=SimpleNamespace(
                         FRONTIER="latest",OTHER="older",
                         verify=lambda **kwargs: {},
                         older=lambda **kwargs: {"untrusted":"fallback"})),
                  patch.object(cli,"validate_independent_stage",
                     side_effect=ValueError("INVALID_SIGNED_PROOF"))):
                with self.assertRaisesRegex(ValueError,"INVALID_SIGNED_PROOF"):
                    cli.independently_reopen_latest_signed_stage(root)

    def test_fresh_master_and_clean_bootstrap_are_required(self):
        with patch.object(cli.governor,"bootstrap",
                          side_effect=governor.GateStop(
                              "BSA396_DIRTY_INITIAL_WORKTREE")):
            with self.assertRaises(governor.GateStop):
                cli.run(root=Path("notclean"),private=Path("none"),
                    master=Path("master"),live_sha="a"*64,
                    live_revision="x",source=Path("source"),
                    candidate=Path("candidate"))

    def test_preflight_never_treats_proposed_tasks_as_signed(self):
        with (patch.object(cli.governor,"bootstrap",
                    return_value={"status":
                      "BSA396_PORTABLE_FIVE_GATE_BOOTSTRAP_VERIFIED",
                      "git":{"localSha":_HEAD,"mainSha":_HEAD}}),
              patch.object(cli,"independently_reopen_latest_signed_stage",
                    return_value={"stage":{},"verifiedCount":104,
                                  "sourceHead":_HEAD}),
              patch.object(cli,"select_original_serway_unsigned_tasks",
                    return_value=_PREVIEW)):
            result=cli.run(root=Path("r"),private=Path("p"),
                master=Path("m"),live_sha="a"*64,live_revision="x",
                source=Path("s"),candidate=Path("c"))
        self.assertEqual(result["signedAcademicCount"],104)
        self.assertEqual(result["pendingAcademicCount"],325)
        self.assertFalse(result["nextProofWorkerStarted"])
        self.assertEqual(result["newAcademicAdmissions"],0)

    def test_selected_duplicate_is_rejected_from_cli_no_side_effect(self):
        with patch.object(cli,"run",side_effect=
                          ValueError("BSA411_ALREADY_SIGNED_TASK_RESELECTED")):
            self.assertEqual(cli.main([
                "--master","m","--live-sha","a"*64,
                "--live-revision","revision","--private-root","p",
                "--source-pdf","s","--candidate","c",
                "--requested-id","a"*64,
            ]),3)
