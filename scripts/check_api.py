"""Checks that the Patram key in .env works. Never prints the key."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from PIL import Image, ImageDraw, ImageFont

from haq.patram import PatramError, ask, settings

if not settings().get("PATRAM_API_KEY"):
    sys.exit("No key yet: open .env and paste it after PATRAM_API_KEY=")
page = Image.new("RGB", (700, 200), "white")
ImageDraw.Draw(page).text((40, 70), "Khasra No. 417/2", fill="black", font=ImageFont.load_default(48))
try:
    r = ask("What is the khasra number? Reply with the number only.", page, max_tokens=30)
except PatramError as e:
    sys.exit(f"FAILED: {e}")
print("WORKING" if "417/2" in r["text"] else "REPLIED, but misread the test image", "|", r["text"].strip(), "|", r["seconds"], "s")
