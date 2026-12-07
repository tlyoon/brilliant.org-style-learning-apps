# BSA429 — A new scientific task must own a distinct completed Chrome conversation

7 December 2026. Actual Dell-115 Windows Chrome, signed original instructor
Serway §9.1 106/429, immutable source SHA256
`cdbea066436ace273b94aedc2eb1b22f94d0fd5b0b3f810d6bfc27469a5e7b50`,
frozen candidate SHA256
`454715ec1a3e23ce19099d4f1ed56babb1de3c8561473b9072c6e01ffbae9c38`.

## Reproduced failure and historical cause

After protected BSA428 merge `6fd160ac34e3f4a77e8b9b7c1c6299aefb503232`, the
actual unscheduled BSA415 non-Codex Dell worker reconciled original hints/0
`a317b274...` ChatGPT response without a replay. A separately journaled
one-time format repair was genuinely submitted in the same original ChatGPT
conversation and its completed output was rejected as
`BSA419_REPAIR_FENCE_UNCLOSED`. BSA426 then successfully recorded a handoff to
different source-bound hints/1 task `1b1d3e14...` with signed count still 106.

**New critical defect**: BSA416 clicked the Bosla project "New chat" button
but only checked the project origin; it did not require that the previous /c/
conversation had actually been replaced. A previous assistant repair response
was then mistaken for hints/1's new code reply. Immutable distinct Send
journals on Dell contained the **identical** Chrome URL:
`https://chatgpt.com/g/g-p-6aaa9eee1a2c81918790af188ada29cf-brilliant-style-learning-app-development/c/6b169650-cde4-83ec-bf0c-796e86db5fd5`.
The second model reply archive was unrelated to new source task and was
misclassified as `MODEL_REPLY_REJECTED` for hints/1. Its attempted repair
raised `BSA419_MISSING_UNIQUE_MODEL_FILE_PATHS` and ended the worker. A
separate live read-only Chrome UIA check still saw "Stop generating" in the
original chat: an empty project draft had not been proven. The issue is
**source-task/Chrome-conversation identity**, not a scientific failure.
BSA417, BSA418, BSA419, BSA426 and BSA428 previously addressed nearby
response, retry, format and dispatch defects but had not tested this bridge.

## Reviewed normal-path recovery

`app_generator/runtime/v3_noncodex_existing_chrome_uia.py` now requires a
different, empty project draft with no prior assistant text, no user-owned
composer draft, no old generation and no foreign /c/ conversation before
preparing an independently source-bound new task. It refuses to record a
new original model Send if the browser chat stays in the previous /c/ thread.
After an original task Send, it only accepts a reply from a freshly allocated
Bosla /c/ conversation; a prior assistant response cannot satisfy the new
task. Same-conversation BSA419 *repair* remains a separate, explicitly bound
once-only mode; authenticated exact original conversation is required there.

`scripts/bosla_bsa415_browser_noncodex_author.py` verifies original
immutable receipts for distinct task IDs sharing a source-bound Chrome /c/
URL, persists a scoped `conversation-collision-<jobIdentity>.json` incident,
quarantines only the **later** misbound technical task as
`BSA429_CROSS_TASK_CHROME_CONVERSATION_QUARANTINED`, and allows BSA426 to
consider another independently eligible unsigned source task. It does not
alter/erase/replay the original Send or any original model reply and never
creates HMAC scientific acceptance. A still-generating predecessor is a
bounded transient hold; unchanged or foreign chat never authorizes a Send.

## Verification and release boundary

`tests/test_bsa429_verified_chrome_conversation_transition.py` exercises
real immutable Dell hint0/hint1 journal copies, strict transcript identity,
no duplicate send, preserved unsent user draft, in-progress generation,
stale response, failed UI new-chat click, and same-loop handoff. BSA416 mock
for a new JSON Send now models a genuine newly allocated /c/ URL. Windows
BSA419/BSA426/BSA428 tests must remain green. Test the actual guarded
new-chat transition in the authorized original single-tab Dell browser
without new Send as appropriate. No claim that UI navigation was verified
live when the source chat was still generating.

Before deployment: execute expanded Dell Windows regression and historical
recovery checks; validate recurrence/manifest; push reviewed feature branch;
require **latest exact-head** hosted Windows push+PR GitHub CI; protected
main merge; clean Dell executor checkout refresh. Then run bounded source-
authenticated browser next-stage reconciliation with no model Send replay.

**No Codex, new scheduled task, paid API, cloned credentials, student
publication or synthetic 107/429 acceptance.** BSA400's installed scheduled
supervisor is separately read-only; its presence does NOT prove unattended
novel code generation or fully automatic GitHub merges across chat sessions.
That remaining architecture gap requires a genuinely authorized persistent
creative-code author and independent reviewer, not a status label.
