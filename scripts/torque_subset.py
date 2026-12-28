"""Picks a fixed subset of TORQUE (bharatgenai/TORQUE, CC-BY-4.0) for testing only. Nothing here is used to tune prompts."""
import json
import random
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from huggingface_hub import hf_hub_download
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
REV = "689ce74f478efb266a1d985cd99dab09b261bb42"
TABLES = 60
ASK = ["{} Reply with only the answer.", "Look at the table again and answer from the exact cell: {} Reply with only the value, or UNCLEAR if you cannot read it."]


def get(name: str) -> str:
    return hf_hub_download("bharatgenai/TORQUE", name, repo_type="dataset", revision=REV)


rows = json.load(open(get("torque_data.json"), encoding="utf-8"))
rows = rows if isinstance(rows, list) else list(rows.values())
low = [{k.lower(): v for k, v in r.items()} for r in rows]
if "--peek" in sys.argv:
    print(len(low), json.dumps(low[0], ensure_ascii=False)[:900])
    raise SystemExit
name = lambda r: Path(r.get("image_name") or r["image"]).name
low = sorted(low, key=name)
pick = sorted(random.Random(2026).sample(low, TABLES), key=name)
out = ROOT / "data" / "torque"
out.mkdir(parents=True, exist_ok=True)


def make(r: dict) -> dict:
    im = Image.open(get(f"images/{name(r)}")).convert("RGB")
    im.thumbnail((1700, 1700))
    file = f"torque-{Path(name(r)).stem}.jpg"
    im.save(out / file, quality=90)
    qa = [(r[f"question {i}"], r[f"answer {i}"]) for i in (1, 2, 3) if r.get(f"question {i}") and r.get(f"answer {i}")]
    return {"image": file, "qa": qa, "prompts": [a.format(q) for q, _ in qa for a in ASK]}


with ThreadPoolExecutor(8) as pool:
    subset = list(pool.map(make, pick))
(out / "subset.json").write_text(json.dumps(subset, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(subset), "tables,", sum(len(s["qa"]) for s in subset), "questions")
