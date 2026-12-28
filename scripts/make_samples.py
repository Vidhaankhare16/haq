"""Fills the app's sample files with saved Patram replies (never the answer key).

    python scripts/make_samples.py RESULTS_DIR:SPLIT:CASE_ID[:entry] ...

With :entry only the title is used, as for a paper that is not in the land record yet.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from evaluate import Replay, replies
from haq.reader import read_record, read_title
from haq.rules import UNCLEAR, as_list

out = []
for spec in sys.argv[1:]:
    spec, only_title = spec.removesuffix(":entry"), spec.endswith(":entry")
    folder, split, cid = spec.rsplit(":", 2)
    ask = Replay(replies(ROOT / folder))
    title = read_title(ask, f"{cid}-title.jpg")
    record = None if only_title else read_record(ask, f"{cid}-record.jpg")
    names = [n for n in as_list(title["holders"]) + as_list((record or {}).get("holders")) if n != UNCLEAR]
    out.append({"id": cid, "name": names[0] if names else "Name not readable", "note": ", ".join(v for v in (title["village"], title["district"]) if v and v != UNCLEAR),
                "images": {k: f"{split}/{cid}-{k}.jpg" for k in (("title",) if only_title else ("title", "record"))}, "title": title, "record": record, "seconds": round(ask.seconds, 1)})
(ROOT / "app" / "samples.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(out), "samples written from saved replies")
