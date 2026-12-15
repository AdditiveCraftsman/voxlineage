"""No VoiceStudio, model, reference recording or real speech in these tests."""
import io
import json
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

from voxlineage import studio as api
from voxlineage.__main__ import run, encoded, sha, duration, check_weights
from voxlineage.integrity import check_render, verify
from voxlineage.review import record


def mock_pcm():
    data = io.BytesIO()
    with wave.open(data, "wb") as f:
        f.setparams((1, 2, 44100, 0, "NONE", ""))
        f.writeframes(b"\x01\x00\xff\xff" * 220500)
    return data.getvalue()


class Integrity(unittest.TestCase):
    def test_alignment(self):
        for actual, key in [("one three four", "deletions"), ("one two", "truncated"),
                            ("one two three four extra", "insertions"),
                            ("one two one two three four", "repeated"),
                            ("two one three four", "reordered"),
                            ("one too three four", "substitutions"), ("", "deletions")]:
            with self.subTest(actual=actual):
                result = verify("one two three four", actual)
                self.assertEqual(result["status"], "REVIEW")
                self.assertTrue(result[key])
        self.assertEqual(verify("A, blue sky.", "a BLUE sky")["wer"], 0)
        self.assertEqual(verify("one two", "one too")["coverage"], 1)
        self.assertEqual(verify("one two", "one too")["wer"], .5)
        self.assertEqual(verify("a", "b")["cer"], 1)

    def test_sse(self):
        start = dict(type="started", job_id="a", chapters=2)
        a, b = [dict(type="chapter", total=2, index=i) for i in (0, 1)]
        done = dict(type="done", failed_chapters=[], output="chapter.m4b", chapters=2)

        def check(*events):
            return check_render("".join("data: "+json.dumps(e)+"\r\n\r\n" for e in events), 2)

        self.assertEqual(check(start, a, b, done), ("a", "chapter.m4b"))
        for tail in [(a, b), (a, done), (b, a, done), (a, a, done),
                     (a, b, dict(done, failed_chapters=[0])), (a, b, done, done),
                     *((a, b, dict(type=t), done) for t in
                       ("error", "chapter_error", "stopped", "routing_notice"))]:
            with self.assertRaises(ValueError):
                check(start, *tail)

    def test_audio(self):
        with self.assertRaises(ValueError):
            duration(mock_pcm()[:-10])

    @patch("http.client.HTTPConnection")
    def test_transport(self, connection):
        response = connection.return_value.getresponse.return_value
        for status, routing in [(302, None), (500, None), (200, "cpu_fallback")]:
            response.status = status
            response.getheader.return_value = routing
            with self.assertRaises(ValueError):
                api.request(api.SPEECH, b"{}")
        connection.assert_called_with("127.0.0.1", 3900, timeout=600)


