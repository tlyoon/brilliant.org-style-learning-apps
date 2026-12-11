"""BSA449: Windows subprocess isolation for BOSLA headless development.

This is only a process-launch helper; it does not grant a scheduler, worker,
reviewer, academic acceptance, secret access, or publication permission.
Windows CREATE_NO_WINDOW must be applied to each console-subprocess boundary.
"""
from __future__ import annotations

import os
from pathlib import Path
import subprocess
from typing import Callable, Sequence


class HeadlessLaunchHold(RuntimeError):
    """Hold instead of silently falling back to an owner-visible terminal."""


def console_python_for_captured_child(
    executable: str, *, platform: str | None = None,
    exists: Callable[[Path], bool] | None = None,
) -> str:
    """Use the paired console Python for *captured* subprocess I/O.

    The parent remains pythonw.exe; the console child uses CREATE_NO_WINDOW.
    Failure to locate the paired interpreter is a hold, not an unsafe fallback.
    """
    if not isinstance(executable, str) or not executable:
        raise HeadlessLaunchHold("BSA449_INTERPRETER_IDENTITY_MISSING")
    selected = os.name if platform is None else platform
    exe = Path(executable)
    if selected != "nt" or exe.name.casefold() != "pythonw.exe":
        return executable
    companion = exe.with_name("python.exe")
    found = companion.is_file() if exists is None else exists(companion)
    if not found:
        raise HeadlessLaunchHold("BSA449_WINDOWLESS_COMPANION_PYTHON_NOT_FOUND")
    return str(companion)


def no_console_subprocess_kwargs(
    *, platform: str | None = None, api=subprocess,
) -> dict:
    """Return actual Windows console-suppression flags, or no flags off Windows.

    These flags are for *ordinary attached child processes*, not a detached
    worker already launched using DETACHED_PROCESS; do not combine those modes.
    """
    selected = os.name if platform is None else platform
    if selected != "nt":
        return {}
    flags = getattr(api, "CREATE_NO_WINDOW", 0)
    start_type = getattr(api, "STARTUPINFO", None)
    show_flag = getattr(api, "STARTF_USESHOWWINDOW", 0)
    hide = getattr(api, "SW_HIDE", None)
    if not flags or start_type is None or not show_flag or hide is None:
        raise HeadlessLaunchHold("BSA449_WINDOWS_CONSOLE_SUPPRESSION_UNAVAILABLE")
    info = start_type()
    info.dwFlags |= show_flag
    info.wShowWindow = hide
    return {"creationflags": flags, "startupinfo": info}


def run_captured_without_console(
    argv: Sequence[str], *, cwd: Path, timeout: int = 180,
    runner=None, platform: str | None = None, api=subprocess,
):
    """Run an explicitly selected executable without shell/window fallback.

    Capture stdout/stderr for a durable parent receipt. This call does not
    perform an unbounded retry or launch a browser. Caller owns its checkpoint.
    """
    if (not isinstance(argv, (tuple, list)) or not argv
            or any(type(x) is not str or not x for x in argv)):
        raise HeadlessLaunchHold("BSA449_INVALID_NON_SHELL_EXECUTABLE")
    if type(timeout) is not int or not 1 <= timeout <= 900:
        raise HeadlessLaunchHold("BSA449_UNBOUNDED_SUBPROCESS_TIMEOUT")
    if not isinstance(cwd, Path) or not cwd.is_dir():
        raise HeadlessLaunchHold("BSA449_INVALID_PROCESS_WORKING_DIRECTORY")
    launch = api.run if runner is None else runner
    return launch(
        list(argv), cwd=cwd, shell=False, stdin=api.DEVNULL,
        capture_output=True, text=True, timeout=timeout,
        check=False, **no_console_subprocess_kwargs(platform=platform, api=api),
    )
