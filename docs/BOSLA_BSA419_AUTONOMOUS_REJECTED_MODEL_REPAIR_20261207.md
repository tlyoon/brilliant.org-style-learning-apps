# BSA419 — Autonomous source-bound rejected model repair (without resending A106)

## Root cause and real reproduction (7 December 2026, MYT)

After BSA418 PR264 merged into protected main (8afafab), Dell-115 correctly
recovered the FIRST authentic A106 browser code proposal and marked it
MODEL_REPLY_REJECTED. The original untrusted response was invalid JSON and
contained invalid Python syntax/indentation. Genuine signed academic proof
remained 105/429.

The BSA415 normal long-horizon loop had an explicit branch that terminated
upon BSA417_COMPLETED_MODEL_REPLY_REJECTED. A subsequent PREVIOUS_PROPOSAL_REVIEW_REQUIRED
also never invoked a code-repair author. The controller stopped after
classifying a genuine development blocker rather than dispatching the obvious
next repair. Merely writing a report or waiting for another user nudge does
NOT meet the live v7.1 master contract.

BSA419 removes that early stop. Its normal runner checks the ORIGINAL
durable A106 one-Send record and exact immutable original source/task/field
fingerprints, then automatically dispatches a SEPARATE format-repair proposal
to an existing authorized authenticated ChatGPT browser. It never deletes,
rewrites, or resends the first A106 request. The repair phase has its own
SHA256 identity, independently fsynced write-ahead receipt, bounded output
format, and strictly quarantined result. The raw rejected reply is preserved
privately for any future repair; private data is not committed to GitHub.

The original ChatGPT deep link sometimes redirects back to chatgpt.com and
cannot be re-entered through existing Chrome. BSA419 has a guarded alternate
route: use a fresh BOSLA-project page in a new ONE-tab window of the SAME
already signed-in regular Chrome profile; include the exact original
SHA-verified rejected output as untrusted context in the new repair request.
This is a new format-repair phase, not a blind retry of original A106.
Browser window/account/project, safe draft, no duplicate Send, prompt size,
and response origin remain strict preconditions. Never touch unrelated tabs,
copy cookies, use Codex or paid APIs, or schedule a new task.

## Format and review gates

The model is asked for explicit BEGIN/END delimited, fully indented Python
files rather than nested JSON-encoded Python sources (the root formatting
failure). This response is checked for exactly the original two model file
paths, valid Python AST, forbidden imports, new-file-only path restrictions,
and source/task/head metadata. All good files are quarantined pending
INDEPENDENT verification against the exact Serway instructor PDF and frozen
candidate, plus controlled regression/adversarial tests and protected
GitHub PR review. A model cannot independently sign its own scientific
output. No signed academic count advances merely by generating code.

A real safe live check found the original signed-in Chrome PID 14076. The
original dedicated project window had returned home; another one-tab regular
Chrome project window was verified with an authenticated account control
and BOSLA project selected. The old original deep link redirected home,
so the new project-chat fallback is necessary. The original 10,427-byte
model response and 105 signed source task retain their original SHA.

Acceptance is not a superficial polling heartbeat: protected CI on BOTH push
and PR for the exact SHA, guarded merge to main, clean owner checkout,
validated original science/HMAC source, real private repair Send journal,
quarantined syntactically valid Python files, independent source review,
A106 signature and automatic next A107 dispatch are separately verifiable
gates. Until all complete, long-horizon autonomy is NOT proven. BSA419 is
a permanent routine for this recovery class, not a claim that all 429
academic tasks have been finished.

## Regression coverage

Tests fault-inject rejected original JSON, new ChatGPT project fallback,
cross-head original journal lookup, missing/tampered raw data, exact
one-Send repair, uncertain Send recovery, malformed Python, foreign
conversations, unsent drafts, incomplete fences, and the normal BSA415
loop automatically handing off a rejected model response. The previous
BSA415-418 and BSA400 regression and recurrence checks must still pass.
No new scheduled task, Codex, paid API, or student content publication.
