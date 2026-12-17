# BSA493 — reuse historical uncertain-Send recovery (BSA415 / BSA431 / BSA432)

## Recurrent failure and original historical fix

The owner's December 17 Dell-115 evidence is not a new kind of dependency:
the earlier browser model writer BSA415 and its BSA426/BSA431/BSA432
continuation already defined the correct non-circular recovery rule.

1. Write the potential-Send journal **before** the irreversible effect.
2. Never infer "never sent" from an empty log, missing answer, absent
   summary, crash, or silent child.
3. Independently re-open the original source-bound identity and exact
   immutable attempt/reply receipt. Do not erase it or change its status.
4. When no actual original worker remains and enough real time has passed,
   classify the attempt as **aged, uncertain and non-replayable**; one such
   durable deferral can allow a *different* independently eligible task to
   proceed. It does not reopen the same Send.
5. Reuse the historical registered repair and fault regressions, rather than
   inventing another self-authorized worker or indefinite polling loop.

The current BSA465 path reused (1)-(2), but the A107 attempt did not produce
a terminal receipt, and BSA489 permitted only a new-task plan. The result was
a repeated `BSA489_UNTRUSTED_ENGINEERING_PLAN` and
`BSA490_PRIOR_OWNER_CODEX_CLAIM_REQUIRES_RECONCILIATION` after the BSA491
resident successfully started. The original authorizing source evidence
and claim must not be discarded merely because the 0-byte Codex log suggests
a pre-process exception.

## Original live evidence, read only

On Dell-115, the immutable case is
`d6898f07b5745da8886e81fab4db216e5f08ad88e1bce789e28ac0e90442eee8`
at protected main
`13fa039b0cdd4fdd48eb888ec9c2a3d3373a5444`.
The original claim hash is
`4c0e6615030e6523a14f429fd610a22b31b6f41574b1a28f33980a3afde04a21`,
created 2026-12-16 23:51:42 UTC. It has the reserved-before-possible-Send
status and an untouched write-ahead
`BSA465_CODEX_RESULT_MAY_BE_UNKNOWN` outcome. There is no terminal
`completed-<claim>.json`, the original log has zero bytes, and no model
summary was observed. No Codex process for that original isolated worktree
was observed at the read-only check on December 17, 2026.

**Safe classification:** `BSA493_AGED_UNCERTAIN_CODEX_DEFERRED_NO_RESEND`.
This is NOT evidence the model Send did not happen, NOT an authorization
to retry A107, and NOT approval of a new scientific result.

## Permanent code integration

- `scripts/bosla_bsa493_historical_uncertain_codex_recovery.py`
  reuses BSA431's age-qualified, immutable exact-identity deferral pattern
  with BSA465's existing SHA-validated `read_claims`. It validates the
  write-ahead outcome and genuine terminal receipt, checks the actual
  worker process, waits for the original age guard and persists precisely
  one content-addressed reconstruction under `BoslaBSA493/reconciled`.
  It does not mutate the original claim, outcome, log, summary, GitHub
  claim or isolated worktree and cannot send a model request.
- `scripts/bosla_bsa489_engineering_handoff.py` recognizes the
  BSA465 `RECONCILE_ALREADY_RESERVED_CODEX_TASK` state only when it
  independently re-opens its real original BSA460 source case. It invokes
  BSA493 and reports a **prior claim under reconciliation**, not a new
  unconsumed engineering task.
- `scripts/bosla_bsa490_independent_l3_executor.py`, dynamically reloaded
  by the already-running BSA491 native resident, now invokes the same
  historical reconciler for the original claim. Invalid evidence continues
  to fail closed; an old unknown result cannot be re-sent, and any genuine
  distinct task must have new independent source evidence.
- `scripts/bosla_bsa492_owner_resident_bootstrap.py` accepts a
  BSA489 historical no-resend state only after independently checking the
  BSA493 classification and its exact SHA. The native owner-context
  resident therefore remains recoverable on later logons, without treating
  the old claim as model authorization.
- Adversarial regressions check the exact old claim, corrupted journal,
  active worker, recent task, empty log, unexpected new output, existing
  terminal evidence, duplicate deferral, legacy unknown-history refusal,
  handoff and owner resident recovery.

## Acceptance and limits

- Offline source tests, exact-head CI, separate protected release approval
  and native owner BSA475 refresh must be verified individually.
- After protected integration, confirm a real owner BSA449 tick reports
  `BSA489_PRIOR_CODEX_CLAIM_DEFERRED_NO_RESEND` and BSA491 reports
  the BSA493 no-replay classification, without a new claim or model Send.
- The original A107 scientific-review/transport problem remains separate.
  This repair removes the **recursive reconciliation reporting** and
  restores eligibility to select a *different genuinely independent local
  engineering task* when one exists. It cannot conjure an authorized
  reviewer, complete an unknown model request, or certify two subsequent
  code integrations.
- Do not mark autonomous long-horizon code development "working" based
  solely on this forensic deferral. Prove new source-bound task, actual
  verified code output, independent CI and protected integration.

The universal contract's "historical repair first" rule should route
future BSA465 uncertain attempts to this existing BSA431/BSA493 family,
not require repetitive manual authorizations or reset old claims.
