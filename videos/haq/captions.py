"""The script spells "Haq" and "1.5" by sound for the voice. This puts the written form back in the captions."""
import json
import re
from pathlib import Path

f = Path(__file__).parent / "out" / "timeline.json"
t = json.loads(f.read_text(encoding="utf-8"))
for c in t["captions"]:
    c["text"] = re.sub(r"\bHuck\b", "Haq", c["text"]).replace("one point five", "1.5").replace("puttah", "patta").replace("two thousand nine", "2009")
    words = []
    for w in c["words"]:
        w["w"] = re.sub(r"\bHuck\b", "Haq", w["w"]).replace("puttah", "patta")
        if len(words) > 1 and [words[-2]["w"], words[-1]["w"], w["w"].strip(",.")] == ["one", "point", "five"]:
            words.pop()
            words[-1] |= {"w": "1.5", "end": w["end"]}
            continue
        if len(words) > 1 and [words[-2]["w"], words[-1]["w"], w["w"].strip(",.")] == ["two", "thousand", "nine"]:
            words.pop()
            words[-1] |= {"w": "2009,", "end": w["end"]}
            continue
        words.append(w)
    c["words"] = words
f.write_text(json.dumps(t, ensure_ascii=False, indent=1), encoding="utf-8")
