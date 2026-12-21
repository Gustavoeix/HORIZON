"""Install the bundled structural model into an empty learning database."""
import gzip
import hashlib
import json
from pathlib import Path


def restore(mem, count=756):
    if mem.db.execute("SELECT 1 FROM state LIMIT 1").fetchone() or mem.counts():
        return False
    if count not in (100, 200, 756):
        raise ValueError("Unknown checkpoint")
    path = Path(__file__).resolve().parents[1] / "checkpoints" / f"{count}.json.gz"
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != path.with_suffix(".sha256").read_text().strip():
        raise ValueError("Checkpoint checksum mismatch")
    state = json.loads(gzip.decompress(raw))
    status = state["structural_status"]
    trajectories = state["structural_traces"]
    if status["papers"] != len({row[0] for row in trajectories}) or status["traces"] != len(trajectories):
        raise ValueError("Inconsistent checkpoint")
    for key, value in state.items():
        mem.put(key, value)
    for paper, source, language, actions in trajectories:
        mem.record("structural_experience", dict(paper=paper, source=source, language=language, actions=actions))
    return True
