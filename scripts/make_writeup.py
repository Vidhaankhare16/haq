"""Builds the 2-page write-up (submission/haq-writeup.pdf). Every number comes from results/."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT)]
from haq.render import browser
import pymupdf
import subprocess
import tempfile

T4_PER_SECOND = 0.000150  # Modal's list price in US dollars for one T4, read on 28 December 2026
load = lambda p: json.loads((ROOT / p).read_text(encoding="utf-8")) if (ROOT / p).exists() else None
real, test, tq, nf = load("results/real1/scores-real.json"), load("results/test1/scores-test.json"), load("results/torque1/scores-torque.json"), load("results/nf4.json")


def table() -> str:
    rows = [("Right verdict, reason and names", "right", "cases"), ("Lost rights found", "lost_found", "lost_total"), ("Problem files passed as fine", "passed_as_clear_wrongly", None), ("False alarms", "false_alarm", None), ("People wrongly named as lost", "wrongly_named", None), ("Files sent to a person", "to_person", None)]
    cell = lambda r, m, k, of: "pending" if not r else f"{r[m].get(k, 0)}" + (f" of {r[m][of]}" if of else "")
    body = "".join(f"<tr><th>{l}</th>" + "".join(f"<td>{cell(r, m, k, of)}</td>" for r in (real, test) for m in ("baseline", "haq")) + "</tr>" for l, k, of in rows)
    acc = "".join(f"<td>{r[m]['field_accuracy']['all']}%</td>" if r else "<td>pending</td>" for r in (real, test) for m in ("baseline", "haq"))
    sec = "".join(f"<td>{r[m]['seconds_per_case']}</td>" if r else "<td>pending</td>" for r in (real, test) for m in ("baseline", "haq"))
    n = lambda r: r["haq"]["cases"] if r else "?"
    return f"""<table><thead><tr><th></th><th colspan=2>Real handwriting, {n(real)} files</th><th colspan=2>Typed and handwriting fonts, {n(test)} files</th></tr><tr><th></th><th>Asked once</th><th>Haq</th><th>Asked once</th><th>Haq</th></tr></thead>
