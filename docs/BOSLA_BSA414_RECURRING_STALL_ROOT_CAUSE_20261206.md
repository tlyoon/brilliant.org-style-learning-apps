# BSA414 — BOSLA recurring long-horizon deadlock: historical root-cause audit

## Evidence read on 6 December 2026

- The reviewed `docs/recurrence_registry.json` now contains over **1 MB** of
  chronological incident history (324 records immediately before this change).
  The v9 `scripts.bosla_portable_development_governor._load_json` default
  maximum was **500,000 bytes**. BSA413's first actual post-main-merge owner
  readback failed with `BSA396_MISSING_UNSAFE_OR_OVERSIZED_FILE`; its
  unit tests had mocked `lookup_registered_repair`. Hosted Windows CI did not
  exercise the live growing registry through that normal controller branch.
- The same real failed run wrote `BSA400_GUARDED_CYCLE_ACTIVE` to
  `%LOCALAPPDATA%/Microvid/BoslaBSA400/last.json`, then raised. The CLI saved
  a separate `last-hold.json` but did not finalize `last.json`. A later
  observer therefore sees an apparent permanently active cycle.
- History `BSA-20261204-394` documents **210 no-gain cycles at 86/429**:
  ordinary watchdog success never invoked the formal next original-source
  admissions. BSA384 deployed one immutable exact-A88 repair; BSA385
  dispatched a finite source-specific queue and then repeated its terminal
  repair result. Neither created a general creative code-writing agent.
- BSA381 prohibited Codex. BSA400 authorizes only read-only source checks;
  its project-local authorization fixes
  `automaticNovelCodeAuthorAvailable=false`. BSA406 introduced a bounded
  original Serway 93-95 script, **not** a general author, and recorded a failed
  login-only probe of the dedicated Chrome ChatGPT profile.
- BSA411 found three would-be new tasks that were already signed. Its
  independent 429-minus-verified-signatures selector excluded the duplicates.
  BSA412 independently authored A105 in the active interactive session; that
  authored work was signed and PR258 merged. BSA413 stopped calling idle
  verification *development progress* but did not instantiate an author.
- The user's master development contract §§0–11, 21–23 mandates an actual
  worker start, safe handoff, historical remedy reuse, proof of next-stage
  dispatch, protected PR integration and honest classification when the
  execution capability does not exist. No text contract alone creates a
  persistent LLM worker.

## Decomposed root causes (not one interchangeable 'stall')

1. **Missing capability:** no configured and independently observed native
   non-Codex code-writing model endpoint. A deterministic recipe runner cannot
   independently invent new source-grounded physics proof code. This remains a
   genuine, unresolved architectural dependency.
2. **False success definition:** repeated read-only health checks were called
   normal controller success despite zero academic acceptance. BSA413 now
   reports an explicit author-absence blocker; this stays unresolved.
3. **Test-fidelity gap:** fixed/mock repair registries passed where real
   1-MB history could not be loaded. An end-to-end normal-path test using the
   *real registry content and checked handler* is required on every change.
4. **One bad lane aborts all:** repair-register lookup threw out of BSA400 after
   other independent checks. BSA414 isolates that lane while continuing safe
   unsigned-task selection and preserving a truthful blocker.
5. **Ambiguous restart:** a failed run left `last.json=ACTIVE` while its
   failure lived only in `last-hold.json`. A durable completed-state frontier
   now survives partial/crashed active updates; terminal failures close the
   normal dashboard record atomically.
6. **Unverified cached successors:** prior task selection was reusable by
   matching a public head/count fingerprint. That is not cryptographic owner
   authorization. BSA414 independently re-derives signed-id exclusion from the
   original source on every eligible selection before reporting it runnable.

## General fixes actually implemented

- `governor.lookup_registered_repair` reads the append-only registry with a
  separate finite 4-MB bound, stable schema and bounded incident count. Generic
  policy/contract JSON files keep the 500-kB limit. Unsupported/malicious
  handler paths remain rejected. This applies to all historical registered
  remedies, not one hard-coded BSA413 file.
- BSA400 normal execution catches registry lookup failures as an isolated
  `recoveryRegistry` blocker; absent author is also separately blocked.
- The last **completed** status is persisted separately and supplies retry
  high-water, anti-Zeno count and next work even if an interrupted run left
  `last.json=ACTIVE`. Terminal exceptions finalize normal telemetry.
- BSA413 science candidate selection always re-verifies the signed roster,
  rather than trusting a potentially forged cached task record.
- Tests reproduce a valid registry larger than 500 kB, invoke real 1-MB
  history in both lookup and ordinary controller entrypoint, and fault-inject
  over-size, path traversal, crash state, poisoned queued task, scientific
  rollback and repeated no-gain.

## Acceptance boundaries

These are code reliability fixes, not any new academic sign-off. The global
scientific high water must remain **105/429**, 324 pending, 0/90 full activity
gates until *independent original-Serway HMAC receipts* prove another task.

Local tests, hosted dual Windows CI, reviewed protected-main merge, clean owner
refresh and actual normal controller readback are separately required. The
root **creative-author unavailable** incident may only be closed after a real
allowed non-Codex author runs new scientific coding jobs and achieves
A106 -> guarded main -> verified dispatch of A107 without a manual prompt.
No new scheduled task, Codex, paid provider, student publication or fabricated
worker receipt is permitted.
