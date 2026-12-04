"""BSA391: Dell-only, SHA-pinned C3 archive recovery and bounded V36 dispatch.

Historical failed C3 evidence remains FAILED. No model, Codex, paid API, PDF,
public branch, publication, or invented academic receipt is used here.
"""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from scripts import bosla_dell115_no_codex_controller as owner

SOURCE_ROOT = Path("G:/My Drive/Projects/yoga 6/brilliant-project-continuity")
TARGET_ROOT = Path.home() / "BoslaDevelopment"
FILES = {
    "C3_round2_manifest_20261104.json": "291d713935cac1493b955f1b51931a18516e2e726d70cf63422af03338d22f10",
    "C3_round2_continuation_technical_results_20261104.json": "5fcde732fae18d161880b01e844e18ce2c3ae96a2ea20e343f86497e8993a63f",
    "C3_round2_continuation_generalization_evaluation_20261104.json": "107c261dec974efe2c39e3c0b3cde3c67755cd40dea979ca9a236c17123658be",
    "C3_round2_continuation_92_1_finished_20261104.json": "2ec30e4f33272ef80fd98b77c1713d3c8fb6b7e851814b26875179abd2562992",
    "C3_round2_continuation_92_2_finished_20261104.json": "283190d60dba3eaa91c895f26d14118bce72c01b7f84064fd37bb412c20fdceb",
    "C3_round2_worktree_92_1_20261104/content/chapter-92/section-92-1/package.json": "f7d3687fb26a6ddc5f895a5a992e3f949d9c38b82c2a7d76229dd0a81610829f",
    "C3_round2_worktree_92_2_20261104/content/chapter-92/section-92-2/package.json": "3a55da0dbcc84fff898f82ba1bcd1150ba25b729775834c3e040201472bb4316",
}
_CHECKPOINT = "bsa391-v36-sourcefree-attempt.json"
_SHA = re.compile(r"[0-9a-f]{64}\Z")


class ArchiveStop(RuntimeError):
    def __init__(self, code: str):
        if not re.fullmatch(r"BSA391_[A-Z0-9_]+", code):
            code = "BSA391_UNKNOWN_ARCHIVE_ERROR"
        self.code = code
        super().__init__(code)


def _digest(path: Path, expected: str) -> None:
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 2_000_000:
        raise ArchiveStop("BSA391_MISSING_OR_UNSAFE_ORIGINAL")
    if sha256(path.read_bytes()).hexdigest() != expected:
        raise ArchiveStop("BSA391_IMMUTABLE_C3_HASH_MISMATCH")


def _restore_files(source: Path, target: Path, files: dict[str, str]) -> int:
    """Never replace an existing historical artifact, including corrupt ones."""
    count = 0
    for name, expected in files.items():
        rel = Path(name)
        if (rel.is_absolute() or ".." in rel.parts or not _SHA.fullmatch(expected)):
            raise ArchiveStop("BSA391_UNSAFE_RESTORATION_MANIFEST")
        dst = target / rel
        if dst.exists() or dst.is_symlink():
            _digest(dst, expected)
            continue
        src = source / rel
        _digest(src, expected)
        dst.parent.mkdir(parents=True, exist_ok=True)
        if dst.parent.is_symlink():
            raise ArchiveStop("BSA391_TARGET_PARENT_SYMLINK")
        # Only atomic create-if-absent; never overwrite any previous evidence.
        fd, temp_name = tempfile.mkstemp(prefix=".bsa391-", suffix=".tmp", dir=dst.parent)
        temp = Path(temp_name)
        try:
            with os.fdopen(fd, "wb") as out:
                out.write(src.read_bytes())
                out.flush()
                os.fsync(out.fileno())
            _digest(temp, expected)
            try:
                os.link(temp, dst)
            except FileExistsError as exc:
                raise ArchiveStop("BSA391_RACING_HISTORICAL_TARGET") from exc
            _digest(dst, expected)
            count += 1
        finally:
            temp.unlink(missing_ok=True)
    return count


def restore_verified_c3() -> dict:
    owner._host_guard()
    if TARGET_ROOT.resolve() != owner.ROOT.parent.resolve():
        raise ArchiveStop("BSA391_UNAUTHORIZED_C3_TARGET_ROOT")
    restored = _restore_files(SOURCE_ROOT, TARGET_ROOT, FILES)
    # The campaign is genuinely unsuccessful. Its frozen evidence must NOT
    # be silently reinterpreted as accepted or rewritten.
    from app_generator.runtime.v3_science_c3_independent_dispatch import (
        _original_c3, _frozen_packages,
    )
    evaluation, technical = _original_c3(TARGET_ROOT)
    originals = _frozen_packages(TARGET_ROOT, technical)
    if evaluation.get("technicalResult") != "FAILED_LIMITED_CAMPAIGN" or len(originals) != 2:
        raise ArchiveStop("BSA391_HISTORICAL_C3_FAILURE_NOT_VERIFIED")
    return {
        "status": ("BSA391_RESTORED_SEVEN_AUTHENTIC_C3_INPUTS" if restored else
                   "BSA391_AUTHENTIC_C3_INPUTS_ALREADY_VERIFIED"),
        "restored": restored,
        "filesVerified": len(FILES),
        "historicalC3": "FAILED_LIMITED_CAMPAIGN",
        "archiveFingerprint": sha256(
            json.dumps(FILES,sort_keys=True).encode("utf8")).hexdigest(),
        "noCodex": True, "modelCalls": 0, "academicAcceptanceAdvanced": False,
        "publicationAuthorized": False,
    }