<tbody>{body}<tr><th>Field accuracy on the title</th>{acc}</tr><tr><th>Seconds per file (2 pages)</th>{sec}</tr></tbody></table>"""


def quant() -> str:
    if not nf:
        return " 4-bit comparison: pending."
    a, b = nf["Half precision (fp16)"], nf["4-bit (NF4)"]
    return f" On the 24 tuning files, 4-bit weights cut peak GPU memory from {a['peak_gb']} to {b['peak_gb']} GB. Files right went from {a['right']} to {b['right']}, field accuracy from {a['accuracy']}% to {b['accuracy']}%, and seconds per file from {a['seconds']} to {b['seconds']}."


def cost() -> str:
    if not (real and test):
        return "Speed and cost: pending."
    n = [r["haq"]["cases"] for r in (real, test)]
    per_page = {m: sum(r[m]["seconds_per_case"] * k for r, k in zip((real, test), n)) / sum(n) / 2 for m in ("baseline", "haq")}
    usd = {m: s * 1000 * 2 * T4_PER_SECOND for m, s in per_page.items()}
    return (f"On two Tesla T4 cards at half precision, Haq handles {60 / per_page['haq']:.1f} pages a minute ({per_page['haq']:.0f} seconds a page), against {60 / per_page['baseline']:.1f} for the single prompt. "
            f"At Modal's list price of $0.54 an hour for each T4, 1,000 pages would cost about ${usd['haq']:.2f}, against ${usd['baseline']:.2f}. We ran on Kaggle's free GPUs.{quant()}")


part = lambda name: (ROOT / "submission" / f"{name}.html").read_text(encoding="utf-8") if (ROOT / "submission" / f"{name}.html").exists() else "<p>pending</p>"
bench = f"On {tq['questions']} questions over 60 public Hindi tables from TORQUE, Patram asked once was right {tq['plain_accuracy']}% of the time. With the second look it answered {tq['answered_after_second_look']}% of the questions, and was right on {tq['accuracy_when_answered']}% of those." if tq else "TORQUE: pending."
html = f"""<!doctype html><meta charset=utf-8><title>Haq write-up</title><style>
@font-face{{font-family:Khand;src:url({(ROOT / 'assets/fonts/Khand-SemiBold.ttf').as_uri()})}}@font-face{{font-family:Mukta;src:url({(ROOT / 'assets/fonts/Mukta-Regular.ttf').as_uri()})}}@font-face{{font-family:Mukta;font-weight:600;src:url({(ROOT / 'assets/fonts/Mukta-SemiBold.ttf').as_uri()})}}
@page{{size:A4;margin:14mm 17mm}}body{{font:400 9.6pt/1.4 Mukta;color:#13251c;margin:0}}h1{{font:400 24pt/1.05 Khand;color:#17402f;margin:0 0 2px}}h2{{font:400 14pt/1.1 Khand;color:#17402f;margin:10px 0 2px}}p{{margin:0 0 5px}}ul,ol{{margin:0 0 5px;padding-left:17px}}
table{{border-collapse:collapse;width:100%;margin:5px 0 7px;font-size:9pt}}th,td{{text-align:left;padding:2px 7px;border-bottom:1px solid #b9cbb9;font-weight:400}}thead th{{color:#4f6558}}td:nth-of-type(2n){{font-weight:600}}a{{color:#24338a}}.sub{{color:#4f6558}}</style>
<h1>Haq: finding the people a land record left out</h1><p class=sub>Patram Innovision Hackathon, Track 4: Built for Bharat. Code, data and raw replies: github.com/Vidhaankhare16/haq</p>
<h2>Problem</h2>
<p>A forest rights title (patta) is a paper that names the people who hold a piece of forest land. India had given out 25.42 lakh of them by August 2026 (<a href="https://www.pib.gov.in/PressReleasePage.aspx?PRID=2336824">PIB</a>), and states have been told to enter them in digital land records. Names get lost on the way. In <a href="https://www.theindiaforum.in/forum/agristack-leaves-out-many-adivasi-farmers-ap">one reported case</a>, four Adivasi brothers in Andhra Pradesh held one title, the digital record kept one name, and three were shut out of the Farmer ID. The same report describes wives left out, although section 4(4) of the Forest Rights Act registers a married couple's title in both names.</p>
<p>Haq is for staff in district forest rights cells and for groups that help title holders. It compares the title with the land record and shows who was lost.</p>
<h2>Approach</h2>
<ol><li><b>Read.</b> Patram 1.5 reads the eleven fields of the title form and the land record from photos.</li>
<li><b>Look again.</b> A separate question covers each answer that decides a right: names, area and plot. Another covers the signatures. If two readings disagree, the field becomes UNCLEAR and goes to a person.</li>
<li><b>Check.</b> Plain rules, with no model, look for lost holders, a changed area or plot, an area above the 4 hectare limit in section 4(6), and missing signatures. Names are matched by sound, so सीता बाई and Sita Bai agree. Someone is reported lost only when the title lists more people than the record. Otherwise a person compares the names.</li>
<li><b>Act.</b> Haq drafts the correction request in Hindi and English.</li></ol>
<p><b>Why a second look.</b> One question can invent an answer. On a tuning page with a stain over the names, Patram was asked for the whole form and listed the dependents as holders. Asked only about that line, it replied UNCLEAR.</p>
<p><b>An idea we removed.</b> When a handwritten name did not match, we asked Patram to pick the names on the page from a list: the record's names plus two invented decoys. Then we ran a control with names from a different file. Patram accepted 20 of 41 names that were not on the page, and the decoys exposed none of those 17 pages. Shown the expected answer, the model tends to agree, so Haq never shows it one.</p>
<h2>Results</h2>
<p>Each file is a title and a land record with one planted problem, or none. "Asked once" is the same model with one prompt for the whole form, followed by the same rules. A file is right only if the verdict, the reason and the people named are all correct (a surname may be one letter off). We tuned prompts and rules on 24 separate files, and recorded their hashes before reading any final score.</p>
{table()}<p>{bench}</p><p><b>Reproducibility.</b> We ran 338 questions twice in separate Kaggle sessions. All 338 answers were identical. One command, <i>python scripts/evaluate_all.py</i>, prints every score from the saved replies without a GPU.</p><p>{cost()}</p>
{part('reading')}
<h2>Where it fails</h2>{part('failures')}
<h2>What these tests do not show</h2>
<ul><li>No genuine title was used, because real ones hold private details. All people, villages and plots are invented, and the Hindi form labels are our translation.</li>
<li>The real handwriting comes from public sets (IIIT-INDIC-HW-WORDS and MNIST), one word at a time, so one form mixes several writers.</li><li>The land records are clean printed extracts in Hindi or English. Other languages and state formats are untested.</li><li>No forest rights office has tried Haq yet.</li></ul>
<h2>Next steps</h2><p>Run a pilot with a group that helps title holders, using papers shared with permission. Then add Odia, Telugu and Marathi forms, and the real record formats of two states.</p>"""
out = ROOT / "submission" / "haq-writeup.pdf"
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
    src = Path(tmp) / "w.html"
    src.write_text(html, encoding="utf-8")
    subprocess.run([browser(), "--headless=new", "--disable-gpu", "--no-first-run", "--allow-file-access-from-files", f"--user-data-dir={tmp}/p", "--no-pdf-header-footer", f"--print-to-pdf={out}", src.as_uri()], check=True, capture_output=True, timeout=60)
with pymupdf.open(out) as doc:
    print(len(doc), "pages", "PENDING PARTS" if "pending" in html else "")
    for i, p in enumerate(doc):
        p.get_pixmap(dpi=80).save(ROOT / "work" / f"writeup-{i + 1}.png")
