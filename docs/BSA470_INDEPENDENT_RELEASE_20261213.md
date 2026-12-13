# BSA470 — independent protected-code recovery and merge-intent safety

BSA470 is a **source repair candidate**. It becomes a production fix only after
genuine protected integration, guarded Dell-115 readback, two native 900-second
cycles and independently witnessed successor dispatch. Green local tests or a PR
cannot authorize themselves.

## Original recurring defects

1. BSA444 imported the live BSA400 controller for atomic state I/O, creating a
   direct source dependency during repair of that same controller.
2. BSA443 and BSA444 accepted identical pre-existing merge-intent records and
   could attempt a second GitHub merge after an uncertain prior response.
3. Windows checkout CRLF conversion invalidated SHA-pinned BSA443, BSA444 and
   BSA456 code-authorization policies, causing false authorization holds.
4. A matching local BSA456 owner JSON record does not alone prove that an
   authenticated owner issued it.

## Permanent source mechanisms

- scripts/bosla_bsa470_state_io.py is a controller-free, bounded atomic state
  adapter used by both integration brokers; it cannot authenticate a reviewer.
- scripts/bosla_bsa470_independent_release.py is a separate finite L0/L1
  entrypoint. It can run without the BSA400 process. It verifies the reviewed
  local master and original authenticated-lease record, current protected main,
  the original SHA-pinned Serway source/candidate, and independent HMAC-backed
  existing academic progress **without requiring a BSA400 checkpoint**. An
  existing native checkpoint is optional corroboration; missing or stale
  checkpoint/main cannot block direct signed-science verification. It then
  invokes the incumbent BSA444 authorizer.
- All identical previous merge intents now require original-outcome readback.
  A repeated source effect never means "send merge again."
- Repeated identical scoped permission holds have one content-addressed
  durable record. The separate safe-lane selector returns a proposal,
  never invented worker-start or effect authorization.
- The .gitattributes file preserves LF for six SHA-pinned authorization
  documents. Pinned policy contents and owner permissions do not change.

## Invocation and trust boundary

The module's default action is source-bound release inspection, with no
GitHub mutation. Its --execute option remains restricted to the actual
installed original owner host paths and a fresh authenticated master lease.
All original-source science checks and protected BSA444 peer/standing gates
still apply, with exact hosted push and pull-request CI, host exclusion,
singleflight intent and readback.

For L0, a local exact-owner JSON file without separately authenticated
origin is a permission hold, never a merge entitlement. The code cannot
create owner approval, count a model's review as an independent human approval,
sign scientific progress, call paid AI providers, make a new scheduled task
or publish student material. A fresh owner-head authorization is one external
trust boundary, not a repairable Python exception.

## Historical and hostile acceptance

The registered BSA-20261213-470 tests cover signed-source reproof, wrong
or expired master lease, forged owner-only local scope, duplicate merge intents,
changed head, malformed state, repeated holds, unsafe action, independent QA,
wrong host path, and no new scientific admission.

Release evidence must be captured separately as tested, hosted CI,
authentically authorized, protected merged, native deployed, two scheduled
900-second witnesses, and distinct successor dispatched.
Keep the academic frontier 106/429 unless a new original independent science
receipt proves otherwise. No code candidate grants itself review authority.
