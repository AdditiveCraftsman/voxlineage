# Local English smoke run

For the provisioned target, start with [the measured run and local launcher](english-control.md).

Use a private checkout of dev/controlled-speech-poc on the target Windows PC. Python 3.11+ standard library only. Work at repository root. Use a trusted private disk. The ignored runs/ directories include private transcripts and audio. Never share them unredacted. Keep private/ and runs/ out of Git and cloud sync.

## 1. Probe without generating

```powershell
git rev-parse HEAD
python -m unittest -v
python -m voxlineage
```

The last command only reads http://127.0.0.1:3900/openapi.json and captures the schema. UNTESTED means the basic short request shapes matched. BLOCKED means inspect the printed run's manifest.json. No proxy, redirect or alternate port. Do not bypass authentication. If the schema differs or isn't available, record it and audit before adapting the client.

## 2. Establish the runtime

Only with operator approval for installation, downloads and applicable terms, use the [release and pins](audit-2026-12-14.md). Compare the installer digest before installation with Get-FileHash .\VoiceStudio-0.6.1-win-x64.exe -Algorithm SHA256. Resolve unsigned binary trust separately. Verify the running build, RAM headroom, free disk, provider FFmpeg, and exact snapshot files. No installs, license acceptance or weight downloads are automated here.

Use the packaged local backend with sharing, remote engines, sync and external networking disabled. Disconnect from the network after approved provisioning. Some upstream loaders download on demand. Loopback alone cannot guarantee offline inference. Set CPU explicitly for both engines, Faster-Whisper small multilingual active, English, no lexicon overrides or voice effects. Inspect the installed OpenAPI and /system/info locally. Confirm 0.6.1, build 941939f6a, and the endpoints in voxlineage/studio.py. If the packaged engine has a different ID or unknown build, stop and document it. Never paste access keys into configs.

## 3. Narrator control

Create private/control.json locally. Use actual snapshot directories containing the files in voxlineage/__main__.py PINS. Set the two false flags to true only after verification. Start cold with a fresh provider, then repeat with start set to warm without restarting. Record cache state separately from warmth.

```json
{
  "engine": "kittentts",
  "kittentts": "E:/approved/kitten",
  "faster-whisper": "E:/approved/whisper-small",
  "start": "cold",
  "offline_cpu_confirmed": false,
  "rights_reviewed": false
}
```

```powershell
python -m voxlineage private/control.json
```

Inspect runs/<id>/manifest.json. BLOCKED means preflight failed. FAIL means an attempted generation or ASR step failed. Keep evidence and retry in a fresh run. REVIEW requires independent listening even with zero WER. HTTP timing includes transport and provider startup costs. Save diagnostic evidence for actual engine, checkpoint files, ASR version, quantization, device, fallback, cache use and peak RAM/VRAM. Never infer execution from file presence. Keep configuration and diagnostics privately alongside the original master.

## 4. Independent review

Have a second listener transcribe speech.wav in full before seeing expected.txt or transcript.txt. Compare all three and check ordering, identity, additions, omissions, repeated speech, pronunciation, and truncation. Check runtime evidence. Write private/decision.json using the actual audio hash and observations. The template intentionally cannot pass unchanged.

```json
{
  "reviewer": "",
  "independent": false,
  "listened_in_full": false,
  "heard": "",
  "speech_sha256": "",
  "finding": "uncertain",
  "notes": "",
  "observed_engine": "",
  "observed_device": "",
  "runtime_evidence": "",
  "voice_confirmed": false,
  "asr_confirmed": false
}
```

Use clear, material_error or uncertain. Give the actual engine ID, device (cpu required), and durable local diagnostic reference. Explain any ASR disagreement. Record only verified confirmations. Replace RUN_ID below.

```powershell
python -m voxlineage.review runs/RUN_ID private/decision.json
```

review.json links the original manifest hash and preserves the listener's independent transcript. The short gate is conservative. PASS requires an exact normalized human transcript and confirmed execution. Material errors or human coverage below 90% fail. Other mismatches remain REVIEW. Normalization case-folds and ignores ordinary sentence punctuation and whitespace. No number or word substitutions are approved. Edits are S/D/I with zero-based expected and observed positions and tokens. CER includes normalized spaces. Reorder, repeated bigram and prefix cutoff flags are hints. WER and alignment expose other changes. This is an operator record without cryptographic authentication. Preserve it. A new trial gets a new ID.

## 5. Authorized clone only after control PASS

Resolve the licensing conflict in the audit before approving this use. Select CPU and Q4_K_M explicitly. Save a clean authorized 10–15 second mono PCM WAV, 44.1 or 48 kHz, 16 or 24 bits. Keep master, derivation log, permission scope and revocation status privately. Independently approve the exact clip hash using Get-FileHash private/clip.wav. Create an unlocked English clone profile in VoiceStudio with those bytes, exact matching transcript, no instructions, and provider attestation. Complete any additional provider verification. Never attest for someone else. Use own_voice or speaker_permission as appropriate. Stop if consent expires or changes. Avoid concurrent profile edits.

Copy the control config to private/clone.json, remove the kittentts directory key, replace engine and add these fields. Keep the ASR path and reconfirm the two flags for this run.

```json
{
  "engine": "omnivoice-gguf",
  "omnivoice-gguf": "E:/approved/gguf",
  "control_run": "runs/REVIEWED_CONTROL_ID",
  "profile": "EXACT_ID",
  "basis": "own_voice",
  "authorized": false,
  "origin": "",
  "consent_record": "",
  "clip": "private/clip.wav",
  "approved_sha256": "",
  "transcript": ""
}
```

Use lowercase SHA256. Supply private evidence references and set authorized only when justified. Run python -m voxlineage private/clone.json and repeat the independent review with the new recording, comparing identity against the authorized speaker. Preserve the manifest, review, hashes and files together. Replay from the same code, configuration and inputs. Byte-identical generated audio is not guaranteed.

This stops at T01. Even a PASS leaves chapter acceptance open. Follow [the staged plan](poc-plan.md) and WORK.md for later experiments.
