"""Prints every reported number from the saved raw replies and refreshes the results table in README.md."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from evaluate import cases, torque

NAMES = {"real": "Real handwriting", "test": "Typed and handwriting fonts"}
ROWS = [("Right verdict, reason and names", "right", "cases"), ("Right verdict", "right_verdict", "cases"), ("Lost rights found", "lost_found", "lost_total"), ("Lost rights found or sent to a person", "lost_found_or_flagged", "lost_total"),
        ("Problem files passed as fine", "passed_as_clear_wrongly", None), ("False alarms", "false_alarm", None), ("People wrongly named as lost", "wrongly_named", None), ("Files sent to a person", "to_person", None)]


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    out, md = {}, []
    for split, name in NAMES.items():
        folder = ROOT / "results" / f"{split}1"
        if not (folder / "replies.jsonl").exists():
            continue
        r = cases(folder, split)
        (folder / f"scores-{split}.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
        out[split] = r
        cell = lambda m, k, of: f"{r[m].get(k, 0)}" + (f" of {r[m][of]}" if of else "")
        md += [f"**{name}: {r['haq']['cases']} files**", "", "| | Patram asked once | Haq |", "|---|---|---|"]
        md += [f"| {label} | {cell('baseline', k, of)} | {cell('haq', k, of)} |" for label, k, of in ROWS]
        md += [f"| Field accuracy on the title | {r['baseline']['field_accuracy']['all']}% | {r['haq']['field_accuracy']['all']}% |",
               f"| Seconds per file (2 pages, Kaggle T4 x2) | {r['baseline']['seconds_per_case']} | {r['haq']['seconds_per_case']} |", ""]
    if (ROOT / "results/torque1/replies.jsonl").exists() and (ROOT / "data/torque/subset.json").exists():
        t = torque(ROOT / "results" / "torque1")
        out["torque"] = t
        md += [f"**Public benchmark, TORQUE Hindi tables: {t['questions']} questions**", "", "| | Patram asked once | With the second look |", "|---|---|---|",
               f"| Accuracy on answered questions | {t['plain_accuracy']}% | {t['accuracy_when_answered']}% |", f"| Questions answered | 100% | {t['answered_after_second_look']}% |", ""]
    if (ROOT / "results/nf4dev/replies.jsonl").exists() and (ROOT / "results/realdev1/replies.jsonl").exists():
        runs = {"Half precision (fp16)": {"dev": "dev1", "realdev": "realdev1"}, "4-bit (NF4)": {"dev": "nf4dev", "realdev": "nf4dev"}}
        md += ["**4-bit weights against half precision: the 24 tuning files, Kaggle T4 x2**", "", "| | Files right | Field accuracy on the title | Seconds per file | Peak GPU memory |", "|---|---|---|---|---|"]
        nf = {}
        for name, folders in runs.items():
            got = [cases(ROOT / "results" / f, split)["haq"] for split, f in folders.items()]
            n = sum(g["cases"] for g in got)
            mean = lambda v: round(sum(v(g) * g["cases"] for g in got) / n, 1)
            peak = round(sum(json.loads((ROOT / "results" / folders["dev"] / "run.json").read_text(encoding="utf-8"))["peak_gb"]), 1)
            nf[name] = {"right": sum(g["right"] for g in got), "cases": n, "accuracy": mean(lambda g: g["field_accuracy"]["all"]), "seconds": mean(lambda g: g["seconds_per_case"]), "peak_gb": peak}
            r = nf[name]
            md.append(f"| {name} | {r['right']} of {n} | {r['accuracy']}% | {r['seconds']} | {r['peak_gb']} GB |")
        md.append("")
        (ROOT / "results" / "nf4.json").write_text(json.dumps(nf, indent=1), encoding="utf-8")
    text = "\n".join(md)
    print(text)
    readme = ROOT / "README.md"
    s = readme.read_text(encoding="utf-8")
    readme.write_text(re.sub(r"<!-- results -->.*?<!-- /results -->", lambda _: "<!-- results -->\n\n" + text + "\n<!-- /results -->", s, flags=re.S), encoding="utf-8")


if __name__ == "__main__":
    main()
