"""Builds docs/, a static copy of the app for GitHub Pages. It shows saved Patram answers and cannot read new pages."""
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "app")]
import server

out = ROOT / "docs"
shutil.rmtree(out, ignore_errors=True)
(out / "pages").mkdir(parents=True)
(out / "fonts").mkdir()
for f in ("Khand-SemiBold.ttf", "Mukta-Regular.ttf", "Mukta-SemiBold.ttf"):
    shutil.copy(ROOT / "assets" / "fonts" / f, out / "fonts" / f)
data = {"live": False, "static": True, "samples": []}
for s in server.SAMPLES:
    r = server.result(s["title"], s["record"], s.get("seconds"), "saved")
    images = {}
    for k, path in s["images"].items():
        images[k] = "pages/" + Path(path).name
        shutil.copy(ROOT / "data" / path, out / images[k])
    data["samples"].append({"id": s["id"], "name": s["name"], "note": s["note"], "images": images, "status": r["status"], "result": r})
page = (ROOT / "app" / "index.html").read_text(encoding="utf-8").replace("url(/fonts/", "url(fonts/")
blob = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
page = page.replace("<script>\nconst $=", f"<script>window.DEMO={blob}</script>\n<script>\nconst $=")
assert "window.DEMO=" in page
(out / "index.html").write_text(page, encoding="utf-8")
(out / ".nojekyll").write_text("")
print(len(data["samples"]), "files in the demo,", round(sum(p.stat().st_size for p in out.rglob("*") if p.is_file()) / 1e6, 1), "MB")
