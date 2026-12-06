# BSA416 — Reuse the existing authenticated Dell-115 Chrome session

## Reproduced issue (6 December 2026)

The BSA415 native Selenium code-proposer launched a separate
LOCALAPPDATA/Microvid/BoslaBSA415/ChromeProfile Chrome instance. The user
could not sign into a Google account in that automation profile. The native
worker completed polling cycles but never had a confirmed logged-in model
account; PID 16212 eventually exited after ChromeDriver produced an error.
No A106 academic result was falsely admitted.

Dell-115's *existing ordinary Chrome instance* (observed root PID 14076)
already has the ChatGPT account menu and the BOSLA project. The preexisting
BOSLA conversation lives in that browser. A new isolated, **one-tab window
of the SAME ordinary Chrome profile** was opened with Chrome --new-window
to the BOSLA project route, rather than starting another Chrome profile.
The original conversation and other tabs were not modified. The dedicated
new window was observed at HWND 42467930 with ordinary process PID 14076.
That HWND and PID are current-session observations, not permanent IDs.

A read-only Windows UI Automation inspection verified the logged-in
'Open profile menu', absence of login control, original project URL and
one true Chrome tab. The new project window's ProseMirror UIA ValuePattern
accepted and then cleared a temporary draft, and exposed a Send control.
No model request was sent during the verification.

## Normal runtime integration

The additional reviewed Windows-only backend lives at
app_generator/runtime/v3_noncodex_existing_chrome_uia.py and is selectable
from the existing BSA415 entrypoint:

    python -m scripts.bosla_bsa415_browser_noncodex_author \
      --master <verified-live-Drive-master> \
      --live-sha <verified-full-master-sha> --live-revision <revision> \
      --existing-chrome-hwnd <verified-new-one-tab-window-handle> \
      --existing-chrome-pid <existing-logged-in-Chrome-pid> \
      --loop

Windows Python uses pywinauto UI Automation to interact directly with a
real existing browser window. It does NOT create or clone a browser
profile, log into Google, read account credentials or authentication
cookies, open a debugging port, stop/restart the user's browser, or touch
preexisting browser conversations. It refuses a wrong PID/HWND, a
multi-tab window, a changed origin, a different ChatGPT project, a visible
login gate, a missing account control or an inaccessible composer.

It reuses the BSA415 original-source and independent 429-minus-signed
selector, the exact one-Send write-ahead idempotence journal, strict
untrusted model-code quarantine, negative tests, and the hold-before-
academic-acceptance rule. UIA writes only to the selected dedicated
project tab and returns nothing unless a complete strict JSON proposal
can be read. Broken or incomplete model replies are *uncertain*, not
accepted evidence. No output or model tests can self-certify physics.

Expected academic frontier remains genuine A105 signed out of 429,
A106 the scalar/vector multilingual classification answerLogic task:
35d9035522ab533f4159777bb684c6ace52ddc71fc7d6b61b8ddea0840b66383.
This browser repair does NOT independently create or accept A106 nor
prove A106 -> protected main -> A107 continuation. Those remain live
acceptance gates.

## Safety and test boundaries

The existing read-only BSA400 controller and all scheduled tasks remain
unchanged. This change uses zero Codex, new scheduled tasks, paid API
calls, student publishing, private PDF upload, or credential copying.

A live no-Send fault-injection uncovered a Chrome accessibility timing race:
ProseMirror's UIA ValuePattern sometimes reports stale text immediately after
a multi-kilobyte set_edit_text. The adapter now polls the complete draft
readback with a finite bound BEFORE recording a possible Send; a 3,442-character
multiline Unicode draft (including Chinese) was faithfully observed and then
cleared in the existing authenticated Chrome window without submission. A
synthetic delayed-readback regression prevents this from recurring.

Local tests cover exact account/window binding, accepted BOSLA project,
identity changes, account logout, disallowed multi-tab browser, cross-
origin diversion, pre-Send composer checks, no duplicate Send, strict
reply capture and worker-exit leaving the existing browser open.

The exact-authorized Windows CI, protected GitHub main merge, clean Dell
owner refresh and real native browser-authoring preflight must all pass
before this UIA adapter is considered deployed. Source-grounded academic
progress is a separate success criterion.
