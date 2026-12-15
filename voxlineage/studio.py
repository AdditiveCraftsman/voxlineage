"""VoiceStudio 0.6.1 only. No proxies, retries, redirects or credential storage."""
import http.client
import json
import re
import uuid

from .integrity import require

ASR = "faster-whisper"
CONTROL = "kittentts"
CLONE = "omnivoice-gguf"
PRESET = "expr-voice-2-f"
SPEECH = "/v1/audio/speech"
TRANSCRIBE = "/v1/audio/transcriptions"
PROFILE = "/profiles/{profile_id}"
INFO = "/system/info"
MODELS = "/v1/models"
VOICES = "/v1/audio/voices"


def request(path, body=None, content_type="application/json"):
    conn = http.client.HTTPConnection("127.0.0.1", 3900, timeout=600 if body else 120)
    try:
        conn.request("POST" if body else "GET", path, body, {"Content-Type": content_type})
        response = conn.getresponse()
        require(response.status == 200, f"{path} HTTP {response.status}")
        require(not response.getheader("X-OmniVoice-Routing"), "engine routing notice")
        data = response.read(32 * 1024**2 + 1)
        require(len(data) <= 32 * 1024**2 and not response.length, "oversize or short response")
        return data
    finally:
        conn.close()


def check_schema(schema, clone):
    require(schema["info"]["version"] == "0.6.1", "unsupported API version")
    paths = schema["paths"]
    for path in [INFO, MODELS, VOICES] + ([PROFILE, PROFILE+"/audio"] if clone else []):
        require("get" in paths.get(path, {}), f"missing GET {path}")
    for path, media, fields in [
        (SPEECH, "application/json", {"input", "model", "voice", "language", "response_format"}),
        (TRANSCRIBE, "multipart/form-data", {"file", "model", "language", "response_format"}),
    ]:
        spec = paths[path]["post"]["requestBody"]["content"][media]["schema"]
        if "$ref" in spec:
            spec = schema["components"]["schemas"][spec["$ref"].split("/")[-1]]
        require(fields <= spec["properties"].keys() and set(spec.get("required", [])) <= fields,
                f"incompatible request {path}")


def discover(schema, engine, evidence):
    check_schema(schema, engine == CLONE)
    info = json.loads(request(INFO))
    evidence["system"] = {k: info.get(k) for k in (
        "app_version", "build_commit", "device", "cpu_model", "ram_total_gb", "gpu_name",
        "vram_total_gb", "disk_free_gb", "ffmpeg_ok", "asr_model", "share_enabled")}
    require(info["app_version"] == "0.6.1" and info["build_commit"] == "941939f6a",
            "unverified build")
    require(info["share_enabled"] is False and info["ffmpeg_ok"] is True, "sharing or FFmpeg")
    require(info["asr_model"] == "Systran/faster-whisper-small", "wrong ASR checkpoint")
    models = json.loads(request(MODELS))["data"]
    ids = [(m["id"], m["voicestudio"]["kind"]) for m in models
           if m["voicestudio"]["alias_for_active_engine"] is False]
    evidence["models"] = ids
    require((engine, "tts") in ids and (ASR, "stt") in ids, "engine unavailable or alias")


def check_voice(voice, clip=None, transcript=None, basis=None):
    voices = json.loads(request(VOICES))["voices"]
    profiles = [v for v in voices if v["type"] == "profile"]
    if clip is None:
        require(voice == PRESET and all(voice not in (v["voice_id"], v["name"].strip().casefold())
                                       for v in profiles), "preset shadowed")
        return
    require(re.fullmatch("[0-9a-f]{8}", voice) and
            any(v["voice_id"] == voice for v in profiles), "missing exact profile")
    path = PROFILE.format(profile_id=voice)
    p = json.loads(request(path))
    require(p["id"] == voice and p["kind"] == "clone" and p["language"] == "en"
            and p["ref_audio_path"] and not p["is_locked"] and not p["locked_audio_path"]
            and p["ref_text"] == transcript and not p.get("instruct"), "profile mismatch")
    require(basis in ("own_voice", "speaker_permission") and p["consent_basis"] == basis
            and p["consent_attested_at"], "missing profile attestation")
    require(request(path+"/audio") == clip, "reference bytes changed")
    return p["consent_attested_at"]


def transcribe(audio, fields):
    boundary = uuid.uuid4().hex
    body = bytearray()
    for key, value in fields.items():
        body.extend((f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"'
                     f'\r\n\r\n{value}\r\n').encode())
    body.extend((f'--{boundary}\r\nContent-Disposition: form-data; name="file"; '
                 'filename="speech.wav"\r\nContent-Type: audio/wav\r\n\r\n').encode())
    body.extend(audio)
    body.extend(f"\r\n--{boundary}--\r\n".encode())
    return request(TRANSCRIBE, bytes(body), "multipart/form-data; boundary="+boundary)
