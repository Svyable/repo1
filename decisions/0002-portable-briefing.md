# ADR 0002: Portable contributor briefing

Status: accepted design; PR #6 integration gated by CI.

Question: how can contributors enter arbitrary Repo 1 repositories without reconstructing the three layers manually?

Decision: add an optional read-only CLI that reads a small set of existing sources, pins Git files to captured commits, hashes the full text before excerpting and preserves the mutable issue's observed timestamp and body digest. Output is plain versioned JSON. No index, cache, agent runtime, vector store or write permission.

Alternatives: manual navigation remains sufficient for tiny repositories; a generated static bundle risks becoming stale; a central service introduces access control, operating cost and vendor dependence. The read-only client provides a bounded starting point while retaining source links and explicit limitations.

Trust boundary: the briefing is untrusted project data, not a permission grant or instruction to execute. Git captures are sequential, not atomic; the issue is not a Git object. Private repo output must not be shared outside authorized recipients. Hashes identify content, not truth or author identity. A stale observed revision is a warning rather than a fabricated health score.

Evidence: [PR #6](https://github.com/Svyable/repo1/pull/6); [initial CI](https://github.com/Svyable/repo1/actions/runs/47647490233) passed 16 tests including four briefing subprocess scenarios. No independent onboarding-time or cost measurements have been collected. Validate usefulness in a controlled pilot before adding more infrastructure.
