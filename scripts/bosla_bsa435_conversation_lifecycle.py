"""BSA435: evidence-first lifecycle for BSA415-owned ChatGPT conversations.

Chat conversations are not disposable on reply receipt. Preserve exact raw
text and immutable task/recovery provenance, reconcile every dependent Send
and independent review first, then optionally archive the CURRENT exact BOSLA
conversation through a verified one-tab browser adapter. Never auto-delete.
Only local BSA415 attempt/format-repair receipts authorize candidates;
no sidebar search, no API, no historical conversation bulk operations.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.runtime import v3_noncodex_browser_science_worker as protocol
from app_generator.runtime import v3_noncodex_browser_format_repair as repair

PROJECT_CHAT = repair.PROJECT
URL_RE = re.compile(re.escape(PROJECT_CHAT) + r"[0-9a-f-]{20,90}$")
MAX_ATTEMPTS = 500
ARCHIVE = "ARCHIVE_ELIGIBLE"
ACTIVE = "ACTIVE"
DELETE = "DELETE_ELIGIBLE"
MIN_DELETE_DAYS = 90
INDEX = "conversation-lifecycle-index.json"


class LifecycleHold(RuntimeError):
    """Fail-closed evidence or browser lifecycle gate."""


def owner_scope_allows_archive(root: Path) -> bool:
    """New opt-in is ANDed with the existing author prohibition on Delete."""
    path=root / "docs" / "bosla_bsa431_existing_task_authorization.json"
    try:
        row=_read(path,limit=16_000)
        return (row.get("schemaVersion")==1
                and row.get("taskName")=="BoslaBSA400-NoCodex-Dell115"
                and row.get("existingWindowsTaskOnly") is True
                and row.get("nonCodexChromeProposalWorkerAllowed") is True
                and row.get("automatedConversationArchiveAfterVerifiedEvidenceAllowed") is True
                and row.get("automatedConversationDeletionAuthorized") is False
                and row.get("paidModelApiCallsAllowed") is False
                and row.get("codexAllowed") is False
                and row.get("scientificHmacAdmissionAuthorized") is False
                and row.get("publicCoursePublicationAuthorized") is False)
    except (LifecycleHold,OSError,ValueError,KeyError):
        return False


def _read(path: Path, limit: int = 250_000) -> dict:
    if path.is_symlink() or not path.is_file() or not 0 < path.stat().st_size <= limit:
        raise LifecycleHold("BSA435_INVALID_OR_UNSAFE_LIFECYCLE_RECEIPT")
    row = protocol._read_json(path, maximum=limit)
    if not isinstance(row, dict):
        raise LifecycleHold("BSA435_NON_OBJECT_LIFECYCLE_RECEIPT")
    return row


def _raw_proof(state: Path, digest: object) -> bool:
    if not isinstance(digest, str) or not protocol.SHA64.fullmatch(digest):
        return False
    path = state / ("raw-unreviewed-" + digest[:16] + ".txt")
    if path.is_symlink() or not path.is_file():
        return False
    if not 1 < path.stat().st_size <= 125_000:
        return False
    return sha256(path.read_bytes()).hexdigest() == digest


def _job_receipt_bound(row: dict, identity: str) -> bool:
    job = row.get("job")
    if (row.get("jobIdentity") != identity or not isinstance(job, dict)
            or not protocol.SHA64.fullmatch(identity)
            or not isinstance(row.get("conversationUrl"), str)
            or not URL_RE.fullmatch(row["conversationUrl"])
            or not isinstance(row.get("modelReplySha256"), str)):
        return False
    try:
        source = protocol.SourceBoundJob(
            task_id=job["taskId"], base_head=job["baseHead"],
            source_sha=job["originalSourceSha256"],
            candidate_sha=job["frozenCandidateSha256"],
            signed_count=job["independentlySignedCount"],
            activity_id=job["activityId"], kind=job["kind"],
            surface_path=job["surfacePath"],
            surface_sha=job["surfaceSha256"])
        return source.identity == identity
    except (KeyError, TypeError, ValueError):
        return False


def _independent_review_closed(state: Path, identity: str, row: dict,
                               repair_sha: str | None = None) -> bool:
    """Never invent an independent review from a model's own declaration."""
    target = state / ("independent-review-closed-" + identity + ".json")
    if not target.exists() or target.is_symlink():
        return False
    proof = _read(target)
    expected = {
        "status": "BSA435_EXTERNAL_INDEPENDENT_REVIEW_CLOSED",
        "jobIdentity": identity,
        "originalTaskId": row["job"]["taskId"],
        "modelReplySha256": row["modelReplySha256"],
        "originalSourceSha256": row["job"]["originalSourceSha256"],
        "frozenCandidateSha256": row["job"]["frozenCandidateSha256"],
    }
    if any(proof.get(k) != v for k,v in expected.items()):
        return False
    if proof.get("repairReplySha256") != repair_sha:
        return False  # Review must cover the final repaired bytes too.
    if (proof.get("reviewDisposition") not in ("REVIEWED_ACCEPTED","REVIEWED_REJECTED")
            or proof.get("independentReviewerIsOriginalModel") is not False
            or proof.get("notScientificAdmission") is not True):
        return False
    artifact = proof.get("reviewEvidenceArtifactName")
    digest = proof.get("reviewEvidenceSha256")
    if (not isinstance(artifact, str)
            or not re.fullmatch(r"independent-evidence-[a-zA-Z0-9_-]{10,100}\.json", artifact)
            or not isinstance(digest, str)
            or not protocol.SHA64.fullmatch(digest)):
        return False
    path = state / artifact
    if path.is_symlink() or not path.is_file() or not 1 < path.stat().st_size < 250_000:
        return False
    return sha256(path.read_bytes()).hexdigest() == digest


