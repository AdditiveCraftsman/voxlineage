# T01-v1 · Target PC · December 14–15, 2026

**REVIEW** pending a second listener. Four real local preset renders, four exact raw ASR matches. Zero substitutions, insertions or deletions, 100% word coverage, 0 WER and CER on each. One original passage, 30 words. These observations do not establish chapter reliability, timbre, identity, Spanish quality or safety of other inputs. No clone or reference profile was used.

## Results

Windows 10 build 19045, i7-4700HQ, 7.9 GiB usable RAM, GTX 860M excluded. Requests used KittenTTS mini 0.8 preset expr-voice-2-f (Bella), English, 24 kHz mono PCM16. The server logged the exact Kitten checkpoint and its inventory reported the CPU-only backend loaded. Kitten's actual provider and device fields were null. CPU execution is strongly supported by the installed CPU packages and settings. The API did not attest the effective preset. ASR inventory confirmed Faster-Whisper small on CPU int8. No prompt. FFmpeg available. WAV writing fell back to SoundFile because TorchCodec was unavailable.

| Trial | Run | Audio s | Speech wall s | RTF | ASR wall s | AudioSeal |
|---|---|---:|---:|---:|---:|---|
| Initial cold | c0ce013e8d6745cf87f00771f1cebb02 | 15.253 | 23.79 | 1.56 | 22.18 | cache denied |
| Initial warm | 72aca1262bcf4a8daba4f977e655de70 | 15.244 | 19.02 | 1.25 | 6.84 | retry deferred |
| Corrected cold | 393a2324f6d74a25bc85c4027cefc304 | 15.240 | 25.37 | 1.67 | 12.20 | confirmed |
| Corrected warm | 4e11fd28ed044aadbe7b1e65ea652e51 | 15.253 | 24.35 | 1.60 | 6.66 | confirmed |

Cold is the first synthesis and transcription in a fresh backend process after discovery. Warm repeats both in the same process. OS file caches persisted. Wall times include HTTP and any load or processing in the route, excluding discovery, weight hashes and review. Synthesis was slower than playback. Cache reuse unverified. Peak Windows backend working set through the corrected pair was 1,667,985,408 bytes, excluding other processes. Peak VRAM unmeasured. The four WAV hashes differ.

VoiceStudio passed through the initial WAVs without a watermark when the default AudioSeal cache was unwritable. Retain those locally as diagnostic trials only. After correcting the cache and restarting, POST /watermark/detect on each saved WAV returned VoiceStudio, positive, confidence 1.0. The provider's own detector confirms its mark only. Initial process termination during restart left a false unclean exit notice. No render was in flight.

- Corrected cold SHA256 1749ee33d232b26c283a3cd9ae056d266e54025b847d93606710640e2a0d41d8
- Corrected warm SHA256 c85615171d0fbd6198e9e8f5b4ec5b6e828745aa67f43665b60069a60d842fea
- T01-v1 and each raw transcript SHA256 9396000d4d36235b96ad8316e570e513918621c9125a28670d5d4c99c4b05d11

## Installation and replay

[Windows instructions](https://github.com/debpalash/VoiceStudio/blob/v0.6.1/docs/install/windows.md) budget about 10 GB free during setup. Measured roughly 3.13 GB in the portable installation after testing, counting hard-linked files once. Includes 568 MB of TTS/ASR snapshots and 93.5 MB of watermark checkpoints. Disk allocation, transient files and pagefile demand vary.

Used the [verified release and model pins](audit-2026-12-14.md). Extracted the x64 installer payload with 7-Zip into VL061/app, without registering a Windows desktop installation. Ran the packaged Python backend directly. Compared packaged uv.lock, pyproject.toml, main, version, short router and both backend modules to the tagged source ignoring line endings. The launcher supplies OMNIVOICE_BUILD_COMMIT from the release tag, so the API echo is not independent proof of build identity. The installer SHA256 matched the GitHub asset digest. Packaged uv.lock SHA256 a94464f488454dd241561d9f24499503727c6cfcfeaccbec90bebd8adf91fb01.

Used uv 0.13.15 sync --no-default-groups --group cpu --frozen --no-install-project with isolated CPython 3.11.18. Torch 2.10.0+cpu, kittentts 0.8.1, onnxruntime 1.29.0, faster-whisper 1.2.1 and ctranslate2 4.4.0. The lock also pulls non-speech dependencies including an English spaCy package. [AudioSeal](https://huggingface.co/facebook/audioseal/tree/3c19eba53390776cf2cc9ed5f6c9ac67ce72ecba) generator and detector SHA256 matched 7a845b5fbe9364a63a3909d8ab3fe064d13a76ae4c2e983573e08c69b7b51748 and 8a78e8a83584113523e161fc599fcab10fd0e94c04d2eb9d2fa1e9ec91ab69d9. AUDIOSEAL_CACHE_DIR points at VL061/data. Hugging Face offline mode, loopback binding, Python socket audit restriction and sharing off were used. No OS-wide firewall change or network trace.

On this PC start the installed launcher in a PowerShell terminal. It sets three OpenMP and MKL threads and uses the isolated model cache. Wait for “all routes live”. The first early probe returned HTTP 503. Model discovery subsequently exceeded 15 seconds, so the client now permits 120 seconds for GET. Both failed attempts remain in runs/.

```powershell
$vl = Join-Path $HOME 'Documents\Codex\VL061'
& "$vl\env\Scripts\python.exe" -X utf8 -u "$vl\control.py"
```

In a second terminal from the development checkout, use the local ignored configs. For a different checkout see [the local procedure](local-smoke.md). Stop the server with Ctrl+C when finished.

```powershell
python -m voxlineage
python -m voxlineage private/cold.json
python -m voxlineage private/warm.json
```

Inspect both manifests and server warnings. Verify the saved WAVs with the installed /watermark/detect multipart file route. Compare /engines/tts and /engines/asr execution_evidence after generation. Keep logs and audio private. Next gate is independent full listening and transcription of the corrected files. No cloning until the control passes and separate permission and rights checks are complete.
