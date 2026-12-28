"""HTML for invented forest rights titles (FRA Rules, Annexure II) and land record extracts."""
from __future__ import annotations

import html
import random

LABELS = {
    "en": ["Name(s) of holder(s) of forest rights (including spouse):", "Name of the father/mother:",
           "Name of dependents:", "Address:", "Village/gram sabha:", "Gram Panchayat:", "Tehsil/Taluka:", "District:",
           "Whether Scheduled Tribe or Other Traditional Forest Dweller:", "Area:",
           "Description of boundaries by prominent landmarks including khasra/compartment No:"],
    "hi": ["वन अधिकारों के धारक (धारकों) के नाम (पति/पत्नी सहित):", "पिता/माता का नाम:", "आश्रितों के नाम:", "पता:",
           "ग्राम/ग्राम सभा:", "ग्राम पंचायत:", "तहसील/तालुका:", "जिला:",
           "अनुसूचित जनजाति या अन्य परंपरागत वन निवासी:", "क्षेत्रफल:",
           "खसरा/कम्पार्टमेंट संख्या सहित प्रमुख चिह्नों द्वारा सीमाओं का विवरण:"]}
FIELDS = ["holders", "parent", "dependents", "address", "village", "gp", "tehsil", "district", "category", "area",
          "bounds"]
HEAD = {"en": ("[See Rule 8(h)]", "TITLE FOR FOREST LAND UNDER OCCUPATION"),
        "hi": ("[नियम 8(ज) देखिए]", "अधिभोगाधीन वन भूमि के लिए हक पत्र")}
HERITABLE = {"en": "This title is heritable, but not alienable or transferable under sub-section (4) of Section 4 of the Act.",
             "hi": "यह हक अधिनियम की धारा 4 की उपधारा (4) के अधीन वंशागत है, किन्तु अन्यसंक्रामणीय या अंतरणीय नहीं है।"}
CONFIRM = {"en": "We, the undersigned, hereby, for and on behalf of the Government of {} affix our signatures to confirm the above forest right.",
           "hi": "हम, अधोहस्ताक्षरी, {} सरकार के लिए और उसकी ओर से उपर्युक्त वन अधिकार की पुष्टि के लिए अपने हस्ताक्षर करते हैं।"}
OFFICERS = {"en": {"dfo": "Divisional Forest Officer/<br>Deputy Conservator of Forests", "dtwo": "District Tribal Welfare Officer",
                   "collector": "District Collector/Deputy Commissioner"},
            "hi": {"dfo": "प्रभागीय वन अधिकारी/<br>उप वन संरक्षक", "dtwo": "जिला आदिम जाति कल्याण अधिकारी",
                   "collector": "जिला कलेक्टर/उपायुक्त"}}
MARK = "SPECIMEN - INVENTED DETAILS - NOT A GOVERNMENT DOCUMENT"

CSS = """
@page{size:210mm 297mm;margin:0}*{box-sizing:border-box}body{margin:0;-webkit-print-color-adjust:exact}
@font-face{font-family:Kalam;src:url(FONTS/Kalam-Regular.ttf)}@font-face{font-family:Dekko;src:url(FONTS/Dekko-Regular.ttf)}
@font-face{font-family:Amita;src:url(FONTS/Amita-Regular.ttf)}@font-face{font-family:Tillana;src:url(FONTS/Tillana-Regular.ttf)}
@font-face{font-family:Typed;src:url(FONTS/CourierPrime-Regular.ttf)}@font-face{font-family:Serif;src:url(FONTS/NotoSerifDevanagari.ttf)}
@font-face{font-family:Sahitya;src:url(FONTS/Sahitya-Regular.ttf)}
.page{width:210mm;height:296.9mm;padding:17mm 18mm;position:relative;overflow:hidden;page-break-after:always;font-size:11.5pt;line-height:1.45}
.c{text-align:center}.t{font-weight:700;font-size:13pt;margin:1mm 0 6mm}.row{display:flex;gap:2.5mm;margin:0 0 2.6mm;align-items:baseline}
.row .n{width:7mm;flex:none}.v{flex:1;border-bottom:.3mm dotted #777;min-height:7mm;position:relative}
.sig{position:absolute;width:62mm;text-align:center;font-weight:600;font-size:10.5pt}.sig svg{display:block;margin:0 auto -2mm}
.mark{position:absolute;left:0;right:0;bottom:6mm;text-align:center;font:7.5pt Arial;color:#888;letter-spacing:.3mm}
.blot{position:absolute;left:-3mm;right:18%;top:-3mm;bottom:-3mm;background:radial-gradient(ellipse at 45% 50%,rgba(64,46,28,.97) 45%,rgba(84,62,40,.9) 70%,rgba(120,95,65,0) 100%);border-radius:45%}
table{border-collapse:collapse;width:100%}td,th{border:.3mm solid #444;padding:2mm;text-align:left;font-size:11pt;vertical-align:top}
"""


