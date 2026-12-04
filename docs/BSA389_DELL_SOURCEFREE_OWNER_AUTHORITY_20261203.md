# BSA389 — Dell-115-only no-Codex V36 source-free owner authorization

## Historical blocker
Previous Yoga6 authorizations were retained in the older
`scripts.run_v3_yoga6_recovery_worker` source-free owner entrypoint.
The user subsequently ordered Bosla coding and unattended source-only
recovery on Dell-115, without Codex or paid Gemini. The
`--source-free-advance` mode unnecessarily required the legacy
Yoga6 native Gemini *review* workstation; it therefore stopped before
the restored exact 108-activity browser/current-head V36 recovery could run.

## Narrow execution change
Only the **mutually exclusive** `--source-free-advance` pathway is
allowed to pass the existing `BSA382_DELL115_NO_CODEX` local host and
local repository guard on Dell-115. All other hosts remain subject
to the former `require_authorized_native_review_host` check, and
all Gemini model or paid execution flags remain prohibited under
the source-free mode. The native paid review guard itself is not
modified, and this does not authorize SDK keys, new model responses,
public deployment, or academic signatures without original signed proof.

The full actual-source V36 owner still requires clean exact Git head,
passing hosted CI, 698 genuine Chrome checks, immutable original Serway
PDF SHA plus revised candidate/18 signed V36 partitions, and a
separate independent A87-A88 acceptance chain.

## Regression and next required action
- Added targeted tests verifying Dell no-Codex guard invocation;
  failure injection for unauthorized Dell repo; foreign hosts retained
  native Gemini review authorization, and no provider flags enter
  the source-free mode.
- Updated the pre-existing browser failure propagation fixture to
  mock the source-free host gate rather than the paid review gate.
  Independent offline Chrome STOP and exact 698 PASS claims remain tested.
- Run the exact-head CI and merge only if verified. After integration
  on Dell-115, use the real source-free worker from its pinned native
  interpreter, revalidate stage receipts and only then attempt a
  formally signed A88 and reconciled 87/429. The historical count
  remains **86/429** until the latest original-source signer proves it.
