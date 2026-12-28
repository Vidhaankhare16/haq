"""Makes the invented test cases: a forest rights title, its land record, and the expected result.

    python scripts/make_cases.py            # writes data/dev and data/test

Every person, village and district is invented. The expected findings come from the planted problem, not from
haq/rules.py, so the answer key does not depend on the code it scores.
"""
from __future__ import annotations

import json
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from haq.forms import record_page, title_page
from haq.render import scan, to_images, to_pdf

# (Latin, Devanagari). Dev and test share no names or places.
POOL = {
    "dev": dict(
        men=[("Sukhlal", "सुखलाल"), ("Budhram", "बुधराम"), ("Mangal", "मंगल"), ("Jethu", "जेठू"), ("Ramdas", "रामदास"), ("Phagu", "फागू")],
        women=[("Sita Bai", "सीता बाई"), ("Phulo Bai", "फूलो बाई"), ("Mangli Bai", "मंगली बाई"), ("Sukwaro Bai", "सुकवारो बाई"), ("Jamuna Bai", "जमुना बाई")],
        clans=[("Markam", "मरकाम"), ("Uikey", "उइके"), ("Netam", "नेताम"), ("Baiga", "बैगा")],
        places=[("Amjhiri", "अमझिरी"), ("Bandhatola", "बांधाटोला"), ("Kosamdihi", "कोसमडीही"), ("Jamunpani", "जामुनपानी")],
        tehsils=[("Salhewada", "सालहेवाड़ा"), ("Motinagar", "मोतीनगर")], districts=[("Vanpur", "वनपुर")]),
    "test": dict(
        men=[("Chaitu", "चैतू"), ("Ghasiram", "घासीराम"), ("Dhaniram", "धनीराम"), ("Lakhan", "लखन"), ("Bisahu", "बिसाहू"), ("Kartik", "कार्तिक"),
             ("Samaru", "समारू"), ("Jagdev", "जगदेव"), ("Itwari", "इतवारी"), ("Bhaiyalal", "भैयालाल"), ("Tularam", "तुलाराम"), ("Shivcharan", "शिवचरण")],
        women=[("Phulmati", "फूलमती"), ("Sonkunwar", "सोनकुंवर"), ("Ramkali", "रामकली"), ("Budhni Bai", "बुधनी बाई"), ("Lakshmi Bai", "लक्ष्मी बाई"),
               ("Bisahin Bai", "बिसाहिन बाई"), ("Anita", "अनीता"), ("Kaushalya", "कौशल्या"), ("Tijan Bai", "तीजन बाई"), ("Durpati", "दुरपती")],
        clans=[("Dhurve", "धुर्वे"), ("Maravi", "मरावी"), ("Paraste", "परस्ते"), ("Tekam", "टेकाम"), ("Korram", "कोर्राम"), ("Poya", "पोया"), ("Sarota", "सरोता")],
        places=[("Karanjtola", "करंजटोला"), ("Bijadhar", "बीजाधार"), ("Saraipani", "सरईपानी"), ("Tendudihi", "तेंदूडीही"), ("Mahuadand", "महुआडांड"),
                ("Harratola", "हर्राटोला"), ("Nimjhar", "नीमझर"), ("Bansaghat", "बांसाघाट"), ("Dumarpani", "डूमरपानी")],
        tehsils=[("Girwar", "गिरवर"), ("Pipalkhar", "पीपलखार"), ("Rampahad", "रामपहाड़")], districts=[("Devgiri", "देवगिरी"), ("Sonbhumi", "सोनभूमि")]),
}
STATES = [("Madhya Pradesh", "मध्य प्रदेश"), ("Chhattisgarh", "छत्तीसगढ़")]
MARKS = [("East: stream, West: mahua tree, North: field of {o}, South: cart track", "पूर्व: नाला, पश्चिम: महुआ का पेड़, उत्तर: {o} का खेत, दक्षिण: गाड़ी रास्ता"),
         ("East: hill, West: village road, North: nala, South: sal tree", "पूर्व: पहाड़ी, पश्चिम: गांव की सड़क, उत्तर: नाला, दक्षिण: साल का पेड़"),
         ("East: old well, West: forest line, North: large rock, South: pond", "पूर्व: पुराना कुआं, पश्चिम: वन सीमा, उत्तर: बड़ी चट्टान, दक्षिण: तालाब")]
