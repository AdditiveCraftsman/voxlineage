# Work handoff — 2026-12-14
Read README, AGENTS and docs. This is the standalone successor to planning in transcript_knowledge_extractor branch work/voice-pipeline-migration; do not merge or alter that repo. The previous branch contains generic planning, not a working speech system.
## First task
Audit repo and upstream VoiceStudio latest packaged release against source audit in docs. Discover actual hardware, RAM, GPU/VRAM, OS, storage, available runtime and model versions. Cloud Work machine is not the operator's PC; never report cloud measurements as local. If local runtime is unavailable, build/test a minimal client and verifier with mocks and provide runnable local instructions; mark live gate blocked.
1. Capture release/commit and runtime API schema. Confirm local-only routing and supported engine IDs. Review licenses and reference consent.
2. Add smallest Python package (client, text audit, verifier, manifest), fixtures and tests. Test API errors, SSE terminal events, incomplete renders, wrong voice fallback, normalized alignment and deliberate missing/repeated/extra text. Preserve evidence.
3. Run generic narrator smoke test, then one authorized 10–15s reference clip and T01, if runtime and consented audio available. Record model, hardware, cold/warm timings, hashes, transcript and human review.
4. Advance to T03/T04/T07/T10, source extraction, chapter preview and export only after smoke passes. Test interruption with at least two chapters; link resumed job IDs. Verify final exported audio, not just preview.
5. Report PASS/REVIEW/FAIL/BLOCKED with evidence and next smallest experiment. Do not add UI, databases, downloads, historical cloning or custom engine management.
## Acceptance
One authorized cloned chapter, no material speech omissions/duplicates/additions, correct ordering, independently reviewed transcript, playable export, recorded provenance, demonstrated cache reuse and API-only control. No actual benchmark results exist yet. Spanish/code switching qualification is separate from English POC. Do not claim reproducible identical audio merely from seed.
