# BSA480 — Source-bound autonomous science-review transport and technical repair routing

14 December 2026. **Code candidate, not approved academic review or deployed controller.**

## Reproduced 616-cycle failure and authority mismatch

Protected Dell-115 BOSLA main `578505a423727211e524118c5f023afd171fc1b9` repeatedly reported `BSA459_INDEPENDENT_REVIEWER_NOT_PROVISIONED`, 106/429 accepted and 91 pending. BSA459 is a read-only consumer of authenticated Ed25519 external science-review receipts, not a reviewer creator. BSA460 normal router used `EXTERNAL_AUTHORIZATION_REQUIRED` and `engineeringTaskPrepared=false`; BSA461/463 created the same private source-bound handoff on repeat cycles. Those steps never invoked any AI reviewer or engineering worker. Worse, BSA400's review-first hold returns before the BSA431 creative science author stage; the existing deterministic `check_regression_contract.py` and `validate_content.py` checks remain independent but do not author new code.

The binding owner Decision 0024 of 25 October says **no routine human academic signoff**. Decisions 0038/0039 establish two distinct role-separated Gemini contexts for V3 generated-only assessment. They do not authorize original Serway A107 review by the generated-only paid API. The November 17 paid charter excludes original §9.1, PDFs, Dell as paid host, and scheduled model requests. Neither the absent Ed25519 roster nor a static CI/agent assertion may be converted into fake AI evidence or science acceptance.

## Actual source repair

`app_generator/validation/bsa480_autonomous_source_review.py` (initial 302 lines authored in the separately user-approved Codex `gpt-6.2-sol` xhigh invocation) provides exact-source/task/original-passage/signed-106/current-head/decision-charter SHA binding, distinct physics/multilingual Gemini session and request types, a separately verified short-lived authorization grant, separate provider attribution checks, fsynced before-effect no-replay per-role journals, and a fail-closed separately authorized signer follow-up. Without a supplied, authentic A107 reviewer transport and approval, the **only live outcome** is `BSA480_GEMINI_SOURCE_REVIEW_TRANSPORT_ABSENT` with zero model requests, zero science admissions, and no manual-human reviewer mandate. Production does not inject a provider, owner key or signer. Test-only fakes may exercise transport mechanics but cannot be treated as live results.

The normal `scripts/bosla_bsa400_continuation_supervisor.py` path now calls the source verifier on the already independently proven A107 source, candidate, review task, original evidence, signed predecessor and current main. This is before BSA460's dependency classification. BSA460 recognizes the pinned **actual BSA480 absent-transport receipt**, upgrades the recurring human-style external-authority stall to a **concrete source-bound engineering repair task** (`ENGINEERING_REPAIR_REQUIRED`), and retains unique, immutable no-repeat engineering cases. The existing separate BSA459 Ed25519 human-style optional route remains available, but cannot become mandatory if an authorized AI transport is later available. BSA461's optional owner onboarding handoff is retained, while the ordinary controller's next action is actual A107 Gemini transport engineering rather than automatically requesting a human reviewer again.

## Bounded Codex incident and physical safety

A single explicitly owner-requested `gpt-6.2-sol`, xhigh Codex invocation on Dell-115 used a CLEAN isolated current-main worktree. The launcher caught a newly visible `ConsoleWindowClass` and foreground disturbance and stopped Codex (exit 1); one original source module was retained as an unapproved candidate. **Do not repeat that uncertain Codex/model attempt automatically or claim no-popup acceptance.** Independent offline QA was run through hidden `pythonw.exe` and no-console subprocess flags afterward. Production and protected main were clean and untouched by Codex. Future unattended Codex requires an independently validated no-console/no-focus process tree before activation.

## True remaining gaps

1. This source candidate must pass full old/new regression, incident registry and lint; exact-head *both push and PR* CI; genuine owner-exact or peer technical approval; protected main integration and source tree readback; guarded original Dell clean-idle windowless cutover; and two scheduled real controller cycles. Until then the deployed BSA459 status will remain unchanged.
2. Implement and securely authorize a **real** two-context A107 source-grounded Gemini transport. Current V3 paid/API scope is insufficient. Source PDF content is not automatically uploaded. AI opinions require actual source/falsification/EN-MS-ZH tests and immutable verified provider receipts, not a JSON PASS or model consensus. The current injectable transport contract does not itself provide such evidence or authority.
3. Implement independent signed/cryptographic and 429-task verified admission without the source author authenticating its own review. Remain at 106/429 until this is demonstrated. Do not bypass a genuine security trust gate to avoid a human signoff; AI execution can be automated, but provenance and signer separation remain necessary.
4. Continue **technical** engineering work independently of the academic backlog. Existing BSA400 deterministic source QA and BSA444 eligible protected PR integration already operate before the review-first return. A *creative* code-author (including conditional Codex) still requires a separately proved, physically no-popup, permissioned runtime. Neither this source update nor BSA460's case writer silently launches one.
5. Do not count repeated ready-state checks, unchanged recovery cases or prepared handoffs as successful scientific review or as actual creative code development.

## Negative controls

`tests/test_bsa480_autonomous_source_review.py` checks real historical policy hashes, missing/unauthorized provider with zero sends, unique independent role/session provenance, immutable grant, author self-review exclusion, ChatGPT fallback exclusion, wrong source and passage, false scientific promotion, model reply mismatch and no replay. Prior `tests/test_bsa460_automatic_registered_repair.py` behavior remains fail closed when no authentic new BSA480 capability result exists.

**Current release status:** isolated worktree source and offline test candidate. No protected PR/merge, no A107 Gemini reviewer calls, no scientific sign, no student publication.
