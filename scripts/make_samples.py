"""Fills the app's sample files with saved Patram replies (never the answer key).

    python scripts/make_samples.py RESULTS_DIR:SPLIT:CASE_ID ...
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from evaluate import Replay, replies
from haq.reader import read_pair
from haq.rules import UNCLEAR, as_list

out = []
for spec in sys.argv[1:]:
    folder, split, cid = spec.rsplit(":", 2)
    ask = Replay(replies(ROOT / folder))
    title, record = read_pair(ask, f"{cid}-title.jpg", f"{cid}-record.jpg")
    names = [n for n in as_list(title["holders"]) + as_list(record["holders"]) if n != UNCLEAR]
    out.append({"id": cid, "name": names[0] if names else "Name not readable", "note": ", ".join(v for v in (title["village"], title["district"]) if v and v != UNCLEAR),
                "images": {k: f"{split}/{cid}-{k}.jpg" for k in ("title", "record")}, "title": title, "record": record, "seconds": round(ask.seconds, 1)})
(ROOT / "app" / "samples.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(out), "samples written from saved replies")
