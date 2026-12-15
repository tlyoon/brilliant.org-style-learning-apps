"""BSA485: genuine native Google Drive read-only master verifier.

Only a real noninteractive Google Application Default Credential can produce
live-master evidence. No cached DriveFS mirror, Chrome profile, chat assertion,
browser cookies, or self-signed JSON file is treated as a remote API check.
This module NEVER requests a model, mutates source, signs science or dispatches.
"""
from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
from typing import Protocol, Any

MASTER_ID = "17g84vOa3B0GNRgle294BzpR8HQfe48ev"
PIN_REL = Path("docs/universal_master_source_pin.json")
MAX_SOURCE_BYTES = 180_000
SCOPES = ("https://www.googleapis.com/auth/drive.readonly",)
LIVE_STATUS = "WITHIN_RECENT_LIVE_ATTESTATION_WINDOW"


class MasterTransportHold(ValueError):
    """An independently authenticated current remote source is unavailable."""


class DriveReader(Protocol):
    def metadata(self, file_id: str) -> dict: ...
    def media(self, file_id: str, byte_limit: int) -> bytes: ...


def _source_pin(root: Path) -> dict:
    file = root / PIN_REL
    if file.is_symlink() or not file.is_file() or file.stat().st_size > 8_000:
        raise MasterTransportHold("BSA485_PIN_MISSING_OR_UNSAFE")
    try:
        pin = json.loads(file.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as exc:
        raise MasterTransportHold("BSA485_PIN_INVALID") from exc
    if type(pin) is not dict:
        raise MasterTransportHold("BSA485_PIN_INVALID")
    digest = pin.get("verifiedSourceSha256")
    if (pin.get("sourceFileId") != MASTER_ID or type(digest) is not str
            or len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest)):
        raise MasterTransportHold("BSA485_SOURCE_PIN_UNREVIEWED")
    return pin


def _stable_metadata(before: Any, after: Any) -> str:
    if type(before) is not dict or type(after) is not dict:
        raise MasterTransportHold("BSA485_UNTRUSTED_REMOTE_METADATA")
    for value in (before, after):
        version = value.get("version")
        modified = value.get("modifiedTime")
        if (value.get("id") != MASTER_ID or type(version) is not str
                or not version.isdecimal() or type(modified) is not str
                or len(modified) > 64 or not modified.endswith("Z")
                or value.get("mimeType") not in
                ("text/markdown", "text/plain", "application/octet-stream")):
            raise MasterTransportHold("BSA485_REMOTE_ID_OR_REVISION_INVALID")
    if (before["version"] != after["version"]
            or before["modifiedTime"] != after["modifiedTime"]
            or before["mimeType"] != after["mimeType"]):
        raise MasterTransportHold("BSA485_MASTER_CHANGED_DURING_READ")
    return before["modifiedTime"]


def verify_remote_exchange(root: Path, reader: DriveReader) -> dict:
    """Pure source proof. It does NOT attest who authenticated the reader."""
    pin = _source_pin(root)
    first = reader.metadata(MASTER_ID)
    raw = reader.media(MASTER_ID, MAX_SOURCE_BYTES)
    last = reader.metadata(MASTER_ID)
    revision = _stable_metadata(first, last)
    if (type(raw) is not bytes or not 0 < len(raw) <= MAX_SOURCE_BYTES):
        raise MasterTransportHold("BSA485_MASTER_BYTES_INVALID")
    digest = sha256(raw).hexdigest()
    if digest != pin["verifiedSourceSha256"]:
        raise MasterTransportHold("BSA485_LIVE_MASTER_DIFFERS_FROM_REVIEWED_PIN")
    try:
        body = raw.decode("utf-8-sig")
    except UnicodeError as exc:
        raise MasterTransportHold("BSA485_MASTER_UTF8_INVALID") from exc
    if ("## 23. Platform-Neutral Development" not in body
            or "protected main" not in body.lower()
            or MASTER_ID not in body):
        raise MasterTransportHold("BSA485_MASTER_SCOPE_INVALID")
    return {
        "kind": "BSA485_VERIFIED_REMOTE_BYTES_NOT_AUTHENTICATION",
        "sourceId": MASTER_ID,
        "sha256": digest,
        "attestedRemoteRevision": revision,
        "sourceVersion": first["version"],
        "sourceBytes": len(raw),
        "transportAuthenticated": False,
        "remoteFreshnessVerifiedThisCycle": False,
    }


