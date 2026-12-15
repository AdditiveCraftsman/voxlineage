"""Conservative English smoke gate. No implicit equivalences for numbers."""
import json
import re
from collections import Counter


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def tokens(text):
    return re.findall(r"\w+(?:['’]\w+)*|[^\w\s.,!?;:]", text.casefold())


def align(expected, heard):
    """Levenshtein with one direction byte per cell for word traceback."""
    row = list(range(len(heard) + 1))
    trace = [bytearray([2]) * len(row)]
    for i, a in enumerate(expected, 1):
        new = [i]
        directions = bytearray([1])
        for j, b in enumerate(heard, 1):
            costs = row[j-1] + (a != b), row[j] + 1, new[-1] + 1
            best = min(costs)
            new.append(best)
            directions.append(costs.index(best))
        trace.append(directions)
        row = new
    i, j = len(expected), len(heard)
    edits = []
    while i or j:
        step = trace[i][j]
        i -= step != 2
        j -= step != 1
        a = expected[i] if step != 2 else None
        b = heard[j] if step != 1 else None
        if a != b:
            edits.append(("SDI"[step], i, j, a, b))
    return edits[::-1]


def distance(a, b):
    row = list(range(len(b)+1))
    for i, x in enumerate(a, 1):
        new = [i]
        for j, y in enumerate(b, 1):
            new.append(min(row[j-1]+(x != y), row[j]+1, new[-1]+1))
        row = new
    return row[-1]


def verify(expected, heard):
    a, b = tokens(expected), tokens(heard)
    require(a and len(expected) <= 4096 and len(heard) <= 8192, "invalid text length")
    edits = align(a, b)
    counts = Counter(e[0] for e in edits)
    x, y = " ".join(a), " ".join(b)
    pairs = Counter(zip(a, a[1:]))
    duplicates = Counter(zip(b, b[1:])) - pairs
    return dict(status="REVIEW" if edits else "PASS", edits=edits,
                substitutions=counts["S"], deletions=counts["D"], insertions=counts["I"],
                coverage=1-counts["D"]/len(a), wer=len(edits)/len(a),
                cer=distance(x, y)/len(x), reordered=a != b and Counter(a) == Counter(b),
                truncated=len(b) < len(a) and a[:len(b)] == b,
                repeated=any(pair in pairs for pair in duplicates))


def check_render(stream, count):
    """Validate VoiceStudio single-data-line SSE captures before export review."""
    events = [json.loads(line[5:]) for line in stream.splitlines() if line.startswith("data:")]
    require(count > 0 and len(events) >= 3, "missing events")
    first, last = events[0], events[-1]
    require(first["type"] == "started" and first["chapters"] == count and first["job_id"],
            "invalid start")
    seen = []
    for event in events[1:-1]:
        if event["type"] == "chapter":
            require(event["total"] == count, "changed chapter count")
            seen.append(event["index"])
        else:
            require(event["type"] in ("progress", "assembling", "mastering"), "unexpected event")
    require(seen == list(range(count)), "missing, repeated or reordered chapters")
    require(last["type"] == "done" and last["failed_chapters"] == []
            and last["chapters"] == count and last["output"], "incomplete render")
    return first["job_id"], last["output"]
