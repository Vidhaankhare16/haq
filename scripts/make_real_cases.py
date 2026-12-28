"""Makes titles filled in with REAL handwriting, taken word by word from public datasets.

    python scripts/make_real_cases.py WORDS_DIR MNIST_PARQUET

Words   IIIT-INDIC-HW-WORDS (Hindi), Gongidi and Jawahar, IIIT Hyderabad. Copy: ianuragbhatt/IIIT-INDIC-HW-WORDS-Hindi (tagged CC-BY-4.0).
Digits  MNIST test set (ylecun/mnist).
The words are real pen strokes by many people. The combinations (person, village, plot) are invented, so no real person is described.
A form mixes several writers, because the dataset does not say who wrote which word.
data/realdev uses the train file, data/real uses the test and validation files, so no image is in both.
"""
from __future__ import annotations

import base64
import io
import json
import random
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from haq.forms import Ink, record_page, title_page
from haq.render import to_images, to_pdf
from make_cases import save

MEN = "मंगल राजू रमेश महेश जगदीश किशन भोलाराम छोटूराम चितराम रामदास चरणदास लखन बलराम भीम दिनेश संजय विजय अजय शंकर जयदेव बलदेव रामकुमार रामपाल श्रीलाल बनवारीलाल शिवराज राजनाथ अमरनाथ मनोहर".split()
WOMEN = "सीता गीता राधा फूलमती सोनपती लक्ष्मी सरस्वती गंगा यमुना आशा कमला सुनीता उषा".split()
CLANS = "कोर्राम नाग कश्यप ध्रुव जगत नेगी".split()
PLACES = "तारापुर धूपगढ़ रामगढ़ जनकपुर विजयनगर नूरपुर सीतापुर नरहरपुर बलदेवनगर फतेहपुर".split()
MARKS = "तालाब जंगल पहाड़ पहाड़ी पीपल नीम साल".split()
FIXED = "हेक्टेयर अनुसूचित जनजाति पत्नी पूर्व पश्चिम".split()
PLAN = {"realdev": {"clear": 2, "wife_dropped": 2, "holder_dropped": 1, "khasra_changed": 1, "stained": 1, "unsigned": 1},
        "real": {"clear": 9, "wife_dropped": 7, "holder_dropped": 4, "area_reduced": 3, "khasra_changed": 3, "unsigned": 2, "stained": 2}}


def load(folder: Path, names: list[str]) -> dict[str, list[bytes]]:
    want, out = set(MEN + WOMEN + CLANS + PLACES + MARKS + FIXED), defaultdict(list)
    for n in names:
        for batch in pq.ParquetFile(folder / n).iter_batches(512):
            texts = [t.strip() for t in batch["text"].to_pylist()]
            hits = [i for i, t in enumerate(texts) if t in want]
            for i in hits:
                out[texts[i]].append(batch["image"][i].as_py()["bytes"])
    return out


def ink(gray: np.ndarray, colour: tuple[int, int, int]) -> Image.Image:
    """Keep the pen strokes and drop the paper."""
    paper = np.percentile(gray, 80)
    dark = np.clip((paper - 14 - gray) / max(paper * .42, 1), 0, 1)
    ys, xs = np.where(dark > .35)
    dark = dark[max(ys.min() - 3, 0):ys.max() + 4, max(xs.min() - 3, 0):xs.max() + 4]
    rgba = np.zeros((*dark.shape, 4), np.uint8)
    rgba[..., :3] = colour
    rgba[..., 3] = (dark ** .8 * 255).astype(np.uint8)
    return Image.fromarray(rgba)


def tag(img: Image.Image, mm: float, drop: float) -> str:
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return (f'<img style="height:{mm:.1f}mm;vertical-align:{drop:.1f}mm;margin-right:1.6mm" '
            f'src="data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}">')


class Pen:
    def __init__(self, words, digits, rng):
        self.words, self.digits, self.rng = words, digits, rng
        self.colour = rng.choice([(26, 42, 120), (20, 30, 90), (30, 30, 34)])

    def word(self, w: str) -> str:
        g = np.asarray(Image.open(io.BytesIO(self.rng.choice(self.words[w]))).convert("L"), np.float32)
        return tag(ink(g, self.colour), 7.2 * self.rng.uniform(.92, 1.05), -1.5)

    def number(self, text: str) -> str:
        """Digits from MNIST. The dot, slash and dash are drawn."""
        parts = []
        for c in text:
            if c.isdigit():
                d = 255 - np.asarray(Image.open(io.BytesIO(self.rng.choice(self.digits[int(c)]))).convert("L").resize((112, 112), Image.LANCZOS), np.float32)
                parts.append(ink(d, self.colour).resize((int(62 * self.rng.uniform(.62, .75)) if c != "1" else 26, 78), Image.LANCZOS))
            else:
                a = np.zeros((78, 26 if c == "/" else 14, 4), np.uint8)
                a[..., :3] = self.colour
                if c == "/":
                    for y in range(78):
                        x = int(21 - y * .23)
                        a[y, x:x + 5, 3] = 235
                else:
                    a[68:75, 4:11, 3] = 235
                parts.append(Image.fromarray(a))
        strip = Image.new("RGBA", (sum(p.width + 7 for p in parts), 78), (0, 0, 0, 0))
        x = 0
        for p in parts:
            strip.paste(p, (x, 0), p)
            x += p.width + 7
        return tag(strip, 5.2, -.7)

    def write(self, text: str) -> Ink:
        out = []
        for token in text.replace(",", " , ").replace("(", " ( ").replace(")", " ) ").replace(":", " : ").split():
            out.append(self.word(token) if token in self.words else self.number(token) if token[0].isdigit() else f'<span style="margin-right:1.4mm">{token}</span>')
        return Ink("".join(out))


