"""Checks a forest rights title and compares it with the land record.

No model is used here. A field is a value, None (blank on the page) or UNCLEAR (present but not readable).
Anything UNCLEAR goes to a person: the rules never guess.
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass

from .names import SAME, match_people, similarity, romanise

UNCLEAR = "UNCLEAR"
MAX_HA = 4.0                    # Forest Rights Act 2006, section 4(6)
AREA_TOLERANCE = 0.02           # rounding when acres are converted to hectares
TO_HA = {"ha": 1.0, "acre": 0.40468564, "sqm": 0.0001}
OFFICERS = {"dfo": "Divisional Forest Officer", "dtwo": "District Tribal Welfare Officer",
            "collector": "District Collector"}

COUPLE = "If they are married, FRA section 4(4) registers the title in both names."
LOST, DEFECT, PERSON, NOTE = "right_lost", "title_defect", "needs_person", "note"


@dataclass(frozen=True)
class Finding:
    code: str
    kind: str
    message: str
    basis: str = ""


def digits(text: str) -> str:
    return text.translate(str.maketrans("०१२३४५६७८९", "0123456789"))


def hectares(area) -> float | None:
    """'1.214 hectare', '3 acres' or '२.५ हेक्टेयर' to hectares. None if the unit or number is missing."""
    text = digits(str(area)).lower()
    m = re.search(r"\d+(?:\.\d+)?", text.replace(",", ""))
    if not m:
        return None
    if re.search(r"hect|\bha\b|हेक्ट|हे\.", text):
        unit = "ha"
    elif re.search(r"acre|एकड़|एकड", text):
        unit = "acre"
    elif re.search(r"sq|वर्ग", text):
        unit = "sqm"
    else:
        return None
    return float(m.group()) * TO_HA[unit]


def plots(text: str) -> set[str]:
    """Khasra or compartment numbers, in a form that can be compared."""
    text = re.sub(r"\s*/\s*", "/", digits(str(text)).lower())
    return set(re.findall(r"\d+(?:/\d+)*(?:[a-z]\b)?", text))


def unclear(v) -> bool:
    return v == UNCLEAR or (isinstance(v, list) and UNCLEAR in v)


def as_list(v) -> list[str]:
    return [v] if isinstance(v, str) else list(v or [])


def check(title: dict, record: dict | None = None) -> list[Finding]:
    out: list[Finding] = []

    def add(code, kind, message, basis=""):
        out.append(Finding(code, kind, message, basis))

    names = {"holders": "holder names", "area": "area", "khasra": "khasra or compartment number",
             "village": "village"}
    for field, label in names.items():
        if unclear(title.get(field)):
            add(f"unclear_{field}", PERSON, f"The {label} on the title cannot be read. A person must look at it.")
        elif not title.get(field):
            add(f"missing_{field}", DEFECT, f"The title has no {label}.", "FRA Rules, Annexure II")

    area = title.get("area")
    ha = hectares(area) if area and not unclear(area) else None
    if area and not unclear(area) and ha is None:
        add("unclear_area", PERSON, f"The area on the title, '{area}', has no clear number and unit.")
    if ha is not None and ha > MAX_HA * (1 + 1e-6):
        add("over_limit", DEFECT, f"The title gives {ha:.3f} ha. An individual title cannot exceed 4 ha.",
            "FRA section 4(6)")

    signed = title.get("signatures") or {}
    for key, officer in OFFICERS.items():
        if signed.get(key) == UNCLEAR:
            add(f"unclear_signature_{key}", PERSON, f"Cannot tell whether the {officer} signed.")
        elif signed.get(key) is False:
            add(f"unsigned_{key}", DEFECT, f"The {officer} has not signed the title.", "FRA Rules, Annexure II")

    if record is None:
        return out

    people, listed = as_list(title.get("holders")), as_list(record.get("holders"))
    if unclear(listed):
        add("unclear_record_holders", PERSON, "The holder names in the land record cannot be read.")
    elif not listed:
        add("no_record_holders", LOST, "The land record names no holder.")
    elif people:
        readable = [p for p in people if p != UNCLEAR]
        pairs, lost, extra = match_people(readable, listed)
        for p in lost:
            add("holder_lost", LOST, f"The title names {p}. The land record does not.", COUPLE if len(people) == 2 else "")
        for a, b, s in pairs:
            if s < SAME:
                add("name_doubt", PERSON, f"'{a}' on the title and '{b}' in the land record do not match. Check whether they are the same person.")
        if extra and not unclear(people):
            for p in extra:
                add("holder_added", PERSON, f"The land record names {p}. The title does not.")

    r_area = record.get("area")
    if unclear(r_area):
        add("unclear_record_area", PERSON, "The area in the land record cannot be read.")
    elif ha is not None and r_area:
        r_ha = hectares(r_area)
        if r_ha is None:
            add("unclear_record_area", PERSON, f"The area in the land record, '{r_area}', has no clear number and unit.")
        elif abs(r_ha - ha) > max(AREA_TOLERANCE * ha, 0.002):
            word = "less" if r_ha < ha else "more"
            add("area_changed", LOST if r_ha < ha else PERSON,
                f"The title gives {ha:.3f} ha. The land record gives {r_ha:.3f} ha, {abs(r_ha - ha):.3f} ha {word}.")

    a, b = title.get("khasra"), record.get("khasra")
    if unclear(b):
        add("unclear_record_khasra", PERSON, "The khasra number in the land record cannot be read.")
    elif a and b and not unclear(a) and plots(a) != plots(b):
        add("khasra_changed", LOST, f"The title gives plot {a}. The land record gives plot {b}.")

    a, b = title.get("village"), record.get("village")
    if a and b and not unclear(a) and not unclear(b) and similarity(a, b) < SAME:
        # If the people, area and plot all agree, a different village name is shown as a note, not sent to a person.
        add("village_changed", PERSON if out else NOTE, f"The title says village {romanise(a)}. The land record says {romanise(b)}.")
    return out


def decide(findings: list[Finding]) -> str:
    """One status for the file. A lost right is urgent, so it outranks a doubt about another field."""
    kinds = {f.kind for f in findings}
    for kind in (LOST, DEFECT, PERSON):
        if kind in kinds:
            return kind
    return "clear"


def report(title: dict, record: dict | None = None) -> dict:
    found = check(title, record)
    return {"status": decide(found), "findings": [asdict(f) for f in found]}
