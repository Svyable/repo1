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

Create a minimal starter directory (no canonical marketing site or history copied):

    python3 repo1.py scaffold my-project

Initialize Git in that directory, commit to main and push to a new empty GitHub repository. Authenticate GitHub CLI, then run the following from the new checkout:

    python3 repo1.py init OWNER/REPO --purpose 'Your project purpose'
    python3 repo1.py doctor OWNER/REPO

The initializer is explicitly scoped to the named repo. It will not replace unrelated issues or an existing context branch. Read the guide for migration and partial initialization recovery.

## Enter any Repo 1 repository

    python3 repo1.py inspect OWNER/REPO > briefing.json

The read-only briefing contains the evergreen issue, agent entrypoint, context index and state, with pinned commit SHAs, source links, SHA-256 digests and truncation flags. Use it as a starting point; inspect relevant code and verify permissions separately. Files are pinned, but the issue is mutable and capture is sequential. Keep private-repo briefings private. Use `--max-chars 4000` for shorter excerpts.

## Preserve a discovery

Create a local JSON record using [the example](examples/checkpoint.json). Replace the sample revision and claims with your actual observed implementation revision, evidence and limitations.

    python3 repo1.py checkpoint OWNER/REPO finding.json
    python3 repo1.py checkpoint OWNER/REPO finding.json --publish

The first command is read-only; review the record for secrets, privacy and authorization before publishing. The second appends a content-addressed JSON file under `context:checkpoints/` using a non-force Git ref update. Identical records are no-ops; conflicts fail without retry. This validates structure and ancestry, not the truth of evidence. It never edits Issue One or STATE.md. If context requires PRs, use the dry-run `path` and exact `record_text` and commit the record through the repository's authorized workflow instead (the CLI cannot bypass protection).

## Retrieve accumulated knowledge

    python3 repo1.py knowledge OWNER/REPO "checkpoint safety" --kind experiment

Search structured checkpoints at a pinned context revision without writes or additional infrastructure. All query words must match; title matches rank higher; ties use digest order. The default scans at most 100 records and returns at most 10. Inspect coverage and invalid records; a partial scan is not exhaustive. Each record's filename digest, exact canonical serialization and schema are checked, not its claims or current ancestry. Follow immutable source links and validate evidence separately.

## Adoption evaluation

See [PILOT.md](PILOT.md) for a paired, controlled comparison against conventional single-branch documentation. The [offline evaluation kit](pilot/README.md) generates balanced paired Git fixtures and analyzes actual recorded observations. No measured productivity claims yet.

## Verify locally

    python3 -m unittest discover -s tests -v
    python3 -m http.server 8000 --directory docs

The static site is designed for GitHub Pages from main /docs. Publication requires repository settings; see [guide](docs/guide.html). No claim of cross-agent productivity gains has been validated. MIT license.

Maintainers: see [launch checklist](LAUNCH.md) for explicit administrative actions and release verification.
