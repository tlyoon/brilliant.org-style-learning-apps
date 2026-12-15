"""BSA487: owner-provisioned, process-scoped native ADC binding for BSA449.

BOSLA does not copy tokens/keys, grant Drive permission, obtain OAuth consent,
or claim scientific authority. Exactly one owner-authorized preexisting Microvid
service account may be bound without a separate config write, subject to identity
validation. The actual BSA485 authenticated source read
is the only route to verified live-master evidence.
"""
from __future__ import annotations

from contextlib import contextmanager
import json
import os
from pathlib import Path
from typing import Iterator, MutableMapping

MASTER_ID = "17g84vOa3B0GNRgle294BzpR8HQfe48ev"
CONFIG_NAME = "google_adc_binding.json"
PREAUTHORIZED_PRINCIPAL = "text-to-speech@glassy-clarity-452004-m0.iam.gserviceaccount.com"
MAX_CONFIG_BYTES = 4096
MAX_CREDENTIAL_BYTES = 32768


class ScopedADCBindingHold(ValueError):
    """Fail closed with a machine-readable code; never print credential data."""


def _safe_regular_file(path: Path, *, limit: int) -> bool:
    try:
        return (path.is_absolute() and path.is_file() and not path.is_symlink()
                and not any(parent.is_symlink() for parent in path.parents)
                and 0 < path.stat().st_size <= limit)
    except (OSError, ValueError):
        return False


def _approved_binding(state: Path, localappdata: Path) -> Path | None:
    """Read *nonsecret* local owner config; never infer an identity from a cache."""
    config = state / CONFIG_NAME
    if not config.exists() and not config.is_symlink():
        # Owner-approved, exactly scoped existing Microvid identity.
        # This eliminates an unnecessary write to a sandbox-restricted folder.
        candidate = localappdata / "Microvid" / "google_cloud_credentials.json"
        if not candidate.exists() and not candidate.is_symlink():
            return None
        if not _safe_regular_file(candidate, limit=MAX_CREDENTIAL_BYTES):
            raise ScopedADCBindingHold("BSA487_PREAUTHORIZED_ADC_FILE_UNSAFE")
        try:
            meta = json.loads(candidate.read_text(encoding="utf-8"))
        except (OSError, ValueError, UnicodeError) as exc:
            raise ScopedADCBindingHold("BSA487_PREAUTHORIZED_ADC_INVALID") from exc
        if (type(meta) is not dict or meta.get("type") != "service_account"
                or meta.get("client_email") != PREAUTHORIZED_PRINCIPAL
                or not isinstance(meta.get("private_key"), str)
                or not meta["private_key"]
                or meta.get("token_uri") != "https://oauth2.googleapis.com/token"):
            raise ScopedADCBindingHold("BSA487_PREAUTHORIZED_ADC_IDENTITY_MISMATCH")
        return candidate
    if not _safe_regular_file(config, limit=MAX_CONFIG_BYTES):
        raise ScopedADCBindingHold("BSA487_CONFIG_UNSAFE")
    try:
        data = json.loads(config.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError) as exc:
        raise ScopedADCBindingHold("BSA487_CONFIG_INVALID") from exc
    if (type(data) is not dict or set(data) != {
            "schemaVersion", "sourceFileId", "credentialsFile",
            "credentialType", "expectedPrincipal"
        } or data["schemaVersion"] != 1 or data["sourceFileId"] != MASTER_ID
            or data["credentialType"] != "service_account"
            or not isinstance(data["credentialsFile"], str)
            or not isinstance(data["expectedPrincipal"], str)
            or not data["expectedPrincipal"].endswith(".iam.gserviceaccount.com")):
        raise ScopedADCBindingHold("BSA487_CONFIG_SCOPE_INVALID")
    credentials = Path(data["credentialsFile"])
    allowed = localappdata / "Microvid"
    if (not credentials.is_absolute()
            or not credentials.is_relative_to(allowed)
            or not _safe_regular_file(credentials, limit=MAX_CREDENTIAL_BYTES)):
        raise ScopedADCBindingHold("BSA487_CREDENTIAL_LOCATION_UNSAFE")
    try:
        meta = json.loads(credentials.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError) as exc:
        raise ScopedADCBindingHold("BSA487_CREDENTIAL_FORMAT_INVALID") from exc
    if (type(meta) is not dict or meta.get("type") != "service_account"
            or meta.get("client_email") != data["expectedPrincipal"]
            or not isinstance(meta.get("private_key"), str)
            or not isinstance(meta.get("token_uri"), str)
            or meta["token_uri"] != "https://oauth2.googleapis.com/token"):
        raise ScopedADCBindingHold("BSA487_CREDENTIAL_IDENTITY_MISMATCH")
    return credentials


@contextmanager
def scoped_drive_adc(
    state: Path, *, environ: MutableMapping[str, str] | None = None,
    localappdata: Path | None = None,
) -> Iterator[str]:
    """Bind a pre-authorized local identity only during the live-master read.

    An explicit GOOGLE_APPLICATION_CREDENTIALS always wins, even if invalid:
    never silently replace a selected identity. Missing config preserves the
    previous BSA485 fail-closed behavior. This is not credential provisioning.
    """
    env = os.environ if environ is None else environ
    if env.get("GOOGLE_APPLICATION_CREDENTIALS"):
        yield "BSA487_EXPLICIT_ADC_UNCHANGED"
        return
    local = (localappdata if localappdata is not None else
             Path(env.get("LOCALAPPDATA", str(Path.home() / "AppData/Local"))))
    binding = _approved_binding(Path(state), Path(local))
    if binding is None:
        yield "BSA487_NO_LOCAL_BINDING"
        return
    source_kind = ("BSA487_OWNER_PROVISIONED_LOCAL_BINDING"
                   if (Path(state) / CONFIG_NAME).exists()
                   else "BSA487_PREAUTHORIZED_LOCAL_SERVICE_ACCOUNT")
    original = env.get("GOOGLE_APPLICATION_CREDENTIALS")
    env["GOOGLE_APPLICATION_CREDENTIALS"] = str(binding)
    try:
        yield source_kind
    finally:
        if original is None:
            env.pop("GOOGLE_APPLICATION_CREDENTIALS", None)
        else:
            env["GOOGLE_APPLICATION_CREDENTIALS"] = original
