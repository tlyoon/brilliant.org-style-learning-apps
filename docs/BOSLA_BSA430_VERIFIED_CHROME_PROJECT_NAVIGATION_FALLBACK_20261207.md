# BSA430 — Verified fallback when Chrome's New-chat button does not navigate

7 December 2026. Owner: Dell-115 authenticated one-tab Bosla Chrome
HWND 30017974, PID 14076; project identity pinned by BSA416 and BSA429.
Original instructor Serway §9.1 SHA256
`cdbea066436ace273b94aedc2eb1b22f94d0fd5b0b3f810d6bfc27469a5e7b50`.
Scientific signed 106/429 remains unchanged.

## Actual post-merge BSA429 probe

After PR #275 passed latest exact-head Windows push and PR CI and merged
`7a15be1b0f953b61ad3c65d3d05102412bf30b75`, Dell executor clean
refresh and an actual `--probe` re-opened the real private original Send
journals. The newly installed independent lane selector detected
`a317b274...` hints/0 and `1b1d3e14...` hints/1 both held the **identical**
Chrome original /c/ URL, wrote an immutable
`conversation-collision-d1a08c50....json`, preserved the original receipts
and selected a **different** verified source task
`1eccd855a9e2090d3c2a44b851c541ae5da88f81fea84dac53424f8a9b9aa635`.
This was real source queue advancement, not academic signing. The probe
correctly refused to Send with `BSA429_NEW_CHAT_TRANSITION_UNVERIFIED`:
a UIA "New chat" click had not changed the browser URL after the bounded
navigation check.

The second read-only Windows UIA check verified the actual original chat
was signed in, no longer generating, with an empty unsent composer and the
original pinned /c/ URL. A carefully bounded diagnostic **without any model
Send** focused that exact existing Chrome address bar, entered the hardcoded
`https://chatgpt.com/g/g-p-6aaa9eee1a2c81918790af188ada29cf-brilliant-style-learning-app-development/project`,
and verified navigation to that exact page. Immediately after navigation
UIA authentication/composer had not yet loaded; a subsequent check showed
the actual profile menu and composer both restored and empty, zero assistant
responses. No user account/tab/profile was created or closed.

From that freshly verified project page, the live original BSA415 worker
with the merged BSA429 source code automatically selected source task
`1eccd855...`, wrote durable one-Send intent receipt
`attempt-c4886c1af5f2ed5be906fc41cac36735932f12578a251ebe602ead1a0cedf070.json`,
and received a model reply from **a distinct fresh /c/** conversation
(`6b16b244-b964-83ec-aa2b-aa5d5264f7bc`).
Strict JSON parsing rejected that untrusted model output as
`BSA415_MODEL_REPLY_NOT_STRICT_JSON`; no model code or scientific HMAC
was admitted. This verifies the BSA429 conversation identity fix and the
real navigation workaround separately.

## Permanent normal-path code remedy

The BSA430 UIA adapter now:

1. Retains the BSA429 exact HWND/PID, one-tab, original-project, active
   generation, and unsent draft safeguards.
2. Clicks the authentic in-project "New chat" once and waits for an exact,
   freshly loaded, **signed-in, empty** `/project` draft. URL change alone
   is not sufficient; old assistant DOM and an unsettled composer stay holds.
3. If, *and only if*, the click leaves the URL at the **exact prior**
   project `/c/`, re-checks authenticated account, no generation, empty
   user composer and exact one address bar. Then navigates the **same tab**
   directly to the hardcoded Bosla `/project` route. No dynamic URL from
   a model or received message is used.
4. Waits independently for route + full profile/composer settlement. A
   different conversation, unknown origin, missing profile, draft or timeout
   fails closed *before any new model Send*. Original one-Send journals remain
   immutable and BSA426 stays free to select a distinct eligible science task.
5. The path is exercised by actual normal BSA415 `check_ready` and
   `prepare_send`; it does not call paid models or create a new scheduler.

`tests/test_bsa430_verified_project_navigation_fallback.py` includes
adversarial button-click-but-no-navigation, exact hardcoded project
fallback, delayed sign-in UI, stale assistant, foreign conversation,
active generation, user draft, missing Omnibox and keyboard failure.
Previous BSA429 source-bound conversation tests are adjusted to the
stronger correct error classifications; BSA428/BSA419/BSA426 regressions
must remain green.

## Release invariant

The protected-code route is separate from durable browser model Sends
and **never** signs academic evidence or publishes learner materials.
Run Dell Windows regression + recurrence ledger/registry/checkpoint guard
and reviewed feature manifest, latest exact-head hosted Windows push and
PR tests, protected GitHub main merge and clean Dell owner checkout refresh.
Recheck live Chrome only after the current authorized BSA415 process is
not touching that window; never click or send into a live generation.

The real scheduled BSA400 monitor remains read-only and does not
independently author, review, sign or merge novel code. A bounded BSA415
browser worker running in this active session does not demonstrate
unattended work across future chat sessions.
