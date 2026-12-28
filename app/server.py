"""Haq desk: a small local web app. Standard library only.

    python app/server.py            # http://localhost:8010

Sample files use saved Patram replies, so the app opens without a GPU. New uploads need a Patram server set in .env.
"""
from __future__ import annotations

import base64
import io
import json
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from haq.entry import draft_entry
from haq.letter import draft
from haq.names import match_people
from haq.patram import PatramError, ask as call, settings
from haq.reader import read_record, read_title
from haq.rules import UNCLEAR, as_list, report

HERE = Path(__file__).resolve().parent
SAMPLES = json.loads((HERE / "samples.json").read_text(encoding="utf-8")) if (HERE / "samples.json").exists() else []


def result(title: dict, record: dict, seconds: float | None, source: str) -> dict:
    out = report(title, record)
    people, listed = ([n for n in as_list(p.get("holders")) if n != UNCLEAR] for p in (title, record))
    pairs, lost, extra = match_people(people, listed)
    if not any(f["code"] == "holder_lost" for f in out["findings"]):
        lost = []
    return out | {"pairs": pairs, "lost": lost, "extra": extra, "title": title, "record": record, "letter": draft(title, record, out["findings"], record.get("serial") or ""), "seconds": seconds, "source": source}


def entry(title: dict, seconds: float | None, source: str) -> dict:
    return {"entry": draft_entry(title), "seconds": seconds, "source": source}


def answer(s: dict) -> dict:
    """A saved sample: a draft record if there is no land record yet, otherwise a comparison."""
    return result(s["title"], s["record"], s.get("seconds"), "saved") if s.get("record") else entry(s["title"], s.get("seconds"), "saved")


def status(r: dict) -> str:
    return r["status"] if "status" in r else "title_defect" if r["entry"]["blockers"] else "draft"


def live(images: dict[str, str]) -> dict:
    from PIL import Image

    start, pages = time.perf_counter(), {}
    for k in [k for k in ("title", "record") if images.get(k) or k == "title"]:
        im = Image.open(io.BytesIO(base64.b64decode(images[k].split(",", 1)[-1]))).convert("RGB")
        im.thumbnail((1700, 2200))
        pages[k] = im
    ask = lambda prompt, image, n: call(prompt, image, n)["text"]
    title = read_title(ask, pages["title"])
    if "record" not in pages:
        return entry(title, round(time.perf_counter() - start, 1), "live")
    record = read_record(ask, pages["record"])
    return result(title, record, round(time.perf_counter() - start, 1), "live")


class Handler(BaseHTTPRequestHandler):
    def send(self, code: int, body: bytes, kind: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def json(self, value, code: int = 200) -> None:
        self.send(code, json.dumps(value, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def do_GET(self) -> None:
        path = self.path.split("?")[0]
        if path == "/":
            return self.send(200, (HERE / "index.html").read_bytes(), "text/html; charset=utf-8")
        if path == "/api/samples":
            return self.json({"live": bool(settings().get("PATRAM_API_URL") and settings().get("PATRAM_API_KEY")),
                              "samples": [{k: s[k] for k in ("id", "name", "note", "images")} | {"status": status(answer(s))} for s in SAMPLES]})
        if path.startswith("/api/sample/"):
            s = next((s for s in SAMPLES if s["id"] == path.rsplit("/", 1)[1]), None)
            return self.json(answer(s)) if s else self.json({"error": "No such sample"}, 404)
        if path.startswith("/fonts/") and path[7:] in {"Khand-SemiBold.ttf", "Mukta-Regular.ttf", "Mukta-SemiBold.ttf"}:
            return self.send(200, (ROOT / "assets" / path[1:]).read_bytes(), "font/ttf")
        allowed = {i for s in SAMPLES for i in s["images"].values()}
        if path.startswith("/pages/") and path[7:] in allowed:
            return self.send(200, (ROOT / "data" / path[7:]).read_bytes(), "image/jpeg")
        self.json({"error": "Not found"}, 404)

    def do_POST(self) -> None:
        size = int(self.headers.get("Content-Length") or 0)
        if self.path != "/api/check" or size > 30_000_000:
            return self.json({"error": "Send a photo of the title, and of the land record if there is one, under 30 MB."}, 400)
        try:
            self.json(live(json.loads(self.rfile.read(size))))
        except PatramError as e:
            self.json({"error": f"Patram did not answer. Check the server address and key in .env. ({e})"}, 502)
        except (KeyError, ValueError, OSError):
            self.json({"error": "Could not open those files as images. Use JPG or PNG."}, 400)

    def log_message(self, *args) -> None:
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8010
    print(f"Haq desk: http://localhost:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
