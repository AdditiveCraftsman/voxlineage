"""Record a separate independent listening decision without rewriting a run."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from .integrity import require, verify


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def checked(folder):
    m = json.loads((folder/"manifest.json").read_bytes())
    require(m["stage"] == "listen" and m["status"] == "REVIEW", "not ready for listening")
    for name, expected in m["artifacts"].items():
        require(Path(name).name == name and digest(folder/name) == expected, "artifact mismatch")
    return m


def record(folder, decision):
    m = checked(folder)
    d = json.loads(decision.read_bytes())
    require(d["reviewer"].strip() and d["notes"].strip() and d["independent"] is True
            and d["listened_in_full"] is True, "independent review incomplete")
    require(d["speech_sha256"] == m["artifacts"]["speech.wav"], "wrong recording")
    expected = (folder/"expected.txt").read_text(encoding="utf8")
    score = verify(expected, d["heard"])
    outcome = d["finding"]
    require(outcome in ("clear", "material_error", "uncertain"), "invalid finding")
    status = "REVIEW"
    if outcome == "material_error" or score["coverage"] < .90:
        status = "FAIL"
    elif outcome == "clear" and score["status"] == "PASS":
        require(d["observed_engine"] == m["engine"] and d["observed_device"] == "cpu"
                and d["voice_confirmed"] is True and d["asr_confirmed"] is True
                and d["runtime_evidence"].strip(), "unconfirmed routing or voice")
        status = "PASS"
    result = dict(manifest_sha256=digest(folder/"manifest.json"), review=d,
                  reviewed=datetime.now(timezone.utc).isoformat(), status=status, alignment=score)
    with (folder/"review.json").open("x", encoding="utf8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    return status


def control_evidence(folder, source_hash):
    m = checked(folder)
    review = json.loads((folder/"review.json").read_bytes())
    require(m["engine"] == "kittentts" and review["status"] == "PASS"
            and m["artifacts"]["source.bin"] == source_hash
            and review["manifest_sha256"] == digest(folder/"manifest.json"), "control not passed")
    return dict(run_id=m["run_id"], review_sha256=digest(folder/"review.json"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("decision", type=Path)
    args = parser.parse_args()
    print(record(args.folder, args.decision))
