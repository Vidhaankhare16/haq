import pytest

from haq.names import SAME, similarity
from haq.rules import UNCLEAR, hectares, plots, report

T = {"holders": ["Sukhlal Markam", "Sita Bai Markam"], "area": "1.214 hectare", "khasra": "417/2", "village": "Amjhar",
     "signatures": {"dfo": True, "dtwo": True, "collector": True}}
R = {"holders": ["Sukhlal Markam", "Sita Bai Markam"], "area": "1.214 hectare", "khasra": "417/2", "village": "Amjhar"}


def codes(t=None, r=None):
    out = report(T | (t or {}), R | (r or {}))
    return out["status"], sorted(f["code"] for f in out["findings"])


@pytest.mark.parametrize("a,b", [("सीता बाई", "Sita Bai"), ("Seeta Bai", "Sita Bai"), ("Laxmi Netam", "Lakshmi Netam"),
                                 ("बुधराम उइके", "Budhram Uikey"), ("श्रीमती फूलवती मरकाम", "Phoolwati Markam"),
                                 ("Ramprasad Dhurve", "रामप्रसाद धुर्वे"), ("Sita Bai w/o Sukhlal", "Sita Bai"),
                                 ("चैतू सिंह पोया", "Chaitu Singh Poya"), ("मंगली बाई", "Mangli Bai"),
                                 ("Shiv Charan Poya", "Shivcharan Poya"),
                                 ("रामदास उडके", "रामदास उड़के")])
def test_same_person(a, b):
    assert similarity(a, b) >= SAME


@pytest.mark.parametrize("a,b", [("Sita Markam", "Rita Markam"), ("Sukhlal Markam", "Sukhmati Markam"),
                                 ("Ramlal Netam", "Shyamlal Netam"), ("Budhram Uikey", "Budhiya Uikey"),
                                 ("Phoolwati Markam", "Markam"), ("सोनू मरावी", "मोनू मरावी")])
def test_different_people(a, b):
    assert similarity(a, b) < SAME


@pytest.mark.parametrize("text,ha", [("1.214 hectare", 1.214), ("3 acres", 1.21406), ("२.५ हेक्टेयर", 2.5), ("3 एकड़", 1.21406),
                                     ("12000 sq m", 1.2), ("1.2", None), ("", None)])
def test_area(text, ha):
    assert hectares(text) == (None if ha is None else pytest.approx(ha, abs=1e-4))


def test_plots():
    assert plots("Khasra No. 417 / 2, 418") == plots("४१७/२ व ४१८")


def test_clear():
    assert codes() == ("clear", [])
    assert codes(r={"area": "3 acres", "holders": ["सुखलाल मरकाम", "सीता बाई मरकाम"]}) == ("clear", [])


@pytest.mark.parametrize("t,r,status,code", [
    ({}, {"holders": ["Sukhlal Markam"]}, "right_lost", "holder_lost"),
    ({}, {"holders": []}, "right_lost", "no_record_holders"),
    ({}, {"area": "0.814 hectare"}, "right_lost", "area_changed"),
    ({}, {"khasra": "471/2"}, "right_lost", "khasra_changed"),
    ({}, {"village": "Bansipur"}, "clear", "village_changed"),
    ({}, {"holders": R["holders"] + ["Ramesh Gupta"]}, "needs_person", "holder_added"),
    ({"signatures": {"dfo": True, "dtwo": True, "collector": False}}, {}, "title_defect", "unsigned_collector"),
    ({"area": "4.6 hectare"}, {"area": "4.6 hectare"}, "title_defect", "over_limit"),
    ({"khasra": None}, {}, "title_defect", "missing_khasra"),
    ({"holders": UNCLEAR}, {}, "needs_person", "unclear_holders"),
    ({"area": UNCLEAR}, {}, "needs_person", "unclear_area"),
    ({}, {"holders": UNCLEAR}, "needs_person", "unclear_record_holders")])
def test_one_problem(t, r, status, code):
    assert codes(t, r) == (status, [code])


def test_misread_name_is_a_doubt_not_a_loss():
    """Husband misread, wife truly dropped: name only the wife as lost."""
    from haq.names import match_people
    pairs, lost, extra = match_people(["लेह उडके", "सुकवारो बाई उडके"], ["जेठू उइके"])
    assert lost == ["सुकवारो बाई उडके"] and extra == [] and pairs[0][:2] == ("लेह उडके", "जेठू उइके") and pairs[0][2] < 0.84


def test_only_names_beyond_the_record_count_as_lost():
    """Two unlike names, one on each paper: a person checks. Nobody is reported lost."""
    from haq.names import match_people
    pairs, lost, extra = match_people(["Ramdas Netam"], ["Sita Baiga"])
    assert lost == extra == [] and pairs[0][2] < 0.68


def test_score_needs_the_right_person():
    from haq.score import score
    title = {"holders": ["Ram Netam", "Sita Bai Netam"], "area": "1 hectare", "khasra": "1/2", "village": "Amjhiri", "signatures": dict(dfo=True, dtwo=True, collector=True)}
    record = {"holders": ["Ram Netam"], "area": "1 hectare", "khasra": "1/2", "village": "Amjhiri"}
    case = {"id": "x", "problem": "wife_dropped", "language": "en", "title": title, "record": record, "expected_status": "right_lost", "expected_codes": ["holder_lost"]}
    assert score([case], {"x": {"title": title, "record": record}})["right"] == 1
    other = title | {"holders": ["Ram Netam", "Phulo Baiga"]}
    s = score([case], {"x": {"title": other, "record": record}})
    assert (s["right"], s["right_verdict"], s["wrongly_named"], s["lost_found"]) == (0, 1, 1, 0)
