"""The removed names check: how often did Patram "find" names that are not on the page? Reads results/checkdev."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT)]
from haq.names import SAME, similarity
from haq.reader import people

folder = ROOT / "results" / "checkdev"
replies = {r["id"]: r["text"] for r in map(json.loads, (folder / "replies.jsonl").read_text(encoding="utf-8").splitlines())}
count = {k: [0, 0] for k in ("own", "other")}
fooled = caught = 0
for job in json.loads((folder / "jobs.json").read_text(encoding="utf-8")):
    chosen = people(replies[job["id"]])
    chosen = chosen if isinstance(chosen, list) else []
    hit = lambda n: any(similarity(c, n) >= SAME for c in chosen)
    count[job["kind"]][0] += sum(map(hit, job["names"]))
    count[job["kind"]][1] += len(job["names"])
    if job["kind"] == "other" and any(map(hit, job["names"])):
        fooled += 1
        caught += any(map(hit, job["decoys"]))
print(f"Names from the page's own record: Patram picked {count['own'][0]} of {count['own'][1]}")
print(f"Names from a different file:      Patram picked {count['other'][0]} of {count['other'][1]}")
print(f"Pages where it accepted a wrong name: {fooled}. A decoy exposed {caught} of them.")
