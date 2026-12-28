import json
from pathlib import Path

import pytest

from haq.reader import agree_area, area, khasra, parse_json, people, read_record, read_title, signs
from haq.rules import UNCLEAR
from haq.score import score

CASES = json.loads((Path(__file__).resolve().parent.parent / "data/dev/cases.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("raw,want", [
    ("Sukhlal Markam, Sita Bai Markam (wife)", ["Sukhlal Markam", "Sita Bai Markam"]),
    ("1. Name(s) of holder(s) of forest rights (including spouse): Sukhlal Markam", ["Sukhlal Markam"]),
    (["सुखलाल मरकाम", "सीता बाई मरकाम (पत्नी)"], ["सुखलाल मरकाम", "सीता बाई मरकाम"]),
    ([{"name": "Sukhlal", "relation": "self"}], ["Sukhlal"]), ("UNCLEAR", UNCLEAR), ("The text is illegible.", UNCLEAR),
    (["Sukhlal", "UNCLEAR"], UNCLEAR), ("BLANK", None), ([], None)])
def test_people(raw, want):
    assert people(raw) == want


@pytest.mark.parametrize("raw,want", [("Khasra No. 417/2. East: stream", "417/2"), ("खसरा क्र. ४१७/२ पूर्व", "417/2"), ("417 / 2", "417/2"),
                                      (417, "417"), ("East: hill, West: road", None), ("UNCLEAR", UNCLEAR), (None, None)])
def test_khasra(raw, want):
    assert khasra(raw) == want


def test_area_and_json():
    assert area("10. Area: 1.214 hectare") == "1.214 hectare" or area("Area: 1.214 hectare") == "1.214 hectare"
    assert parse_json('```json\n{"a": 1}\n```') == {"a": 1}
    assert parse_json('{"a": "x", "b": ["y"], "c": "cut o') == {"a": "x", "b": ["y"]}
    assert parse_json("sorry") == {}


def test_lost_decimal_point():
    assert agree_area("2308 hectare", "2.308 hectare") == "2.308 hectare"
    assert agree_area("2.308 hectare", "2.808 hectare") == UNCLEAR


def test_signature_keys_with_positions():
    data = {"forest_officer (left)": True, "tribal_welfare_officer (right)": False, "collector (bottom centre)": True}
    assert signs(data, "forest_officer", "tribal_welfare_officer", "collector") == {"dfo": True, "dtwo": False, "collector": True}


def perfect(case):
    """A stand-in model that reads every page correctly."""
    t, r = case["title"], case["record"]

    def ask(prompt, image, _):
        s = t["signatures"]
        if image == "record":
            return json.dumps({"village": r["village"], "holders": r["holders"], "khasra_number": r["khasra"], "area": r["area"]})
        if prompt.startswith("Look only"):
            return json.dumps({"forest_officer": s["dfo"], "tribal_welfare_officer": s["dtwo"], "collector": s["collector"]})
        if prompt.startswith("Transcribe only"):
            v = t["holders"] if "line 1 " in prompt else t["area"] if "line 10" in prompt else t["khasra"] and (t["khasra"] if t["khasra"] == UNCLEAR else f"Khasra No. {t['khasra']}. East: hill")
            return "BLANK" if v is None else ", ".join(v) if isinstance(v, list) else v
        return json.dumps({"holders": t["holders"], "father_or_mother": t["parent"], "dependents": t["dependents"], "address": t["village"], "village": t["village"],
                           "gram_panchayat": t["gp"], "tehsil": t["tehsil"], "district": t["district"], "category": t["category"], "area": t["area"], "khasra_number": t["khasra"],
                           "forest_officer_signed": s["dfo"], "tribal_welfare_officer_signed": s["dtwo"], "collector_signed": s["collector"]})
    return ask


@pytest.mark.parametrize("mode", ["baseline", "haq"])
def test_perfect_model_scores_full(mode):
    got = {c["id"]: {"title": read_title(perfect(c), "title", mode), "record": read_record(perfect(c), "record")} for c in CASES}
    out = score(CASES, got)
    assert out["right"] == out["cases"], out["wrong"]
    assert out["false_alarm"] == out["passed_as_clear_wrongly"] == 0


def test_disagreeing_readings_go_to_a_person():
    case = next(c for c in CASES if c["problem"] == "clear")
    good = perfect(case)
    ask = lambda p, i, n: "Someone Else" if "line 1 " in p else good(p, i, n)
    assert read_title(ask, "title")["holders"] == UNCLEAR