def _repaired_terminal(state: Path, identity: str, row: dict) -> tuple[bool,list[str],set[str],str|None]:
    """A rejected original stays ACTIVE until its exact repair is resolved."""
    if row["status"] != "MODEL_REPLY_REJECTED":
        return True, [], set(), None
    try:
        job = row["job"]
        original = protocol.SourceBoundJob(
            task_id=job["taskId"], base_head=job["baseHead"],
            source_sha=job["originalSourceSha256"],
            candidate_sha=job["frozenCandidateSha256"],
            signed_count=job["independentlySignedCount"],
            activity_id=job["activityId"], kind=job["kind"],
            surface_path=job["surfacePath"], surface_sha=job["surfaceSha256"])
        key = repair.repair_id(original,row["modelReplySha256"])
        path = repair.repair_path(state,key)
    except (KeyError,TypeError,ValueError,protocol.AuthorHold):
        return False, ["FORMAT_REPAIR_IDENTITY_INVALID"],set(),None
    if path.is_symlink() or not path.exists():
        return False, ["FORMAT_REPAIR_REQUIRED"],set(),None
    record = _read(path)
    urls = set()
    if record.get("repairConversationUrl"):
        urls.add(record["repairConversationUrl"])
    if (record.get("repairIdentity") != key
            or record.get("originalIdentity") != identity
            or record.get("originalReplySha256") != row["modelReplySha256"]
            or record.get("originalConversationUrl") != row["conversationUrl"]
            or record.get("originalJob") != row["job"]
            or record.get("status") not in (
                "REPAIR_MODEL_CODE_REJECTED","REPAIR_CODE_QUARANTINED")):
        return False,["REPAIR_STILL_UNRESOLVED"], urls,None
    if not _raw_proof(state,record.get("replySha256")):
        return False,["REPAIR_COMPLETE_RAW_REPLY_NOT_PRESERVED"],urls,None
    if (record["status"]=="REPAIR_CODE_QUARANTINED"
            and not (state/("quarantine-repair-"+key+".json")).is_file()):
        return False,["REPAIR_QUARANTINE_NOT_PRESERVED"],urls,None
    return True, [], urls,record["replySha256"]


def _archive_proof(state: Path, url: str) -> bool:
    path = state / ("archive-once-" + sha256(url.encode("utf8")).hexdigest() + ".json")
    if not path.exists() or path.is_symlink():
        return False
    row = _read(path)
    return row.get("status")=="BSA435_ARCHIVE_VERIFIED" and row.get("conversationUrl")==url


