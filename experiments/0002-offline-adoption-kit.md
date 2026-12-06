# Experiment 0002 — Offline adoption evaluation kit

Status: implementation merged in [PR #12](https://github.com/Svyable/repo1/pull/12); no independent participant observations collected.

## Design
Two representative synthetic projects (interval arithmetic and inventory counts), two distinct tasks per project, conventional README-linked docs versus Repo 1 layout. The facts, task descriptions, implementation and public tests are matched within each pair. Each condition uses an independent local Git checkout; issue files are offline exports, not live GitHub issues. Four pairs/eight planned runs, balanced slot order and recorded seed. Assessor materials are separate. Primary metric is time to full evidence-backed onboarding within 600 seconds; report paired B−A only where both contributors meet all four rubric items without timeout. Retain missing, timeout and incorrect observations. Secondary outcomes are recorded separately.

## Rationale and limitations
An offline kit makes the study reproducible without credentials or services. It cannot measure GitHub issue behavior, remote CLI latency or permissions and does not prove productivity. Small synthetic tasks and non-blind paths constrain generalization. Independent sessions, matched tools/models and consented actual observations are still required. Synthetic test inputs are software verification only.

## Execution
See [pilot/README.md](https://github.com/Svyable/repo1/blob/main/pilot/README.md) for execution. Generate with a recorded seed, freeze assignments, provide one run folder per contributor, collect real data, run the analyzer, and publish limitations alongside results. A separate live disposable-repo trial remains necessary.

## Verification
[PR CI](https://github.com/Svyable/repo1/actions/runs/47701720683) passed 29 tests including five evaluation-kit tests. These tests generate real local Git fixtures, verify same-seed reproducibility and matched facts/code/tasks, exercise task-specific acceptance tests before and after reference fixes, and test the analyzer with explicitly synthetic inputs. No independent participant data was produced.
