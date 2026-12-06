# ADR 0003: Bounded knowledge discovery

Status: accepted; implementation merged in [PR #10](https://github.com/Svyable/repo1/pull/10).

Decision: retrieve structured checkpoints from a pinned context commit using a deterministic lexical scan; require exact canonical bytes and filename SHA-256 digest. Filter by kind, rank title hits higher, break ties by digest. Report invalid and ignored entries, scanned count and incomplete coverage. Do not claim provenance beyond content integrity or current ancestry of stored records.

Alternatives: a persistent index or embeddings service would introduce cost, deployment and privacy burdens before evidence of scale; unbounded scans would hide performance cost. Manual links remain sufficient for very small projects. Reconsider when measured usage exceeds the bounded scan.

Evidence: [PR CI](https://github.com/Svyable/repo1/actions/runs/47693640272) passed 24 tests including four new retrieval scenarios. First existing checkpoint's filename digest was independently recomputed from canonical bytes and matched. No productivity benchmarks have been run.

Evaluation: [PILOT.md](https://github.com/Svyable/repo1/blob/ca8c1206d0de18beb9dd52a1fa65a50f19dd1f1b/PILOT.md) defines a proposed controlled comparison against equally accessible single-branch documentation. No participants or results yet. A disposable live write-path trial is also outstanding.
