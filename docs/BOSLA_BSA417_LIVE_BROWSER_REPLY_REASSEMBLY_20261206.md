# BSA417 — Recover real fragmented browser LLM response without resending

## Actual Dell-115 reproduction, 6 December 2026

After BSA416 merged to protected main at edc4f5062c6348105dc572583aebf3daf6add9e1,
native Windows UIA BSA415 authored its first live A106 source-bound
request in the SAME user-authenticated Dell Chrome session. The ChatGPT
project conversation remained under the verified BOSLA project URL.

A durable one-Send journal was saved at 15:17:16 UTC. The model completed
the reply. Yet BSA415 repeatedly classified its Send outcome as UNCERTAIN
because its UIA extractor required one Text element to contain the
entire JSON. In the actual Chrome accessibility tree the code response
was syntax-highlighted into 311 adjacent Text nodes, not one.

The real response was assembled and privately retained on Dell under
LOCALAPPDATA/Microvid/BoslaBSA415/raw-unreviewed-A106-c2fa8a7b00c0affa.txt.
The reconstructed 10,427 UTF-8 bytes hash to
c2fa8a7b00c0affa70a4cb3ec35d2c17c40cdebaa8f1c2ad07b6bdf15decfd2e.
The dedicated window's last "ChatGPT said:" marks the exact assistant
response boundary, after the user's own model prompt. "Latest response"
marks the end of code/text before model UI metadata. A real live
read-only test of the reviewed BSA417 extractor reproduced the exact
same SHA-256, without making another model call.

## Persistent fix and quality boundary

The verified BSA417 adapter now reassembles the last assistant turn
from bounded UIA Text fragments inside that unique one-tab authenticated
BOSLA window, only after response generation has ended. It never
accepts a proposal from the preceding user prompt, older assistant
replies, another project, a second Chrome tab, an unverified browser
window or an incomplete stream. Once extracted, the raw response is
passed to the **existing independent strict code JSON/source/task/head
validator**. A completed but malformed model answer must be recorded
as MODEL_REPLY_REJECTED, not falsely reported as no model answer.

The actual first model-produced A106 response was NOT valid strict JSON:
it contained unescaped source-language quotation marks/backslashes
inside files[].content. Therefore even after correct accessibility
reassembly it remains **UNTRUSTED AND REJECTED**, not genuine academic
evidence. This fix does NOT silently rewrite the model's science
or execute any generated file. A separately reviewed format-repair
worker/follow-up or new source-bound author proposal is needed, each
with its own durable one-Send journal and no blind replay of the
existing request.

No new scientific admissions: original HMAC high water remains
105/429, with genuine A106 answerLogic still unsigned. No Codex,
API credits, new scheduled tasks, private PDF upload or student
publication. BSA417 corrects real I/O evidence classification; it
does not alone deliver the true A106->A107 uninterrupted scientific
development milestone.

## Regression and acceptance

The suite explicitly reproduces 300+ syntax-highlighted fragments,
invalid model JSON, complete standalone JSON, partial in-progress
generation, response-source containment, duplicate-turn isolation,
oversized reply, cross-origin diversion and wrong multi-tab browser.
A live Dell exact SHA-256 comparison verifies the actual real A106
model output reassembly.

Protected two-check GitHub validation and owner main refresh are
mandatory. The old BSA415 native process must be reconciled and
restarted only once against the exact merged head, preserving the
existing write-ahead journal, and MUST NOT resend the first A106
request. Record the completed malformed response as rejected,
preserve evidence and keep academic proof admission OPEN.
