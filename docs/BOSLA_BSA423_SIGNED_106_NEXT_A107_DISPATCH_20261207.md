# BSA423 — Signed 106 HMAC frontier must select the first genuine unsigned A107

## Real observed issue

On 7 Dec, a verified original-instructor Serway A106 semantic source-proof
passed, a new HMAC A106 receipt was signed and independently reverified,
and PR267 merged to protected main at e0224cc2a656dedf3da22f57b16d3ae6dda24adc.
The true academic high-water became **106/429**, leaving **323** unsigned tasks.

However the canonical signed-roster selector in
`app_generator/runtime/v3_incremental_signed_science_progress.py::STAGES`
was frozen at 105. The BSA411/BSA415 long-horizon science controller
would therefore continue to reopen the old 105 receipt and reselect A106,
even after the HMAC A106 acceptance. This is a concrete repeated
post-merge signed-frontier refresh defect—not a genuine scientific
blocker—and directly contradicts the universal contract's advance rule.

## Durable reviewed fix

BSA423 registers 106 as the highest trusted original-source HMAC science
frontier ahead of the old 105 and all historical stages, using the
existing BSA421 verifier and exact signed frontier file. The BSA421
verifier now exposes `currentGitHead` in the same field name required
by the STRICT existing independent-stage validator, while retaining
its previous `currentSignedSourceHead` referent and full signed
original-PDF receipt integrity verification.

BSA411's existing source-grounded queue subtracts the full 106 signed
IDs from the immutable 429 canonical tasks and chooses the next
eligible A107, without reusing A106 or treating any model message
as a signature. The A105 fallback MUST fail closed if the newest
106 frontier exists but does not pass HMAC readback. It cannot report
a lower stage simply because 106 verification failed.

BSA423 includes realistic adversarial tests for monotonic 106 frontier
registration, wrong or duplicated accepted IDs, wrong source code head,
corrupt HMAC, silent 105 fallback, exact remaining task count, safe
read-only source selection, and a real Dell original Serway/HMAC
integration test (skipped in public CI lacking private source data).

## Actual GitHub CI regression and structural permanent repair

First BSA423 feature commit b8a177468b352740a6e239eadf5bfd409448be4a
failed the full GitHub validation workflow, although the genuine Dell 106
signed-source regression was green. Nine inherited tests (BSA400, BSA402,
BSA405, BSA406, BSA408, BSA409, BSA410, BSA412, and v140) hardcoded
the numeric positions of old academic STAGES and assumed maximum 105.
Prepending genuine HMAC 106 shifted those legacy indices, producing nine
false failures. This was not a new scientific failure nor a reason to
drop the authentic 106 frontier. The correct permanent test repair is to
assert each historical 105-and-below stage in its own stable filtered
subsequence, preserving all prior order/name assertions, while new
independently verified 106,107,... may be safely prepended. All nine
stale CI tests have been repaired in their original test functions.
Real Dell subset of 86 regression tests passed after this update
(including original Serway source/HMAC test; one optional skip), as did
recurrence and content validation. Hosted exact-head push/PR CI must
be rerun for the new feature SHA; never merge the earlier failed SHA.

## Success criteria

- Authenticated Dell private signed A106 + source readback returns
  exactly 106 signed and 323 remaining, with no new signature.
- Next unsigned task differs from canonical A106, includes true
  original Serway source and a frozen field SHA, and can be bound
  to the new non-Codex code author without another user nudge.
- Strict push+PR exact GitHub CI and protected main integration
  preserve new code; no bypass of BSA422 latest-run CI checks.
- Production job must actually dispatch the A107 proof path;
  correct source selection is a mandatory but not sufficient
  long-horizon development acceptance.
- No Codex, paid model APIs, new scheduled tasks, student publishing
  or fabricated academic evidence.