def _adc_file_present() -> bool:
    """Never trigger interactive login or a speculative metadata-server probe."""
    explicit = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
    if explicit:
        file = Path(explicit)
        return file.is_file() and not file.is_symlink()
    candidates = (
        Path(os.environ.get("APPDATA", "")) / "gcloud" / "application_default_credentials.json",
        Path.home() / ".config" / "gcloud" / "application_default_credentials.json",
    )
    return any(p.is_file() and not p.is_symlink() for p in candidates)


class GoogleADCReader:
    """Google-authenticated REST over TLS. Only fixed Drive URL and file ID."""

    def __init__(self) -> None:
        if not _adc_file_present():
            raise MasterTransportHold("BSA485_NONINTERACTIVE_GOOGLE_ADC_NOT_PROVISIONED")
        try:
            import google.auth
            from google.auth.transport.requests import AuthorizedSession
            credentials, _ = google.auth.default(scopes=list(SCOPES))
            if credentials is None:
                raise MasterTransportHold("BSA485_ADC_IDENTITY_UNAVAILABLE")
            self.session = AuthorizedSession(credentials)
        except MasterTransportHold:
            raise
        except Exception as exc:
            raise MasterTransportHold("BSA485_AUTHENTICATED_DRIVE_SESSION_UNAVAILABLE") from exc

    def _get(self, file_id: str, params: dict, *, binary: bool) -> Any:
        if file_id != MASTER_ID:
            raise MasterTransportHold("BSA485_REMOTE_ID_REJECTED")
        url = "https://www.googleapis.com/drive/v3/files/" + MASTER_ID
        try:
            response = self.session.get(
                url, params=params, timeout=12, allow_redirects=False, stream=binary,
            )
            if response.status_code != 200 or response.history:
                raise MasterTransportHold("BSA485_AUTHENTICATED_DRIVE_READ_FAILED")
            return response
        except MasterTransportHold:
            raise
        except Exception as exc:
            raise MasterTransportHold("BSA485_DRIVE_API_UNAVAILABLE") from exc

    def metadata(self, file_id: str) -> dict:
        response = self._get(
            file_id, {"fields": "id,version,modifiedTime,mimeType",
                      "supportsAllDrives": "false"}, binary=False,
        )
        try:
            if len(response.content) > 4_096:
                raise ValueError("oversized metadata")
            value = response.json()
            if type(value) is not dict:
                raise ValueError("not object")
            return value
        except ValueError as exc:
            raise MasterTransportHold("BSA485_REMOTE_METADATA_MALFORMED") from exc
        finally:
            response.close()

    def media(self, file_id: str, byte_limit: int) -> bytes:
        response = self._get(file_id, {"alt": "media"}, binary=True)
        chunks: list[bytes] = []
        count = 0
        try:
            for chunk in response.iter_content(chunk_size=16_384):
                count += len(chunk)
                if count > byte_limit:
                    raise MasterTransportHold("BSA485_REMOTE_MASTER_OVERSIZED")
                chunks.append(chunk)
        finally:
            response.close()
        return b"".join(chunks)


def fetch_current_authenticated_master(root: Path, *, now: datetime | None = None) -> dict:
    """The only exported READY authority. No external caller-provided trust bool."""
    stamp = datetime.now(timezone.utc) if now is None else now
    if stamp.tzinfo is None or stamp.utcoffset() is None:
        raise MasterTransportHold("BSA485_NON_UTC_OR_NAIVE_CLOCK")
    # This call itself performs a new authenticated remote round trip.
    source = verify_remote_exchange(root, GoogleADCReader())
    return {
        **source,
        "kind": "BSA485_GOOGLE_ADC_LIVE_MASTER_ATTESTATION",
        "contractVerificationMode": LIVE_STATUS,
        "remoteFreshnessVerifiedThisCycle": True,
        "transportAuthenticated": True,
        "remoteMetadataFetchedByProgram": True,
        "verifiedAtUtc": stamp.astimezone(timezone.utc).isoformat(),
        "credentialValueIncluded": False,
        "noModelRequest": True,
        "newAcademicAdmissions": 0,
        "studentPublicationAuthorized": False,
    }
