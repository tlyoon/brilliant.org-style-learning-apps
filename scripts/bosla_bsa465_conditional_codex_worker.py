"""BSA465: bounded windowless Codex CLI executor, NOT an authorization grant.

The old BSA400 task and BOSLA portable policy still explicitly deny Codex.
An eligible selector result must first survive a *new* protected owner/master
authorization and real host/windowless/GitHub-global-claim checks. No local
implementation can silently convert the old no-Codex lease into permission.

This runner is never imported as a shortcut around the existing Windows
task's guarded role. Invocation is explicit and single-use; source, PR,
scientific review, HMAC signing and publication remain separately gated.
"""
from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
from typing import Callable, Any

from app_generator.runtime import bsa465_conditional_codex_invocation as decision
from scripts import bosla_bsa483_engineering_role_gate as engineering_role

_ALLOWED_BINARY_NAMES = {"node.exe", "node"}
_MAX_SECONDS = 1200
_FORBIDDEN_ENV = (
    "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY",
    "GOOGLE_API_KEY", "AZURE_OPENAI_API_KEY", "GH_TOKEN", "GITHUB_TOKEN",
)


class CodexLaunchHold(ValueError):
    """The exact bounded silent worker cannot be authenticated."""


def _sha_file(file: Path) -> str:
    if file.is_symlink() or not file.is_file():
        raise CodexLaunchHold("BSA465_UNSAFE_NODE_OR_CODEX_EXECUTABLE")
    return sha256(file.read_bytes()).hexdigest()


def _worktree_ok(worktree: Path, owner_state: Path, head: str) -> bool:
    root = owner_state / "BoslaBSA465" / "worktrees"
    if (root.is_symlink() or worktree.is_symlink() or not worktree.is_dir()
            or not worktree.resolve().is_relative_to(root.resolve())
            or worktree.resolve() == root.resolve()
            or not (worktree / ".git").exists()):
        return False
    # Require external, independent exact-head/clean-worktree verification.
    # The subprocess below must NEVER execute in the production main checkout.
    return bool(head and decision.MAIN40.fullmatch(head))


def _safe_prompt(status: dict) -> str:
    case = status["caseSha256"]
    issue = status["issue"]
    if (not decision.SHA64.fullmatch(str(case))
            or not isinstance(issue, str)
            or not 1 <= len(issue) <= 128
            or any(ch in issue for ch in "\r\n\t{}<>\"'\\")
            or any(ord(ch) < 32 or ord(ch) > 126 for ch in issue)):
        raise CodexLaunchHold("BSA465_UNTRUSTED_CODEX_TASK_PROMPT_ID")
    technical_prompt = ""
    task_intro = "Investigate exact private sanitized failure receipt only inside your isolated clean worktree. "
    source_scope = ("Use registered historical repair before any new code; if still genuinely "
                    "new, change only independently reviewed allowed Python validation/test "
                    "files; write adversarial regressions, preserve recovery registry and "
                    "document proposed integration. ")
    from scripts import bosla_bsa498_verified_engineering_backlog as backlog
    if status.get("technicalCaseKind") == backlog.KIND:
        try:
            technical_prompt = backlog.prompt_for(status)
        except (ValueError, KeyError, TypeError) as exc:
            raise CodexLaunchHold("BSA498_UNVERIFIED_BACKLOG_PROMPT") from exc
        task_intro = "Implement the independently verified objective only inside your isolated clean worktree. "
        source_scope = ("Follow only the exact reviewed objective and paths above; write "
                        "adversarial regressions and a reviewable proposal. ")
    elif "technicalCaseKind" in status:
        from scripts import bosla_bsa496_technical_recovery_lane as technical
        if (status["technicalCaseKind"] != technical.KIND
                or issue not in technical.PROBES
                or status.get("technicalTaskId") != technical.task_id(issue)
                or status.get("technicalProbePath") != "tests/" + technical.PROBES[issue]):
            raise CodexLaunchHold("BSA496_UNVERIFIED_TECHNICAL_PROMPT")
        technical_prompt = (
            "This is a source-free TECHNICAL regression, NOT the A107 task. "
            "Reproduce the recorded failing reviewed test suite: "
            + status["technicalProbePath"] + ". Repair the underlying source "
            "without weakening checks. Never reopen, resend, alter or use "
            "any quarantined academic model claim. Stable technical ID: "
            + status["technicalTaskId"] + ".\n"
        )
    return (
        "BOSLA bounded source-code repair; no user interface and no paid API fallback.\n"
        + task_intro +
        "No original textbook PDFs, personal credentials, "
        "scientific PASS or private signer bytes are supplied or permitted.\n"
        f"Current original protected-main base: {status['sourceMainSha']}\n"
        f"Prevalidated engineering-case SHA256: {case}\n"
        f"Code failure family: {issue}\n"
        + technical_prompt + source_scope +
        "Do NOT merge, publish, sign academic "
        "evidence, alter protected permissions or start a new scheduler.\n"
    )


