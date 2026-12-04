"""Portable, fail-closed master-contract and per-project authorization verifier.

Universal rules are independent of hardware. A project-specific policy supplies
authorized hosts/tools. This module never executes a development operation and
does not authorize background scheduling, provider calls or publication.
"""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import re

_SHA = re.compile(r"[0-9a-f]{64}\Z")
_DRIVE_ID = re.compile(r"[A-Za-z0-9_-]{20,}\Z")
_REQUIRED_MASTER_SECTIONS = (
    "# Autonomous Continuous Development, Recovery, and Forward Progress Contract",
    "## 0. Highest-Priority Rule:",
    "## 2. Mandatory Historical Failure Review and Recovery",
    "## 20. Enforced Cross-Session / Cross-PC Five-Gate Continuity",
    "## 22. Universal Cross-PC Applicability and Project-Specific Execution Authorization",
)
_MAX_MASTER_BYTES = 256_000
_CODEX_FORMS = {"codex", "codex.exe", "codex.cmd", "codex-cli", "codex_api", "codex-agent"}


class ContractScopeStop(ValueError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def verify_universal_master(
    master_path: Path, *, pinned_sha256: str, drive_file_id: str,
) -> dict:
    """Read the complete current local file; reject a stale/unreviewed revision.

    The caller must separately verify that pinned_sha256 is the CURRENT live
    Drive revision, not an old local cache or a guessed SHA. This method proves
    exact bytes and scope only; it does not pretend to perform a remote read.
    """
    if (not isinstance(pinned_sha256, str) or not _SHA.fullmatch(pinned_sha256)
            or not isinstance(drive_file_id, str) or not _DRIVE_ID.fullmatch(drive_file_id)):
        raise ContractScopeStop("UVC_INVALID_AUTHORITY_PIN")
    master_path = Path(master_path)
    if (master_path.is_symlink() or not master_path.is_file()
            or not 0 < master_path.stat().st_size <= _MAX_MASTER_BYTES):
        raise ContractScopeStop("UVC_MASTER_UNAVAILABLE_OR_UNSAFE")
    content = master_path.read_bytes()
    actual_sha = sha256(content).hexdigest()
    if actual_sha != pinned_sha256:
        raise ContractScopeStop("UVC_MASTER_CHANGED_REQUIRE_LIVE_REFRESH_AND_REVIEW")
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ContractScopeStop("UVC_MASTER_INVALID_ENCODING") from exc
    if (any(section not in text for section in _REQUIRED_MASTER_SECTIONS)
            or f"Google Drive file ID `{drive_file_id}`" not in text
            or "## 22." not in text):
        raise ContractScopeStop("UVC_REQUIRED_UNIVERSAL_SCOPE_MISSING")
    return {
        "status": "UVC_MASTER_BYTES_VERIFIED_AT_PINNED_REVISION",
        "sha256": actual_sha,
        "driveFileId": drive_file_id,
        "masterIsPortableAcrossPCs": True,
        "projectHostAuthorizationSeparate": True,
        "remoteFreshnessIndependentlyRequired": True,
    }


def enforce_project_authority(
    project_policy: dict, *, project: str, host: str, tool: str,
) -> dict:
    """Project-scoped check: never copy Bosla's restrictions to another project."""
    if not isinstance(project_policy, dict) or project_policy.get("project") != project:
        raise ContractScopeStop("UVC_PROJECT_POLICY_IDENTITY_MISMATCH")
    hosts = project_policy.get("authorizedDevelopmentHosts")
    if (not isinstance(hosts, list) or not hosts
            or any(not isinstance(h, str) or not h.strip() for h in hosts)):
        raise ContractScopeStop("UVC_PROJECT_HOST_POLICY_MISSING")
    actual = host.strip().upper() if isinstance(host, str) else ""
    allowed = {h.strip().upper() for h in hosts}
    if actual not in allowed:
        raise ContractScopeStop("UVC_PROJECT_DENIES_THIS_DEVELOPMENT_PC")
    if not isinstance(tool, str) or not tool.strip():
        raise ContractScopeStop("UVC_TOOL_IDENTITY_REQUIRED")
    choice = tool.strip().casefold()
    if (project_policy.get("codexAllowed") is False
            and (choice in _CODEX_FORMS or "codex " in choice or "codex/" in choice
                 or "@openai/codex" in choice)):
        raise ContractScopeStop("UVC_PROJECT_FORBIDS_CODEX")
    if project_policy.get("scheduleAuthorized") is not True and choice in (
        "task-scheduler", "schtasks", "schedule-bosla"
    ):
        raise ContractScopeStop("UVC_PROJECT_SCHEDULING_NOT_AUTHORIZED")
    return {
        "status": "UVC_PROJECT_AUTHORITY_VERIFIED",
        "project": project,
        "host": actual,
        "tool": choice,
        "universalPCRestrictionApplied": False,
    }
