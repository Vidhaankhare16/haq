"""Small client for Patram 1.5 behind any OpenAI-compatible endpoint."""
from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RETRY = {408, 429, 500, 502, 503, 504, 520, 521, 522, 523, 524}


class PatramError(RuntimeError):
    pass


def settings() -> dict[str, str]:
    values = {}
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8-sig").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                values[k.strip()] = v.strip().strip("\"'")
    for k in ("PATRAM_API_KEY", "PATRAM_API_URL", "PATRAM_MODEL"):
        if os.environ.get(k):
            values[k] = os.environ[k]
    return values


def image_url(image) -> str:
    """PIL image or path -> data URL."""
    if isinstance(image, (str, Path)):
        raw = Path(image).read_bytes()
        kind = "jpeg" if str(image).lower().endswith((".jpg", ".jpeg")) else "png"
    else:
        buf = io.BytesIO()
        image.convert("RGB").save(buf, "JPEG", quality=92)
        raw, kind = buf.getvalue(), "jpeg"
    return f"data:image/{kind};base64,{base64.b64encode(raw).decode()}"


def ask(prompt: str, image=None, max_tokens: int = 1024, cache: Path | None = None,
        retries: int = 5) -> dict:
    """One greedy call. Returns {text, seconds, usage, cached}."""
    s = settings()
    key, url = s.get("PATRAM_API_KEY", ""), s.get("PATRAM_API_URL", "").rstrip("/")
    model = s.get("PATRAM_MODEL", "patram1.5-7B")
    if not url:
        raise PatramError("PATRAM_API_URL is not set in .env")
    content = [{"type": "text", "text": prompt}]
    if image is not None:
        content.insert(0, {"type": "image_url", "image_url": {"url": image_url(image)}})
    body = json.dumps({"model": model, "messages": [{"role": "user", "content": content}],
                       "max_tokens": max_tokens, "temperature": 0}).encode()
    slot = None
    if cache is not None:
        slot = Path(cache) / f"{hashlib.sha256(url.encode() + body).hexdigest()[:32]}.json"
        if slot.exists():
            return json.loads(slot.read_text(encoding="utf-8")) | {"cached": True}
    headers = {"Content-Type": "application/json", "User-Agent": "haq/0.1"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    for attempt in range(retries):
        start = time.perf_counter()
        try:
            req = urllib.request.Request(url + "/chat/completions", body, headers)
            with urllib.request.urlopen(req, timeout=180) as r:
                reply = json.load(r)
            break
        except urllib.error.HTTPError as e:
            if e.code not in RETRY or attempt == retries - 1:
                raise PatramError(f"HTTP {e.code}: {e.read(300).decode(errors='replace')}") from None
            wait = float(e.headers.get("Retry-After") or 2 ** attempt)
        except (urllib.error.URLError, TimeoutError) as e:
            if attempt == retries - 1:
                raise PatramError(f"no reply: {e}") from None
            wait = 2 ** attempt
        time.sleep(min(wait, 30))
    out = {"text": reply["choices"][0]["message"]["content"] or "",
           "finish": reply["choices"][0].get("finish_reason"),
           "seconds": round(time.perf_counter() - start, 2), "usage": reply.get("usage", {})}
    if slot is not None:
        slot.parent.mkdir(parents=True, exist_ok=True)
        slot.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    return out | {"cached": False}
