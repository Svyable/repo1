# Experiment 0001 — Bootstrap subprocess simulation

## Question
Can an adopter run the actual CLI from a clean scaffold, recover after a failed ref creation, and rerun without replacing unrelated data?

## Protocol
Run `python3 -m unittest discover -s tests -v` on the PR candidate; the test fixture places a stateful fake `gh` binary on PATH and drives actual Python subprocesses. The simulator models GitHub reads, issue creation, tree and commit creation, ref publication and comparison. No real remote writes or credentials are used.

## Observations
[GitHub Actions run 47588682937](https://github.com/Svyable/repo1/actions/runs/47588682937), candidate `02ba67c73935435850e10bcca8e05a21475e9a75`: 12 tests passed, including 5 subprocess integration scenarios (clean scaffold and rerun, partial ref failure recovery, unrelated issue preservation, nested context entrypoint, colliding entrypoint refusal).

## Limitations
This validates the reference CLI against the simulated API contract, not GitHub write permissions, actual live bootstrap behavior, browser rendering, or independent human/agent adoption. A disposable live repository trial remains necessary. Do not interpret test duration as a productivity benchmark.

## Next experiment
Use a separate empty repository with an authorized maintainer, perform scaffold/commit/push/init/doctor/reinit, record commands and actual revisions. Compare independent agent onboarding under Repo 1 and a conventional single-branch baseline only after establishing a fair test design.
