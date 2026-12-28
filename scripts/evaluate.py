"""Scores saved Patram replies. This one script prints every number we report.

    python scripts/evaluate.py results/dev1 dev            # one split
    python scripts/evaluate.py results/torque1 torque
"""
from __future__ import annotations

import json
import re
import statistics
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from haq.reader import DOUBT, read_pair
from haq.rules import digits
from haq.score import score
from kaggle_go import key


def replies(folder: Path) -> dict[str, dict]:
    return {r["id"]: r for r in map(json.loads, (folder / "replies.jsonl").read_text(encoding="utf-8").splitlines())}


class Replay:
    """Answers from the saved replies and adds up the time they took."""

    def __init__(self, saved):
        self.saved, self.seconds = saved, 0.0

    def __call__(self, prompt, image, _):
        r = self.saved[key(image, prompt)]
        self.seconds += r["seconds"]
        return r["text"]


def cases(folder: Path, split: str) -> dict:
    saved, all_cases = replies(folder), json.loads((ROOT / "data" / split / "cases.json").read_text(encoding="utf-8"))
    out = {}
    for mode in ("baseline", "haq"):
        got, times = {}, []
        for c in all_cases:
            ask = Replay(saved)
            title, record = read_pair(ask, f"{c['id']}-title.jpg", f"{c['id']}-record.jpg", mode)
            got[c["id"]] = {"title": title, "record": record}
            times.append(ask.seconds)
        out[mode] = score(all_cases, got) | {"seconds_per_case": round(statistics.mean(times), 1), "readings": got}
    return out


def norm(text: str) -> str:
    """Drops spaces and punctuation, so 23/09/2017 equals 23-09-2017. Letters and digits must still be the same."""
    text = unicodedata.normalize("NFC", digits(str(text))).lower().replace("़", "")
    return re.sub(r"[\s,।.\"'()%₹*:/–-]+", "", text)


def number(text: str) -> float | None:
    """The value, if the text is one number and nothing else (a date is not)."""
    m = re.fullmatch(r"₹?\s*(-?\d[\d,]*(?:\.\d+)?)\s*%?", digits(str(text)).strip().rstrip("।"))
    return float(m.group(1).replace(",", "")) if m else None


def same(got: str, want: str) -> bool:
    """Numbers by value. Other answers by their letters and digits, or when a longer reply contains the answer."""
    got, want = str(got), str(want)
    if number(want) is not None:
        first = re.match(r"₹?\s*-?\d[\d,]*(?:\.\d+)?\s*%?(?=\s|$)", digits(got).strip())       # "12 मिमी" for 12
        value = number(got) if number(got) is not None else number(first.group()) if first and len(re.findall(r"\d+(?:\.\d+)?", digits(got).replace(",", ""))) == 1 else None
        return value == number(want)
    g, w = norm(got), norm(want)
    return bool(g and w) and (g == w or (len(w) >= 3 and w in g and len(g) <= 3 * len(w)))


def torque(folder: Path) -> dict:
    saved = replies(folder)
    n = plain = kept = kept_right = 0
    misses = []
    for t in json.loads((ROOT / "data/torque/subset.json").read_text(encoding="utf-8")):
        for i, (q, a) in enumerate(t["qa"]):
            one, two = (saved[key(t["image"], p)]["text"] for p in t["prompts"][2 * i:2 * i + 2])
            n += 1
            ok = same(one, a)
            plain += ok
            if not DOUBT.search(two) and (same(one, two) or same(two, one)):
                kept += 1
                kept_right += ok
            if not ok:
                misses.append([q, a, one[:80]])
    pct = lambda a, b: round(100 * a / b, 1) if b else None
    return {"questions": n, "plain_accuracy": pct(plain, n), "answered_after_second_look": pct(kept, n), "accuracy_when_answered": pct(kept_right, kept), "misses": misses}


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    folder, split = Path(sys.argv[1]), sys.argv[2]
    if split == "torque":
        out = torque(folder)
        print(json.dumps({k: v for k, v in out.items() if k != "misses"}, indent=1))
        for m in out["misses"][:int(sys.argv[3]) if len(sys.argv) > 3 else 0]:
            print("  ", *m, sep=" | ")
    else:
        out = cases(folder, split)
        rows = [("Right verdict, reason and names", "right"), ("Right verdict", "right_verdict"), ("People wrongly named as lost", "wrongly_named"), ("Lost rights found", "lost_found"), ("  of", "lost_total"), ("Lost rights found or sent to a person", "lost_found_or_flagged"),
                ("Problem files passed as clear", "passed_as_clear_wrongly"), ("False alarms", "false_alarm"), ("Files sent to a person", "to_person"), ("Seconds per case", "seconds_per_case")]
        print(f"{split}: {out['haq']['cases']} cases{'':22}baseline       haq")
        for label, k in rows:
            print(f"{label:40}{out['baseline'].get(k, 0):>8}{out['haq'].get(k, 0):>10}")
        for k in ("field_accuracy", "fields", "by_problem"):
            print(k, *(f"\n   {f:22}{out['baseline'][k][f]!s:>8}{out['haq'][k][f]!s:>10}" for f in out["haq"][k]))
        if "-v" in sys.argv:
            for w in out["haq"]["wrong"]:
                print(w)
    (folder / f"scores-{split}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
