"""Turn page images into checked fields with Patram 1.5.

`ask(prompt, image, max_tokens)` can be any backend that returns text, so the same code runs on Kaggle,
against an OpenAI-compatible server and on saved replies.

baseline   one prompt, the whole form as JSON, answers used as they come
haq        the same reading, then a second, separate look at the fields that decide a right. Two readings that
           disagree are not averaged or guessed: the field becomes UNCLEAR and goes to a person.
"""
from __future__ import annotations

import json
import re

from .names import SAME, match_people, similarity
from .rules import UNCLEAR, digits, hectares, plots

TITLE_BASELINE = (
    "Extract these fields from the form as JSON: holders (list of names), father_or_mother, dependents (list of names), "
    "address, village, gram_panchayat, tehsil, district, category, area, khasra_number, "
    "forest_officer_signed (true or false), tribal_welfare_officer_signed (true or false), collector_signed (true or false).")
TITLE_FIRST = (
    "Read the filled answers on this form and return JSON with these keys: holders (list, every person written on line 1), "
    "father_or_mother, dependents (list), address, village, gram_panchayat, tehsil, district, category, "
    "area (number and unit as written), khasra_number (only the khasra or compartment number from line 11).\n"
    "Copy each answer exactly as written, in the script on the page. Do not translate. Use null if a line is blank. "
    'Use "UNCLEAR" if an answer is stained, scribbled over or cannot be read. Never guess.')
TITLE_SECOND = {
    "holders": "Transcribe only the answer written on line 1 (names of the holders), exactly as written. "
               "If it is stained, scribbled over or cannot be read, reply UNCLEAR. If it is blank, reply BLANK.",
    "area": "Transcribe only the answer written on line 10 (area), number and unit, exactly as written. "
            "If it is stained, scribbled over or cannot be read, reply UNCLEAR. If it is blank, reply BLANK.",
    "khasra": "Transcribe only the answer written on line 11 (khasra or compartment number and boundaries), exactly as written. "
              "If it is stained, scribbled over or cannot be read, reply UNCLEAR. If it is blank, reply BLANK."}
SIGNATURES = (
    "Look only at the three signature places at the bottom of this form. For each officer, is there a pen signature "
    "above the printed designation? Reply as JSON with true or false: forest_officer (left), "
    "tribal_welfare_officer (right), collector (bottom centre).")
RECORD = (
    "Extract from this land record as JSON: village, holders (list of names), khasra_number, area (number and unit). "
    'Copy exactly as printed, in the script on the page. Use null if a cell is blank and "UNCLEAR" if it cannot be read.')

BLANKS = {"", "null", "none", "blank", "n/a", "na", "-", "nil", "not mentioned", "not provided"}
DOUBT = re.compile(r"unclear|illegible|unreadable|not (?:clearly )?(?:legible|readable|visible)|cannot (?:be )?read|"
                   r"can't (?:be )?read|obscured|redacted|smudge|stain|covered|i don.?t know|अस्पष्ट", re.I)


def parse_json(text: str) -> dict:
    """The first JSON object in a reply. Empty if there is none."""
    text = re.sub(r"```(?:json)?", "", text)
    start = text.find("{")
    if start < 0:
        return {}
    try:
        value, _ = json.JSONDecoder().raw_decode(text[start:])
    except json.JSONDecodeError:
        # A reply cut off by the token limit still has complete "key": value pairs.
        value = {}
        for k, v in re.findall(r'"([^"]+)"\s*:\s*("(?:[^"\\]|\\.)*"|\[[^\]]*\]|true|false|null|-?\d+(?:\.\d+)?)', text[start:]):
            try:
                value[k] = json.loads(v)
            except json.JSONDecodeError:
                pass
    return value if isinstance(value, dict) else {}


def get(data: dict, *keys):
    flat = {re.sub(r"[^a-z]", "", str(k).lower()): v for k, v in data.items()}
    for k in keys:
        k = re.sub(r"[^a-z]", "", k.lower())
        if k in flat:
            return flat[k]
    for k in keys:                               # "forest_officer (left)" for forest_officer
        k = re.sub(r"[^a-z]", "", k.lower())
        for name, v in flat.items():
            if name.startswith(k):
                return v
    return None


