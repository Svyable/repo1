# State

Observed implementation revision: a9c43e0d79dcfc15d4b058a42dbae0e2f8709346

2026-12-05 (Chicago): v1.0 MVP and release hardening merged via [PR #2](https://github.com/Svyable/repo1/pull/2) and [PR #4](https://github.com/Svyable/repo1/pull/4). [PR CI](https://github.com/Svyable/repo1/actions/runs/47588723087) passed after the final permission change; twelve tests were observed in the preceding [run](https://github.com/Svyable/repo1/actions/runs/47588682937). The scaffold and CLI simulator are implemented; see [experiment evidence](experiments/0001-bootstrap-simulation.md). Main-push CI now includes a live read-only canonical conformance check; [Main CI run 47588775330](https://github.com/Svyable/repo1/actions/runs/47588775330) completed successfully, including the live canonical structural doctor.

2026-12-06: [PR #6](https://github.com/Svyable/repo1/pull/6) merged after [final PR CI](https://github.com/Svyable/repo1/actions/runs/47647564531) passed 16 tests. Added read-only `inspect`, pinned source revisions, bounded excerpts and source digests. See [ADR 0002](decisions/0002-portable-briefing.md). [Main CI](https://github.com/Svyable/repo1/actions/runs/47647600504) passed all 16 tests, live structural conformance and live canonical briefing.

Remaining launch gates: enable native template setting, pin Issue One, configure Pages from main /docs, verify the live website and publish the formal tag/release. [Launch instructions](https://github.com/Svyable/repo1/blob/main/LAUNCH.md). Repository administration actions are unavailable through the current connector. No independent adoption experiment, browser audit or live separate-repository bootstrap has been performed.

Next: run a disposable live bootstrap trial and independent onboarding comparison. Keep Issue #1 open.
