"""Drafts a correction request from the findings. A template, not a model, so it can only state what was found."""
from __future__ import annotations

from .names import match_people
from .rules import UNCLEAR, as_list

BLANK = "____________"


def show(v) -> str:
    return BLANK if not v or v == UNCLEAR else ", ".join(v) if isinstance(v, list) else str(v)


def draft(title: dict, record: dict, findings: list[dict], serial: str = "") -> dict[str, str]:
    codes = {f["code"] for f in findings}
    names, listed = [n for n in as_list(title.get("holders")) if n != UNCLEAR], [n for n in as_list(record.get("holders")) if n != UNCLEAR]
    lost = match_people(names, listed)[1] if listed else names
    en, hi = [], []
    if codes & {"holder_lost", "no_record_holders"}:
        en.append(f"Add the holder(s) named on the title but missing from the record: {show(lost)}.")
        hi.append(f"हक पत्र में दर्ज, परन्तु अभिलेख में छूटे धारक का नाम जोड़ा जाए: {show(lost)}।")
    if "area_changed" in codes:
        en.append(f"Correct the area from {show(record.get('area'))} to {show(title.get('area'))}.")
        hi.append(f"क्षेत्रफल {show(record.get('area'))} के स्थान पर {show(title.get('area'))} किया जाए।")
    if "khasra_changed" in codes:
        en.append(f"Correct the khasra or compartment number from {show(record.get('khasra'))} to {show(title.get('khasra'))}.")
        hi.append(f"खसरा/कम्पार्टमेंट संख्या {show(record.get('khasra'))} के स्थान पर {show(title.get('khasra'))} की जाए।")
    if not en:
        return {}
    couple = ("If the holders are married, section 4(4) of the Forest Rights Act, 2006 registers their title jointly in both names. ",
              "यदि धारक पति-पत्नी हैं, तो वन अधिकार अधिनियम, 2006 की धारा 4(4) के अनुसार हक दोनों के नाम से संयुक्त रूप से पंजीकृत होता है। ") \
        if "holder_lost" in codes and len(names) == 2 else ("", "")
    where = f"{show(title.get('village'))}, {show(title.get('tehsil'))}, {show(title.get('district'))}"
    number = lambda items: "\n".join(f"{i}. {t}" for i, t in enumerate(items, 1))
    return {
        "en": f"To: The District Level Committee (Forest Rights), {show(title.get('district'))}\n"
              f"Subject: Correction of the record of forest rights{f' {serial}' if serial else ''}\n\n"
              f"The forest rights title for {show(names)}, village {where}, does not match the computerised record. "
              f"Please make these corrections:\n\n{number(en)}\n\n"
              f"{couple[0]}"
              "A copy of the title is attached.\n\nName and signature: ____________    Date: ____________",
        "hi": f"सेवा में: जिला स्तरीय समिति (वन अधिकार), {show(title.get('district'))}\n"
              f"विषय: वन अधिकार अभिलेख{f' {serial}' if serial else ''} में सुधार\n\n"
              f"{show(names)}, ग्राम {where} का वन अधिकार हक पत्र कम्प्यूटरीकृत अभिलेख से मेल नहीं खाता। "
              f"कृपया निम्न सुधार किए जाएं:\n\n{number(hi)}\n\n"
              f"{couple[1]}"
              "हक पत्र की प्रति संलग्न है।\n\nनाम एवं हस्ताक्षर: ____________    दिनांक: ____________"}
