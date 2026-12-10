"""BSA442: source-verified, cross-run deferral of unsent oversized repairs.

This registry records *technical* holds, never scientific acceptance. It prevents
A -> B -> A ping-pong when several model replies exceed the browser composer
limit. Entries preserve their original model-Send commit while matching the
current signed frontier and original source hashes across later Git merges.
Each exclusion is rechecked against the immutable original
model rejection and exact repair identity before it can influence selection.
"""
from pathlib import Path
import re

from app_generator.runtime import v3_noncodex_browser_science_worker as protocol
from app_generator.runtime import v3_noncodex_browser_format_repair as repair

FILE = "bsa442-oversized-repair-deferrals.json"
STATUS = "BSA441_OVERSIZED_FRESH_REPAIR_DEFERRED_NO_SEND"
ACTIVE_STATUS = "BSA442_VERIFIED_PERSISTENT_UNSENT_OVERSIZE_HOLD"
SCHEMA = 1
MAX_ENTRIES = 429


def _path(state: Path) -> Path:
    return state / FILE


def _scope(head: str, source_sha: str, candidate_sha: str,
           signed_count: int) -> dict:
    if (not isinstance(head, str)
            or re.fullmatch(r"[0-9a-f]{40}", head) is None
            or any(not isinstance(v, str) or not protocol.SHA64.fullmatch(v)
                   for v in (source_sha, candidate_sha))):
        raise protocol.AuthorHold("BSA442_INVALID_SIGNED_SOURCE_SCOPE")
    if not isinstance(signed_count, int) or not 0 <= signed_count <= MAX_ENTRIES:
        raise protocol.AuthorHold("BSA442_INVALID_SIGNED_FRONTIER")
    return dict(schemaVersion=SCHEMA, baseHead=head,
                originalSourceSha256=source_sha,
                frozenCandidateSha256=candidate_sha,
                signedAcademicCount=signed_count)


def _load(state: Path) -> dict | None:
    path = _path(state)
    if path.is_symlink():
        raise protocol.AuthorHold("BSA442_DEFERRAL_REGISTRY_SYMLINK")
    if not path.exists():
        return None
    value = protocol._read_json(path)
    if not isinstance(value, dict) or value.get("schemaVersion") != SCHEMA:
        raise protocol.AuthorHold("BSA442_DEFERRAL_REGISTRY_INVALID")
    items = value.get("deferrals")
    if not isinstance(items, list) or len(items) > MAX_ENTRIES:
        raise protocol.AuthorHold("BSA442_DEFERRAL_REGISTRY_INVALID")
    return value


def _validated_entries(state: Path, ledger: dict, scope: dict) -> dict:
    # A Git code merge changes the current head, but cannot erase an older
    # immutable model Send. BSA418 deliberately reuses source/task identity
    # across commits; BSA442 must not reselect the same oversize reply merely
    # because the reviewed repair itself was integrated to main.
    prior_head = ledger.get("baseHead")
    if (not isinstance(prior_head, str)
            or re.fullmatch(r"[0-9a-f]{40}", prior_head) is None):
        raise protocol.AuthorHold("BSA442_DEFERRAL_HEAD_PROVENANCE_INVALID")
    stable = ("schemaVersion", "originalSourceSha256",
              "frozenCandidateSha256", "signedAcademicCount")
    if any(ledger.get(key) != scope[key] for key in stable):
        return {}  # Only a genuinely changed source/frontier resets holds.
    validated = {}
    for row in ledger["deferrals"]:
        if not isinstance(row, dict):
            raise protocol.AuthorHold("BSA442_DEFERRAL_ENTRY_INVALID")
        task_id = row.get("taskId")
        reply_sha = row.get("originalReplySha256")
        identity = row.get("originalIdentity")
        key = row.get("repairIdentity")
        if (not isinstance(task_id, str)
                or not protocol.SHA64.fullmatch(task_id)
                or not isinstance(identity, str)
                or not protocol.SHA64.fullmatch(identity)
                or not isinstance(reply_sha, str)
                or not protocol.SHA64.fullmatch(reply_sha)
                or not isinstance(key, str)
                or row.get("status") != STATUS
                or task_id in validated):
            raise protocol.AuthorHold("BSA442_DEFERRAL_ENTRY_INVALID")
        validated[task_id] = row
    return validated


