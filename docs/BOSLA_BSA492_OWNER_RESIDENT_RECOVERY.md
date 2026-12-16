# BSA492 — permanent owner-session resident activation recovery

## Why this repair exists

History repeatedly returned to the same incomplete state: a source-bound task
was selected and verified, and a separate BSA491 resident executor was merged
and installed, but no existing owner process started it. Asking the owner to
paste PowerShell commands or create a Startup shortcut would merely hand the
unfinished automation step back to the user. Successful CI or a prepared
BSA489 handoff is not a started development worker.

## The non-circular mechanism

The existing `BoslaBSA400-NoCodex-Dell115` Windows scheduled task already
executes the reviewed `scripts.bosla_bsa449_windowless_supervisor --once`
under the owner's normal Windows identity every 15 minutes and at logon.
BSA492 is now invoked **only** in that genuine native BSA449 entry, **after
the BSA400 deterministic no-Codex controller returns**, and never from
injected test entrypoints. No new Task Scheduler registration, Startup link,
PowerShell window, administrator approval, or owner impersonation is used.

To qualify for BSA491 process recovery BSA492 reopens and verifies:

1. Reviewed current SHA-pinned L3 source authorization. The L2 task remains
   `codexAllowed=false`, has no direct Codex Send permission, and cannot
   self-approve review, merge, science, or publication.
2. Actual clean, exact Git protected-main checkout. A BSA475 source refresh
   in the same process is not enough; another normal owner tick must import
   the new source before starting a distinct worker.
3. A fresh authenticated BSA485 Google Drive master exchange.
4. The correct-head BSA488 actual input-desktop **no-Send** proof, explicitly
   marked `modelSendAuthorized=false` and `independentWitnessVerified=false`.
   This proof does not authorize an actual model Send.
5. One real immutable BSA489 request, reopened through its original BSA460
   case digest and scientific frontier; a mere status string is insufficient.
6. A Windows owner token SID matching both the checked-out repository and the
   native Python executable file's owner SID. This is verified through
   pywin32's real process token and file security descriptors. The
   `CodexSandboxOnline` Desktop Commander account is rejected, not upgraded.
7. An actual process inventory showing no existing owner-owned BSA491 loop.
   If one exists, preserve its PID and do not duplicate or restart it.

When those facts hold, the owner-context BSA449 invokes
`pythonw.exe -B -m scripts.bosla_bsa491_independent_l3_resident --loop`
with `CREATE_NO_WINDOW`, `SW_HIDE`, no shell, no terminal streams, and
the exact current source working directory. The child remains independently
running when BSA449 exits; its own `supervisor.lock` prohibits duplicates.
The existing 15-minute BSA449 action checks again and restarts a missing
resident after a normal Windows login, without creating a new scheduler.

**No false success:** A successful process creation only records
`BSA492_OWNER_L3_STARTED_PENDING_RUNTIME_VERIFICATION`; a pre-existing
verified process records `BSA492_OWNER_L3_RESIDENT_ALREADY_ACTIVE`.
Neither is a Codex model result. BSA490 still rechecks live source, isolated
worktree, original case, independently authorized model Send, fresh Google
Drive master, global GitHub claim, anti-replay, no-popup real input-desktop
observation, and the current model quota. Model uncertainty or previous
same-case claims cannot be cleared or retried by BSA492. Scientific
admission, review, protected release, and publication remain separate.

## Acceptance tests, not claims

- Adversarial offline tests cover owner SID refusal, stale or dirty source,
  foreign or duplicate process, executable type, wrong master/preflight,
  invalid handoff, actual `CREATE_NO_WINDOW` arguments, and child exit.
- Exact-head GitHub CI, owner's technical protected merge and guarded
  BSA475 source refresh are separately required.
- On live Dell-115, the first subsequent genuine scheduled BSA449 owner tick
  must emit `ownerL3ResidentRecovery`, and the child PID must be seen under
  `USM\\tlyoon`. Its BSA491 last.json must advance to a real `checkedAtUtc`.
- Genuine Codex Send, a verified code proposal and protected integration are
  **further milestones**. Neither a PID nor the resident loop alone proves
  BOSLA has resumed long-horizon code development.
- Acceptance of continuous autonomy requires two distinct new development
  tasks completed and independently verified without any manual prompting.

This implementation repairs the **recurring startup handoff**, not every
possible scientific-review or provider availability blocker. New blockers must
be assigned to their proper gate and repaired once rather than causing a
recursive request for the owner to repeat the startup procedure.
