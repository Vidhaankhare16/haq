import sys
from pathlib import Path

import pytest

sys.path[:0] = [str(Path(__file__).parent.parent / "scripts")]
from evaluate import same


@pytest.mark.parametrize("got,want,ok", [
    ("1.2.2015", "1.2.2015", True), ("23-09-2017", "23/09/2017", True), ("1.2.2016", "1.2.2015", False), ("12 मिमी", 12, True), ("1.25", "125", False),
    ("१५.१० %", "15.10%", True), ("₹ 1,500", "1500", True), ("-45.07", "67.23", False), ("तमिलनाडु", "उत्तर प्रदेश", False), ("77,85,266", "77,85,266 मीट्रिक टन", False),
    ("अमेरिका", "अमरीका", False), ("", "7", False)])
def test_same(got, want, ok):
    assert same(got, want) is ok
