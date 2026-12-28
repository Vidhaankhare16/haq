"""HTML to PDF to page images, using an installed Chrome or Edge, plus scan effects."""
from __future__ import annotations

import io
import os
import random
import shutil
import subprocess
import tempfile
from pathlib import Path

import pymupdf
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

from .forms import CSS

FONTS = Path(__file__).resolve().parent.parent / "assets" / "fonts"


def browser() -> str:
    for p in (os.environ.get("CHROME"), r"C:\Program Files\Google\Chrome\Application\chrome.exe",
              r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              shutil.which("google-chrome"), shutil.which("chromium"), shutil.which("chromium-browser")):
        if p and Path(p).exists():
            return p
    raise RuntimeError("Chrome or Edge is needed to draw the pages. Set CHROME to its path.")


def to_pdf(pages: list[str], out: Path) -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        src = Path(tmp) / "pages.html"
        css = CSS.replace("FONTS", FONTS.as_uri())
        src.write_text(f"<!doctype html><meta charset=utf-8><style>{css}</style>{''.join(pages)}", encoding="utf-8")
        out.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([browser(), "--headless=new", "--disable-gpu", "--no-first-run", "--allow-file-access-from-files",
                        f"--user-data-dir={tmp}/profile", "--no-pdf-header-footer", f"--print-to-pdf={out.resolve()}",
                        src.as_uri()], check=True, capture_output=True, timeout=120)


def to_images(pdf: Path, dpi: int = 130) -> list[Image.Image]:
    with pymupdf.open(pdf) as doc:
        return [Image.open(io.BytesIO(p.get_pixmap(dpi=dpi).tobytes("png"))).convert("RGB") for p in doc]


def scan(img: Image.Image, seed: int, level: int) -> Image.Image:
    """level 0 clean, 1 office scan, 2 old photocopy, 3 phone photo of a worn sheet."""
    if level == 0:
        return img
    rng, nrng = random.Random(seed), np.random.default_rng(seed)
    w, h = img.size
    a = np.asarray(img).astype(np.float32)
    if level >= 2:                                      # ageing: warm paper, fold lines, blotches
        a *= np.array([[[0.97, 0.93, 0.82]]], np.float32) if level == 3 else 0.95
        for _ in range(rng.randint(1, 3)):
            y = int(h * rng.uniform(.2, .85))
            a[y:y + 2] *= 0.72
            a[y + 2:y + 5] = np.minimum(a[y + 2:y + 5] * 1.08, 255)
        blot = Image.fromarray((nrng.random((9, 7)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        a *= 1 - 0.13 * (np.asarray(blot, np.float32)[..., None] / 255)
    if level == 3:                                      # uneven light
        a *= np.linspace(rng.uniform(.68, .85), 1.03, w, dtype=np.float32)[None, :, None]
    a += nrng.normal(0, (0, 4, 9, 7)[level], (h, w, 1)).astype(np.float32)
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    if level == 2:
        out = ImageEnhance.Contrast(out.convert("L").convert("RGB")).enhance(1.25)
    out = out.filter(ImageFilter.GaussianBlur((0, .4, .75, .8)[level]))
    paper = tuple(int(v) for v in np.asarray(out)[5, 5])
    out = out.rotate(rng.uniform(-1, 1) * (0, .6, 1.4, 2.2)[level], Image.BICUBIC, fillcolor=paper)
    if level == 3:
        d = [rng.uniform(0, .02) for _ in range(8)]
        out = out.transform((w, h), Image.QUAD, (-d[0] * w, -d[1] * h, -d[2] * w, h * (1 + d[3]), w * (1 + d[4]),
                                                 h * (1 + d[5]), w * (1 + d[6]), -d[7] * h), Image.BICUBIC, fillcolor=(92, 80, 66))
    return out
