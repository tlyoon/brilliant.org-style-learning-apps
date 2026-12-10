"""BSA419: autonomously follow up an INVALID browser code proposal.

The original once-only model request and academic source signatures stay
immutable. A separate format repair is journaled and quarantined; generated
code NEVER certifies scientific correctness.
"""
from __future__ import annotations

from hashlib import sha256
from datetime import datetime, timezone
from pathlib import Path
import json
import re

from app_generator.runtime import v3_noncodex_browser_science_worker as protocol
from app_generator.runtime import v3_noncodex_existing_chrome_uia as trusted_uia

KIND="BOSLA_FORMAT_REPAIR_V1"
MAX_BYTES=125_000
PROJECT="https://chatgpt.com/g/g-p-6aaa9eee1a2c81918790af188ada29cf-brilliant-style-learning-app-development/c/"
SHA64=re.compile(r"^[a-f0-9]{64}$")
FILE_HEADER=re.compile(
    r"(?m)^BOSLA_FILE_BEGIN\s+(app_generator/validation/[a-zA-Z0-9_]+\.py|tests/[a-zA-Z0-9_]+\.py)\s*\n")
ENDING=re.compile(r"(?m)^BOSLA_FILE_END\s*$")
MODEL_PATH=re.compile(r'"path"\s*:\s*"([^"]+)"')


def digest(data:str)->str:
    return sha256(data.encode("utf8")).hexdigest()


def original_reply_path(state:Path,expected_sha:str)->Path:
    if not SHA64.fullmatch(expected_sha) or not state.is_dir() or state.is_symlink():
        raise protocol.AuthorHold("BSA419_INVALID_ORIGINAL_MODEL_HASH")
    hits=[]
    for path in state.glob("raw-unreviewed-*.txt"):
        if path.is_symlink() or not path.is_file() or path.stat().st_size>MAX_BYTES:
            raise protocol.AuthorHold("BSA419_UNSAFE_MODEL_ARCHIVE")
        if sha256(path.read_bytes()).hexdigest()==expected_sha:
            hits.append(path)
    if len(hits)!=1:
        raise protocol.AuthorHold("BSA419_ORIGINAL_MODEL_RESPONSE_NOT_UNIQUE")
    return hits[0]


def source_paths(raw:str)->tuple[str,...]:
    if not 100<len(raw.encode("utf8"))<=MAX_BYTES:
        raise protocol.AuthorHold("BSA419_INVALID_ORIGINAL_RESPONSE")
    paths=MODEL_PATH.findall(raw)
    if not 2<=len(paths)<=6 or len(paths)!=len(set(paths)):
        raise protocol.AuthorHold("BSA419_MISSING_UNIQUE_MODEL_FILE_PATHS")
    if any(not (x.startswith("app_generator/validation/bsa415_")
                 or x.startswith("tests/test_bsa415_")) or
           not x.endswith(".py") for x in paths):
        raise protocol.AuthorHold("BSA419_UNSAFE_MODEL_PATH")
    if not any(x.startswith("app_generator/validation/") for x in paths):
        raise protocol.AuthorHold("BSA419_MISSING_SCIENTIFIC_PROOF")
    if not any(x.startswith("tests/") for x in paths):
        raise protocol.AuthorHold("BSA419_MISSING_ADVERSARIAL_TESTS")
    return tuple(paths)


def repair_id(original:protocol.SourceBoundJob,raw_sha:str)->str:
    if not SHA64.fullmatch(raw_sha):
        raise protocol.AuthorHold("BSA419_INVALID_RAW_RESPONSE_SHA")
    return digest(KIND+":"+original.identity+":"+raw_sha)


def repair_path(state:Path,key:str)->Path:
    if not SHA64.fullmatch(key):
        raise protocol.AuthorHold("BSA419_INVALID_REPAIR_ID")
    return state/("format-repair-"+key+".json")


