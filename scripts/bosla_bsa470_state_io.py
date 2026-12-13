"""BSA470: controller-independent bounded atomic state records.

This low-level dependency must not import BSA400, GitHub integration, models,
academic signers or candidate code. Its callers retain authorization gates.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import tempfile


class StateHold(ValueError):
    """Unsafe or uncertain persisted state. Never grant permission."""


def _read(path: Path, maximum: int = 24000) -> dict:
    path = Path(path)
    if (path.is_symlink() or path.parent.is_symlink()
            or not path.is_file() or path.stat().st_size > maximum):
        raise StateHold("BSA470_UNSAFE_OR_MISSING_STATE_RECORD")
    try:
        data = json.loads(path.read_text(encoding="utf8"))
    except (OSError, ValueError) as exc:
        raise StateHold("BSA470_INVALID_STATE_RECORD") from exc
    if type(data) is not dict:
        raise StateHold("BSA470_INVALID_STATE_RECORD")
    return data


def _write(path: Path, body: dict) -> None:
    path = Path(path)
    if (type(body) is not dict or path.is_symlink()
            or path.parent.is_symlink()):
        raise StateHold("BSA470_UNSAFE_STATE_WRITE")
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.parent.is_symlink():
        raise StateHold("BSA470_UNSAFE_STATE_WRITE")
    fd, temporary = tempfile.mkstemp(
        prefix=".bsa470-", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf8") as output:
            json.dump(body, output, sort_keys=True, indent=2,
                      ensure_ascii=True, allow_nan=False)
            output.write("\n")
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)
