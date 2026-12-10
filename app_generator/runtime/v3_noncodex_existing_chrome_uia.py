"""BSA416: reuse a real existing signed-in Chrome session via Windows UIA.

No cloned profile, debugging port, cookies, browser login, credential access,
Chrome restart or model APIs. The operator-approved Chrome window is isolated
by an exact HWND and user-owned Chrome PID. Only a new one-tab BOSLA project
window may be used. Existing user conversations/tabs remain untouched.
"""
from __future__ import annotations
from hashlib import sha256
import json
import re
import time

from app_generator.runtime.v3_noncodex_browser_adapter import BrowserAuth
from app_generator.runtime import v3_noncodex_browser_science_worker as protocol

PROJECT="g-p-6aaa9eee1a2c81918790af188ada29cf-brilliant-style-learning-app-development"
PROJECT_URL="https://chatgpt.com/g/"+PROJECT
# The live ChatGPT router also emits this exact, slugless project-ID URL.
# Only these two pinned spellings of the SAME project ID are trusted.
PROJECT_ID="g-p-6aaa9eee1a2c81918790af188ada29cf"
PROJECT_ID_URL="https://chatgpt.com/g/"+PROJECT_ID
TRUSTED_PROJECT_BASES=(PROJECT_URL,PROJECT_ID_URL)


def _trusted_project_url(url: str)->bool:
    return isinstance(url,str) and any(
        url==base or url.startswith(base+"/") for base in TRUSTED_PROJECT_BASES)


def _trusted_project_chat(url: str)->bool:
    return isinstance(url,str) and any(
        url.startswith(base+"/c/") and
        re.fullmatch(r"[A-Za-z0-9_-]{1,100}",url[len(base)+3:]) is not None
        for base in TRUSTED_PROJECT_BASES)


def _trusted_project_draft(url: str)->bool:
    return isinstance(url,str) and url in {
        base+"/project" for base in TRUSTED_PROJECT_BASES}


SEND_MARKER="BOSLA_CODE_PROPOSAL"
_MAX_REPLY=125_000


