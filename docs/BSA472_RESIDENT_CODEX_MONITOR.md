# BSA472 — resident 15-minute BOSLA development monitoring

## Scope and trust

This is NOT an OS scheduled task. It is one user-launched, continuously
resident, headless Python process with monotonic 900-second checks. It can
run on Dell-115 while the user works without opening any Python, Anaconda,
PowerShell or Windows console. It does not replace the existing BSA400
No-Codex controller task.

The monitor observes original evidence: BSA400 last-completed.json and
GitHub PR plus exact-head CI. ChatGPT messages are not executable evidence.

Decision hierarchy:
- Missing current GitHub evidence: request source readback, never guess.
- In-progress CI: wait without model calls.
- Failed hosted CI: prefer registered deterministic repair, original
  error inspection and read-only QA before Codex.
- Missing genuine technical or science reviewer/owner authorization:
  persist one exact-scope request; no repeated Codex on the same hold.
- Novel failed source-grounded engineering step: conditional Codex,
  first gpt-6.2-sol medium then gpt-6.3-astra high, maximum 2 calls per
  UTC day, minimum 1 hour apart, no identical prompt replay.
- Independently eligible bounded work: persist a proposal. An actual
  controller dispatch requires a separately reviewed consumer.

## Policy boundary

The current protected source policy at
docs/bosla_portable_development_policy_v9.json sets codexAllowed false.
BSA472 checks that reviewed policy and does not permit self-authorization.
The conditional model launcher is installed but held until a genuine
separately authorized policy update. BSA400 remains No-Codex.

A Codex model can propose changes but cannot approve/merge a PR, execute
unreviewed source, sign science or publish to students. The runner uses
no interactive shell or approval, Windows CREATE_NO_WINDOW and bounded
model output and attempts.

## Dell-115 operation

From a reviewed checkout, one-shot:

    python -m scripts.bosla_bsa472_resident_codex_supervisor --once

Persistent loop, windowless:

    pythonw -m scripts.bosla_bsa472_resident_codex_supervisor --loop

Runtime state:
%USERPROFILE%\BoslaDevelopment\BSA472ResidentMonitor\

Last-monitor.json records verified controller/GitHub evidence and last
checked time. One request-<fingerprint>.json per persistent external
authorization hold, model usage history and a singleflight OS file lock.
These files cannot proactively deliver messages into ChatGPT. Any actual
notification needs a separately authorized delivery connector.

This process does not automatically restart after a Windows reboot,
sign-out or crash. That is the deliberate consequence of no scheduled
task or start-on-boot mechanism. Verify a live PID and changing checkedUtc
after a full interval; file existence alone is not proof of continuation.

## Acceptance

25 hostile source tests, source recurrence checker and lint, live Dell
one-shot GitHub/native readback, a windowless persistent pythonw process,
one OS lock, no OS task created, no model calls under denied policy, no
fake approved science, no protected GitHub merge or student publication.
Protected main integration and formal release authority remain separate.
