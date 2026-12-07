# BSA432 — Resume from an aged exact unsent browser-repair draft

7 December 2026. Follow-on to BSA431 in the existing-task persistent native
development architecture.

## New observed root failure, not a speculative workaround

Real Dell-115 BSA415 Python worker PID 18656 (started 21:31:43 MYT) had
repeated `BSA419_REPAIR_OUTCOME_UNCERTAIN` for more than 240 cycles after
attempting source-bound Serway §9.1 task
`12292313e018b444b172556d8e27a765a00d2aab4b9459ec4d6d174ad158056d`.
The earlier BSA431 age-gated nonblocking lane selection was necessary but
insufficient: the existing Chrome project's ProseMirror composer had nonempty
text. BSA429/BSA430 correctly refuse to abandon a user-owned draft on
New-chat navigation, so the worker could not transition.

A native read-only live Chrome probe on the exact dedicated owner Chrome
PID 14076/HWND 30017974 in interactive session 1 found:
- Authenticated project conversation exactly matches the original
  `MODEL_REPLY_REJECTED` receipt URL ending
  `6b16b815-d034-83ec-8373-a4a8f6ab7dfc`.
- No active "Stop generating" button, one ProseMirror composer present.
- The composer contains precisely the **worker's own** one-time BSA419
  repair request, reconstructed from immutable original Serway job,
  archived malformed model SHA and original source-bound paths.
- Normalized complete text digest on both browser and reconstructed prompt
  is SHA256 `7573bb24d6b6fcaf0321e46dfc8ce61a9ea2237e78f3db58689631a77df95987`.
- The repair journal's immutable `promptSha256` exactly matches the
  reconstructed original prompt:
  `adcd49336e24b3e42fb59843c857cbf6a616410015b70d105d55f35cdfd01d57`.
- Its journal remains `REPAIR_OUTCOME_UNCERTAIN`, possibleSend true,
  replyConfirmed false. This is not an academic verification or a proved
  no-Send event. It must not be resent or silently marked failed.

## Strict BSA432 normal-path remedy

The actual existing `v3_noncodex_existing_chrome_uia` adapter now exposes
`clear_exact_worker_owned_repair_draft`. It checks exact current signed-in
owner single-tab Chrome identity, untouched original source conversation
URL, exact full original prompt and SHA256 tied to the immutable repair
journal, non-generating response, no changed user text. **Only if the entire
composer equals that exact worker-written repair prompt** may it clear that
known residual with a bounded empty-readback. It does not Send a model
request, create another tab/profile or alter any original repair receipt.
A nonempty composer containing even a single additional user sentence is
a strict hold: no clearing, no navigation, no retry.

In the normal BSA415 `--loop --continue-independent-lanes`, after a
time-bounded truly uncertain one-time repair is verified, helper
`_clear_journaled_aged_worker_repair_draft` reconstructs exact source
task/reply/repaired request and writes a separate, evidence-bound
`known-worker-draft-<repairIdentity>.json` receipt. After (and only after)
actual verified empty composer, BSA431 can dispatch a different independently
source-eligible task. **The same source-bound cleanup executes at fresh BSA415
startup, before the independently eligible task queue is selected, under the
existing singleflight lock.** Otherwise the BSA426 selector would first skip
the old uncertain repair, never enter its cleanup branch, and leave the old
composer blocking the new task forever. A no-send `--probe` never clears the
composer. Old possible Send remains unresolved and immutable; no academic
accepted count change or learner publication is permitted.

## Acceptance and release gates

`tests/test_bsa432_exact_worker_unsent_repair_draft_cleanup.py`
contains no-send, foreign-chat, changed-user-draft, generating-response,
wrong-SHA, missing-auth, idempotent-empty and exact-copy real historical
Dell private journal fault controls (real private copy skipped by GitHub CI).
Older BSA431 handoff regression also verifies cleanup is invoked before
independent task dispatch.

Require full Dell BSA4 historical tests, executable recurrence registry,
reviewed PR manifest, latest exact-head GitHub push AND PR Windows CI,
protected main merge and clean Dell owner refresh. Then verify the actual
old worker has safely exited without mutating its original one-Send
journal, launch a BSA415 worker using the **existing** BSA400 scheduled
task and observe the exact BSA432 residual cleanup and subsequent source
task dispatch. A native PID or a deferred task by itself is not proof of
a science acceptance or a complete unattended cycle.

The original Serway instructor PDF source SHA256 stays
`cdbea066436ace273b94aedc2eb1b22f94d0fd5b0b3f810d6bfc27469a5e7b50`,
candidate SHA256 stays
`454715ec1a3e23ce19099d4f1ed56babb1de3c8561473b9072c6e01ffbae9c38`,
genuine signed high-water stays 106/429 until separate HMAC source-science
verification. No Codex, paid API, new scheduled task, unreviewed source
execution, automatic GitHub merge or course publication.