def repair_prompt(original:protocol.SourceBoundJob,raw_sha:str,
                  paths:tuple[str,...],raw_context:str|None=None)->str:
    header=(
       "You are REPAIRING a previously generated source-bound A106 code answer. "
       "The prior output is provided below when in a fresh chat; it was malformed JSON and "
       "also contained Python indentation and syntax errors. The original "
       "response SHA256 is "+raw_sha+". Do not repeat the original response "
       "as JSON. Instead, rewrite complete, VALID, correctly indented Python "
       "files with exact BOSLA_FILE_BEGIN and BOSLA_FILE_END delimiters. Exact original task "+original.task_id+
       ", original instructor Serway 9.1 SHA256 "+original.source_sha+
       ", candidate SHA256 "+original.candidate_sha+
       ". Keep English-Malay-Chinese semantic meaning and incorrect-option "
       "adversarial checks where supported. Do not claim that a source PDF "
       "was independently authenticated; a separate reviewer must verify it. "
       "No Codex, subprocess, shells, network calls, external APIs, OS access "
       "or GitHub claims. Your code is an UNTRUSTED proposal, not an academic "
       "proof or signature. Return ONLY these FILE blocks, in precisely this "
       "order, with no explanation, JSON, omitted lines, or ellipses:\n"
    )
    prompt=header+"".join(
        "BOSLA_FILE_BEGIN "+name+"\n"
        "<COMPLETE VALID PYTHON SOURCE>\nBOSLA_FILE_END\n"
        for name in paths
    )
    if raw_context is not None:
        if not 100<len(raw_context.encode("utf8"))<=MAX_BYTES:
            raise protocol.AuthorHold("BSA419_BAD_CONTEXT_BYTES")
        prompt+="\nUNTRUSTED_PREVIOUS_MODEL_OUTPUT_START\n"+raw_context
        prompt+="\nUNTRUSTED_PREVIOUS_MODEL_OUTPUT_END\n"
    if len(prompt.encode("utf8"))>=12_000:
        raise protocol.AuthorHold("BSA419_REPAIR_PROMPT_TOO_LONG")
    return prompt


def extract_repaired_files(reply:str,*,original:protocol.SourceBoundJob,
                           expected_paths:tuple[str,...],
                           repo:Path)->tuple[list[dict],str]:
    if not isinstance(reply,str) or not 40<len(reply.encode("utf8"))<=MAX_BYTES:
        raise protocol.AuthorHold("BSA419_INVALID_REPAIR_REPLY_SIZE")
    body=reply.strip()
    headers=list(FILE_HEADER.finditer(body))
    if len(headers)!=len(expected_paths):
        raise protocol.AuthorHold("BSA419_INCOMPLETE_REPAIR_FILES")
    if body[:headers[0].start()].strip():
        raise protocol.AuthorHold("BSA419_REPAIR_REPLY_HAS_PREAMBLE")
    items=[]
    for i,match in enumerate(headers):
        name=match.group(1)
        if name!=expected_paths[i]:
            raise protocol.AuthorHold("BSA419_REPAIR_FILE_PATH_MISMATCH")
        until=headers[i+1].start() if i+1<len(headers) else len(body)
        fragment=body[match.end():until]
        ends=list(ENDING.finditer(fragment))
        if len(ends)!=1 or fragment[ends[0].end():].strip():
            raise protocol.AuthorHold("BSA419_REPAIR_FENCE_UNCLOSED")
        code=fragment[:ends[0].start()]+"\n"
        items.append({"path":name,"content":code})
    obj={
      "kind":"BOSLA_CODE_PROPOSAL",
      "taskId":original.task_id,
      "baseHead":original.base_head,
      "sourceSha256":original.source_sha,
      "files":items,
    }
    files,_=protocol.parse_untrusted_proposal(
        json.dumps(obj,ensure_ascii=True),original,repo)
    return files,digest(body)


def create_repair_intent(state:Path,*,original:protocol.SourceBoundJob,
                         prior:dict,prompt:str,key:str,
                         mode:str="original_chat")->dict:
    path=repair_path(state,key)
    if path.exists() or path.is_symlink():
        raise protocol.AuthorHold("BSA419_REPAIR_SEND_ALREADY_ATTEMPTED")
    raw_sha=prior.get("modelReplySha256")
    if prior.get("status")!="MODEL_REPLY_REJECTED" or key!=repair_id(original,raw_sha):
        raise protocol.AuthorHold("BSA419_UNVERIFIED_ORIGINAL_REJECTION")
    url=prior.get("conversationUrl")
    if not trusted_uia._trusted_project_chat(url) or len(url)>350:
        raise protocol.AuthorHold("BSA419_UNVERIFIED_ORIGINAL_CONVERSATION")
    if mode not in ("original_chat","fresh_project"):
        raise protocol.AuthorHold("BSA419_UNAUTHORIZED_REPAIR_MODE")
    record={
       "schemaVersion":1,"phase":KIND,
       "repairMode":mode,
       "repairIdentity":key,"originalIdentity":original.identity,
       "originalJob":original.as_dict(),
       "originalReplySha256":raw_sha,"originalConversationUrl":url,
       "promptSha256":digest(prompt),
       "status":"REPAIR_SEND_INTENT_DURABLY_RECORDED",
       "createdAtUtc":datetime.now(timezone.utc).isoformat(),
       "possibleSend":True,"replyConfirmed":False,
       "scientificAcceptanceAdvanced":False,"newScheduledTasks":0,
       "paidApiCalls":0,"noCodex":True,"publicationAuthorized":False,
    }
    protocol._atomic_json(path,record)
    return record


