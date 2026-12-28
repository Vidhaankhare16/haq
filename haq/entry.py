"""Turns one title into a draft land record: what is filled, what a person must confirm, and what blocks the entry.

The split is fixed by field, not guessed page by page. On the 24 tuning files Patram's accepted answers for area, plot,
category and signatures were right 140 of 141 times, and its names of people and places were not reliable. So a person
always confirms names and places, however sure the reading looks.
"""
from __future__ import annotations

from .rules import DEFECT, UNCLEAR, as_list, report, unclear

FILLED = ("category", "area", "khasra")            # filled in without asking, if the readings agree
CONFIRM = ("holders", "dependents", "parent", "address", "village", "gp", "tehsil", "district")
REQUIRED = ("holders", "village", "area", "khasra")


def draft_entry(title: dict) -> dict:
    """state: filled (Patram's answer stands), confirm (a person checks it) or write (blank or unreadable)."""
    found = report(title)["findings"]
    doubt = {f["code"].removeprefix("unclear_") for f in found if f["code"].startswith("unclear_")}
    fields = {}
    for key in CONFIRM + FILLED:
        v = title.get(key)
        text = ", ".join(x for x in as_list(v) if x != UNCLEAR)
        state = "write" if not text or unclear(v) or key in doubt else "filled" if key in FILLED else "confirm"
        fields[key] = {"value": text, "state": state}
    signed = title.get("signatures") or {}
    return {"fields": fields, "signatures": {k: signed.get(k) for k in ("dfo", "dtwo", "collector")},
            "blockers": [f for f in found if f["kind"] == DEFECT]}
