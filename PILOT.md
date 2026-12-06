# Repo 1 adoption pilot — protocol v1

Status: executable offline fixture kit available; no independent participants, trials or productivity results yet.

See [pilot/README.md](pilot/README.md) for generation, assessor instructions and analysis. The offline kit tests repository layout with exported issues; it does not reproduce live GitHub behavior or CLI latency.

## Question

Does separating intent, implementation and reusable evidence improve contributor onboarding or reduce repeated work enough to justify its maintenance cost?

## Design

Use at least two small real or representative projects and two equivalent tasks per project. Prepare two snapshots with identical implementation, tests, task description and factual knowledge. A uses ordinary README/docs/ADRs on the implementation branch and a normal task issue. B uses Repo 1's manifest, Issue One, context branch and optional CLI. Give A equally accessible information; do not deliberately hide evidence or make its navigation worse. Record immutable starting revisions and issue-body digests for both.

Use independent contributors or fresh agent sessions, matched by model/version, settings, tool access and time budget. Randomize condition order and task assignment with a recorded seed; avoid the same task twice for a participant and isolate sessions to reduce carryover. Start with an exploratory paired pilot (at least four pairs); do not generalize from it. Record deviations and failed runs. Obtain consent for human participants and do not publish private traces.

## Tasks

1. Locate purpose, current implementation revision, relevant constraint and prior failed approach; cite evidence.
2. Make a bounded change against the same acceptance tests.
3. Hand off a discovered fact, with evidence and limitations, to a fresh contributor who must use it to answer a follow-up or avoid repeated work.

## Measures

Primary: time to correct evidence-backed onboarding (seconds, fixed cap; record timeouts separately). Secondary: correctness against a prewritten rubric, task test pass/fail, redundant attempts, retrieval/tool calls, tokens if observable, and maintainer minutes to create or update the knowledge. Keep latency, model cost, task outcomes and missing values separate. Assessors should score anonymized outputs without knowing condition where feasible. Do not treat passing structural checks as successful onboarding.

Before running, freeze the rubric, time budget, tasks, sample plan and analysis. Report per-pair results and paired differences, median and range; retain failures and missing observations. This small pilot is descriptive, not proof of statistical significance. Record confounders (prior knowledge, tooling, project complexity, model drift). Report negative findings too. Consider retaining conventional documentation if it wins.

## Minimal run record

- Pair ID, condition, project/task ID, start revision and issue digest.
- Contributor/model/version and tool availability (no secrets).
- Start/end UTC timestamps, timeout status, correctness rubric score and test result.
- Redundant attempts, tool calls/tokens if observed, knowledge maintenance minutes.
- Evidence references, deviations, limitations and assessor ID/pseudonym.

Store raw consented observations and analysis in context/experiments. Avoid speculative savings or claims of broad adoption. A separate live bootstrap trial must verify scaffold/init/doctor/inspect/checkpoint/knowledge and repeat publication against a disposable GitHub repository before a full workflow claim.

## Decision rule

If the pilot finds no practical benefit or adds disproportionate maintenance, simplify or retain ordinary docs. If results are promising, replicate with more projects and independent contributors before making quantitative marketing claims.
