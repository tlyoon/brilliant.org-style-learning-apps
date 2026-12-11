"""BSA457 real guarded merge ancestry commands must never open a console."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from scripts import bosla_portable_main_integrator as m
from scripts import bosla_bsa443_reviewed_integration_broker as b
from app_generator.runtime.bsa449_headless_launch import no_console_subprocess_kwargs

OLD="a"*40
HEAD="b"*40
NEW="c"*40


class WindowlessMergeAncestryTests(TestCase):
    def test_confirm_merged_passes_explicit_nonconsole_creation_parameters(self):
        with TemporaryDirectory() as t:
            root=Path(t)
            with patch.object(m,"get_pr",return_value={
                    "state":"MERGED","headRefOid":HEAD}), \
                 patch.object(m.g,"git_reconcile",return_value={"mainSha":NEW}), \
                 patch.object(m.g,"_call",side_effect=lambda args,**kwargs:
                              NEW if args[:3]==["git","rev-parse","FETCH_HEAD"]
                              else ""), \
                 patch.object(m,"no_console_subprocess_kwargs",
                              return_value={"creationflags":987}) as flags, \
                 patch.object(m.subprocess,"run",
                              return_value=SimpleNamespace(returncode=0)) as process:
                result=m.confirm_merged(root,299,HEAD,OLD)
            self.assertEqual(result["status"],
                             "BSA396_PROTECTED_MAIN_INTEGRATION_VERIFIED")
            self.assertEqual(process.call_count,1)
            self.assertEqual(process.call_args.kwargs["creationflags"],987)
            self.assertEqual(process.call_args.kwargs["cwd"],root)
            self.assertEqual(process.call_args.kwargs["timeout"],30)
            self.assertFalse(process.call_args.kwargs.get("shell",False))
            flags.assert_called_once_with()

    def test_failed_ancestry_does_not_claim_merge(self):
        with TemporaryDirectory() as t:
            root=Path(t)
            with patch.object(m,"get_pr",return_value={"state":"MERGED"}), \
                 patch.object(m.g,"git_reconcile",return_value={"mainSha":NEW}), \
                 patch.object(m.g,"_call",side_effect=lambda args,**kwargs:
                              NEW if args[:3]==["git","rev-parse","FETCH_HEAD"]
                              else ""), \
                 patch.object(m,"no_console_subprocess_kwargs",
                              return_value={"creationflags":987}), \
                 patch.object(m.subprocess,"run",
                              return_value=SimpleNamespace(returncode=1)):
                with self.assertRaisesRegex(m.g.GateStop,
                                            "MERGED_SOURCE_ANCESTRY_NOT_VERIFIED"):
                    m.confirm_merged(root,299,HEAD,OLD)

    def test_bsa443_prior_main_ancestry_is_windowless(self):
        with TemporaryDirectory() as t:
            root=Path(t)
            policy={"exactReviewedPullRequests":[
                {"number":288,"headSha":HEAD},
                {"number":289,"headSha":NEW}]}
            def lookup(_root,num):
                if num==288:
                    return {"state":"MERGED","headRefOid":HEAD}
                return {"state":"OPEN","headRefOid":NEW}
            with patch.object(b.integrator,"get_pr",side_effect=lookup), \
                 patch.object(b.gov,"git_reconcile",return_value={
                     "mainSha":NEW}), \
                 patch.object(b.gov,"_call",return_value=""), \
                 patch.object(b,"no_console_subprocess_kwargs",
                              return_value={"creationflags":987}) as flags, \
                 patch.object(b.subprocess,"run",
                              return_value=SimpleNamespace(returncode=0)) as proc:
                prior,_=b._next(root,policy)
            self.assertEqual(prior["number"],289)
            self.assertEqual(proc.call_args.kwargs["creationflags"],987)
            flags.assert_called_once_with()

    def test_crash_reconciler_has_no_unprotected_git_launch(self):
        # Verify the second old recovery ancestor subprocess boundary also
        # uses the same tested, fail-closed launch primitive.
        text=(Path(__file__).resolve().parents[1]/
              "scripts/bosla_bsa443_reviewed_integration_broker.py"
              ).read_text(encoding="utf8")
        self.assertEqual(text.count("subprocess.run("),2)
        self.assertEqual(text.count("**no_console_subprocess_kwargs()"),2)

    def test_bsa449_no_console_wrapper_genuinely_supplies_windows_flags(self):
        import subprocess
        params=no_console_subprocess_kwargs()
        if __import__("os").name=="nt":
            self.assertTrue(params["creationflags"] &
                            subprocess.CREATE_NO_WINDOW)
            self.assertIsNotNone(params.get("startupinfo"))
        else:
            self.assertEqual(params,{})
