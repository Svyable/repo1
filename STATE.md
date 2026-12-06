# State

Observed implementation revision: a883eb8937b5e6890ca4931d7b1c9498c12b1eee

2026-12-05 (Chicago): v1.0 MVP and release hardening merged via [PR #2](https://github.com/Svyable/repo1/pull/2) and [PR #4](https://github.com/Svyable/repo1/pull/4). [PR CI](https://github.com/Svyable/repo1/actions/runs/47588723087) passed after the final permission change; twelve tests were observed in the preceding [run](https://github.com/Svyable/repo1/actions/runs/47588682937). The scaffold and CLI simulator are implemented; see [experiment evidence](experiments/0001-bootstrap-simulation.md). Main-push CI now includes a live read-only canonical conformance check; [Main CI run 47588775330](https://github.com/Svyable/repo1/actions/runs/47588775330) completed successfully, including the live canonical structural doctor.

2026-12-06: [PR #6](https://github.com/Svyable/repo1/pull/6) merged after [final PR CI](https://github.com/Svyable/repo1/actions/runs/47647564531) passed 16 tests. Added read-only `inspect`, pinned source revisions, bounded excerpts and source digests. See [ADR 0002](decisions/0002-portable-briefing.md). [Main CI](https://github.com/Svyable/repo1/actions/runs/47647600504) passed all 16 tests, live structural conformance and live canonical briefing.

2026-12-06: [PR #8](https://github.com/Svyable/repo1/pull/8) merged after [PR CI](https://github.com/Svyable/repo1/actions/runs/47648095323) passed 20 tests, including four new checkpoint scenarios. [Main CI](https://github.com/Svyable/repo1/actions/runs/47648150932) completed successfully. First [canonical checkpoint](checkpoints/ffe2bd3e90d5f2d67997152fb7bd2b00c5ee7b9843f7a9fbcb3ade27f5b12991.json) records this evidence; deposited via the connector, not a live CLI publish. The optional checkpoint mechanism is append-only by convention, uses non-force updates and does not refresh STATE.md automatically. No protection against administrative rewinds is claimed.

Remaining launch gates: enable native template setting, pin Issue One, configure Pages from main /docs, verify the live website and publish the formal tag/release. [Launch instructions](https://github.com/Svyable/repo1/blob/main/LAUNCH.md). Repository administration actions are unavailable through the current connector. No independent adoption experiment, browser audit or live separate-repository bootstrap has been performed.

Next: run a disposable live bootstrap trial and independent onboarding comparison. Keep Issue #1 open.