def build(split: str, n: int, problem: str, words, digits, rng: random.Random) -> tuple[dict, str, str]:
    clan = rng.choice(CLANS)
    men, women = rng.sample(MEN, 6), rng.sample(WOMEN, 3)
    joint = problem == "holder_dropped" or (problem == "clear" and rng.random() < .35)
    holders = [f"{m} {clan}" for m in men[:rng.choice([2, 3]) if joint else 1]] + ([] if joint else [f"{women[0]} {clan}"])
    village, gp, tehsil, district = rng.sample(PLACES, 4)
    ha, khasra = round(rng.uniform(.45, 3.7), 2), f"{rng.randint(11, 989)}/{rng.randint(1, 9)}"
    signed = {"dfo": True, "dtwo": True, "collector": True}
    truth = dict(holders=holders, parent=f"{men[4]} {clan}", dependents=[f"{women[1]} {clan}", f"{women[2]} {clan}"], village=village, gp=gp, tehsil=tehsil,
                 district=district, category="अनुसूचित जनजाति", area=f"{ha:.2f} हेक्टेयर", khasra=khasra)
    rec = dict(holders=list(holders), village=village, tehsil=tehsil, district=district, area=truth["area"], khasra=khasra, serial=f"RFR/{rng.randint(1000, 9999)}")
    status, codes, hide = "clear", [], None
    if problem == "wife_dropped":
        status, codes, rec["holders"] = "right_lost", ["holder_lost"], holders[:-1]
    elif problem == "holder_dropped":
        status, codes, rec["holders"] = "right_lost", ["holder_lost"] * (len(holders) - 1), holders[:1]
    elif problem == "area_reduced":
        status, codes, rec["area"] = "right_lost", ["area_changed"], f"{ha * rng.uniform(.45, .8):.2f} हेक्टेयर"
    elif problem == "khasra_changed":
        a, b = khasra.split("/")
        status, codes, rec["khasra"] = "right_lost", ["khasra_changed"], f"{int(a) + rng.choice([9, 18, 90])}/{b}"
    elif problem == "unsigned":
        who = rng.choice(list(signed))
        signed[who], status, codes = False, "title_defect", [f"unsigned_{who}"]
    elif problem == "stained":
        hide = ("holders", "area")[n % 2]
        status, codes = "needs_person", [f"unclear_{hide}"]
    truth["signatures"] = signed
    pen = Pen(words, digits, rng)
    shown = " , ".join(holders) + ("" if joint else " ( पत्नी )")
    east, west = rng.sample(MARKS, 2)
    form = dict(holders=pen.write(shown), parent=pen.write(truth["parent"]), dependents=pen.write(" , ".join(truth["dependents"])), address=pen.write(village), village=pen.write(village),
                gp=pen.write(gp), tehsil=pen.write(tehsil), district=pen.write(district), category=pen.write(truth["category"]), area=pen.write(truth["area"]),
                bounds=Ink("<span style='margin-right:1.5mm'>खसरा क्र.</span>" + pen.write(f"{khasra} , पूर्व : {east} , पश्चिम : {west}")), state=rng.choice(["मध्य प्रदेश", "छत्तीसगढ़"]))
    if hide:
        truth[hide] = "UNCLEAR"
    look = dict(seed=rng.randint(0, 10**6), hand=False, fill="Kalam", print=rng.choice(["Serif", "Sahitya"]), ink="#1a2a78", size=13)
    case = dict(id=f"{split}-{n:02d}", problem=problem, language="hi", fill="real handwriting (public dataset words)", scan_level=rng.choice([0, 1, 2, 3]), title=truth, record=rec,
                expected_status=status, expected_codes=sorted(codes))
    return case, title_page(form, "hi", look, signed, hide), record_page(dict(rec, holders=", ".join(rec["holders"])), "hi")


def main() -> None:
    folder, mnist = Path(sys.argv[1]), Path(sys.argv[2])
    digits = defaultdict(list)
    for r in pq.read_table(mnist).to_pylist():
        digits[r["label"]].append(r["image"]["bytes"])
    files = {"realdev": ["train-00000-of-00003.parquet"], "real": ["test-00000-of-00001.parquet", "validation-00000-of-00001.parquet"]}
    with ProcessPoolExecutor(4) as pool:
        for split, plan in PLAN.items():
            words = load(folder, files[split])
            for group in (MEN, WOMEN, CLANS, PLACES, MARKS, FIXED):
                missing = [w for w in group if w not in words]
                if missing:
                    print(split, "has no image of", *missing)
                    group[:] = [w for w in group if w in words]
            rng = random.Random({"realdev": 11, "real": 1927}[split])
            problems = [p for p, n in plan.items() for _ in range(n)]
            rng.shuffle(problems)
            made = [build(split, i, p, words, digits, rng) for i, p in enumerate(problems, 1)]
            pdf = ROOT / "work" / f"{split}.pdf"
            to_pdf([m[1] for m in made] + [m[2] for m in made], pdf)
            images = to_images(pdf)
            assert len(images) == 2 * len(made), f"{len(images)} pages for {len(made)} cases"
            out = ROOT / "data" / split
            out.mkdir(parents=True, exist_ok=True)
            jobs = [(images[i], i, m[0]["scan_level"], out / f"{m[0]['id']}-title.jpg") for i, m in enumerate(made)]
            jobs += [(images[i + len(made)], i, min(m[0]["scan_level"], 1), out / f"{m[0]['id']}-record.jpg") for i, m in enumerate(made)]
            list(pool.map(save, jobs))
            (out / "cases.json").write_text(json.dumps([m[0] for m in made], ensure_ascii=False, indent=1), encoding="utf-8")
            print(split, len(made), "cases")


if __name__ == "__main__":
    main()
