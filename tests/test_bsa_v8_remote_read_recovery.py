"""BSA376: original V8 read-only transport retry, fail-closed regression tests.

No live GitHub reads, no original Serway source, and no public writes.
"""
from io import StringIO
import subprocess
import unittest
from unittest.mock import patch

from app_generator.runtime import v3_public_deployment_scope as scope


class V8RemoteReadRecoveryTests(unittest.TestCase):
    command = ["gh", "api", "repos/tlyoon/section-8-1-learning-app"]

    @staticmethod
    def result(code=0, stdout="safe-result", stderr=""):
        return subprocess.CompletedProcess(["gh", "api"], code, stdout, stderr)

    def test_success_keeps_one_read(self):
        with patch.object(scope.subprocess, "run", return_value=self.result()) as run, \
             patch.object(scope.time, "sleep") as sleep:
            self.assertEqual(scope._proc(self.command), "safe-result")
        self.assertEqual(run.call_count, 1)
        sleep.assert_not_called()

    def test_transient_dns_failure_recovers_after_one_retry(self):
        first = self.result(128, "", "fatal: Could not resolve host: github.com")
        with patch.object(scope.subprocess, "run", side_effect=[first, self.result()]) as run, \
             patch.object(scope.time, "sleep") as sleep, \
             patch.object(scope.sys, "stderr", new_callable=StringIO) as log:
            self.assertEqual(scope._proc(self.command), "safe-result")
            self.assertIn("V8_PUBLIC_READ_RETRY op=gh-api attempt=1/3", log.getvalue())
            self.assertNotIn("github.com", log.getvalue())
        self.assertEqual(run.call_count, 2)
        sleep.assert_called_once_with(0.4)

    def test_timeout_recovers_after_one_retry(self):
        with patch.object(scope.subprocess, "run", side_effect=[
                subprocess.TimeoutExpired(self.command, 2), self.result()]) as run, \
             patch.object(scope.time, "sleep") as sleep:
            self.assertEqual(scope._proc(self.command), "safe-result")
        self.assertEqual(run.call_count, 2)
        sleep.assert_called_once_with(0.4)

    def test_connection_reset_oserror_recovers(self):
        with patch.object(scope.subprocess, "run", side_effect=[
                ConnectionResetError("socket reset"), self.result()]) as run, \
             patch.object(scope.time, "sleep") as sleep:
            self.assertEqual(scope._proc(self.command), "safe-result")
        self.assertEqual(run.call_count, 2)
        sleep.assert_called_once()

    def test_repeated_transient_stops_after_three_reads(self):
        first = self.result(128, "", "fatal: curl 28 timeout")
        with patch.object(scope.subprocess, "run", return_value=first) as run, \
             patch.object(scope.time, "sleep") as sleep:
            with self.assertRaisesRegex(ValueError,
                    "V8_PUBLIC_SCOPE_REMOTE_READ_FAILED"):
                scope._proc(self.command)
        self.assertEqual(run.call_count, 3)
        self.assertEqual([x.args[0] for x in sleep.call_args_list], [0.4, 0.8])

    def test_authentication_denied_does_not_retry(self):
        failed = self.result(1, "", "HTTP 401: Bad credentials")
        with patch.object(scope.subprocess, "run", return_value=failed) as run, \
             patch.object(scope.time, "sleep") as sleep:
            with self.assertRaisesRegex(ValueError,
                    "V8_PUBLIC_SCOPE_REMOTE_READ_FAILED"):
                scope._proc(self.command)
        run.assert_called_once()
        sleep.assert_not_called()

    def test_repository_not_found_does_not_retry(self):
        failed = self.result(128, "", "fatal: repository not found")
        with patch.object(scope.subprocess, "run", return_value=failed) as run, \
             patch.object(scope.time, "sleep") as sleep:
            with self.assertRaises(ValueError):
                scope._proc(["git", "clone", "https://example.invalid/repo", "x"])
        run.assert_called_once()
        sleep.assert_not_called()

    def test_missing_program_does_not_retry(self):
        with patch.object(scope.subprocess, "run",
                          side_effect=FileNotFoundError("gh missing")) as run, \
             patch.object(scope.time, "sleep") as sleep:
            with self.assertRaisesRegex(ValueError,
                    "V8_PUBLIC_SCOPE_REMOTE_READ_FAILED"):
                scope._proc(self.command)
        run.assert_called_once()
        sleep.assert_not_called()

    def test_oversized_success_response_does_not_retry(self):
        with patch.object(scope.subprocess, "run",
                          return_value=self.result(stdout="x" * 20001)) as run, \
             patch.object(scope.time, "sleep") as sleep:
            with self.assertRaises(ValueError):
                scope._proc(self.command)
        run.assert_called_once()
        sleep.assert_not_called()

    def test_writing_operation_is_never_executed(self):
        with patch.object(scope.subprocess, "run") as run:
            with self.assertRaisesRegex(ValueError,
                    "V8_PUBLIC_SCOPE_WRITING_COMMAND_FORBIDDEN"):
                scope._proc(["git", "push", "origin", "main"])
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
