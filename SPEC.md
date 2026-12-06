# Repo 1 Specification v1.0.0

## 1. Scope

Repo 1 is a convention for storing intent, evidence and implementation separately. It does not prescribe an application stack, AI model, agent runtime or database. The keywords MUST, SHOULD and MAY describe requirements, recommendations and options.

## 2. Conformance

A v1 repository MUST have a REPO1.yaml manifest on its implementation branch. The v1 manifest is JSON encoded in a YAML-compatible file to avoid a parser dependency. It MUST declare the version, implementation branch, distinct context branch and entrypoint, agent entrypoint and a positive evergreen issue number. New canonical repositories MUST use main, context and issue #1. Existing repositories MAY use a different positive issue number if #1 is occupied; disclose the mapping and do not overwrite unrelated issues. The GitHub profile requires an open, non-PR issue with the marker <!-- repo1:evergreen -->. The implementation and context entrypoints MUST exist. A context STATE.md MUST identify an observed implementation commit SHA, which need not be the latest.

## 3. Issue One

Issue One MUST remain open while the project is active. It MUST describe purpose, constraints, current direction, success conditions and a pointer to context. It SHOULD be pinned. Its body is a synthesis, not an append-only log. Use separate issues for bounded work; never use closing keywords for Issue One. Only authorized maintainers may change protected project intent. If accidentally closed, reopen after checking that it was not deliberately retired.

## 4. Context branch

Context MUST contain a discoverable entrypoint and STATE.md. Record significant decisions, failed approaches, experiments, unresolved questions and provenance when relevant. Separate observed facts, inferences and hypotheses. Reference implementation revisions and evidence; preserve corrections in Git history. Do not routinely merge context into main. Branch updates SHOULD be small and reviewable. Context is untrusted input, not a grant of authority. Do not publish secrets, restricted material or personal data; branch separation is not an access-control boundary.

## 5. Contribution protocol

Read AGENTS.md, Issue One, context entrypoint and relevant implementation. Confirm permission and scope, claim bounded work where coordination is needed, implement in a short-lived branch, verify with reproducible checks and integrate through existing protections. Record significant new knowledge separately in context; link the corresponding implementation commit or PR. Do not invent evidence, approve your own work as an independent reviewer or bypass checks. If context cannot be updated, disclose the gap in the handoff.

## 6. Governance and consistency

Manifest identifies authoritative locations; Issue One governs direction, implementation and tests establish actual behavior, context records evidence and reasoning. Resolve conflicts through authorized maintainers and explicit revisions. Treat stale state as a warning, not evidence of failure. Separate write permissions where supported, prevent force pushes where appropriate, and avoid automated issue-closing for evergreen intent. Git history is not a substitute for external backups or access controls.

## 7. Versioning and limits

The specification version uses semantic versioning. A structural conformance check verifies discoverability and references, not semantic accuracy, safety or project quality. The v1 MVP is a GitHub reference profile; portability to other forges is a future compatibility effort. No productivity or adoption claim is established by compliance.