def _attempt_key(head: str, archive_fp: str) -> str:
    # Changes in signed history permit a reattempt at the same code head.
    history = owner._history_fingerprint()
    return sha256((head+"|"+archive_fp+"|"+history).encode("utf8")).hexdigest()


def bounded_sourcefree_owner(archive: dict) -> dict:
    """One authenticated V36 rebuild per immutable code/evidence fingerprint.

    Failed historical stages remain immutable. A new code head or a newly
    signed history constitutes new evidence; blind loops do not.
    """
    owner._host_guard()
    if archive.get("filesVerified") != 7 or archive.get("historicalC3") != "FAILED_LIMITED_CAMPAIGN":
        raise ArchiveStop("BSA391_NO_AUTHENTIC_C3_ARCHIVE")
    state = owner._load_state()
    head = owner._repo_guard()
    if state.get("lastHead") != head:
        return {"status":"BSA391_WAIT_VERIFIED_CONTROLLER_HEAD","academicAcceptanceAdvanced":False}
    if state.get("lastSignedHead") == head:
        return {"status":"BSA391_V36_ALREADY_SIGNED_THIS_HEAD","academicAcceptanceAdvanced":False}
    if owner._ci_state(head) != "BSA382_EXACT_HOSTED_CI_PASSED":
        return {"status":"BSA391_WAIT_CURRENT_HEAD_TWO_GREEN_CI","academicAcceptanceAdvanced":False}
    if owner._source_preflight() != "BSA382_ORIGINAL_SOURCE_VERIFIED":
        return {"status":"BSA391_WAIT_AUTHENTIC_SERWAY_OR_CANDIDATE","academicAcceptanceAdvanced":False}
    if state.get("academicCountConfirmedOnDell") is None:
        return {"status":"BSA391_WAIT_INDEPENDENT_SIGNED_HISTORY","academicAcceptanceAdvanced":False}
    key = _attempt_key(head, archive["archiveFingerprint"])
    path = owner.STATUS_DIR / _CHECKPOINT
    if path.exists():
        if path.is_symlink() or path.stat().st_size > 10000:
            raise ArchiveStop("BSA391_UNSAFE_ATTEMPT_CHECKPOINT")
        old = json.loads(path.read_text(encoding="utf8"))
        if old.get("key") == key:
            return {"status":"BSA391_PREVIOUS_ATTEMPT_SAME_EVIDENCE_NOT_REPLAYED",
                    "previousResult":old.get("status"),
                    "academicAcceptanceAdvanced":False}
    start = {
        "status":"BSA391_SOURCEFREE_OWNER_DISPATCHED","key":key,
        "gitHead":head,"archiveFingerprint":archive["archiveFingerprint"],
        "startedAt":owner.utcnow(),"noCodex":True,"modelCalls":0,
        "academicAcceptanceAdvanced":False,"publicationAuthorized":False,
    }
    owner._atomic_json(path,start)
    try:
        done = subprocess.run(
            [sys.executable,"-B","-m","scripts.run_v3_yoga6_recovery_worker",
             "--source-free-advance"],
            cwd=str(owner.ROOT),capture_output=True,text=True,timeout=900,
            creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0),check=False,
        )
        # Persist only the safe, standardized stop code, never source text.
        result_text = done.stderr[-6000:]+done.stdout[-6000:]
        stop = re.findall(r'"errorCode"\s*:\s*"([A-Z0-9_]+)"',result_text)
        status = ("BSA391_SOURCEFREE_OWNER_RAN_TO_COMPLETION" if done.returncode==0
                  else "BSA391_SOURCEFREE_OWNER_REPORTED_STOP")
        result = {**start,"status":status,"exitCode":done.returncode,
                  "lastStopCode":stop[-1] if stop else None,
                  "finishedAt":owner.utcnow()}
    except (OSError,subprocess.TimeoutExpired):
        result = {**start,"status":"BSA391_SOURCEFREE_OWNER_FAILED_OR_TIMEOUT",
                  "finishedAt":owner.utcnow()}
    owner._atomic_json(path,result)
    return result