def scribble(rng: random.Random, ink: str) -> str:
    x, y, d = 5, 28, "M5 28"
    for _ in range(rng.randint(6, 10)):
        nx, ny = x + rng.randint(9, 20), rng.randint(8, 42)
        d += f" C{x + rng.randint(-6, 14)} {rng.randint(0, 50)} {nx - rng.randint(-4, 12)} {rng.randint(0, 50)} {nx} {ny}"
        x, y = nx, ny
    return (f'<svg width="42mm" height="14mm" viewBox="0 0 190 52"><path d="{d}" fill="none" stroke="{ink}" '
            f'stroke-width="{rng.uniform(1.4, 2.4):.1f}" stroke-linecap="round"/></svg>')


class Ink(str):
    """Ready-made HTML, used for pasted images of real handwriting."""


def ink_or_text(value) -> str:
    return value if isinstance(value, Ink) else html.escape(value or "")


def title_page(form: dict, lang: str, look: dict, signed: dict, hide: str | None = None) -> str:
    """form: the text written against each label. hide: a field covered by a stain."""
    rng = random.Random(look["seed"])
    ink = look["ink"]
    rows = []
    for i, (label, field) in enumerate(zip(LABELS[lang], FIELDS), 1):
        blot = '<div class="blot"></div>' if field == hide else ""
        tilt = f"transform:rotate({rng.uniform(-.5, .5):.2f}deg);transform-origin:left" if look["hand"] else ""
        rows.append(f'<div class="row"><span class="n">{i}.</span><span style="max-width:{"62%" if i in (1, 9, 11) else "50%"}">{label}</span>'
                    f'<span class="v" style="font-family:{look["fill"]},Kalam;color:{ink};font-size:{look["size"]}pt;line-height:1.35">'
                    f'<div style="{tilt}">{ink_or_text(form.get(field))}</div>{blot}</span></div>')
    places = {"dfo": "left:14mm;top:0", "dtwo": "right:14mm;top:0", "collector": "left:74mm;top:33mm"}
    sigs = "".join(f'<div class="sig" style="{places[k]}"><div style="height:14mm">{scribble(rng, "#1b2a6b") if signed[k] else ""}</div>{OFFICERS[lang][k]}</div>'
                   for k in places)
    return (f'<div class="page" style="font-family:{look["print"]},Serif"><div>{"Annexure II" if lang == "en" else "उपाबंध 2"}</div>'
            f'<div class="c">{HEAD[lang][0]}</div><div class="c t">{HEAD[lang][1]}</div>{"".join(rows)}'
            f'<p style="margin:3mm 0">{HERITABLE[lang]}</p><p style="margin:0 0 4mm">{CONFIRM[lang].format(form["state"])}</p>'
            f'<div style="position:relative;height:60mm;margin:0 -18mm">{sigs}</div><div class="mark">{MARK}</div></div>')


RECORD = {"en": ("Record of Forest Rights - Computerised Extract", ["Village", "Tehsil", "District", "Record serial no.",
                 "Name of right holder(s)", "Khasra / compartment no.", "Extent of land", "Nature of right"], "Individual forest right (habitation and cultivation)"),
          "hi": ("वन अधिकार अभिलेख - कम्प्यूटरीकृत प्रति", ["ग्राम", "तहसील", "जिला", "अभिलेख क्रमांक", "अधिकार धारक का नाम",
                 "खसरा / कम्पार्टमेंट संख्या", "क्षेत्रफल", "अधिकार का प्रकार"], "व्यक्तिगत वन अधिकार (निवास एवं कृषि)")}


def record_page(rec: dict, lang: str) -> str:
    head, labels, nature = RECORD[lang]
    values = [rec["village"], rec["tehsil"], rec["district"], rec["serial"], rec["holders"], rec["khasra"], rec["area"], nature]
    rows = "".join(f"<tr><th style='width:42%'>{a}</th><td>{html.escape(b)}</td></tr>" for a, b in zip(labels, values))
    return (f'<div class="page" style="font-family:Arial,Serif"><div class="c t" style="margin-top:8mm">{head}</div>'
            f'<table>{rows}</table><div class="mark">{MARK}</div></div>')
