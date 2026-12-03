# BSA390 — Isolate frozen C3 historical failure from independent Serway science

**Date:** 3 December 2026, Dell-115, Bosla only, non-Codex.

## Reproduced blocker
Current private Bosla development head `54fa709a3b23902a3e3e33a6c75a65a0eccd0abe`
passed both hosted exact-head GitHub CI runs, the genuine 108/698 Selenium
browser checks, and V1–V16 private-only technical gates. The genuine
V17 C3 read-only dispatcher attempted both historical Nov 4 tasks and
recorded both as signed `READONLY_TASK_QUARANTINED`; V17 status was
`V17_SCIENCE_C3_READONLY_TASKS_QUARANTINED_NO_RELEASE`, NOT C3 PASS.
V18 then stopped immediately with `V18_GENUINE_SIGNED_V17_REQUIRED`
despite being an independent original Serway Section 9.1 source audit.

The authentic Nov 4 C3 frozen metadata/drafts were unavailable at
the expected project predecessor root on Dell-115; an equivalent
archival file was not found in Yoga6's Microvid project tree.
Do not invent replacement C3 records, replay the failed provider
requests, or reinterpret the failed historical campaign as successful.

## Narrow fail-closed repair
V18 retains the original strict signed-success V17 path. It now also
accepts a V17 **signed failure quarantine for independent tasks** solely
as proof that C3 was isolated, provided:
- V17 exact current Git head, proposal, hash, original C3 failed status,
  zero model/PDF calls and explicit no-acceptance/no-deploy fields pass;
- all expected V17 task RESULT files are present with independently
  verified full SHA integrity, exact source V16 receipt linkage, named
  task ID and handler, expected task order/state and matching V17
  task-result fingerprint;
- all quarantined records retain the documented error class;
- any genuine, separately successful C3 task result is still scoped as
  its own private, no-release result.
Missing, forged, conflicting, foreign, approved, or altered task receipts
all fail closed. The specific independent V18 original-textbook audit
may proceed, but V17 C3 itself stays quarantined. V18 pre-call records
`independentC3QuarantinedTasks` and
`independentC3ScientificAcceptanceGranted=false`.

## Real-source evidence and regression
On Dell-115, the actual SHA-bound original Serway local source
`cdbea066436ace273b94aedc2eb1b22f94d0fd5b0b3f810d6bfc27469a5e7b50`
was independently read and rechecked in the unmodified original V18
source verifier: 18 source-location proofs, 6 exact arithmetic witnesses,
zero formal academic PASS and no release. No external PDF, model call,
Gemini, Codex or provider fallback occurred.

Six new positive, restart and adversarial fault-injection tests in
`tests/test_bsa390_v17_isolation.py` pass; the existing original
V18, V17, final-two, learner browser and source-only tests also pass.
The current-head 86/429 source-bound **formal** academic acceptance is
NOT increased by this repair.

## Next checkpoint
Push BSA390 as a private development-only PR; require two exact-head
GitHub CI PASS runs before integration. Dell-115 then must fast-forward
and reconstruct its new full Git-head V36 signed owner evidence before
A88 can be considered. If the old frozen C3 audit is later available,
reverify it separately without retroactively overwriting this genuine
quarantine. Continue other eligible original Serway tasks automatically.
