"""Compares two separate Kaggle runs of the same questions. Greedy decoding should give the same words."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "results"
load = lambda p: {r["id"]: r["text"] for r in map(json.loads, (ROOT / p).read_text(encoding="utf-8").splitlines())}
for first, second in (("dev1/replies.jsonl", "rerun/dev.jsonl"), ("torque1/replies.jsonl", "rerun/torque.jsonl")):
    a, b = load(first), load(second)
    print(f"{first}: {sum(a[k] == b.get(k) for k in a)} of {len(a)} answers identical in {second}")