def _original_receipt_matches(state: Path, job: protocol.SourceBoundJob,
                              entry: dict) -> bool:
    # The current selected job has a NEW base_head after a protected code
    # merge. Resolve the SINGLE historical original Send using BSA418's
    # immutable signed-source identity (which ignores only the code head).
    # Never reconstruct or re-send an old model request under the new head.
    if job.task_id != entry["taskId"]:
        raise protocol.AuthorHold("BSA442_DEFERRAL_ORIGINAL_IDENTITY_CHANGED")
    original = protocol.original_unfinished_attempt(state, job)
    if original is None:
        raise protocol.AuthorHold("BSA442_ORIGINAL_REJECTION_MISSING")
    if (original.identity != entry["originalIdentity"]
            or repair.repair_id(original, entry["originalReplySha256"])
            != entry["repairIdentity"]):
        raise protocol.AuthorHold("BSA442_DEFERRAL_ORIGINAL_IDENTITY_CHANGED")
    path = protocol.attempt_path(state, original)
    if not path.is_file() or path.is_symlink():
        raise protocol.AuthorHold("BSA442_ORIGINAL_REJECTION_MISSING")
    receipt = protocol._read_json(path)
    if (receipt.get("jobIdentity") != original.identity
            or receipt.get("modelReplySha256")
            != entry["originalReplySha256"]):
        raise protocol.AuthorHold("BSA442_ORIGINAL_REJECTION_CHANGED")
    if receipt.get("status") != "MODEL_REPLY_REJECTED":
        return False  # Another independently reviewed outcome is now present.
    if repair.repair_path(state, entry["repairIdentity"]).exists():
        return False  # A separate one-time repair now exists; inspect it normally.
    return True


def active_ids(state: Path, *, head: str, source_sha: str,
               candidate_sha: str, signed_count: int,
               eligible_jobs: dict) -> set[str]:
    """Exclude only currently source-rostered, still-rejected original tasks."""
    scope = _scope(head, source_sha, candidate_sha, signed_count)
    ledger = _load(state)
    if ledger is None:
        return set()
    entries = _validated_entries(state, ledger, scope)
    if not entries:
        return set()
    for task_id, entry in entries.items():
        job = eligible_jobs.get(task_id)
        if job is None:
            raise protocol.AuthorHold("BSA442_UNROSTERED_DEFERRED_SOURCE_TASK")
        if not _original_receipt_matches(state, job, entry):
            entries[task_id] = None
    return {k for k, v in entries.items() if v is not None}


def record(state: Path, *, job: protocol.SourceBoundJob,
           outcome: dict) -> None:
    """Durably defer exactly an authenticated pre-Send BSA441 size failure."""
    if outcome.get("status") != STATUS:
        raise protocol.AuthorHold("BSA442_NOT_A_VERIFIED_OVERSIZE_HOLD")
    if outcome.get("sendAttempted") is not False:
        raise protocol.AuthorHold("BSA442_AMBIGUOUS_SEND_MUST_NOT_DEFER")
    sha = outcome.get("originalReplySha256")
    original = protocol.original_unfinished_attempt(state, job)
    if original is None:
        raise protocol.AuthorHold("BSA442_ORIGINAL_REJECTION_MISSING")
    if (not isinstance(sha, str) or not protocol.SHA64.fullmatch(sha)
            or outcome.get("repairIdentity") != repair.repair_id(original, sha)):
        raise protocol.AuthorHold("BSA442_ORIGINAL_REPLY_PROOF_MISSING")
    scope = _scope(job.base_head, job.source_sha,
                   job.candidate_sha, job.signed_count)
    ledger = _load(state)
    previous = _validated_entries(state, ledger, scope) if ledger else {}
    entry = dict(taskId=job.task_id, originalIdentity=original.identity,
                 originalReplySha256=sha,
                 repairIdentity=outcome["repairIdentity"], status=STATUS)
    if not _original_receipt_matches(state, job, entry):
        raise protocol.AuthorHold("BSA442_ORIGINAL_NOT_REJECTED")
    if job.task_id in previous and previous[job.task_id] != entry:
        raise protocol.AuthorHold("BSA442_DEFERRAL_ENTRY_CONFLICT")
    previous[job.task_id] = entry
    if len(previous) > MAX_ENTRIES:
        raise protocol.AuthorHold("BSA442_DEFERRAL_REGISTRY_FULL")
    protocol._atomic_json(_path(state), {
        **scope, "deferrals": [previous[k] for k in sorted(previous)],
        "newAcademicAdmissions": 0, "publicationAuthorized": False,
        "sendReplayed": False,
    })
