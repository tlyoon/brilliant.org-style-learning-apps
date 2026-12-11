# BSA448 — Universal Cross-PC Headless Background Development Policy

**Owner directive:** 11 December 2026. **Scope:** BOSLA codebase on every authorized development PC, including Dell-115 and any other authorized host. **Status:** master contract and Git review staged; actual launchers and machine-specific verification are a separate tracked deployment.

## Authority and exact source
- Shared global master `7auto_cont_dev_prompt_v7.1.md`, Google Drive file ID `17g84vOa3B0GNRgle294BzpR8HQfe48ev`, appended **Section 24**, independently read back from the live Drive file.
- Authoritative after sync: SHA-256 `4236267ea2384271791250de63a6d0ea9ec5d791314e662185486b225cc623f5` (Google Drive files.get metadata, 11 December 2026, revision modified at `2026-12-11T03:20:45.699Z`).
- Versioned BOSLA adoption: `docs/BOSLA_PORTABLE_DEVELOPMENT_CONTRACT_v9.md` Section 7 and `docs/bosla_portable_development_policy_v9.json`, plus `AGENTS.md` bootstrap rule.
- Contract/source pins: `docs/universal_master_source_pin.json` and `docs/bosla_portable_contract_pin_v9.json`; do not use cached 4 December source digest `2b71855d...`.

## Binding default
No visible PowerShell, cmd, Anaconda Prompt, Python, shell, or GUI windows for noninteractive BOSLA code-development commands; no active-desktop focus theft, keyboard takeover, tab launch or desktop rearrangement. Applies to any authorized PC. Prefer direct provider tools for simple reads. Windows workers and nested children must run using genuinely invisible process creation under the authorized account. A hidden scheduler setting or a visible launch that later hides is not an acceptable substitute.

## Genuine interactive exception
Source-bound Chrome/UIA, authentication or other visible GUI work requires separately scoped user consent and verified ownership of its window/account. No headless mandate can legitimize a browser takeover, secret export or bypass of authentication. If silent execution is unavailable, record `BOSLA_INTERACTIVE_DESKTOP_LAUNCH_HELD` and continue only safe file-based alternatives; do not pop a terminal.

## Logging, reliability and limits
Require durable code/SHA/machine/PID/job identity, bounded stdout/stderr, timeout, exit/error receipt, atomic checkpoints, once-only Sends, no duplicate start, and safe scheduled-task integration. No newly approved host, scheduler, Codex, paid API, academic signing, unreviewed code merge, or publication is implied.

## Acceptance criteria: do NOT mistake documentation for runtime enforcement
- Static regression verifies the new global source SHA pin, local file SHA pins, portable no-host-lock policy, the universal/agent/JSON rules and no privilege broadening.
- Machine acceptance must separately test actual **zero console popups and zero focus changes** during a user-occupied Windows desktop, including parent + child PowerShell/Conda/Python and failure-recovery paths; verify no credential/Drive or GUI-only workflow breakage.
- Review and merge this policy change via exact-head protected CI and required approval; refresh each authorized host from main with source-pin validation.
- Do not silently change live scheduled task actions to `pythonw.exe`. A tested supervised windowless launcher and controlled idle migration are a distinct implementation task.
- Report separately: `DOCUMENTED`, `CI_VALIDATED`, `MERGED`, `HOST_REFRESHED`, `ACTUALLY_HEADLESS_TESTED`, `ACADEMIC_COUNT`.

## Source trust and project scope
This is a BOSLA-specific enforcement of the shared cross-PC owner directive; it does **not** alter MicroGen_AI_Web platform/CI requirements, existing independent science/HMAC gates or owner cancellations. Historical Dell-only wording remains archival and must not override portable Section 23/24 and portable BOSLA v9 Section 7.
