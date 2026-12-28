"""Compares 4-bit (NF4) with half precision on the same tuning files. Only files whose replies are complete count.

    python scripts/evaluate_nf4.py      # reads results/nf4dev, writes results/nf4.json and prints the README table
"""
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from evaluate import Replay, replies
from haq.reader import read_pair
from haq.score import score


def compare() -> dict:
    four = replies(ROOT / "results" / "nf4dev")
    rows = {"fp16": [], "nf4": []}
    for split, folder in (("dev", "dev1"), ("realdev", "realdev1")):
        half = replies(ROOT / "results" / folder)
        for c in json.loads((ROOT / "data" / split / "cases.json").read_text(encoding="utf-8")):
            got = {}
            for name, saved in (("fp16", half), ("nf4", four)):
                ask = Replay(saved)
                try:
                    title, record = read_pair(ask, f"{c['id']}-title.jpg", f"{c['id']}-record.jpg", "haq")
                except KeyError:
                    break
                got[name] = (c, {"title": title, "record": record}, ask.seconds)
            if len(got) == 2:
                for name, r in got.items():
                    rows[name].append(r)
    if not rows["nf4"]:
        return {}
    runs = {"fp16": json.loads((ROOT / "results/dev1/run.json").read_text(encoding="utf-8")), "nf4": json.loads((ROOT / "results/nf4dev/run.json").read_text(encoding="utf-8"))}
    out = {}
    for name, label in (("fp16", "Half precision (fp16)"), ("nf4", "4-bit (NF4)")):
        s = score([c for c, *_ in rows[name]], {c["id"]: r for c, r, _ in rows[name]})
        out[label] = {"right": s["right"], "cases": s["cases"], "accuracy": s["field_accuracy"]["all"], "seconds": round(statistics.mean(t for *_, t in rows[name]), 1),
                      "peak_gb": round(sum(runs[name]["peak_gb"]), 1), "gpus": len(runs[name]["peak_gb"])}
    return out


def table(nf: dict) -> list[str]:
    n = next(iter(nf.values()))["cases"]
    return [f"**4-bit weights against half precision: the same {n} tuning files, asked with Haq's questions**", "", "| | GPU | Files right | Field accuracy on the title | Seconds per file (2 pages) | Peak GPU memory |", "|---|---|---|---|---|---|"] + \
           [f"| {k} | {'one T4' if r['gpus'] == 1 else 'two T4s'} | {r['right']} of {n} | {r['accuracy']}% | {r['seconds']} | {r['peak_gb']} GB |" for k, r in nf.items()] + [""]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    nf = compare()
    (ROOT / "results" / "nf4.json").write_text(json.dumps(nf, indent=1), encoding="utf-8")
    print("\n".join(table(nf)))
