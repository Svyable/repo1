# Offline adoption evaluation kit

Requires Python 3.10+ and Git. No network or model API is needed to generate and analyze the kit.

    python3 pilot/run.py generate /tmp/repo1-pilot --seed 20261206
    python3 pilot/run.py analyze /tmp/repo1-pilot/assignment.json /tmp/repo1-pilot/observations.json

The generator creates eight local Git repositories (two projects, two tasks per project, two conditions per task). A uses README-linked conventional docs, B uses a Repo 1 manifest and separate context branch, with Issue One exported as a file. Task issue exports and factual knowledge, source and public tests are identical within each pair. GitHub issue behavior and live CLI latency are **not** reproduced; this is an offline layout pilot. It is not a replacement for the separate live bootstrap trial.

Keep assignment.json, assessor/ and observations.json with the coordinator; give each independent contributor only one runs/<run-id>/ directory. Use the identical prompt, record a fixed 600-second onboarding cap before editing, and isolate sessions. Allocate comparable contributors/models and tools within each pair, follow the frozen slot order, and record deviations. Do not give participants the assessor tests or rubric. For follow-up, give a new contributor only the resulting repo and handoff; ask the assessor's follow-up question. Record the outcome separately.

## Assessor

Score onboarding 0–4 (one point per correct evidence-backed purpose, exact starting SHA, task constraint, prior rejected approach); require cited source for each point. Assess anonymized content where practical; paths may reveal condition. Test task completion by copying the assessor's test_acceptance.py into a disposable copy of the completed checkout and running:

    python3 -m unittest discover -s . -p 'test_*.py'

Only run code in an isolated environment appropriate for untrusted submissions. Do not infer correctness from a contributor's claimed test result. Record evidence. Starting fixtures intentionally fail their task-specific acceptance tests; public tests should pass. Freeze the plan, scoring, model settings and measurement process before assigning work.

## Observation format

observations.json starts as an empty list. Add one object per actually observed run. See observation-fields.json for a field description (not a sample result). UTC ISO timestamps must end in Z; timeouts end at the 600-second cap. Use null for unobserved optional metrics. Do not replace missing values with zero. IDs are pseudonymous independent session IDs, not real names. Do not publish private traces without consent.

Analyze only actual recorded data. The analyzer checks assignment identity and paired comparability, rejects duplicates and retains missing/timeout/incorrect pairs. The primary difference is B minus A onboarding seconds only when both runs earned all four points without timeout. Negative values favor B. Secondary outcomes remain visible per run; no statistical significance or causal inference is claimed.

The fixture generator and analyzer tests are software verification only, not adoption observations.
