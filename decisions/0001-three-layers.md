# ADR 0001: Three persistent layers

Status: accepted for MVP, revisitable.

Decision: main is implementation; context is a dedicated Git branch; Issue One is the living intent. Use an explicit manifest to map the layers. Context is not routinely merged into main.

Alternatives: a single docs folder is simpler and should be preferred for projects that do not need independent context history; a separate repo creates discovery and permissions overhead; a vector store is not necessary for durable source material.

Tradeoffs: independent lifecycle and clean checkout versus additional branch management. Validate usefulness in pilots; do not assume savings.

Evidence: founding request and canonical Issue #1; no comparative experiment yet.
