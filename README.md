# VoxLineage

*Every voice has an origin. Every word has a source.*

Local-first, model-agnostic audiobook production with multilingual narration, authorized voice reconstruction, text transformation, speech integrity verification and traceable provenance.

## Status
The English T01 client, verifier and review workflow are implemented. [Real CPU narrator trials](docs/english-control.md) matched all 30 words in four runs. The two corrected outputs passed watermark detection. **REVIEW** awaits independent listening. Cloning and chapter acceptance remain untested. See [local execution](docs/local-smoke.md), [release audit and decision](docs/audit-2026-12-14.md) and [evidence](WORK.md).

## Scope
Preserve legally usable source books; extract and audit text; optionally translate or adapt textual style without overwriting the original; synthesize using interchangeable voice profiles; compare speech against intended text; export MP3/M4B with a provenance manifest. Clearly label synthetic historical reconstructions; do not represent them as archival recordings.

The transcript_knowledge_extractor repository remains independent. Its exported text may be an optional input; no merger, deployment change or migration of its code is intended.

## Start here
- AGENTS.md — execution constraints
- WORK.md — handoff and milestone gates
- docs/architecture.md — contracts and reuse boundary
- docs/model-policy.md — candidate evaluation
- docs/benchmark.md — experiment design
- docs/poc-plan.md — execution protocol

First milestone: one verified cloned chapter from a controlled text and an authorized recording, using a public local API and a reproducible manifest. No GUI, database, downloader or historical cloning in the POC.

License for VoxLineage is undecided. Upstream code, model weights, recordings, books and outputs have separate rights. Do not copy AGPL code into this repo without a deliberate licensing decision.
