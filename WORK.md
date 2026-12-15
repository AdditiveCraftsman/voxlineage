# Work handoff — 2026-12-14
Read README, AGENTS and docs. This is the standalone successor to planning in transcript_knowledge_extractor branch work/voice-pipeline-migration; do not merge or alter that repo. The previous branch contains generic planning, not a working speech system.
## Current gate · 2026-12-15

The operator confirmed this target and approved VoiceStudio and the English control. [Measured CPU results and replay](docs/english-control.md) supersede the initial blocked status below. Four real renders passed automated alignment. Use only the two corrected, watermark-confirmed WAVs for independent listening. REVIEW remains open. No clone authorization or chapter pass inferred. Backend stopped after testing. No generated audio or private evidence in Git.

## Original handoff
Audit repo and upstream VoiceStudio latest packaged release against source audit in docs. Discover actual hardware, RAM, GPU/VRAM, OS, storage, available runtime and model versions. Cloud Work machine is not the operator's PC; never report cloud measurements as local. If local runtime is unavailable, build/test a minimal client and verifier with mocks and provide runnable local instructions; mark live gate blocked.
1. Capture release/commit and runtime API schema. Confirm local-only routing and supported engine IDs. Review licenses and reference consent.
2. Add smallest Python package (client, text audit, verifier, manifest), fixtures and tests. Test API errors, SSE terminal events, incomplete renders, wrong voice fallback, normalized alignment and deliberate missing/repeated/extra text. Preserve evidence.
3. Run generic narrator smoke test, then one authorized 10–15s reference clip and T01, if runtime and consented audio available. Record model, hardware, cold/warm timings, hashes, transcript and human review.
4. Advance to T03/T04/T07/T10, source extraction, chapter preview and export only after smoke passes. Test interruption with at least two chapters; link resumed job IDs. Verify final exported audio, not just preview.
5. Report PASS/REVIEW/FAIL/BLOCKED with evidence and next smallest experiment. Do not add UI, databases, downloads, historical cloning or custom engine management.
## Acceptance
One authorized cloned chapter, no material speech omissions/duplicates/additions, correct ordering, independently reviewed transcript, playable export, recorded provenance, demonstrated cache reuse and API-only control. No actual benchmark results exist yet. Spanish/code switching qualification is separate from English POC. Do not claim reproducible identical audio merely from seed.

## Development evidence · 2026-12-14

Branch dev/controlled-speech-poc from main 2f674ec. [ADR 001](docs/audit-2026-12-14.md) and [local smoke procedure](docs/local-smoke.md) govern this experiment.

- **Measured on this Windows execution host** — Windows 10 build 19045, Intel i7-4700HQ, NVIDIA GTX 860M 2048 MiB driver 582.78. GlobalMemoryStatusEx reported 8,470,376,448 physical bytes and 807,063,552 available at sampling. C had 21.24 GiB free, E 208.30 GiB. Recheck before use. Confirm host is the intended target. No inference speed or compatibility established.
- **PASS offline** — Python 3.15.2, python -m unittest -v, 10 tests. Real file hashing, alignment, WAV parsing, SSE and loopback HTTP to a fake receiver. Synthetic PCM, mock profiles, mocked model checks in pipeline tests, synthetic listener decisions and echoed ASR. Wrong weight rejection tested separately. No speech inference.
- **BLOCKED live** — 2026-12-15T03:23:49Z, probe d5665d4c55f94dc38982d46484ee9d92, GET 127.0.0.1:3900/openapi.json refused (WinError 10061). No matching process or installation found in checked standard locations. FFmpeg absent from PATH. Bundled FFmpeg, runtime schema, engines, weights and routing unverified. No authorized clip supplied. No installer, weights, reference or benchmark outputs committed.
- **Next experiment** — confirm target, memory headroom and approved offline provisioning. Probe the pinned build, then run and independently review the cold and warm Kitten controls. Resolve GGUF rights and obtain clip-specific permission before the clone. A real T01 PASS is still required before extending the client. Chapter, export, cache and resume gates remain UNTESTED.
