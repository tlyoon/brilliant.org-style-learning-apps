# BSA439 — project-ID-preserving slugless ChatGPT URL recovery

Date: 10 December 2026. **This is a code candidate until protected merge and live dispatcher proof.**

## Verified original failure
Dell-115's existing BSA400 scheduled controller is still enabled and reverified 106/429 signed original Serway tasks on protected main `73675c3231d0d1a8003a2eab06efaf3781309111`. BSA438 had genuinely created a separate one-tab authenticated browser HWND `6293622`, PID `13688` (Moodle remains in a separate WebDriver Chrome root PID `16156`), and started one BSA415 worker at approximately 14:04 MYT. The worker later held `BSA430_NEW_CHAT_UNTRUSTED_DESTINATION`; later BSA431 cycles held `BSA431_SIGNED_IN_ONE_TAB_CHATGPT_REQUIRED`.

A read-only UIA inspection of the *current bound real window* revealed an **exact different spelling of the same pinned project identity**:
- Previous reviewed full URL: `https://chatgpt.com/g/g-p-6aaa9eee1a2c81918790af188ada29cf-brilliant-style-learning-app-development/project`
- Actual current exact URL: `https://chatgpt.com/g/g-p-6aaa9eee1a2c81918790af188ada29cf/project`

The returned ID `g-p-6aaa9eee1a2c81918790af188ada29cf` is identical. The previous adapter checked the decorative full-slug URL literally, so `BrowserAuth(authenticated=False, visible_login=False, account_control=True, composer_ready=True)` despite valid signed-in account, one window, no generated response, empty composer and zero assistant turns. A read-only **isolated candidate** probe against the real same HWND and Chrome PID returned `BrowserAuth(authenticated=True, visible_login=False, account_control=True, composer_ready=True)` with exact trusted project route, same empty composer, no generation and zero assistant turns. The candidate performed **no browser mutation or model Send**.

## Narrow reusable repair
The normal-path adapter `app_generator/runtime/v3_noncodex_existing_chrome_uia.py` adds exactly one pinned equivalent project base URL, based on the same immutable 32-hex ID, leaving all other projects, origins, query fragments, percent-encoded paths and ambiguous routes untrusted. Both the original full-slug URL and exact slugless-ID URL are allowed only for the original project identity; project draft requires an exact `/project` route, and source chat requires a bounded single `/c/<chat-token>` within that exact project base. The repair covers:
- BSA431 existing bound one-tab signed-in Chrome check through normal `_auth`.
- BSA430 exact new-project-draft landing after a real in-project New chat button click. Different `/c/` routes are still rejected as untrusted.
- BSA429 source-task pre-Send check and post-Send newly allocated conversation under the same exact immutable project ID.
- BSA419 exact original repair-chat URL and BSA435 archive targeting only when that original conversation has been separately source-bound.
- BSA432 worker-owned precise draft cleanup. No user draft ever cleared by this repair.

The new code does **not** click any new browser tab, relax account or one-tab verification, accept any different project ID, clear a draft, bypass generation checks, launch a new worker unconditionally, use credentials, invoke paid APIs, sign academic science, merge unreviewed code, or publish content.

## Evidence / release sequence
- `tests/test_bsa439_exact_dual_project_identity.py`: 14 positive, adversarial and source-path cases including exact observed route, long-to-short New chat, old short /c/ navigation, wrong project ID and prefix, query/fragment, foreign-origin, wrong new conversation, old assistant DOM, unsent draft, active generation, exact repair URL and post-Send short conversation.
- Existing BSA416/BSA429/BSA430 suites: 35 cases. **49/49 focused tests PASS** in Dell-115 isolated worktree as initial check.
- Read-only actual HWND probe: original installed validator FALSE, changed candidate validator TRUE with authenticated account, zero assistant messages, empty draft, no response.
- Must pass latest exact-head protected GitHub push+PR CI, complete historical Dell BSA4 real-source/negative tests, recurrence registry, owner-reviewed PR and protected merge, then clean live Dell-115 install with scheduler not concurrently running.
- Existing BSA400 schedule may then dispatch the already approved BSA415 creative worker. Verify a **real PID and safe authenticated BSA415 source-bound work**, and continue to independently reviewed A107. Never claim a browser success as scientific admission.

The project-wide universal master v7.1 source SHA remains `2b71855d5a8d606c7249c1852ee8352b89601e01338b3bcd9c34ecc516e3abe8`, latest revision `2026-12-04T06:47:37.971Z`, and signed original Serway science remains **106/429** until a separate genuine independent source-proof signature is verified.