def classify(state: Path, *, now: datetime|None = None) -> list[dict]:
    """Read-only, complete history scan. Never silently drop unreadable data."""
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise LifecycleHold("BSA435_AWARE_CLOCK_REQUIRED")
    if not state.is_dir() or state.is_symlink():
        raise LifecycleHold("BSA435_PRIVATE_STATE_NOT_SAFE")
    paths = sorted(state.glob("attempt-*.json"))
    if len(paths)>MAX_ATTEMPTS:
        raise LifecycleHold("BSA435_ATTEMPT_INVENTORY_UNBOUNDED")
    groups: dict[str,list[tuple[str,dict]]] = {}
    unknown_conversation_exists=False
    for path in paths:
        identity = path.stem[len("attempt-"):]
        row = _read(path)
        url = row.get("conversationUrl")
        if url is None:
            unknown_conversation_exists=True
            continue  # unresolved Send may belong to any chat: hold all
        if not isinstance(url,str) or not URL_RE.fullmatch(url):
            raise LifecycleHold("BSA435_NON_PROJECT_CHAT_IN_MODEL_ATTEMPT")
        groups.setdefault(url,[]).append((identity,row))
    reports=[]
    for url, items in sorted(groups.items()):
        reasons=[]
        if unknown_conversation_exists:
            reasons.append("UNKNOWN_CONVERSATION_SEND_IN_HISTORY")
        distinct_tasks={row.get("job",{}).get("taskId") for _,row in items
                        if isinstance(row.get("job"),dict)}
        if len(distinct_tasks)!=1:
            reasons.append("CROSS_TASK_CONVERSATION_COLLISION")
        urls={url}
        for identity,row in items:
            if not _job_receipt_bound(row,identity):
                reasons.append("UNVERIFIED_ATTEMPT_OR_SOURCE_IDENTITY")
                continue
            if row.get("status") not in ("PROPOSAL_QUARANTINED","MODEL_REPLY_REJECTED"):
                reasons.append("UNRESOLVED_OR_UNCONFIRMED_SEND")
                continue
            if row.get("replyConfirmed") is not True or not _raw_proof(
                    state,row.get("modelReplySha256")):
                reasons.append("COMPLETE_ORIGINAL_MODEL_REPLY_NOT_PRESERVED")
                continue
            if row["status"]=="PROPOSAL_QUARANTINED":
                package=state/("quarantine-"+identity+".json")
                if (package.is_symlink() or not package.is_file()
                        or _read(package).get("modelReplySha256")!=row["modelReplySha256"]):
                    reasons.append("QUARANTINED_FILES_MISSING_OR_DIFFERENT")
            repaired, holds, related, repair_sha = _repaired_terminal(state,identity,row)
            urls.update(related)
            if not repaired:
                reasons.extend(holds)
            if not _independent_review_closed(state,identity,row,repair_sha):
                reasons.append("INDEPENDENT_REVIEW_NOT_VERIFIED")
        if len(urls)>1:
            # Separate format-repair conversations have independent chat
            # identities. They require an additional explicitly reviewed
            # restoration path; never archive the original automatically.
            reasons.append("CROSS_CONVERSATION_REPAIR_LINK_ACTIVE")
        previously_archived=_archive_proof(state,url)
        status=ACTIVE if reasons else ARCHIVE
        if previously_archived and not reasons:
            status="ARCHIVED"
            approval=state/("delete-approval-"+sha256(url.encode()).hexdigest()+".json")
            if approval.exists() and not approval.is_symlink():
                decision=_read(approval)
                archived=_read(state/("archive-once-"+sha256(url.encode()).hexdigest()+".json"))
                try:
                    date=datetime.fromisoformat(archived["verifiedAtUtc"])
                    old= date.tzinfo is not None and now-date>=timedelta(days=MIN_DELETE_DAYS)
                except (ValueError,TypeError,KeyError):
                    old=False
                if (old and decision.get("conversationUrl")==url
                        and decision.get("explicitOwnerDeletionApproved") is True
                        and decision.get("approvalScope")=="EXACT_ONE_ARCHIVED_CONVERSATION"
                        and decision.get("archiveReceiptSha256")==sha256(
                            (state/("archive-once-"+sha256(url.encode()).hexdigest()+".json")).read_bytes()
                        ).hexdigest()):
                    status=DELETE
        reports.append({
            "conversationUrl":url,
            "status":status,
            "taskIds":sorted(str(t) for t in distinct_tasks),
            "attemptIdentities":[x for x,_ in items],
            "evidenceVerified":not reasons,
            "holds":sorted(set(reasons)),
            "remoteDeletionPerformed":False,
        })
    return reports


