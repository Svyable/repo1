# Repo 1

**Code changes. Knowledge compounds.**

An open, model-independent repository standard for continuous human–AI collaboration. This repository is its own canonical example.

| Layer | Canonical location | Purpose |
| --- | --- | --- |
| Intent | [Issue One](https://github.com/Svyable/repo1/issues/1) | Evergreen direction |
| Understanding | [context](https://github.com/Svyable/repo1/tree/context) | Versioned evidence and decisions |
| Implementation | [main](https://github.com/Svyable/repo1/tree/main) | Working deliverables |

[Website source](docs/index.html) · [Specification](SPEC.md) · [Adoption guide](docs/guide.html) · [Agent protocol](AGENTS.md)

## Quick start

Copy the manifest, agent instructions, repo1.py and template/context into a fresh main branch and push. Authenticate GitHub CLI, then run:

    python3 repo1.py init OWNER/REPO --purpose 'Your project purpose'
    python3 repo1.py doctor OWNER/REPO

The initializer is explicitly scoped to the named repo. It will not replace unrelated issues or an existing context branch. Read the guide for migration and partial initialization recovery.

## Verify locally

    python3 -m unittest discover -s tests -v
    python3 -m http.server 8000 --directory docs

The static site is designed for GitHub Pages from main /docs. Publication requires repository settings; see [guide](docs/guide.html). No claim of cross-agent productivity gains has been validated. MIT license.
