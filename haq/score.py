"""Scores readings against the answer key: field accuracy and whether each case ends with the right result."""
from __future__ import annotations

from collections import Counter, defaultdict

from .names import SAME, match_people, similarity
from .rules import DEFECT, LOST, UNCLEAR, as_list, hectares, plots, report

TEXT = ("parent", "village", "gp", "tehsil", "district", "category")


def field_ok(field: str, got, want) -> bool:
    if want == UNCLEAR or got == UNCLEAR or want is None or got is None:
        return got == want
    if field in ("holders", "dependents"):
        pairs, a, b = match_people(got, want)
        return not a and not b and all(s >= SAME for *_, s in pairs)
    if field == "area":
        x, y = hectares(got), hectares(want)
        return x is not None and y is not None and abs(x - y) < 1e-3
    if field == "khasra":
        return plots(got) == plots(want)
    return similarity(got, want) >= SAME


def lost_names(title: dict, record: dict) -> list[str]:
    people = [p for p in as_list(title.get("holders")) if p != UNCLEAR]
    return match_people(people, as_list(record.get("holders")))[1]


def same_person(got: str, want: str) -> bool:
    """The given names must match by sound. The surname may be one letter off (उडके for उइके)."""
    if similarity(got, want) >= SAME:
        return True
    a, b = got.split(), want.split()
    return len(a) > 1 and len(b) > 1 and similarity(" ".join(a[:-1]), " ".join(b[:-1])) >= SAME and similarity(a[-1], b[-1]) >= 0.6


def score(cases: list[dict], readings: dict[str, dict]) -> dict:
    fields, by_lang, kinds, wrong = defaultdict(list), defaultdict(list), defaultdict(list), []
    count = Counter()
    for c in cases:
        r = readings[c["id"]]
        for f in ("holders", "area", "khasra", "dependents", *TEXT):
            ok = field_ok(f, r["title"].get(f), c["title"].get(f))
            fields[f"title.{f}"].append(ok)
            by_lang[c["language"]].append(ok)
        for k, v in c["title"]["signatures"].items():
            fields["title.signatures"].append(r["title"]["signatures"].get(k) == v)
        for f in ("holders", "area", "khasra", "village"):
            fields[f"record.{f}"].append(field_ok(f, r["record"].get(f), c["record"].get(f)))
        out = report(r["title"], r["record"])
        got, want = out["status"], c["expected_status"]
        # Right means the right verdict, for the right reason, naming the right people.
        # One misread letter in a surname is allowed here (same_person). Spelling is measured by field accuracy.
        serious = {f["code"] for f in out["findings"] if f["kind"] in (LOST, DEFECT)}
        named = lost_names(r["title"], r["record"]) if "holder_lost" in serious else []
        truly = lost_names(c["title"], c["record"]) if "holder_lost" in c["expected_codes"] else []
        pairs, false_names, missed = match_people(named, truly)
        names_ok = not false_names and not missed and all(same_person(a, b) for a, b, _ in pairs)
        false_names = [*false_names, *(a for a, b, _ in pairs if not same_person(a, b))]
        wanted = {k for k in c["expected_codes"] if not k.startswith("unclear")}
        right = got == want and serious == wanted and names_ok
        kinds[c["problem"]].append(right)
        count["right"] += right
        count["right_verdict"] += got == want
        count["wrongly_named"] += len(false_names)
        count["to_person"] += got == "needs_person"
        count["lost_total"] += want == LOST
        count["lost_found"] += want == LOST and wanted <= serious and not missed and all(same_person(a, b) for a, b, _ in pairs)
        count["lost_found_or_flagged"] += want == LOST and got != "clear"
        count["passed_as_clear_wrongly"] += got == "clear" and want != "clear"
        count["false_alarm"] += got in (LOST, "title_defect") and want in ("clear", "needs_person")
        if not right:
            wrong.append({"id": c["id"], "problem": c["problem"], "language": c["language"], "want": want, "got": got,
                          "findings": [f["message"] for f in out["findings"]]})
    pct = lambda v: round(100 * sum(v) / len(v), 1)
    return {"cases": len(cases), **count, "fields": {k: pct(v) for k, v in fields.items()},
            "field_accuracy": {k: pct(v) for k, v in by_lang.items()} | {"all": pct([x for v in by_lang.values() for x in v])},
            "by_problem": {k: f"{sum(v)}/{len(v)}" for k, v in sorted(kinds.items())}, "wrong": wrong}