def reconcile(*, state: Path, browser=None, now: datetime|None=None,
              archive_allowed:bool=False) -> dict:
    """Native BSA415 loop calls this; one-shot UI archiving is optional.

    No sidebar/chat-list mutations without all receipt and active-browser
    guards. Even DELETE_ELIGIBLE is only reported; no remote Delete action.
    """
    reports=classify(state,now=now)
    attempted=0
    verified=0
    archive_error=None
    for item in reports:
        if item["status"]!=ARCHIVE or not archive_allowed or browser is None:
            continue
        url=item["conversationUrl"]
        if (not hasattr(browser,"preflight_archive_exact_current_chat")
                or not hasattr(browser,"archive_exact_current_chat_once")):
            continue
        # Never disturb another chat, an active response or a user draft.
        # An exact reviewed chat may be revisited only from the idle,
        # empty BOSLA /project landing using BSA419 source-bound guards.
        receipt_path=state/("archive-once-"+sha256(url.encode()).hexdigest()+".json")
        if receipt_path.exists() or receipt_path.is_symlink():
            continue  # ambiguous prior intent is never revisited/replayed
        try:
            current=browser._url()
            if current!=url:
                # Only a genuinely idle, blank, signed-in project draft may
                # revisit one old reviewed conversation. BSA419's existing
                # source-bound navigation refuses other chats, live replies,
                # unrelated sites and unsent user drafts. Never close tabs.
                clean_project=PROJECT_CHAT.rsplit("/c/",1)[0]+"/project"
                if (current!=clean_project
                        or not hasattr(browser,"ensure_original_repair_conversation")):
                    continue
                browser.ensure_original_repair_conversation(url)
                if browser._url()!=url:
                    raise LifecycleHold("BSA435_SAFE_ARCHIVE_REVISIT_NOT_VERIFIED")
            browser.preflight_archive_exact_current_chat(url)
        except Exception as exc:  # UIA/COM faults must never stop scientific work
            archive_error=str(exc)[:160]
            continue
        receipt_path=state/("archive-once-"+sha256(url.encode()).hexdigest()+".json")
        if receipt_path.exists() or receipt_path.is_symlink():
            continue  # one native Archive click at most, even if uncertain
        intent={
            "schemaVersion":1,"status":"BSA435_ARCHIVE_INTENT_RECORDED",
            "conversationUrl":url,
            "taskIdentities":item["attemptIdentities"],
            "createdAtUtc":datetime.now(timezone.utc).isoformat(),
            "remoteDeletionPerformed":False,"newAcademicAdmissions":0,
            "modelSends":0,
        }
        protocol._atomic_json(receipt_path,intent)
        attempted+=1
        try:
            ok=browser.archive_exact_current_chat_once(url)
        except Exception as exc:  # UIA/COM faults must never stop scientific work
            archive_error=str(exc)[:160]
            continue
        if ok is True:
            intent["status"]="BSA435_ARCHIVE_VERIFIED"
            intent["verifiedAtUtc"]=datetime.now(timezone.utc).isoformat()
            protocol._atomic_json(receipt_path,intent)
            verified+=1
    # Recompute after any verified native Archive action.
    reports=classify(state,now=now) if verified else reports
    report={
        "status":"BSA435_CONVERSATION_LIFECYCLE_RECONCILED",
        "conversations":reports,
        "active":sum(x["status"]==ACTIVE for x in reports),
        "archiveEligible":sum(x["status"]==ARCHIVE for x in reports),
        "archived":sum(x["status"]=="ARCHIVED" for x in reports),
        "deleteEligible":sum(x["status"]==DELETE for x in reports),
        "archiveClicksAttempted":attempted,
        "archiveActionsVerified":verified,
        "remoteDeletionPerformed":False,
        "noCodex":True,"newScheduledTasks":0,
        "academicAcceptanceAdvanced":False,
    }
    if archive_error:report["archiveHold"]=archive_error
    protocol._atomic_json(state/INDEX,report)
    return report
