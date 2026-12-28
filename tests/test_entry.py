from haq.entry import CONFIRM, FILLED, draft_entry
from haq.rules import UNCLEAR

T = {"holders": ["धनीराम टेकाम", "दुरपती टेकाम"], "dependents": ["फूलमती टेकाम"], "parent": "घासीराम टेकाम", "address": "हर्राटोला", "village": "हर्राटोला", "gp": "महुआडांड",
     "tehsil": "पीपलखार", "district": "देवगिरी", "category": "अनुसूचित जनजाति", "area": "1.553 हेक्टेयर", "khasra": "780/1", "signatures": {"dfo": True, "dtwo": True, "collector": True}}


def state(**changes):
    e = draft_entry(T | changes)
    return {k: f["state"] for k, f in e["fields"].items()}, [b["code"] for b in e["blockers"]]


def test_names_and_places_always_go_to_a_person():
    states, blockers = state()
    assert {k for k, s in states.items() if s == "confirm"} == set(CONFIRM)
    assert {k for k, s in states.items() if s == "filled"} == set(FILLED) and not blockers


def test_unclear_answers_are_left_for_a_person_to_write():
    e = draft_entry(T | {"area": UNCLEAR, "holders": UNCLEAR})
    assert e["fields"]["area"] == e["fields"]["holders"] == {"value": "", "state": "write"}


def test_partly_unclear_names_keep_the_readable_one():
    assert draft_entry(T | {"holders": ["धनीराम टेकाम", UNCLEAR]})["fields"]["holders"] == {"value": "धनीराम टेकाम", "state": "write"}


def test_area_without_a_unit_is_not_filled():
    assert state(area="1.553")[0]["area"] == "write"


def test_what_blocks_the_entry():
    assert state(khasra=None) == (state()[0] | {"khasra": "write"}, ["missing_khasra"])
    assert state(signatures={"dfo": False, "dtwo": True, "collector": True})[1] == ["unsigned_dfo"]
    assert state(area="4.5 hectare")[1] == ["over_limit"]