class MockPipeline(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.config = self.root/"config.json"
        self.clip = self.root/"clip.wav"
        self.clip.write_bytes(mock_pcm())
        self.settings = dict(engine=api.CONTROL, start="cold", offline_cpu_confirmed=True,
                             rights_reviewed=True, kittentts="mock",
                             **{api.ASR: "mock", api.CLONE: "mock"})
        paths = {k: {"get": {}} for k in (api.INFO, api.MODELS, api.VOICES,
                                          api.PROFILE, api.PROFILE+"/audio")}
        for path, media, fields in [
            (api.SPEECH, "application/json", "input voice model language response_format"),
            (api.TRANSCRIBE, "multipart/form-data", "file model language response_format"),
        ]:
            schema = {"properties": dict.fromkeys(fields.split(), {})}
            paths[path] = {"post": {"requestBody": {"content": {media: {"schema": schema}}}}}
        self.schema = dict(info=dict(version="0.6.1"), paths=paths)
        self.profile = dict(id="abcdef12", kind="clone", language="en", ref_audio_path="mock",
                            is_locked=0, locked_audio_path="", ref_text="mock",
                            consent_basis="own_voice", consent_attested_at="mock")
        self.voices = [dict(type="profile", voice_id="abcdef12", name="fixture")]
        self.speeches = []
        self.info = dict(app_version="0.6.1", build_commit="941939f6a", share_enabled=False,
                         ffmpeg_ok=True, asr_model="Systran/faster-whisper-small")
        for p in [patch.object(api, "request", self.fake),
                  patch("voxlineage.__main__.check_weights", return_value={})]:
            p.start()
            self.addCleanup(p.stop)

    def fake(self, path, body=None, media=None):
        if path == "/openapi.json":
            return encoded(self.schema)
        if path == api.INFO:
            return encoded(self.info)
        if path == api.MODELS:
            return encoded(dict(data=[dict(id=k, voicestudio=dict(
                kind="stt" if k == api.ASR else "tts", alias_for_active_engine=False))
                for k in (api.CONTROL, api.CLONE, api.ASR)]))
        if path == api.VOICES:
            return encoded(dict(voices=self.voices))
        if path == "/profiles/abcdef12":
            return encoded(self.profile)
        if path == "/profiles/abcdef12/audio":
            return mock_pcm()
        if path == api.SPEECH:
            self.speeches.append(json.loads(body))
            return mock_pcm()
        self.assertEqual(path, api.TRANSCRIBE)
        self.assertIn(mock_pcm(), body)
        self.assertIn(b"faster-whisper", body)
        self.assertTrue(media.startswith("multipart/form-data; boundary="))
        return encoded(dict(text=self.speeches[-1]["input"]))

    def execute(self):
        self.config.write_bytes(encoded(self.settings))
        folder, m = run(self.config, self.root)
        self.assertEqual(json.loads((folder/"manifest.json").read_bytes())["status"], m["status"])
        for path, digest in m["artifacts"].items():
            self.assertEqual(sha((folder/path).read_bytes()), digest)
        return folder, m

    def control(self, finding="clear"):
        folder, m = self.execute()
        self.assertEqual(m["status"], "REVIEW", m["issue"])
        decision = self.root/"decision.json"
        decision.write_bytes(encoded(dict(
            reviewer="fixture", independent=True, listened_in_full=True, finding=finding,
            notes="mock only", heard=self.speeches[-1]["input"], observed_engine=api.CONTROL,
            speech_sha256=m["artifacts"]["speech.wav"], observed_device="cpu",
            voice_confirmed=True, asr_confirmed=True, runtime_evidence="mock")))
        status = record(folder, decision)
        self.settings.update(engine=api.CLONE, profile="abcdef12", authorized=True,
                             approved_sha256=sha(mock_pcm()), clip=str(self.clip), transcript="mock",
                             control_run=str(folder), origin="mock", basis="own_voice",
                             consent_record="fixture")
        return status

    def test_mock_clone(self):
        self.assertEqual(self.control(), "PASS")
        folder, m = self.execute()
        self.assertEqual(m["status"], "REVIEW", m["issue"])
        self.assertEqual(m["alignment"]["status"], "PASS")
        self.assertIsNone(m["actual_voice"])
        self.assertEqual(self.speeches[-1]["voice"], "abcdef12")

    def test_failed_control(self):
        self.assertEqual(self.control("material_error"), "FAIL")
        self.assertEqual(self.execute()[1]["status"], "BLOCKED")
        self.assertEqual(len(self.speeches), 1)

    def test_no_fallback(self):
        self.control()
        for key, bad in [("kind", "design"), ("consent_basis", ""), ("is_locked", 1),
                         ("ref_text", "other"), ("language", "es")]:
            with patch.dict(self.profile, {key: bad}):
                self.assertEqual(self.execute()[1]["status"], "BLOCKED")
        for key, bad in [("authorized", False), ("approved_sha256", "wrong"), ("profile", "alloy")]:
            with patch.dict(self.settings, {key: bad}):
                self.assertEqual(self.execute()[1]["status"], "BLOCKED")
        self.voices.clear()
        self.assertEqual(self.execute()[1]["status"], "BLOCKED")
        self.assertEqual(len(self.speeches), 1)

    def test_discovery(self):
        for key, bad in [("build_commit", "unknown"), ("share_enabled", True), ("asr_model", "x")]:
            with patch.dict(self.info, {key: bad}):
                self.assertEqual(self.execute()[1]["status"], "BLOCKED")
        del self.schema["paths"][api.TRANSCRIBE]
        self.assertEqual(self.execute()[1]["status"], "BLOCKED")
        self.assertFalse(self.speeches)

    def test_weight_mismatch(self):
        (self.root/"model.bin").write_bytes(b"test")
        with self.assertRaises(ValueError):
            check_weights(api.ASR, self.root)
