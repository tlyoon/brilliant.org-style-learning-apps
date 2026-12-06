"""BSA415: one-send Selenium ChatGPT-browser author, not a model API.

Use an ISOLATED Chrome profile and exact task-linked browser tab. No Codex,
network SDK model calls, password access, or extraction of existing user chats.
The attached account must expose the account menu and no visible login button.
"""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from hashlib import sha256
import json
import time

from app_generator.runtime import v3_noncodex_browser_science_worker as protocol


@dataclass(frozen=True)
class BrowserAuth:
    authenticated: bool
    visible_login: bool
    account_control: bool
    composer_ready: bool


class NonCodexChromeBrowser:
    def __init__(self, *, profile: Path | None = None, debugger_port: int | None = None,
                 webdriver_factory=None):
        if (profile is None) == (debugger_port is None):
            raise protocol.AuthorHold("BSA415_REQUIRE_EXACTLY_ONE_BROWSER_PROFILE_OR_DEBUG_PORT")
        if debugger_port is not None and not 1 <= debugger_port <= 65535:
            raise protocol.AuthorHold("BSA415_INVALID_BROWSER_DEBUG_PORT")
        if profile is not None and profile.is_symlink():
            raise protocol.AuthorHold("BSA415_UNSAFE_CHROME_PROFILE")
        self.profile = profile
        self.debugger_port = debugger_port
        self._factory = webdriver_factory
        self.driver = None
        self._owns_chrome = debugger_port is None
        self._prepared = None

    def attach(self) -> None:
        if self.driver is not None:
            return
        if self._factory is not None:
            self.driver = self._factory(self.profile, self.debugger_port)
            return
        try:
            from selenium import webdriver
            from selenium.webdriver.chrome.options import Options
            opts = Options()
            if self.debugger_port is not None:
                opts.debugger_address = "127.0.0.1:" + str(self.debugger_port)
            else:
                if not self.profile:
                    raise protocol.AuthorHold("BSA415_BROWSER_PROFILE_ABSENT")
                self.profile.parent.mkdir(parents=True, exist_ok=True)
                opts.add_argument("--user-data-dir=" + str(self.profile))
                opts.add_argument("--no-default-browser-check")
                opts.add_argument("--no-first-run")
                opts.add_argument("--disable-popup-blocking")
            self.driver = webdriver.Chrome(options=opts)
            self.driver.set_page_load_timeout(18)
        except Exception as exc:
            raise protocol.AuthorHold("BSA415_CHROME_BROWSER_BACKEND_UNAVAILABLE") from exc

    def close(self) -> None:
        if self.driver is None:
            return
        try:
            if self._owns_chrome:
                self.driver.quit()
            else:
                # Do not quit the user's pre-existing Chrome.
                self.driver.service.stop()
        finally:
            self.driver = None

    def _probe(self) -> BrowserAuth:
        if self.driver is None:
            raise protocol.AuthorHold("BSA415_BROWSER_NOT_ATTACHED")
        ui = self.driver.execute_script("""
          let elems=[...document.querySelectorAll('button,a')];
          let visible=e=>!!(e.offsetWidth||e.offsetHeight||e.getClientRects().length);
          let text=e=>(e.getAttribute('aria-label')||e.textContent||'').trim().toLowerCase();
          let login=elems.some(e=>visible(e)&&
                    ['log in','login','sign in'].includes(text(e)));
          let profile=elems.some(e=>visible(e)&&
                    ['profile','account','my account'].includes(text(e)));
          let profileSel=!!document.querySelector(
                    '[data-testid="profile-button"],[data-testid="account-menu"]');
          let edit=[...document.querySelectorAll(
                    'textarea#mobile-composer-prompt,textarea#prompt-textarea,[contenteditable=true]')]
                    .some(e=>visible(e)&&!e.disabled);
          return {login:login,account:profile||profileSel,composer:edit};
        """)
        if not isinstance(ui, dict):
            raise protocol.AuthorHold("BSA415_UNVERIFIED_BROWSER_AUTH_DOM")
        authenticated = (ui.get("login") is False and
                         ui.get("account") is True and
                         ui.get("composer") is True)
        return BrowserAuth(authenticated=authenticated,
                           visible_login=ui.get("login") is True,
                           account_control=ui.get("account") is True,
                           composer_ready=ui.get("composer") is True)

    def _ensure_tab(self, job_identity: str, *, permit_create: bool) -> bool:
        """Find an existing task-specific tab before any possible new Send."""
        if self.driver is None:
            raise protocol.AuthorHold("BSA415_BROWSER_NOT_ATTACHED")
        mark = "BSA415_" + job_identity
        for handle in self.driver.window_handles:
            self.driver.switch_to.window(handle)
            try:
                if self.driver.execute_script("return window.name") == mark:
                    return True
            except Exception:
                continue
        if not permit_create:
            return False
        self.driver.switch_to.new_window("tab")
        self.driver.get("https://chatgpt.com/")
        self.driver.execute_script("window.name=arguments[0]", mark)
        return True

    def check_ready(self, job_identity: str) -> BrowserAuth:
        self.attach()
        if not self._ensure_tab(job_identity, permit_create=True):
            raise protocol.AuthorHold("BSA415_NO_BROWSER_TAB")
        if not str(self.driver.current_url).startswith("https://chatgpt.com/"):
            raise protocol.AuthorHold("BSA415_BROWSER_NOT_ON_CHATGPT_HOST")
        return self._probe()

    def _candidate_reply(self) -> str | None:
        """Look only in the isolated job tab, not other browser conversations."""
        if self.driver is None:
            return None
        result = self.driver.execute_script("""
          let busy=[...document.querySelectorAll(
            'button[data-testid="stop-button"],button[aria-label="Stop generating"]')]
            .some(x=>!!(x.offsetWidth||x.offsetHeight||x.getClientRects().length));
          return {busy:busy, replies:[
            ...document.querySelectorAll('[data-message-author-role="assistant"]')]
            .slice(-2).map(e=>e.innerText.slice(0,125000))};
        """)
        if (not isinstance(result, dict) or result.get("busy") is True
                or not isinstance(result.get("replies"), list)):
            return None
        for text in reversed(result["replies"]):
            if (not isinstance(text, str)
                    or not 1 < len(text.encode("utf8")) <= 125_000):
                continue
            candidate = text.strip()
            fence = chr(96)*3
            if candidate.startswith(fence):
                parts = candidate.split("\n", 1)
                if len(parts) != 2 or fence not in parts[1]:
                    continue
                candidate = parts[1].rsplit(fence, 1)[0].strip()
            try:
                obj = json.loads(candidate)
            except ValueError:
                continue
            if isinstance(obj, dict) and obj.get("kind") == "BOSLA_CODE_PROPOSAL":
                return text
        return None

    def reconcile(self, job_identity: str) -> tuple[str | None, str | None]:
        self.attach()
        if not self._ensure_tab(job_identity, permit_create=False):
            return None, None
        url = str(self.driver.current_url)
        if not url.startswith("https://chatgpt.com/"):
            raise protocol.AuthorHold("BSA415_MODEL_TAB_WRONG_ORIGIN")
        return self._candidate_reply(), url

    def prepare_send(self, job_identity: str, prompt: str) -> None:
        """Only UI preflight and local composer fill; NO Send before journal.

        A missing send button is not an uncertain provider call. Previous code
        journaled before discovering there was no clickable Send, so it could
        deadlock after a harmless UI change.
        """
        self.attach()
        if not self._ensure_tab(job_identity, permit_create=False):
            raise protocol.AuthorHold("BSA415_NO_EXISTING_TASK_TAB")
        auth = self._probe()
        if not auth.authenticated:
            raise protocol.AuthorHold("BSA415_AUTH_CHANGED_BEFORE_SEND")
        try:
            from selenium.webdriver.common.by import By
            elements = self.driver.find_elements(By.CSS_SELECTOR,
                "textarea#mobile-composer-prompt,textarea#prompt-textarea,[contenteditable=true]")
            editor = next(x for x in elements if x.is_displayed() and x.is_enabled())
            editor.send_keys(prompt)
            buttons = self.driver.find_elements(By.CSS_SELECTOR,
                'button[data-testid="send-button"],button[aria-label="Send prompt"],button[aria-label="Send message"]')
            send = next(x for x in buttons if x.is_displayed() and x.is_enabled())
        except Exception as exc:
            raise protocol.AuthorHold("BSA415_UI_NOT_READY_BEFORE_SEND_NO_JOURNAL") from exc
        self._prepared = (job_identity, sha256(prompt.encode("utf8")).hexdigest(), send)

    def send_once(self, job_identity: str, prompt: str, *,
                  journal_written: bool, wait_seconds: int = 45
                  ) -> tuple[str | None, str | None]:
        if not journal_written:
            raise protocol.AuthorHold("BSA415_SEND_WITHOUT_DURABLE_PRECALL_FORBIDDEN")
        if (not isinstance(self._prepared, tuple) or
                self._prepared[0] != job_identity or
                self._prepared[1] != sha256(prompt.encode("utf8")).hexdigest()):
            raise protocol.AuthorHold("BSA415_UNPREPARED_SEND_AFTER_JOURNAL_FORBIDDEN")
        try:
            # Exactly one click for this write-ahead task record.
            self._prepared[2].click()
            self._prepared = None
        except Exception as exc:
            # May have clicked successfully before the exception; MUST reconcile.
            raise protocol.AuthorHold("BSA415_AMBIGUOUS_BROWSER_SEND_DO_NOT_RETRY") from exc
        end = time.monotonic() + max(0, min(wait_seconds, 180))
        while time.monotonic() < end:
            reply = self._candidate_reply()
            if reply is not None:
                return reply, str(self.driver.current_url)
            time.sleep(2)
        return None, str(self.driver.current_url)
