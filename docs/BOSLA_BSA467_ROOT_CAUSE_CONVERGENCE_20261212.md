# BSA467 — source-bound convergence for recurring three-PR registry conflicts

12 December 2026 · isolated engineering candidate, NOT protected-main deployment.

## Why the BSA464/BSA465/BSA466 loop persists

These are different gates. PR #309 (owner-exact integrator correction), PR #307 (automatic original-source review routing), and PR #308 (conditional Codex mechanism) all passed source-specific tests and dual hosted CI. Protected BSA444 correctly holds sensitive changed code when there is neither genuine independent technical GitHub approval nor an original BSA456 exact PR/head/base/all-path owner release. CI cannot invent that authority. Academic scientific admission is independent and remains 106/429 until genuine autonomous original-source two-Gemini review/signature proof is available.

An independently executed, non-mutating `git merge-tree --write-tree` experiment additionally established conflicts in **all three pairwise merges** of these heads. All pairings conflict in `docs/recurrence_registry.json`, `docs/FAILURE_TO_FIX_LEDGER.md`, and `docs/CONTINUATION_CHECKPOINT_LATEST.md`. PR307/308 also edit BSA400 (auto-mergeable in the observed tree). Blind multi-PR integration would fail even with legitimate approval. Any rebase changes exact head SHA and invalidates previous exact-head CI/authorization.

## Implemented candidate code

`app_generator/runtime/bsa467_convergent_registry.py` contains a deterministic fail-closed three-way **incidents-only** merger for actual `recurrence_registry.json`: validates schema, immutable metadata, unchanged historical incidents, unique IDs, and nonconflicting additive records. Identical independently added IDs dedupe; different content for one ID rejects. Produces deterministic full-input/result SHA-256 proof, with safe canonical encoding of legacy surrogate strings. A separate immutable rebase guard rejects stale CI or reuse of an old exact owner release. It creates no GitHub mutation, owner authority, academic signature or model send.

`tests/test_bsa467_convergent_registry.py`: 11/11 adversarial Windows Python tests passed on Dell-115. Actual pinned source replay: common base `d2cee3d` contains 366 incidents; union of #307 `1a2c7f1`, #308 `de3400f` and #309 `9eed4b5` produces 369 incidents containing all three incident IDs with deterministic result hash `ef0bc90d1e3a0f31137d20ebd2bcd2dfc1cf287fa4a765750ce787942d7cc2eb`. The helper does NOT silently reconcile narrative ledger or latest-checkpoint semantic changes; those must retain all distinct facts under reviewed rules.

## Strongest Codex attempt and headless acceptance

Codex CLI 0.172.0 on Dell-115 confirmed model `gpt-6.2-sol` and `xhigh` reasoning. Two separate source-inspection sessions attempted: first in Git shared worktree, then in a self-contained clone after finding the shared Git object-database sandbox issue. Both were **terminated by the existing safety monitor** after the native Windows Codex subprocess created a visible console window and changed desktop focus. Both exit 1, produce NO source patch and leave protected main unchanged. This is a headless acceptance failure, not a successful autonomous fix. No more native Codex on the occupied desktop until a real no-popup mechanism is independently tested.

## Required closure, still pending

1. Source-review and integrate the reusable registry helper, then build/verify semantic append-preserving reconciliation for ledger/checkpoint and a normal BSA400 entrypoint (do not silently mutate protected core).
2. Obtain genuine exact-head protected code authorization or an independent code approval as required by Universal Contract §25; never self-mint approvals.
3. Sequence the integration with a fresh PR head and dual push/pull_request CI after each rebase. Confirm crash/no-replay and guarded Dell refresh.
4. Verify a live existing BSA400 cycle advances code autonomously and does not create console windows. Conditional paid Codex usage must remain disabled until scoped approval and physical no-focus verification.
5. Add genuine two-role Gemini original-PDF review transport and verified independent academic signing before 107/429.

This document is factual development evidence and does not claim the integration or autonomous science stages are complete.
