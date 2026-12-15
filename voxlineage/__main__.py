"""Private, append-only run directories for the English T01 smoke test."""
import argparse
import hashlib
import io
import json
import platform
import time
import uuid
import wave
from datetime import datetime, timezone
from pathlib import Path

from . import studio as api
from .integrity import require, verify
from .review import control_evidence

PINS = {
    api.CONTROL: ("KittenML/kitten-tts-mini-0.8", "c02725660cea441db4c383af69f1f26f5cd00947", {
        "kitten_tts_mini_v0_8.onnx": "0f5bbae4fc4800c98dbc544a87ecfa79510de2fb8222db30d12e5bfe9177df91",
        "voices.npz": "40ad2638952b77b7b2f30127e2608e169fc69dd256b53bd8aaa3409a33193c42"}),
    api.CLONE: ("Serveurperso/OmniVoice-GGUF", "361609388ae572a820d085185bbbe2a2aac4b30e", {
        "omnivoice-base-Q4_K_M.gguf": "4836ba5affcb83c04d08b3e96b6e48ac839947ee3864188739807b68e0e159c6",
        "omnivoice-tokenizer-Q4_K_M.gguf": "988fc32bc699bce361c44e9af8383be9811960441f293eb5ab4ec6bf6386378d"}),
    api.ASR: ("Systran/faster-whisper-small", "536b0662742c02347bc0e980a01041f333bce120", {
        "model.bin": "3e305921506d8872816023e4c273e75d2419fb89b24da97b4fe7bce14170d671"}),
}


def encoded(obj):
    return json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=False).encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def duration(data, reference=False):
    with wave.open(io.BytesIO(data)) as wav:
        frames = wav.getnframes()
        width = wav.getsampwidth()
        seconds = frames / wav.getframerate()
        pcm = wav.readframes(frames)
        require(frames and len(pcm) == frames*width*wav.getnchannels(),
                "empty or truncated WAV")
        require(width >= 2 and any(pcm), "unsupported or zero PCM")
        if reference:
            require(wav.getnchannels() == 1 and width in (2, 3) and 10 <= seconds <= 15
                    and wav.getframerate() in (44100, 48000), "invalid reference format")
        return seconds


def check_weights(engine, directory):
    repo, revision, files = PINS[engine]
    for name, digest in files.items():
        with (Path(directory)/name).open("rb") as f:
            require(hashlib.file_digest(f, "sha256").hexdigest() == digest, "wrong weight "+name)
    return dict(repo=repo, revision=revision, sha256=files)


def run(config=None, root=Path("runs")):
    run_id = uuid.uuid4().hex
    folder = root/run_id
    folder.mkdir(parents=True)
    m = dict(schema=1, run_id=run_id, started=datetime.now(timezone.utc).isoformat(),
             platform=platform.platform(), python=platform.python_version(), status="UNTESTED",
             artifacts={}, human_review=None, actual_engine=None, actual_device=None,
             actual_voice=None, cache_hit=None, peak_ram=None, peak_vram=None, issue=None)

    def save(name, data):
        (folder/name).write_bytes(data)
        m["artifacts"][name] = sha(data)
        return data

    m["client_sha256"] = {p.name: sha(p.read_bytes()) for p in Path(__file__).parent.glob("*.py")}
    try:
        m["stage"] = "openapi"
        schema = json.loads(save("openapi.json", api.request("/openapi.json")))
        if config is None:
            api.check_schema(schema, False)
            return folder, m
        m["stage"] = "configuration"
        c = json.loads(config.read_bytes())
        m["config_sha256"] = sha(encoded(c))
        engine = c["engine"]
        require(engine in (api.CONTROL, api.CLONE), "unsupported engine")
        require(c["offline_cpu_confirmed"] is True and c["rights_reviewed"] is True,
                "confirm offline CPU and rights first")
        require(c["start"] in ("cold", "warm"), "declare cold or warm")
        m.update(engine=engine, start_declared=c["start"], requested_device="cpu",
                 quant="Q4_K_M" if engine == api.CLONE else None,
                 source="T01-v1", rights="original VoxLineage test passage, local evaluation",
                 transform="identity", plan={"chapter": 0, "span": 0, "start": 0}, parent_job=None,
                 rights_reviewed=True, offline_cpu_confirmed=True)
        m["stage"] = "discovery"
        api.discover(schema, engine, m)
        m["stage"] = "weights"
        m["weights"] = {k: check_weights(k, c[k]) for k in (engine, api.ASR)}
        source = (Path(__file__).parents[1]/"fixtures/T01-v1.txt").read_bytes()
        require(sha(source) == "9396000d4d36235b96ad8316e570e513918621c9125a28670d5d4c99c4b05d11",
                "T01-v1 changed")
        for name in ("source.bin", "raw.txt", "clean.txt", "transformed.txt", "expected.txt"):
            save(name, source)
        text = source.decode()
        require(text.strip() and len(text) <= 4096, "invalid passage")
        m["plan"]["end_exclusive"] = len(text)
        m["stage"] = "voice"
        voice, clip, transcript, basis = api.PRESET, None, None, None
        if engine == api.CLONE:
            m["control"] = control_evidence(Path(c["control_run"]), sha(source))
            require(c["authorized"] is True
                    and c["origin"].strip() and c["consent_record"].strip(), "authorization missing")
            voice, basis, transcript = c["profile"], c["basis"], c["transcript"]
            require(transcript.strip(), "reference transcript required")
            clip = Path(c["clip"]).read_bytes()
            require(sha(clip) == c["approved_sha256"], "unapproved clip")
            m["reference"] = dict(seconds=duration(clip, True), sha256=sha(clip),
                                  origin=c["origin"], consent=c["consent_record"], basis=basis,
                                  transcript=transcript, profile=voice, authorized=True)
        m["attested_at"] = api.check_voice(voice, clip, transcript, basis)
        payload = dict(model=engine, voice=voice, input=text, language="en", response_format="wav")
        body = save("request.json", encoded(payload))
        m["stage"] = "speech"
        start = time.perf_counter()
        audio = api.request(api.SPEECH, body)
        m["wall_s"] = time.perf_counter()-start
        save("speech.wav", audio)
        m["duration_s"] = duration(audio)
        m["rtf"] = m["wall_s"]/m["duration_s"]
        require(api.check_voice(voice, clip, transcript, basis) == m["attested_at"],
                "profile changed during generation")
        m["stage"] = "asr"
        m["asr"] = dict(model=api.ASR, language="en", response_format="json")
        start = time.perf_counter()
        result = save("asr.json", api.transcribe(audio, m["asr"]))
        m["asr_wall_s"] = time.perf_counter()-start
        heard = json.loads(result)["text"]
        save("transcript.txt", heard.encode())
        m["alignment"] = verify(text, heard)
        m.update(status="REVIEW", stage="listen")
    except Exception as exc:
        m["status"] = "BLOCKED" if m["stage"] in ("openapi", "configuration", "discovery",
                                                  "weights", "voice") else "FAIL"
        m["issue"] = f"{type(exc).__name__}: {exc}"
    finally:
        (folder/"manifest.json").write_bytes(encoded(m))
    return folder, m


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("config", nargs="?", type=Path, help="omit for schema-only probe")
    folder, manifest = run(parser.parse_args().config)
    print(folder, manifest["status"], manifest["stage"], manifest["issue"] or "")
    raise SystemExit(int(manifest["status"] in ("BLOCKED", "FAIL")))