# Spelling changes a data-entry operator makes. The person is the same, so these must not raise an alarm.
RESPELL = {"Lakshmi Bai": "Laxmi Bai", "Phulmati": "Phoolmati", "Kartik": "Kartick", "Sita Bai": "Seeta Bai", "Dhurve": "Dhurwe",
           "Maravi": "Maravi", "Shivcharan": "Shiv Charan", "Bhaiyalal": "Bhaiya Lal", "Ghasiram": "Ghasi Ram"}
PLAN = {
    "dev": {"clear": 2, "clear_respelled": 1, "clear_acres": 1, "clear_cross_script": 1, "wife_dropped": 2, "holder_dropped": 2,
            "area_reduced": 1, "khasra_changed": 1, "unsigned": 1, "over_limit": 1, "no_khasra": 1, "stained": 2},
    "test": {"clear": 4, "clear_respelled": 3, "clear_acres": 2, "clear_cross_script": 3, "wife_dropped": 6, "holder_dropped": 5,
             "area_reduced": 4, "khasra_changed": 4, "unsigned": 3, "over_limit": 2, "no_khasra": 2, "stained": 4}}
EXPECT = {"wife_dropped": ("right_lost", ["holder_lost"]), "area_reduced": ("right_lost", ["area_changed"]),
          "khasra_changed": ("right_lost", ["khasra_changed"]), "over_limit": ("title_defect", ["over_limit"]),
          "no_khasra": ("title_defect", ["missing_khasra"])}


def build(split: str, n: int, problem: str, rng: random.Random) -> dict:
    pool = POOL[split]
    lang = "hi" if n % 2 else "en"
    k = 1 if lang == "hi" else 0
    rk = 1 - k if problem == "clear_cross_script" else k            # script used by the land record
    clan = rng.choice(pool["clans"])
    men = rng.sample(pool["men"], 6)
    joint = problem == "holder_dropped" or (problem.startswith("clear") and rng.random() < .3)
    heads = men[:rng.choice([2, 3, 4]) if joint else 1]
    if problem == "clear_respelled":
        heads = [rng.choice([m for m in pool["men"] if m[0] in RESPELL] or pool["men"])]
    wives = [] if joint else [rng.choice(pool["women"])]
    people = [(f"{m[0]} {clan[0]}", f"{m[1]} {clan[1]}") for m in heads] + [(f"{w[0]} {clan[0]}", f"{w[1]} {clan[1]}") for w in wives]
    father, kids = men[4], rng.sample(pool["women"], 2)
    village, gp = rng.sample(pool["places"], 2)
    tehsil, district, state = rng.choice(pool["tehsils"]), rng.choice(pool["districts"]), rng.choice(STATES)
    ha = round(rng.uniform(.45, 3.6), 3)
    if problem == "over_limit":
        ha = round(rng.uniform(4.3, 6.2), 3)
    acres = problem == "clear_acres" or rng.random() < .2
    if acres:
        acre = round(ha / .40468564, 2)
        ha = round(acre * .40468564, 3)
    unit = (("hectare", "हेक्टेयर"), ("acre", "एकड़"))
    area = f"{acre:.2f} {unit[1][k]}" if acres else f"{ha:.3f} {unit[0][k]}"
    khasra = f"{rng.randint(11, 989)}/{rng.randint(1, 9)}"
    marks = rng.choice(MARKS)[k].format(o=men[5][k])
    names = [p[k] for p in people]
    shown = [f"{x} ({('wife', 'पत्नी')[k]})" if wives and i == len(names) - 1 else x for i, x in enumerate(names)]
    signed = {"dfo": True, "dtwo": True, "collector": True}
    truth = dict(holders=names, parent=f"{father[k]} {clan[k]}", dependents=[f"{c[k]} {clan[k]}" for c in kids], village=village[k], gp=gp[k],
                 tehsil=tehsil[k], district=district[k], category=("Scheduled Tribe", "अनुसूचित जनजाति")[k], area=area, khasra=khasra)
    rec = dict(holders=[p[rk] for p in people], village=village[rk], tehsil=tehsil[rk], district=district[rk],
               area=f"{ha:.3f} {unit[0][rk]}", khasra=khasra, serial=f"RFR/{rng.randint(1000, 9999)}")
    status, codes, hide = "clear", [], None
    if problem in EXPECT:
        status, codes = EXPECT[problem]
    if problem == "wife_dropped":
        rec["holders"] = rec["holders"][:-1]
    elif problem == "holder_dropped":
        keep = 1 if rng.random() < .6 else len(people) - 1
        status, codes, rec["holders"] = "right_lost", ["holder_lost"] * (len(people) - keep), rec["holders"][:keep]
    elif problem == "area_reduced":
        rec["area"] = f"{ha * rng.uniform(.45, .85):.3f} {unit[0][rk]}"
    elif problem == "khasra_changed":
        a, b = khasra.split("/")
        rec["khasra"] = f"{a[1] + a[0] + a[2:] if a[0] != a[1] and a[1] != '0' else str(int(a) + 10)}/{b}"
    elif problem == "unsigned":
        who = rng.choice(list(signed))
        signed[who], status, codes = False, "title_defect", [f"unsigned_{who}"]
    elif problem == "no_khasra":
        truth["khasra"] = None
    elif problem == "clear_respelled":
        for old, new in RESPELL.items():
            rec["holders"] = [h.replace(old, new) for h in rec["holders"]] if rk == 0 else rec["holders"]
    elif problem == "stained":
        hide = ("holders", "area", "holders", "bounds")[n % 4]
        status, codes = "needs_person", [f"unclear_{'khasra' if hide == 'bounds' else hide}"]
    truth["signatures"] = signed
    form = dict(truth, holders=", ".join(shown), dependents=", ".join(truth["dependents"]), state=state[k],
                address=f"{village[k]}, {('Post', 'पोस्ट')[k]} {gp[k]}",
                bounds=(f"{('Khasra No.', 'खसरा क्र.')[k]} {khasra}. " if truth["khasra"] else "") + marks)
    if hide:
        truth[{"bounds": "khasra"}.get(hide, hide)] = "UNCLEAR"
    hand = rng.random() < .6
    hands = ["Kalam", "Dekko", "Tillana"] if split == "test" else ["Kalam", "Amita"]
    look = dict(seed=rng.randint(0, 10**6), hand=hand, fill=rng.choice(hands) if hand else rng.choice(["Typed", "Serif"]),
                print=rng.choice(["Serif", "Sahitya"]) if lang == "hi" else rng.choice(["'Times New Roman'", "Arial", "Serif"]),
                ink=rng.choice(["#1a2f8a", "#16225c", "#222"]) if hand else "#1c1c1c", size=14 if hand else 12)
    return dict(id=f"{split}-{n:02d}", problem=problem, language=lang, fill="handwriting font" if hand else "typed",
                scan_level=rng.choice([0, 1, 2, 3, 3]), title=truth, record=rec, expected_status=status, expected_codes=sorted(codes),
                _form=form, _look=look, _signed=signed, _hide=hide, _rk=rk)


