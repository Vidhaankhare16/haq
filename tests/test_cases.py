"""The rules must give the planted answer when every field is read perfectly."""
import json
from pathlib import Path

import pytest

from haq.rules import report

DATA = Path(__file__).resolve().parent.parent / "data"
CASES = [c for s in ("dev", "test", "realdev", "real") if (DATA / s / "cases.json").exists()
         for c in json.loads((DATA / s / "cases.json").read_text(encoding="utf-8"))]


@pytest.mark.parametrize("case", CASES, ids=lambda c: f"{c['id']}-{c['problem']}")
def test_perfect_reading(case):
    out = report(case["title"], case["record"])
    assert (out["status"], sorted(f["code"] for f in out["findings"])) == (case["expected_status"], case["expected_codes"])


def test_splits_share_no_people():
    names = {s: {n for c in CASES if c["id"].startswith(s) for n in c["record"]["holders"]} for s in ("dev", "test")}
    assert not names["dev"] & names["test"]