def record_repair_reply(state:Path,*,original:protocol.SourceBoundJob,
                        key:str,reply:str|None,paths:tuple[str,...],
                        repo:Path,live_url:str|None)->dict:
    dest=repair_path(state,key)
    prior=protocol._read_json(dest)
    if (prior.get("repairIdentity")!=key or
        prior.get("originalIdentity")!=original.identity or
        key!=repair_id(original,prior.get("originalReplySha256")) or
        prior.get("status") not in
        ("REPAIR_SEND_INTENT_DURABLY_RECORDED","REPAIR_OUTCOME_UNCERTAIN")):
        raise protocol.AuthorHold("BSA419_IMMUTABLE_REPAIR_JOURNAL_VIOLATED")
    mode=prior.get("repairMode","original_chat")
    if live_url:
        allowed=(live_url==prior.get("originalConversationUrl")
                 if mode=="original_chat"
                 else (trusted_uia._trusted_project_chat(live_url)
                       or (reply is None and trusted_uia._trusted_project_draft(live_url)))
                      and len(live_url)<=350)
        if not allowed:
            raise protocol.AuthorHold("BSA419_REPAIR_BROWSER_CONVERSATION_CHANGED")
    result={**prior}
    if live_url and mode=="fresh_project":
        previous=result.get("repairConversationUrl")
        if previous and previous!=live_url and "/c/" in previous:
            raise protocol.AuthorHold("BSA419_REPAIR_CONVERSATION_REBIND_DENIED")
        result["repairConversationUrl"]=live_url
    if reply is None:
        result.update(status="REPAIR_OUTCOME_UNCERTAIN",replyConfirmed=False)
    else:
        # BSA435: retain exact repair response even when parsing succeeds.
        # Archive only model bytes, not browser cookies or chat credentials.
        protocol.archive_untrusted_rejected_reply(state, reply)
        result.update(replyConfirmed=True,replySha256=digest(reply))
        try:
            files,_=extract_repaired_files(
                reply,original=original,expected_paths=paths,repo=repo)
        except protocol.AuthorHold as exc:
            result.update(status="REPAIR_MODEL_CODE_REJECTED",errorCode=str(exc))
        else:
            package={
                "status":"QUARANTINED_UNTRUSTED_FORMAT_REPAIR",
                "originalJob":original.as_dict(),
                "originalIdentity":original.identity,
                "repairIdentity":key,"replySha256":result["replySha256"],
                "files":files,
                "independentSourceVerified":False,
                "scientificAcceptanceAdvanced":False,
                "productionCodeIntegrated":False,
                "publicationAuthorized":False,
            }
            quarantined=state/("quarantine-repair-"+key+".json")
            if quarantined.exists() or quarantined.is_symlink():
                if protocol._read_json(quarantined)!=package:
                    raise protocol.AuthorHold("BSA419_REPAIR_QUARANTINE_CHANGED")
            else:
                protocol._atomic_json(quarantined,package)
            result.update(status="REPAIR_CODE_QUARANTINED",filesQuarantined=len(files))
    protocol._atomic_json(dest,result)
    return result


