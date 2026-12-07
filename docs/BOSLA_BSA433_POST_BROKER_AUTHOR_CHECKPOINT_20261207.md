# BSA433 — Durable post-broker native-author status

7 December 2026. Following protected BSA431/BSA432 PR #277, the actual
existing Dell-115 scheduled BSA400 task successfully started non-Codex
BSA415 PID 18896, verified the original stalled BSA419 repair draft was
cleared with zero sends, selected distinct unsigned Serway task 29de2357,
and created one fresh task-specific Chrome response journal. Its following
15-minute scheduled run verified PID 18896 was already running and launched
no duplicate. The signed independent academic count stayed 106/429.

**Observed architectural contradiction:** the existing BSA400 run_once
writes last-completed.json BEFORE it invokes the scoped BSA431 broker, so
the durable original BSA400 status still said
BSA413_UNRESOLVED_CREATIVE_WORKER_ABSENT while the actual BSA431 receipt
said BSA431_EXISTING_AUTHOR_REPAIR_UNCERTAIN with existingPid=18896.
The main() path only modified its in-memory printout. Such a conflicting
checkpoint misleads future sessions and can recreate unnecessary recovery
work; no unsupported progress claim should replace this discrepancy.

## Normal-path repair

BSA400's independent signed-science source verification remains read-only.
After the separately authorized BSA431 broker verifies or launches one
BSA415 author, new _checkpoint_verified_native_author confirms the
post-broker status belongs to one of four whitelisted outcomes. It
preserves the read-only-science checkpoint under readOnlyScienceSweepStatus,
sets the final top-level result to an accurate BSA433 launched/running/
running-uncertain status with the real broker PID, and retains all original
academic blockers and accepted count unchanged. In particular, an
unresolved BSA419 repair is a living process but NOT a scientific PASS,
not verified code progress, and not permission to merge or publish.

The BSA400 controller first re-acquires its kernel singleflight lock,
checks the current protected-main SHA, independently accepted source
count, and exact audited completion timestamp against the durable
last-completed record; if another controller has changed that record,
it fails closed without overwriting. It then writes BOTH
BoslaBSA400/last-completed.json and last.json using the existing atomic
write helper. No new scheduled task or model, no change to the existing
Windows Task Scheduler action, no Codex, paid model API, private credential
export, unreviewed GitHub merge, HMAC sign or student publication.

## Required proof

Unit/fault tests in test_bsa433_native_author_status_checkpoint.py
cover both atomic durable records, accurate launch versus preexisting
worker, transparent uncertain status, failed broker hold, missing native
PID, unauthorized science or code merge, unknown status, and concurrent
scientific checkpoint mismatch. Retain all earlier BSA4 historical tests.
Require recurrence registry and recovery-contract validation, reviewed
manifest, GitHub latest exact-head Windows push+pull_request CI,
protected main merge and clean Dell-115 installation without damaging
the active native BSA415 worker.

This closes the misleading *status* feedback loop, not the remaining
unattended authenticated-Drive lease renewal, independent scientific
review, verified code integration and automatically signed 107/429
dependencies. The science count is still 106/429.