def execute_once(*, decision_receipt: dict, owner_state: Path,
                 policy_root: Path, authenticated_project_policy: dict,
                 authenticated_owner_scope: dict, live_master: dict,
                 protected_main_sha: str,
                 worktree: Path, node: Path, codex_js: Path,
                 expected_node_sha256: str, expected_codex_sha256: str,
                 current_head_verified: bool, clean_isolated_worktree_verified: bool,
                 global_claim_sha256: str, global_claim_verified: bool,
                 quiet_host_attestation_sha256: str,
                 quiet_host_tested_on_this_head: bool,
                 now: datetime, timeout_seconds: int = 1000,
                 command_runner: Callable[..., Any] | None = None) -> dict:
    """Reserve first, make at most one windowless CLI call, save immutable result.

    This requires a separately certified isolated worktree and authenticated
    cross-PC GitHub task claim. No path in the old BSA400 actually calls this
    function while both project/owner codexAllowed fields remain false.
    """
    if (os.name != "nt" and command_runner is None):
        raise CodexLaunchHold("BSA465_WINDOWS_HEADLESS_WORKER_REQUIRED")
    from app_generator.runtime.bsa500_ui_only import codex_paused, PAUSED
    if codex_paused(owner_state):
        raise CodexLaunchHold(PAUSED)
    # A forged/cached READY JSON is NEVER a standalone execution permit.
    # At the possible-Send boundary, independently reopen protected
    # repo policy and both separately authenticated project/owner scopes.
    scope = decision.reviewed_policy(policy_root)
    # Reopen the *real* pinned L1/L3 scope at the possible Send boundary.
    # Never broaden the existing BSA400 no-Codex task. This source check
    # is necessary but still not sufficient without physical no-focus,
    # current master, exact task and independent global claim.
    original_legacy = (authenticated_project_policy.get("codexAllowed") is True
                       and authenticated_owner_scope.get("codexAllowed") is True)
    original_independent = decision.separately_authorized_independent_l3(
        policy_root, authenticated_project_policy, authenticated_owner_scope)
    if (scope["enabled"] is not True
            or scope["maxLaunchesPerMalaysiaDay"] == 0
            or not (original_legacy or original_independent)
            or live_master.get("contractVerificationMode") !=
                "WITHIN_RECENT_LIVE_ATTESTATION_WINDOW"
            or live_master.get("remoteFreshnessVerifiedThisCycle") is not True
            or protected_main_sha != decision_receipt.get("sourceMainSha")
            or not decision.MAIN40.fullmatch(str(protected_main_sha))):
        raise CodexLaunchHold("BSA465_PROTECTED_OWNER_SCOPE_STILL_DENIES_CODEX")
    if (decision_receipt.get("dailyBudget") != scope["maxLaunchesPerMalaysiaDay"]
            or decision_receipt.get("perIssueBudget") !=
                scope["maxAttemptsPerIssuePerMalaysiaDay"]):
        raise CodexLaunchHold("BSA465_BUDGET_CHANGED_AFTER_PLANNING")
    if (not isinstance(decision_receipt, dict)
            or decision_receipt.get("status") != decision.STATUS_READY
            or decision_receipt.get("codexAuthorizationVerified") is not True
            or current_head_verified is not True
            or clean_isolated_worktree_verified is not True
            or quiet_host_tested_on_this_head is not True
            or not decision.SHA64.fullmatch(str(quiet_host_attestation_sha256))
            or not decision.MAIN40.fullmatch(str(
                decision_receipt.get("sourceMainSha", "")))
            or not _worktree_ok(worktree, owner_state,
                                decision_receipt["sourceMainSha"])
            or not isinstance(timeout_seconds, int)
            or not 1 <= timeout_seconds <= _MAX_SECONDS):
        raise CodexLaunchHold("BSA465_CODEX_WORKTREE_OR_HOST_HEADLESS_NOT_VERIFIED")
    for file, expected in ((node, expected_node_sha256),
                           (codex_js, expected_codex_sha256)):
        if (not decision.SHA64.fullmatch(str(expected))
                or _sha_file(file) != expected):
            raise CodexLaunchHold("BSA465_CODEX_RUNTIME_BINARY_SHA_CHANGED")
    if node.name.lower() not in _ALLOWED_BINARY_NAMES or codex_js.name != "codex.js":
        raise CodexLaunchHold("BSA465_INVALID_CODEX_COMMAND_BINARY_NAMES")
    if "technicalCaseKind" in decision_receipt:
        if not decision.SHA64.fullmatch(str(decision_receipt.get("caseSha256"))):
            raise CodexLaunchHold("BSA496_INVALID_TECHNICAL_CASE_DIGEST")
        from scripts import bosla_bsa496_technical_recovery_lane as technical
        case_path = (owner_state / "BoslaBSA400" / decision.PROTECTED_CASE_DIR /
                     ("case-" + str(decision_receipt.get("caseSha256")) + ".json"))
        try:
            case = decision._json(case_path, 12000)
            technical.reopen_case(owner_state, case, policy_root)
            from scripts import bosla_bsa498_verified_engineering_backlog as backlog
            if case.get("caseKind") == backlog.KIND:
                backlog.reopen_case(owner_state, case, policy_root, live=True)
            fields = technical.decision_fields(case)
            if (any(decision_receipt.get(k) != v for k, v in fields.items())
                    or decision.sha(case) != decision_receipt["caseSha256"]
                    or case["currentProtectedMainSha"] != protected_main_sha
                    or case["canonicalTaskId"] != decision_receipt["technicalTaskId"]
                    or case["observedRootCause"] != decision_receipt["issue"]):
                raise ValueError("BSA496_CASE_DECISION_MISMATCH")
        except (ValueError, OSError, KeyError, TypeError) as exc:
            raise CodexLaunchHold("BSA496_TECHNICAL_SEND_EVIDENCE_UNVERIFIED") from exc
    prompt = _safe_prompt(decision_receipt)
    # All purely deterministic source/model checks must happen BEFORE the
    # irreversible BSA465 claim. An invalid reviewed model pin cannot
    # create another unexplained MAY_BE_UNKNOWN journal.
    if scope.get("preferredModel") != engineering_role.EXPECTED_MODEL:
        raise CodexLaunchHold("BSA465_MODEL_PIN_OR_POLICY_DISAGREES")
    # In actual deployment the caller RECHECKS protected main, fresh master
    # authorization, active-worker liveness and the global GitHub claim
    # immediately before calling here. This function is not independently
    # entitled to attest a remote GitHub lease.
    if codex_paused(owner_state):
        raise CodexLaunchHold(PAUSED)
    reserved = decision.reserve(
        decision=decision_receipt, owner_state=owner_state,
        global_claim_sha256=global_claim_sha256,
        global_claim_verified=global_claim_verified,
        isolated_worktree_verified=clean_isolated_worktree_verified,
        quiet_launcher_verified=quiet_host_tested_on_this_head, now=now)
    root = owner_state / "BoslaBSA465" / "runs"
    root.mkdir(parents=True, exist_ok=True)
    stem = reserved["claimSha256"]
    log = root / ("codex-" + stem + ".log")
    summary = root / ("codex-" + stem + "-summary.txt")
    outcome = root / ("outcome-" + stem + ".json")
    # O_EXCL result intent prevents another process interpreting an
    # incomplete run as an unsubmitted Codex request after a crash.
    try:
        fd = os.open(outcome, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError as exc:
        raise CodexLaunchHold("BSA465_CODEX_OUTCOME_ALREADY_RESERVED") from exc
    with os.fdopen(fd, "wb") as out:
        body = {"status": "BSA465_CODEX_RESULT_MAY_BE_UNKNOWN",
                "claimSha256": stem, "exitCode": None,
                "newAcademicAdmissions": 0, "studentPublicationAuthorized": False}
        out.write(decision.canonical(body))
        out.flush()
        os.fsync(out.fileno())
    # The reviewed model pin was already verified before reservation.
    args = [str(node), str(codex_js), "exec", "-C", str(worktree),
            "-m", engineering_role.EXPECTED_MODEL,
            "-s", "workspace-write", "--color", "never",
            "-c", 'approval_policy="never"',
            "-c", 'model_reasoning_effort="high"',
            "-o", str(summary), "-"]
    env = os.environ.copy()
    for key in _FORBIDDEN_ENV:
        env.pop(key, None)
    # Never allow interactive authentication, terminal credential prompts
    # or a fallback that steals the signed-in user's screen.
    env.update(PYTHONUTF8="1", PYTHONIOENCODING="utf-8",
               CI="1", NO_COLOR="1", GIT_TERMINAL_PROMPT="0",
               GCM_INTERACTIVE="never", TERM="dumb")
    run = command_runner or subprocess.run
    # command_runner exists for OFFLINE tests only; on Windows, every actual
    # command must suppress visible console and not interact with user Chrome.
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    info = None
    if os.name == "nt":
        info = subprocess.STARTUPINFO()
        info.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        info.wShowWindow = subprocess.SW_HIDE
    error = None
    with log.open("x", encoding="utf8") as writer:
        try:
            # Recheck at the last possible boundary even if the pause arrived
            # after reservation. Preserve the claim and terminal evidence.
            if codex_paused(owner_state):
                raise CodexLaunchHold(PAUSED)
            result = run(
                args, cwd=str(worktree), input=prompt, stdout=writer,
                stderr=subprocess.STDOUT, text=True, encoding="utf8",
                errors="replace", timeout=timeout_seconds, env=env,
                check=False, creationflags=flags, startupinfo=info)
            exit_code = result.returncode
        except subprocess.TimeoutExpired:
            exit_code = 124
            error = "TIMEOUT_UNCERTAIN"
        except OSError:
            exit_code = None
            error = "STARTUP_ERROR_UNKNOWN_SEND"
        except Exception as exc:
            # BSA415/BSA431 rule: unexpected exceptions inside the real
            # guarded Send are NOT proof the child never started. Persist
            # the original write-ahead uncertainty plus a separate terminal
            # *failed/uncertain* receipt; never silently drop it or retry.
            exit_code = None
            error = ("UNHANDLED_SEND_EXCEPTION_OUTCOME_UNKNOWN_"
                     + type(exc).__name__[:45])
    # Write-once final evidence, do not rewrite the original MAY_BE_UNKNOWN
    # reservation (which must survive uncertain process death).
    finished = {
        "status": ("BSA465_CODEX_PROCESS_COMPLETED" if exit_code == 0
                   else "BSA465_CODEX_PROCESS_FAILED_OR_UNCERTAIN"),
        "claimSha256": stem, "exitCode": exit_code,
        "errorClass": error, "finishedAtUtc": datetime.now(timezone.utc).isoformat(),
        "codeValidated": False, "codeIntegrated": False,
        "newAcademicAdmissions": 0, "studentPublicationAuthorized": False,
    }
    result_path = root / ("completed-" + stem + ".json")
    with result_path.open("x", encoding="utf8") as out:
        json.dump(finished, out, sort_keys=True, ensure_ascii=True)
        out.write("\n")
        out.flush()
        os.fsync(out.fileno())
    return {**finished, "resultPath": str(result_path), "mayReplay": False}