def save(job) -> None:
    image, seed, level, path = job
    scan(image, seed, level).save(path, quality=80)


def main() -> None:
    with ProcessPoolExecutor(4) as pool:
        for split in PLAN:
            rng = random.Random({"dev": 417, "test": 2006}[split])
            problems = [p for p, n in PLAN[split].items() for _ in range(n)]
            rng.shuffle(problems)
            cases = [build(split, i, p, rng) for i, p in enumerate(problems, 1)]
            out = ROOT / "data" / split
            pages = [title_page(c["_form"], c["language"], c["_look"], c["_signed"], c["_hide"]) for c in cases]
            pages += [record_page(dict(c["record"], holders=", ".join(c["record"]["holders"])), ("en", "hi")[c["_rk"]]) for c in cases]
            pdf = ROOT / "work" / f"{split}.pdf"
            to_pdf(pages, pdf)
            images = to_images(pdf)
            assert len(images) == len(pages), f"{len(images)} pages drawn, {len(pages)} expected"
            out.mkdir(parents=True, exist_ok=True)
            jobs = [(images[i], i, c["scan_level"], out / f"{c['id']}-title.jpg") for i, c in enumerate(cases)]
            jobs += [(images[i + len(cases)], i, min(c["scan_level"], 1), out / f"{c['id']}-record.jpg") for i, c in enumerate(cases)]
            list(pool.map(save, jobs))
            clean = [{k: v for k, v in c.items() if not k.startswith("_")} for c in cases]
            (out / "cases.json").write_text(json.dumps(clean, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"{split}: {len(cases)} cases, {len(pages)} pages")


if __name__ == "__main__":
    main()
