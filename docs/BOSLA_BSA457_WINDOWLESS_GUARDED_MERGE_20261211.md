# BSA457 — Windowless guarded GitHub main ancestry verification

11 December 2026. A follow-on source-controlled safety repair from the universal master Section 24. Baseline: BSA456 candidate 407446fa953925864b38865fdabf4925e3f113ce, based on BSA455. This candidate is NOT yet protected main, academic admission or desktop proof.

## Original failure and evidence

While designing the real BSA456 owner-exact guarded protected-main release on Dell-115, direct source inspection found three remaining raw subprocess.run git merge-base calls: scripts/bosla_portable_main_integrator.py confirm_merged; scripts/bosla_bsa443_reviewed_integration_broker.py crash-recovery merge ancestry; and the same BSA443 script predecessor ancestry check. These calls used capture_output but omitted the existing BSA449 Windows no-console process kwargs. They can therefore launch a console subprocess in a user-occupied desktop, violating the universally adopted Section 24 rule despite earlier BSA449 parent and governor protections. The ordinary g._call and guarded refresh already use BSA449, so the missing coverage is limited to these three direct calls.

## Repair

Import the reviewed BSA449 no_console_subprocess_kwargs helper into both modules and add its platform-aware explicit creationflags/STARTUPINFO kwargs to all three subprocess.run sites. The actual merge logic, GitHub protected-main verifier, exact-head CI, ancestry predicate, code permissions, source evidence, per-PR authorization and crash semantics remain unchanged. A failure to find Windows console-suppression APIs results in an explicit hold rather than a visible-terminal fallback. The launcher still does not authorize GUI/browser changes, a scheduler, Codex, paid API, academic HMAC or publication.

## Tests and acceptance

tests/test_bsa457_guarded_merge_ancestry_no_console.py has five adversarial tests: confirm_merged passes the tested no-console flags, failure ancestry cannot claim a merge, BSA443 predecessor merge-base passes the no-console flags, BSA443 crash-reconciler source has no unguarded remaining direct merge-base, and the real platform adapter supplies the Windows flags/STARTUPINFO. Historical BSA443/BSA396/BSA449 and full recurrence registry regression are required. Hosted exact-head PR CI, owner-exact or genuinely independent protected-script review, protected main integration, guarded runtime reload and a real user-occupied Windows zero-popup/zero-focus check are all separate release gates. No one may assert complete host enforcement based on mocked flag tests alone.

## Additional historical test isolation correction

The complete historical suite exposed two BSA443 synthetic controller tests that unexpectedly inspected live BSA444 merge-recovery state because the BSA444 startup hook was not mocked. Each test expected BSA443 to run but returned exit 3 based on a concurrent real external merge intent. The original failing tests were reproduced. Both now isolate BSA444 recovery as NO_OWNED_MERGE_INTENT, while preserving the independent live BSA444 recovery tests and real controller behavior. Both failing cases pass on Dell-115; the full suite is rerunning.