class ExistingChromeUIABrowser:
    """Exactly one signed-in browser window, no additional Chrome process."""

    def __init__(self, *, hwnd: int, expected_pid: int,
                 window_factory=None, sleeper=time.sleep, monotonic=time.monotonic):
        if type(hwnd) is not int or hwnd <= 0 or type(expected_pid) is not int or expected_pid <= 0:
            raise protocol.AuthorHold("BSA416_EXACT_EXISTING_CHROME_HWND_PID_REQUIRED")
        self.hwnd=hwnd
        self.expected_pid=expected_pid
        self._factory=window_factory
        self._sleeper=sleeper
        self._monotonic=monotonic
        self._win=None
        self._prepared=None
        self._current_job=None
        self._repair_mode=None  # BSA428: source-bound mode set only by repair controller

    def attach(self):
        if self._win is None:
            if self._factory is not None:
                self._win=self._factory(self.hwnd)
            else:
                # UIA dependency is Windows only. Linux CI exercises mocks.
                try:
                    from pywinauto import Desktop
                    self._win=Desktop(backend="uia").window(handle=self.hwnd)
                except Exception as exc:
                    raise protocol.AuthorHold("BSA416_EXISTING_CHROME_UIA_UNAVAILABLE") from exc
        self._verify_window()
        return self._win

    def _verify_window(self):
        try:
            w=self._win
            if (w is None or not w.is_visible()
                    or w.element_info.process_id!=self.expected_pid
                    or "Chrome" not in w.window_text()):
                raise protocol.AuthorHold("BSA416_CHROME_WINDOW_IDENTITY_CHANGED")
            tabs=[t for t in w.descendants(control_type="TabItem")
                  if (t.element_info.class_name or "")=="Tab"]
            if len(tabs)!=1:
                raise protocol.AuthorHold("BSA416_REFUSE_SHARED_MULTI_TAB_BROWSER_WINDOW")
        except protocol.AuthorHold:
            raise
        except Exception as exc:
            raise protocol.AuthorHold("BSA416_BROWSER_WINDOW_LOST") from exc

    def _url(self)->str:
        self._verify_window()
        edit=[e for e in self._win.descendants(control_type="Edit")
              if "OmniboxViewViews" in (e.element_info.class_name or "")]
        if len(edit)!=1:
            raise protocol.AuthorHold("BSA416_CURRENT_URL_NOT_VERIFIABLE")
        raw=edit[0].window_text().strip()
        if raw.startswith("https://"):
            url=raw
        else:
            url="https://"+raw
        if (not url.startswith("https://chatgpt.com/")
                or len(url)>350 or "@" in raw.split("/",1)[0]):
            raise protocol.AuthorHold("BSA416_BROWSER_ORIGIN_CHANGED")
        return url

    def ensure_original_repair_conversation(self, target: str)->bool:
        """Restore only the automation-owned 1-tab Chrome from safe landing.

        A dedicated Chrome tab can unexpectedly return to chatgpt.com after a
        browser refresh. Never navigate from a different conversation, other
        site, active generation, or a nonempty user draft.
        """
        self.attach()
        if (not _trusted_project_chat(target) or len(target)>350):
            raise protocol.AuthorHold("BSA419_UNTRUSTED_REPAIR_NAVIGATION_TARGET")
        bar=[e for e in self._items("Edit") if
             "OmniboxViewViews" in (e.element_info.class_name or "")]
        if len(bar)!=1:
            raise protocol.AuthorHold("BSA419_NO_EXACT_BROWSER_ADDRESS_BAR")
        raw=bar[0].window_text().strip()
        current=raw if raw.startswith("https://") else "https://"+raw
        if current==target:
            return False
        allowed={
            "https://chatgpt.com",
            "https://chatgpt.com/",
            "https://chatgpt.com/g/"+PROJECT,
            "https://chatgpt.com/g/"+PROJECT+"/project",
            PROJECT_ID_URL,
            PROJECT_ID_URL+"/project",
        }
        if current not in allowed:
            raise protocol.AuthorHold("BSA419_NO_NAVIGATION_FROM_UNRELATED_CHAT")
        buttons=[x.window_text().strip() for x in self._items("Button")]
        if ("Open profile menu" not in buttons
                or any(x.lower() in ("log in","sign in","stop generating")
                       for x in buttons)):
            raise protocol.AuthorHold("BSA419_EXISTING_ACCOUNT_NOT_SAFE_TO_NAVIGATE")
        composer=self._composer()
        if composer.window_text().strip():
            raise protocol.AuthorHold("BSA419_UNSENT_USER_DRAFT_MUST_BE_PRESERVED")
        try:
            from pywinauto.keyboard import send_keys
            bar[0].set_focus()
            bar[0].set_edit_text(target)
            send_keys("{ENTER}")
            self._sleeper(2)
        except Exception as exc:
            raise protocol.AuthorHold("BSA419_REPAIR_NAVIGATION_FAILED") from exc
        if self._url()!=target:
            raise protocol.AuthorHold("BSA419_REPAIR_TARGET_NOT_CONFIRMED")
        if not self._auth().authenticated:
            raise protocol.AuthorHold("BSA419_RESTORED_BROWSER_NOT_AUTHENTICATED")
        return True

    def _project_is_current(self)->bool:
        url=self._url()
        return _trusted_project_url(url)

    def _items(self,kind):
        return self._win.descendants(control_type=kind)

    def _composer(self):
        controls=[e for e in self._items("Edit")
                  if "ProseMirror" in (e.element_info.class_name or "")
                  and e.is_enabled()]
        if len(controls)!=1:
            raise protocol.AuthorHold("BSA416_CHAT_COMPOSER_NOT_UNIQUE")
        return controls[0]

    def clear_exact_worker_owned_repair_draft(
            self, *, conversation_url: str, repair_prompt: str,
            journal_prompt_sha256: str) -> bool:
        """BSA432: clear ONLY an exact stale BOSLA worker draft, never Send.

        An uncertain BSA419 one-time repair may leave its *own* prompt in the
        ProseMirror composer. Its immutable intent remains uncertain and is
        NEVER retried. Clear the exact known model-owned draft only when its
        journaled SHA, normalized full text, old chat identity, single owner
        Chrome window and no-generation guards all agree. A different draft
        is user-owned and must not be modified.
        """
        self.attach()
        if (not isinstance(repair_prompt,str) or
                not 100<len(repair_prompt.encode("utf8"))<12_000 or
                sha256(repair_prompt.encode("utf8")).hexdigest()
                    != journal_prompt_sha256):
            raise protocol.AuthorHold("BSA432_UNVERIFIED_WORKER_PROMPT_SHA")
        if (not isinstance(conversation_url,str)
                or not _trusted_project_chat(conversation_url)
                or self._url()!=conversation_url
                or not self._auth().authenticated):
            raise protocol.AuthorHold("BSA432_REPAIR_BROWSER_IDENTITY_CHANGED")
        names=[b.window_text().strip().casefold()
               for b in self._items("Button")]
        if any(x in ("stop generating","stop response","stop") for x in names):
            raise protocol.AuthorHold("BSA432_ACTIVE_REPAIR_MUST_NOT_BE_INTERRUPTED")
        editor=self._composer()
        normalize=lambda v:v.replace("\r\n","\n").strip()
        original=editor.window_text()
        if not normalize(original):
            return False
        if normalize(original)!=normalize(repair_prompt):
            raise protocol.AuthorHold("BSA432_UNSENT_USER_DRAFT_PRESERVED")
        try:
            editor.set_edit_text("")
            for _ in range(20):
                if not normalize(self._composer().window_text()):
                    return True
                self._sleeper(0.15)
        except protocol.AuthorHold:
            raise
        except Exception as exc:
            raise protocol.AuthorHold("BSA432_EXACT_WORKER_DRAFT_CLEAR_FAILED") from exc
        raise protocol.AuthorHold("BSA432_WORKER_DRAFT_NOT_CLEARED")

    def _auth(self)->BrowserAuth:
        self.attach()
        buttons=[b.window_text().strip() for b in self._items("Button")]
        login=any(x.lower() in ("log in","login","sign in") for x in buttons)
        account=any(x=="Open profile menu" for x in buttons)
        try:
            composer=self._composer()
            ready=composer.is_enabled()
        except protocol.AuthorHold:
            ready=False
        return BrowserAuth(
            authenticated=bool(account and not login and ready and self._project_is_current()),
            visible_login=login,account_control=account,
            composer_ready=ready,
        )

    def _archive_menu_button_for_current_chat(self):
        """BSA435: fail closed if Chrome does not expose a unique CHAT menu.

        A generic browser/side-panel "More" is deliberately insufficient;
        we must not archive an unrelated project chat or user tab.
        """
        names={"chat options","conversation options",
               "more options for this chat","more options for conversation"}
        choices=[e for e in self._items("Button")
                 if e.window_text().strip().casefold() in names]
        if len(choices)!=1:
            raise protocol.AuthorHold("BSA435_EXACT_CHAT_ARCHIVE_MENU_UNVERIFIED")
        return choices[0]

    def preflight_archive_exact_current_chat(self, target: str)->None:
        """Only the currently visible, signed-in, idle, one-tab BOSLA chat."""
        self.attach()
        if (not isinstance(target,str)
                or not _trusted_project_chat(target)
                or self._url()!=target
                or not self._auth().authenticated):
            raise protocol.AuthorHold("BSA435_ARCHIVE_WRONG_OR_UNAUTHENTICATED_CHAT")
        if self._composer().window_text().strip():
            raise protocol.AuthorHold("BSA435_UNSENT_DRAFT_MUST_NOT_BE_ARCHIVED")
        names=[e.window_text().strip().casefold()
               for e in self._items("Button")]
        if any(n in ("stop","stop generating","stop response") for n in names):
            raise protocol.AuthorHold("BSA435_ACTIVE_MODEL_GENERATION_MUST_FINISH")
        self._archive_menu_button_for_current_chat()

    def archive_exact_current_chat_once(self,target: str)->bool:
        """BSA435: one real UIA Archive, never Delete; caller journals first.

        The exact chat menu and Archive option are independently verified.
        If a click outcome is ambiguous, report an explicit HOLD; the
        caller's durable intent prevents another click.
        """
        self.preflight_archive_exact_current_chat(target)
        try:
            self._archive_menu_button_for_current_chat().click_input()
            self._sleeper(0.3)
            options=[e for kind in ("MenuItem","Button")
                     for e in self._items(kind)
                     if e.window_text().strip().casefold() in
                        ("archive","archive chat","archive conversation")]
            if len(options)!=1:
                raise protocol.AuthorHold("BSA435_EXACT_ARCHIVE_MENU_ITEM_UNVERIFIED")
            options[0].click_input()
        except protocol.AuthorHold:
            raise
        except Exception as exc:
            raise protocol.AuthorHold("BSA435_ARCHIVE_CLICK_OUTCOME_UNCERTAIN") from exc
        for _ in range(12):
            self._sleeper(0.3)
            try:
                url=self._url()
                notices=[e.window_text().strip().casefold()
                         for e in self._items("Text")]
                confirmed=any(n in ("chat archived","conversation archived",
                                    "archived chat","chat moved to archive")
                              for n in notices)
                if url!=target and confirmed:
                    return True
            except protocol.AuthorHold:
                # The navigation might be mid-flight. No automatic re-click.
                continue
        raise protocol.AuthorHold("BSA435_ARCHIVE_OUTCOME_UNCERTAIN_NO_RETRY")

    def _verified_new_project_draft(self, previous_url: str)->bool:
        """Check a truly empty, signed-in, single-tab project draft.

        A redirect URL alone is never proof of a loaded composer. The
        original chat can linger in UIA during SPA or full-page transitions.
        """
        self.attach()  # also reverify the exact original HWND/PID/single tab
        current=self._url()
        if current==previous_url:
            return False
        if not _trusted_project_draft(current):
            raise protocol.AuthorHold("BSA430_NEW_CHAT_UNTRUSTED_DESTINATION")
        if not self._auth().authenticated:
            return False  # page still loading: keep original Send untouched
        labels=[b.window_text().strip().casefold() for b in self._items("Button")]
        if any(s in ("stop generating", "stop response", "stop") for s in labels):
            return False
        if any(t.window_text().strip()=="ChatGPT said:"
               for t in self._items("Text")):
            return False
        try:
            if self._composer().window_text().strip():
                raise protocol.AuthorHold("BSA430_NEW_CHAT_UNSENT_USER_DRAFT")
        except protocol.AuthorHold as exc:
            if str(exc)=="BSA430_NEW_CHAT_UNSENT_USER_DRAFT":
                raise
            return False
        return True

    def _navigate_pinned_project_draft(self, original_url: str)->None:
        """BSA430 fallback after a real clicked New-chat failed to navigate.

        Only one verified automation-owned previous /c/ chat is eligible.
        Does not Send a model request or create another browser tab/profile.
        """
        self.attach()
        if (self._url()!=original_url or
                not _trusted_project_chat(original_url)
                or not self._auth().authenticated):
            raise protocol.AuthorHold("BSA430_FALLBACK_ORIGINAL_CHAT_CHANGED")
        buttons=[b.window_text().strip().casefold() for b in self._items("Button")]
        if any(s in ("stop generating", "stop response", "stop",
                     "log in", "sign in") for s in buttons):
            raise protocol.AuthorHold("BSA430_FALLBACK_ACTIVE_OR_UNAUTHENTICATED")
        if self._composer().window_text().strip():
            raise protocol.AuthorHold("BSA430_FALLBACK_USER_DRAFT_PRESERVED")
        bar=[e for e in self._items("Edit") if
             "OmniboxViewViews" in (e.element_info.class_name or "")]
        if len(bar)!=1 or self._url()!=original_url:
            raise protocol.AuthorHold("BSA430_FALLBACK_OMNIBOX_NOT_EXACT")
        try:
            from pywinauto.keyboard import send_keys
            bar[0].set_focus()
            bar[0].set_edit_text(PROJECT_URL+"/project")
            send_keys("{ENTER}")
        except Exception as exc:
            raise protocol.AuthorHold("BSA430_FALLBACK_CHROME_NAVIGATION_FAILED") from exc

    def _new_project_chat(self):
        """Click first; if it fails, safely navigate exact pinned project home.

        The original UIA New-chat button sometimes does not change the /c/
        route. BSA429 correctly blocked this. Direct verified address-bar
        navigation has been reproduced on the real dedicated Dell Chrome.
        No response or Send from the old conversation may carry forward.
        """
        self.attach()
        prior_url=self._url()
        if not _trusted_project_chat(prior_url):
            raise protocol.AuthorHold("BSA429_NEW_CHAT_PREDECESSOR_NOT_VERIFIED")
        buttons=[b for b in self._items("Button") if b.window_text().strip() ==
                 "New chat in Brilliant style learning app development"]
        if len(buttons)!=1 or not buttons[0].is_enabled():
            raise protocol.AuthorHold("BSA416_PROJECT_NEW_CHAT_BUTTON_MISSING")
        labels=[b.window_text().strip().casefold() for b in self._items("Button")]
        if any(s in ("stop generating", "stop response", "stop") for s in labels):
            raise protocol.AuthorHold("BSA429_NEW_CHAT_PREVIOUS_REPLY_STILL_GENERATING")
        if self._composer().window_text().strip():
            raise protocol.AuthorHold("BSA429_NEW_CHAT_UNSENT_USER_DRAFT")
        buttons[0].click_input()
        for _ in range(24):
            self._sleeper(0.25)
            if self._verified_new_project_draft(prior_url):
                return
        if self._url()==prior_url:
            # Proven same /c/ after the actual New-chat click: recover in
            # same dedicated tab only. Never retry the model Send.
            self._navigate_pinned_project_draft(prior_url)
        for _ in range(40):
            self._sleeper(0.5)
            if self._verified_new_project_draft(prior_url):
                return
        raise protocol.AuthorHold("BSA430_VERIFIED_PROJECT_DRAFT_UNAVAILABLE")

    def check_ready(self, job_identity: str)->BrowserAuth:
        self.attach()
        if not re.fullmatch(r"[0-9a-f]{64}",job_identity):
            raise protocol.AuthorHold("BSA416_INVALID_TASK_IDENTITY")
        auth=self._auth()
        if not auth.authenticated:
            return auth
        if "/c/" in self._url():
            # Distinct new task after independently signed predecessor;
            # don't accidentally append to an old user's conversation.
            self._new_project_chat()
            auth=self._auth()
        return auth

    def prepare_send(self, job_identity: str, prompt: str,
                     *, continue_url: str | None = None)->None:
        self.attach()
        if not self._auth().authenticated:
            raise protocol.AuthorHold("BSA416_AUTHENTICATION_OR_PROJECT_CHANGED")
        if continue_url is not None:
            # A format repair must continue EXACTLY the old A106 conversation.
            # Never append to any other private ChatGPT conversation.
            if (not _trusted_project_chat(continue_url)
                    or self._url()!=continue_url):
                raise protocol.AuthorHold("BSA419_REPAIR_CONVERSATION_NOT_ORIGINAL")
        else:
            if "/c/" in self._url():
                self._new_project_chat()
            # Only an EMPTY newly opened project draft can receive a distinct
            # scientific source task; a completed prior assistant is not
            # evidence that a new task conversation was created.
            if ("/c/" in self._url() or
                    any(t.window_text().strip()=="ChatGPT said:"
                        for t in self._items("Text"))):
                raise protocol.AuthorHold("BSA429_SOURCE_TASK_CHAT_NOT_FRESH")
            labels=[b.window_text().strip().casefold()
                    for b in self._items("Button")]
            if any(s in ("stop generating", "stop response", "stop")
                   for s in labels):
                raise protocol.AuthorHold("BSA429_PRE_SEND_REPLY_STILL_GENERATING")
            if self._composer().window_text().strip():
                raise protocol.AuthorHold("BSA429_SOURCE_TASK_UNSENT_DRAFT")
        if (not isinstance(prompt,str)
                or not 10<len(prompt.encode("utf8"))<12_000):
            raise protocol.AuthorHold("BSA416_INVALID_MODEL_PROMPT_SIZE")
        try:
            control=self._composer()
            # UIA ValuePattern works on the authenticated ProseMirror editor;
            # unlike clipboard paste it does not overwrite user clipboard.
            control.set_edit_text(prompt)
            # Chrome's accessibility ValuePattern can report the previous
            # value for a short interval after writing a long ProseMirror
            # draft. A synchronous equality test falsely rejected real
            # 3-kB prompts. Observe a bounded, settled full-length readback.
            normalized=lambda x:x.replace("\r\n","\n").strip()
            matched=False
            for _ in range(20):
                if normalized(self._composer().window_text())==normalized(prompt):
                    matched=True
                    break
                self._sleeper(0.15)
            if not matched:
                raise protocol.AuthorHold("BSA416_PROMPT_EDIT_VERIFICATION_FAILED")
            send=[b for b in self._items("Button")
                  if b.window_text().strip()=="Send" and b.is_enabled()]
            if len(send)!=1:
                raise protocol.AuthorHold("BSA416_SEND_CONTROL_UNAVAILABLE_BEFORE_JOURNAL")
        except protocol.AuthorHold:
            raise
        except Exception as exc:
            raise protocol.AuthorHold("BSA416_UIA_COMPOSER_NOT_READY_BEFORE_SEND") from exc
        self._prepared=(job_identity,sha256(prompt.encode("utf8")).hexdigest(),
                        send[0],self.hwnd,self._url())
        self._current_job=job_identity

    @staticmethod
    def _extract_json(text: str)->str | None:
        # Accept only an entire complete JSON response, not a substring from
        # an existing chat or partial model stream.
        if not isinstance(text,str) or not 1<len(text.encode("utf8"))<=_MAX_REPLY:
            return None
        raw=text.strip()
        fence=chr(96)*3
        if raw.startswith(fence) and raw.endswith(fence):
            raw=raw.split("\n",1)[-1].rsplit(fence,1)[0].strip()
        try:
            obj=json.loads(raw)
        except (ValueError,UnicodeError):
            return None
        if isinstance(obj,dict) and obj.get("kind")==SEND_MARKER:
            return raw
        return None

    @staticmethod
    def _clean_uia_assistant_fragments(fragments: list[str]) -> str:
        """Strip only exact Chrome UI accessibility labels, not model prose.

        The live signed-in Chrome code block exposes JSON as its first Text
        node and the ChatGPT disclaimer as its LAST Text node. Both are UI
        decoration, not part of the model's source-bound JSON. Never locate
        an arbitrary JSON substring in an untrusted assistant paragraph.
        """
        fragments=list(fragments)
        if fragments and fragments[0].strip().casefold() in ("json", "python"):
            fragments.pop(0)
        if (fragments and fragments[-1].strip() ==
                "ChatGPT can make mistakes. Check important info."):
            fragments.pop()
        return "".join(fragments).strip()

    def set_repair_mode(self, mode: str) -> None:
        """Require the source-verified controller to bind the repair origin."""
        if mode not in ("original_chat", "fresh_project"):
            raise protocol.AuthorHold("BSA428_UNREVIEWED_REPAIR_MODE")
        self._repair_mode=mode

    def _candidate_reply(self)->str | None:
        self.attach()
        if not self._project_is_current():
            raise protocol.AuthorHold("BSA416_UNTRUSTED_REPLY_ORIGIN")
        names=[b.window_text().strip().lower() for b in self._items("Button")]
        if any(x in ("stop generating","stop response","stop") for x in names):
            return None
        # This window began with a new project page, not old messages.
        # Read text from this dedicated project tab only. Never use another
        # Chrome window or clipboard.
        texts=[e.window_text() for e in self._items("Text")]
        # BSA417: Chrome accessibility represents syntax-highlighted JSON
        # as hundreds of adjacent Text nodes. The real first A106 author
        # reply was 311 fragments: the original one-node extractor returned
        # None forever even though the model had completed its response.
        # Only rebuild the LAST assistant message in this dedicated one-tab
        # BOSLA project window; never concatenate the preceding user prompt
        # (which also contains the BOSLA_CODE_PROPOSAL marker).
        boundaries=[i for i,value in enumerate(texts)
                    if value.strip()=="ChatGPT said:"]
        if not boundaries:
            return None
        start=boundaries[-1]+1
        markers={"Latest response","Response complete"}
        stops=[i for i,value in enumerate(texts[start:],start=start)
               if value.strip() in markers]
        end=stops[0] if stops else len(texts)
        fragments=texts[start:end]
        if not fragments or len(fragments)>8_000:
            return None
        # Never accept an earlier assistant's proposal when the most recent
        # assistant reply differs or has superseded it.
        for fragment in reversed(fragments):
            result=self._extract_json(fragment)
            if result is not None:
                return result
        raw=self._clean_uia_assistant_fragments(fragments)
        if not 1<len(raw.encode("utf8"))<=_MAX_REPLY:
            return None
        if SEND_MARKER in raw[:250] and raw.rstrip().endswith("}"):
            # The separate task/source/head-bound parser will still reject
            # malformed JSON or malformed/unsafe Python; never trust the UI.
            return raw
        if stops:
            # BSA428: a completed malformed reply is NOT an uncertain Send.
            # Return the bounded untrusted assistant text to the strict
            # parser for an immutable MODEL_REPLY_REJECTED record. No replay.
            return raw
        return None

    def candidate_format_repair(self)->str | None:
        """Return ONLY a completed follow-up model format repair in same tab.

        The previous model reply cannot satisfy the BOSLA_FILE_BEGIN sentinel,
        so an immediate post-click read cannot falsely finalize an old response.
        """
        self.attach()
        if not self._project_is_current():
            raise protocol.AuthorHold("BSA419_REPAIR_UNTRUSTED_BROWSER_PROJECT")
        buttons=[b.window_text().strip().lower() for b in self._items("Button")]
        if any(x in ("stop generating","stop response","stop") for x in buttons):
            return None
        texts=[e.window_text() for e in self._items("Text")]
        bounds=[i for i,value in enumerate(texts)
                if value.strip()=="ChatGPT said:"]
        if not bounds:
            return None
        start=bounds[-1]+1
        markers={"Latest response","Response complete"}
        stops=[i for i,value in enumerate(texts[start:],start=start)
               if value.strip() in markers]
        if not stops:
            return None
        reply=self._clean_uia_assistant_fragments(texts[start:stops[0]])
        if not 40<len(reply.encode("utf8"))<=125_000:
            return None
        if (reply.startswith("BOSLA_FILE_BEGIN ") and
                reply.rstrip().endswith("BOSLA_FILE_END")):
            return reply
        # BSA428: accept malformed *completed* repair text only if an
        # independently verified repair mode proves this is a NEW assistant
        # turn. In original-chat mode one earlier assistant is the source
        # rejected reply; fresh-project mode began on a clean project page.
        # The strict repair parser then records REPAIR_MODEL_CODE_REJECTED.
        needed=2 if self._repair_mode=="original_chat" else 1
        if (self._repair_mode in ("original_chat", "fresh_project")
                and len(bounds)>=needed):
            return reply
        return None

    def reconcile(self, job_identity: str)->tuple[str | None,str | None]:
        self.attach()
        if not re.fullmatch(r"[0-9a-f]{64}",job_identity):
            raise protocol.AuthorHold("BSA416_INVALID_TASK_IDENTITY")
        if not self._project_is_current():
            raise protocol.AuthorHold("BSA416_UNTRUSTED_CONVERSATION_ORIGIN")
        return self._candidate_reply(),self._url()

    def send_once(self,job_identity: str,prompt: str, *,
                  journal_written: bool,wait_seconds: int=45,
                  reply_kind: str = "json"
                  )->tuple[str | None,str | None]:
        if not journal_written:
            raise protocol.AuthorHold("BSA416_NO_DURABLE_SEND_INTENT")
        if (not self._prepared or
                self._prepared[0]!=job_identity or
                self._prepared[1]!=sha256(prompt.encode("utf8")).hexdigest()
                or self._prepared[3]!=self.hwnd):
            raise protocol.AuthorHold("BSA416_SEND_NOT_PREPARED_FOR_EXACT_TASK")
        start_url=self._prepared[4]
        if (reply_kind=="json" and
                not _trusted_project_draft(start_url)):
            raise protocol.AuthorHold("BSA429_JSON_SEND_NOT_FROM_NEW_PROJECT_DRAFT")
        try:
            if not self._auth().authenticated:
                raise protocol.AuthorHold("BSA416_AUTH_LOST_BEFORE_SEND")
            self._prepared[2].click_input()
            self._prepared=None  # never allow second click
        except Exception as exc:
            self._prepared=None
            raise protocol.AuthorHold("BSA416_AMBIGUOUS_CLICK_DO_NOT_RETRY") from exc
        if reply_kind not in ("json","format_repair"):
            raise protocol.AuthorHold("BSA419_UNKNOWN_RESPONSE_PROTOCOL")
        end=self._monotonic()+max(0,min(wait_seconds,180))
        while self._monotonic()<end:
            if reply_kind=="json":
                # A new task's reply cannot be the last assistant from the
                # original /c/ chat, or an old cached project-page response.
                # Require a newly allocated source-project conversation ID.
                current=self._url()
                if (not _trusted_project_chat(current)
                        or current==start_url):
                    self._sleeper(2)
                    continue
                reply=self._candidate_reply()
            else:
                reply=self.candidate_format_repair()
            if reply is not None:
                return reply,self._url()
            self._sleeper(2)
        return None,self._url()

    def close(self):
        # The user's signed-in Chrome process, tab, profile and account must
        # survive a failed or completed BOSLA worker.
        self._prepared=None
        self._repair_mode=None
        self._win=None
