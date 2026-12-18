"""BSA486: bounded, no-popup discovery of *pre-authorized* native Google ADC.

File presence is NOT OAuth permission, a live Google Drive read or scientific
authority. Never return token contents, credential paths, or claim authentication.
Provisioning an initial credential requires genuine Google account authorization.
No browsers, shells, network calls, model requests or scheduler changes here.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Mapping

MAX_ADC_BYTES = 1_048_576
CANDIDATE = "BSA486_NATIVE_ADC_FILE_CANDIDATE_UNVERIFIED"
ENROLLMENT = "BSA486_INITIAL_GOOGLE_AUTHORIZATION_REQUIRED"
BAD_EXPLICIT = "BSA486_EXPLICIT_ADC_PATH_MISSING_OR_UNSAFE"


def _safe_candidate(path: Path) -> bool:
    try:
        if not path.is_absolute() or path.is_symlink() or not path.is_file():
            return False
        if any(parent.is_symlink() for parent in path.parents):
            return False
        return 0 < path.stat().st_size <= MAX_ADC_BYTES
    except (OSError, ValueError):
        return False


def native_adc_probe(
    *, environ: Mapping[str, str] | None = None, home: Path | None = None,
) -> dict:
    """Report whether a *candidate* credential file exists, never authenticate.

    Honor GOOGLE_APPLICATION_CREDENTIALS over every fallback, including when
    it is invalid; do not silently change identity in that situation. Discover
    Google SDK's explicit config directory and Windows/XDG standard ADC paths.
    The actual Google-auth library, not this probe, verifies credentials/scopes.
    """
    env = os.environ if environ is None else environ
    base = Path.home() if home is None else Path(home)
    explicit = env.get("GOOGLE_APPLICATION_CREDENTIALS", "")
    candidates: list[tuple[str, Path]] = []
    if explicit:
        candidate = Path(explicit).expanduser()
        status = CANDIDATE if _safe_candidate(candidate) else BAD_EXPLICIT
        return {
            "status": status,
            "sourceKind": "GOOGLE_APPLICATION_CREDENTIALS",
            "credentialPresent": status == CANDIDATE,
            "authenticatedDriveRead": False,
            "initialAuthorizationCanBeAutoCreated": False,
            "credentialContentDisclosed": False,
            "mayContinueIndependentL2": True,
        }

    sdk = env.get("CLOUDSDK_CONFIG")
    if sdk:
        candidates.append(("CLOUDSDK_CONFIG", Path(sdk) / "application_default_credentials.json"))
    appdata = env.get("APPDATA")
    if appdata:
        candidates.append(("WINDOWS_APPDATA", Path(appdata) / "gcloud" / "application_default_credentials.json"))
    xdg = env.get("XDG_CONFIG_HOME")
    if xdg:
        candidates.append(("XDG_CONFIG_HOME", Path(xdg) / "gcloud" / "application_default_credentials.json"))
    candidates.append(("HOME_GCLOUD", base / ".config" / "gcloud" / "application_default_credentials.json"))
    for kind, path in candidates:
        if _safe_candidate(path):
            return {
                "status": CANDIDATE,
                "sourceKind": kind,
                "credentialPresent": True,
                "authenticatedDriveRead": False,
                "initialAuthorizationCanBeAutoCreated": False,
                "credentialContentDisclosed": False,
                "mayContinueIndependentL2": True,
            }
    return {
        "status": ENROLLMENT,
        "sourceKind": None,
        "credentialPresent": False,
        "authenticatedDriveRead": False,
        "initialAuthorizationCanBeAutoCreated": False,
        "credentialContentDisclosed": False,
        "mayContinueIndependentL2": True,
        "nextExternalDependency": "ONE_TIME_OWNER_AUTHORIZED_GOOGLE_ADC_ENROLLMENT",
    }