def clean(value):
    """None for blank, UNCLEAR for a refusal, otherwise the text."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, dict):
        value = " ".join(str(v) for v in value.values() if v is not None)
    text = re.sub(r"\s+", " ", str(value)).strip().strip("\"'").strip()
    if text.lower().rstrip(".") in BLANKS:
        return None
    return UNCLEAR if DOUBT.search(text) else text


def people(value):
    """A list of names. Accepts a list, a list of objects, or one line of text."""
    if isinstance(value, list):
        items = [clean(v.get("name") if isinstance(v, dict) and v.get("name") else v) for v in value]
    else:
        text = clean(value)
        if text is None or text == UNCLEAR:
            return text
        text = re.sub(r"^\s*(?:line\s*)?1[.)]\s*", "", text)
        if ":" in text:                           # the printed label was copied too
            text = text.rsplit(":", 1)[1]
        items = [clean(v) for v in re.split(r",|;|\n|\s+(?:and|एवं|और|व|तथा)\s+", text)]
    out = []
    for item in items:
        if item is None:
            continue
        if item == UNCLEAR:
            return UNCLEAR
        item = re.sub(r"\s*[(\[].*?[)\]]", "", item).strip(" .।")
        if item and not re.fullmatch(r"(?i)wife|husband|spouse|पत्नी|पति", item):
            out.append(item)
    return out or None


def khasra(value):
    text = clean(value)
    if text is None or text == UNCLEAR:
        return text
    text = digits(text)
    m = re.search(r"(?:khasra|compartment|plot|survey|खसरा|कम्पार्टमेंट|कक्ष)\D{0,25}?(\d+(?:\s*/\s*\d+)*)", text, re.I) \
        or re.search(r"\d+(?:\s*/\s*\d+)+", text) or re.fullmatch(r"\D{0,6}(\d+)\D{0,3}", text)
    if not m:
        return None
    return re.sub(r"\s", "", m.group(m.lastindex or 0))


def area(value):
    text = clean(value)
    if text is None or text == UNCLEAR:
        return text
    m = re.search(r"\d+(?:[.,]\d+)?\s*[^\d\s,;]+(?:\s*मीटर|\s*m\w*)?", digits(text))
    return m.group().strip() if m else text


def to_bool(v):
    if isinstance(v, bool):
        return v
    t = str(v).strip().lower()
    return True if t in ("true", "yes", "signed") else False if t in ("false", "no", "none", "null", "unsigned", "blank") else UNCLEAR


def fields(data: dict) -> dict:
    return {"holders": people(get(data, "holders", "holder", "names")), "parent": clean(get(data, "father_or_mother")),
            "dependents": people(get(data, "dependents")), "address": clean(get(data, "address")),
            "village": clean(get(data, "village", "village_gram_sabha")), "gp": clean(get(data, "gram_panchayat")),
            "tehsil": clean(get(data, "tehsil")), "district": clean(get(data, "district")), "category": clean(get(data, "category")),
            "area": area(get(data, "area")), "khasra": khasra(get(data, "khasra_number", "khasra"))}


def signs(data: dict, *keys) -> dict:
    return {k: to_bool(get(data, name)) for k, name in zip(("dfo", "dtwo", "collector"), keys)}


def agree_people(a, b):
    if UNCLEAR in (a, b) or (a is None) != (b is None):
        return UNCLEAR
    if a is None:
        return None
    pairs, only_a, only_b = match_people(a, b)
    return a if not only_a and not only_b and all(s >= SAME for *_, s in pairs) else UNCLEAR


def agree_area(a, b):
    if UNCLEAR in (a, b) or (a is None) != (b is None):
        return UNCLEAR
    if a is None:
        return None
    x, y = hectares(a), hectares(b)
    number = [re.search(r"[\d.]+", digits(t)) for t in (a, b)]
    if all(number) and number[0].group().replace(".", "") == number[1].group().replace(".", "") and ("." in number[0].group()) != ("." in number[1].group()):
        return a if "." in number[0].group() else b          # 2308 and 2.308: one reading lost the point
    return a if x is not None and y is not None and abs(x - y) < 1e-3 else UNCLEAR


def agree_khasra(a, b):
    if UNCLEAR in (a, b):
        return UNCLEAR
    if a is None and b is None:
        return None
    return a if a and b and plots(a) == plots(b) else UNCLEAR


def read_title(ask, image, mode: str = "haq") -> dict:
    if mode == "baseline":
        data = parse_json(ask(TITLE_BASELINE, image, 700))
        return fields(data) | {"signatures": signs(data, "forest_officer_signed", "tribal_welfare_officer_signed", "collector_signed")}
    first = fields(parse_json(ask(TITLE_FIRST, image, 700)))
    second = {k: ask(p, image, 160) for k, p in TITLE_SECOND.items()}
    out = dict(first)
    out["holders"] = agree_people(first["holders"], people(second["holders"]))
    out["area"] = agree_area(first["area"], area(second["area"]))
    out["khasra"] = agree_khasra(first["khasra"], khasra(second["khasra"]))
    out["signatures"] = signs(parse_json(ask(SIGNATURES, image, 80)), "forest_officer", "tribal_welfare_officer", "collector")
    return out


def read_pair(ask, title_image, record_image, mode: str = "haq") -> tuple[dict, dict]:
    return read_title(ask, title_image, mode), read_record(ask, record_image)


def read_record(ask, image) -> dict:
    data = fields(parse_json(ask(RECORD, image, 400)))
    return {k: data[k] for k in ("village", "holders", "khasra", "area")}
