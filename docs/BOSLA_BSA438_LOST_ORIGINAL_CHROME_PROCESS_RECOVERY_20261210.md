# BSA438 — safely recover a LOST original Chrome PROCESS (not just HWND)

10 December 2026, Dell-115. **Code candidate, not installed; original signed science stays 106/429.**

## Incident and exact scope

The BSA431 original, signed one-tab browser binding is Chrome PID `14076`, HWND `92539112`, Windows interactive session `1`. The 10 December 12:23 MYT real existing-scheduler run reverified signed **106/429** original Serway and a refreshed authentic Drive master lease (expires 11 Dec, 11:22 MYT), then held `BSA431_CHROME_PROCESS_NO_LONGER_AVAILABLE`: PID 14076 no longer exists. BSA434's existing recovery requires the old Chrome PID to remain alive with only the HWND absent. BSA436's proposed recovery requires the old PID and old HWND to remain alive but shared. **Neither can be applied to a dead PID.**

Read-only Dell profile inventory identified normal Chrome root PID `13688` with no `--user-data-dir`, debugging or automation flags, and a *separate Moodle WebDriver profile* Chrome root PID `16156`, with `--user-data-dir=...ChatGPT_Moodle_Attendance/ChromeProfile`, `--enable-automation` and `--remote-debugging-port`. Visible user windows under the two roots failed the one-tab-only BSA416 check. No live user tab or draft was changed.

## Narrow new verified-path proposal

The already-existing BSA431 broker gains a **distinct opt-in owner scope**, `existingUserChromeLostProcessRecoveryAllowed`, with exact 10 December owner directive. It is not inferred from either missing-HWND or shared-window permission. The current shared-window takeover permission stays explicitly FALSE. The branch's owner policy proposes TRUE for this *missing-original-PID-only new-window* mechanism; it is inactive until genuine independent source review, guarded main merge and clean Dell-115 installation.

Only after BSA431 itself has reverified original signed science, exact Serway source/candidate SHAs, clean protected current main, existing BSA400 local authorization, fresh authenticated Google Drive master lease, zero existing BSA415 author processes, and a valid SHA-bound original Chrome binding:

1. Prove the original Chrome **process** PID does not exist. Any present/reused/unknown PID is a HOLD.
2. Inventory all Chrome windows in the same owner session **without changing any**; require one and only one genuine `Program Files/Google/Chrome/Application/chrome.exe` **default-profile** root in that session. Exclude child/renderer, explicit user-data-dir/profile-directory, debug-port, WebDriver/automation, guest/Incognito/app/headless profiles. This must exclude the actual Moodle separate WebDriver Chrome root rather than arbitrarily choosing it.
3. Atomically create a SHA-bound, one-shot `lost-original-chrome-process-<old PID>-<old HWND>.json` request journal **before** delegating exactly one `chrome.exe --new-window <hardcoded BOSLA /project URL>` to that same verified default-profile process. Do not use a new profile, debugger, cookies, credentials, browser tab takeover, Chrome process termination or Selenium driver.
4. Compare global Chrome HWND snapshots. Preserve **all** existing windows, including Moodle. Only a unique newly appearing HWND owned by the original selected default-profile root may be considered. Validate that it has exactly one tab, exact BOSLA project landing URL, actual signed-in ChatGPT account, empty composer and no active response through original BSA434 UIA guards. No active window or other tab is touched.
5. Independently recheck the old PID is still absent, root PID + creation time/binary identity stable, original signed binding unchanged, no other BSA415 worker appeared, old HWND inventory preserved and no other new windows appeared; re-read UIA identity a second time and rerun final global-window/worker checks before atomically replacing the binding.
6. After recovery, the BSA431 broker rechecks owner scope, original SHA/HMAC scientific evidence, current protected main, fresh Drive master SHA/revision and a second distinct zero-worker inventory **before** issuing any new creative-worker start. Uncertain model sends continue to use existing BSA419 no-replay journal guards.

If zero/multiple eligible default Chrome roots, ambiguous launch, wrong profile, changed user HWND, a concurrent user window, changed draft/account/URL, inaccessible process/session, expired Drive pin, changed owner approval or a previously issued one-shot attempt exists, **HOLD**; do not reissue Chrome window requests and do not create or rebind to user shared tabs. The existing BSA400 15-minute schedule is untouched. No automatic GitHub merge, unreviewed model code execution, scientific HMAC signer, paid API, publication or chat deletion is added.

## Engineering verification and integration sequence

Source files: `scripts/bosla_bsa438_lost_chrome_process_recovery.py`, existing BSA431 broker and reviewed owner-scope JSON. New `tests/test_bsa438_lost_chrome_process_recovery.py` contains injected fault cases for missing original PID, root identity, unrelated Moodle profile, window/user draft isolation, one-shot uncertain launch, race/rebinding revocation and precise broker dispatch.

This PR is intentionally stacked on **PR #283** (which is stacked on PR #282), so it does not accidentally merge the live-worker truthfulness fix or shared-window recovery out of sequence. First independently review/integrate PR #282 then review/integrate PR #283 with shared-window permission still FALSE, then independently review PR #438 candidate and its exact-head Windows CI/historical 43-module tests. Confirm clean main and guarded Dell-115 deployment. Verify exact live Windows user profile and all fail-closed checks before any native browser request. If main code review cannot be supplied, **do not deploy** an unreviewed PR under the original user policy.

**No scientific progress may be counted for a recovered browser, created PR, green unit tests, or a new code author.** Only independently signed original academic proofs can advance 106/429.