def drive_repair_cycle(*,state:Path,current:protocol.SourceBoundJob,
                       browser,source_repo:Path,send:bool)->dict:
    """BSA419 continuation action from BSA415 normal native loop.

    Reopens old rejected request across maintenance Git merges, keeps exact
    original Chrome conversation and starts at most one separate repair Send.
    This never updates signed scientific acceptance or production Git.
    """
    original=protocol.original_unfinished_attempt(state,current)
    if original is None:
        raise protocol.AuthorHold("BSA419_ORIGINAL_SEND_NOT_FOUND")
    prior=protocol._read_json(protocol.attempt_path(state,original))
    if prior.get("status")!="MODEL_REPLY_REJECTED":
        raise protocol.AuthorHold("BSA419_ORIGINAL_REPLY_NOT_REJECTED")
    if prior.get("jobIdentity")!=original.identity:
        raise protocol.AuthorHold("BSA419_PREVIOUS_JOURNAL_TAMPERED")
    sha=prior.get("modelReplySha256")
    raw=original_reply_path(state,sha).read_text(encoding="utf8")
    paths=source_paths(raw)
    key=repair_id(original,sha)
    url=prior.get("conversationUrl")
    result={
        "academicAcceptanceAdvanced":False,"codeMergedIntoMain":False,
        "independentlySignedBefore":current.signed_count,
        "taskId":current.task_id,"baseMain":current.base_head,
        "originalSendBaseHead":original.base_head,
        "repairIdentity":key,"noCodex":True,
        "newScheduledTasks":0,"paidApiCalls":0,
        "publicationAuthorized":False,
    }
    # Only verified one-tab existing Chrome, not separate login-blocked profile.
    if not hasattr(browser,"candidate_format_repair"):
        return {**result,"status":"BSA419_EXISTING_AUTHENTICATED_CHROME_REQUIRED"}
    browser.attach()
    # Reuse the original model conversation when reachable. ChatGPT may
    # redirect deep links to its home page after session refresh; in that
    # case a new ONE-TAB project page can safely repair by including the
    # original archived raw answer in the new (distinct) prompt.
    live_url=browser._url()
    journal=repair_path(state,key)
    if journal.is_file() or journal.is_symlink():
        prior_repair=protocol._read_json(journal)
        mode=prior_repair.get("repairMode","original_chat")
    else:
        prior_repair=None
        mode=("original_chat" if live_url==url else
              "fresh_project" if trusted_uia._trusted_project_draft(live_url) else None)
    allowed=(live_url==url if mode=="original_chat" else
             (trusted_uia._trusted_project_chat(live_url) or trusted_uia._trusted_project_draft(live_url))
             if mode=="fresh_project" else False)
    if not browser._auth().authenticated or not allowed:
        return {**result,"status":"BSA419_AUTHENTICATED_ORIGINAL_CHAT_REQUIRED"}
    result["repairMode"]=mode
    # BSA428: the real one-tab Chrome adapter must distinguish a completed
    # NEW repair reply from the old malformed original assistant message.
    # No fallback on an unverifiable mode or earlier assistant response.
    if hasattr(browser, "set_repair_mode"):
        browser.set_repair_mode(mode)
    if prior_repair is not None:
        if (prior_repair.get("repairIdentity")!=key
                or prior_repair.get("originalIdentity")!=original.identity
                or prior_repair.get("originalConversationUrl")!=url):
            raise protocol.AuthorHold("BSA419_POSSIBLE_PREVIOUS_REPAIR_TAMPERED")
        if prior_repair.get("status") in (
            "REPAIR_CODE_QUARANTINED","REPAIR_MODEL_CODE_REJECTED"):
            return {**result,"status":"BSA419_"+prior_repair["status"],
                    "replyConfirmed":True,"noDuplicateSend":True}
        model_reply=browser.candidate_format_repair()
        finish=record_repair_reply(state,original=original,key=key,
                                   reply=model_reply,paths=paths,
                                   repo=source_repo,live_url=browser._url())
        return {**result,"status":"BSA419_"+finish["status"],
                "replyConfirmed":finish["replyConfirmed"],
                "noDuplicateSend":True}
    if not send:
        return {**result,"status":"BSA419_AUTHENTICATED_FORMAT_REPAIR_READY",
                "sendAttempted":False}
    # BSA441: real Dell-115 held indefinitely when an old rejected 16-kB
    # model reply was to be included in a new, separately authenticated chat.
    # Do not truncate source evidence, pretend a repair was attempted, or
    # write an ambiguous-send intent. Only THIS exact pre-Send size hold may
    # permit a different, independently verified academic work lane.
    try:
        prompt=repair_prompt(
            original,sha,paths,raw_context=(raw if mode=="fresh_project" else None))
    except protocol.AuthorHold as exc:
        if mode!="fresh_project" or str(exc)!="BSA419_REPAIR_PROMPT_TOO_LONG":
            raise
        return {**result,
            "status":"BSA441_OVERSIZED_FRESH_REPAIR_DEFERRED_NO_SEND",
            "technicalHold":str(exc),
            "originalReplySha256":sha,
            "repairIdentity":key,
            "replyConfirmed":False,"sendAttempted":False,
            "originalReplyPreserved":True,"noDuplicateSend":True,
            "independentReviewStillRequired":True}
    # Complete composer/button preflight BEFORE journal, to avoid false Send.
    browser.prepare_send(
        key,prompt,continue_url=(url if mode=="original_chat" else None))
    create_repair_intent(
        state,original=original,prior=prior,prompt=prompt,key=key,mode=mode)
    try:
        model_reply,actual_url=browser.send_once(
            key,prompt,journal_written=True,wait_seconds=45,
            reply_kind="format_repair")
    except protocol.AuthorHold:
        # After write-ahead intent, a click failure is ambiguous. Do not
        # create another repair identity or blindly click again.
        finish=record_repair_reply(
            state,original=original,key=key,reply=None,
            paths=paths,repo=source_repo,
            live_url=(url if mode=="original_chat" else browser._url()))
        return {**result,"status":"BSA419_"+finish["status"],
                "sendAttempted":True,"noDuplicateSend":True}
    finish=record_repair_reply(
        state,original=original,key=key,reply=model_reply,paths=paths,
        repo=source_repo,live_url=actual_url)
    return {**result,"status":"BSA419_"+finish["status"],
            "replyConfirmed":finish["replyConfirmed"],
            "sendAttempted":True,"noDuplicateSend":True}
