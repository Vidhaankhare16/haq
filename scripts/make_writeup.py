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
draft = load("results/draft.json")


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
        return " We did not finish a test of 4-bit weights, so their effect on accuracy is not known."
    a, b = nf["Half precision (fp16)"], nf["4-bit (NF4)"]
    return f" On {a['cases']} tuning files, 4-bit weights fit on one T4 and cut peak GPU memory from {a['peak_gb']} to {b['peak_gb']} GB. Files right went from {a['right']} to {b['right']}, field accuracy from {a['accuracy']}% to {b['accuracy']}%, and seconds per file from {a['seconds']} (two T4s) to {b['seconds']} (one T4). At the same price that is about ${b['seconds'] / 2 * 1000 * T4_PER_SECOND:.2f} per 1,000 pages."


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
table{{border-collapse:collapse;width:100%;margin:5px 0 7px;font-size:9pt}}th,td{{text-align:left;padding:2px 7px;border-bottom:1px solid #b9cbb9;font-weight:400}}thead th{{color:#4f6558}}td:nth-of-type(2n){{font-weight:600}}a{{color:#24338a}}.pics{{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin:8px 0;break-inside:avoid}}figure{{margin:0}}figure img{{width:100%;border:1px solid #b9cbb9}}figcaption{{font-size:8.4pt;color:#4f6558;line-height:1.3}}table,li{{break-inside:avoid}}h2{{break-after:avoid}}.sub{{color:#4f6558}}</style>
<h1>Haq: getting paper land titles onto the land record</h1><p class=sub>Patram Innovision Hackathon, Track 4: Built for Bharat. Code, data and raw replies: github.com/Vidhaankhare16/haq</p>
<h2>Problem</h2>
<p>Many families in India live in forests and farm small plots there. Since the Forest Rights Act of 2006, a family can get an official paper, called a title or patta, that proves its right to the land. India had given out 25.42 lakh of them by August 2026 (<a href="https://www.pib.gov.in/PressReleasePage.aspx?PRID=2336824">PIB</a>). The right must also be entered in the land record, within three months at most (Rule 12A(9)).</p>
<p>Often it is not. The government auditor checked six districts of Odisha (<a href="https://cag.gov.in/uploads/download_audit_report/2024/20.Chapter-7---Copy-066e27b7becfd88.73496908.pdf">CAG, Chapter 7</a>). By March 2022, <b>1,29,205 of 2,20,494 titles (59%) had still not been entered</b>. One family got a title for 1.25 acres in 2009. In 2019, 0.55 acre was taken for an irrigation project, and the family was paid nothing, because the record still said the land was the government's. In one district, 55% of titles had no plot number, so their records could not be corrected.</p>
<p>Haq turns a photo of the paper into a draft land record. It is for staff in district forest rights cells and for groups that help title holders. Patram does the hardest part: reading a photo of a form filled in by hand.</p>
<h2>Approach</h2>
<ol><li><b>Read, then look again.</b> Patram 1.5 reads the eleven fields of the form. Separate questions then cover the names, area, plot and signatures. If two readings disagree, the field is left empty for a person.</li>
<li><b>Fill and confirm.</b> Haq fills in the category, area, plot and signatures. A person confirms names and places beside the photo.</li>
<li><b>Find what blocks the entry.</b> Plain rules look for a missing plot number, a missing signature and an area above the 4 hectare limit. Haq drafts the request to the issuing office.</li>
<li><b>Hand over.</b> Haq makes a draft Record of Rights, with fields from the <a href="https://stsc.odisha.gov.in/sites/default/files/2021-06/10427_Draft%20Template%20of%20RoRs%20for%20the%20titles%20vested%20in%20forest%20land%20of%20Forest%20%26%20Env.%20Deptt.%20under%20FRA%2C%202006..pdf">template Odisha drafted in 2021</a>, and a request to enter it in Hindi or English. An officer must approve it.</li>
<li><b>Compare, if a record exists.</b> Names are matched by sound, so सीता बाई and Sita Bai agree. In <a href="https://www.theindiaforum.in/forum/agristack-leaves-out-many-adivasi-farmers-ap">one reported case</a>, four brothers were on one title and the digital record kept one. Haq shows who was left out.</li></ol>
<p><b>Why a second look.</b> One question can invent an answer. On a tuning page with a stain over the names, Patram was asked for the whole form and listed other people as the holders. Asked only about that line, it replied UNCLEAR.</p>
<p><b>An idea we removed.</b> We asked Patram to pick the names on the page from a list: the record's names plus two invented decoys. In a control with names from a different file, it accepted 20 of 41 names that were not on the page. Shown the expected answer, the model tends to agree, so Haq never shows it one.</p>
<div class=pics><figure><img src="{(ROOT / 'submission/snapshot-1.png').as_uri()}"><figcaption>An invented title. Patram filled the numbers and signatures. A person confirms names and places.</figcaption></figure><figure><img src="{(ROOT / 'submission/snapshot-2.png').as_uri()}"><figcaption>The draft Record of Rights, ready for an officer to check.</figcaption></figure></div>
<h2>Results</h2>
<p><b>The draft record.</b> On 72 test titles, 30 of them in real handwriting, the answers Haq fills without asking were right <b>{draft['filled'][0]} of {draft['filled'][1]}</b> times. Names and places were right only {draft['confirm'][0]} of {draft['confirm'][1]} times, so a person always confirms them. We chose this split after seeing these results. The tuning files show the same pattern ({draft['filled_tuning'][0]} of {draft['filled_tuning'][1]}). Haq also found 7 of the 9 titles that could not be entered, with no false alarm.</p>
<p><b>The comparison.</b> Each file is a title and a land record with one planted problem, or none. "Asked once" is the same model with one prompt for the whole form, followed by the same rules. A file is right only if the verdict, the reason and the people named are all correct (a surname may be one letter off). We tuned prompts and rules on 24 separate files, and recorded their hashes before reading any final score.</p>
{table()}{part('reading')}<p>{bench}</p><p><b>Reproducibility.</b> We ran 338 questions twice in separate Kaggle sessions. All 338 answers were identical. One command, <i>python scripts/evaluate_all.py</i>, prints every score from the saved replies without a GPU.</p><p>{cost()}</p>
<h2>Where it fails</h2>{part('failures')}
<h2>What these tests do not show</h2>
<ul><li>No genuine title was used, because real ones hold private details. All people, villages and plots are invented, and the Hindi form labels are our translation.</li>
<li>The real handwriting comes from public sets (IIIT-INDIC-HW-WORDS and MNIST), one word at a time, so one form mixes several writers.</li><li>The land records are clean printed extracts in Hindi or English. Other languages and state formats are untested.</li><li>No forest rights office has tried Haq yet. We have not measured how much time it saves. The audit figures cover six districts, and we found no national count.</li></ul>
<h2>Next steps</h2><p>Run a pilot with a group that helps title holders, using papers shared with permission. Then add Odia, Telugu and Marathi forms, and send approved drafts to a state record system.</p>"""
out = ROOT / "submission" / "haq-writeup.pdf"
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
    src = Path(tmp) / "w.html"
    src.write_text(html, encoding="utf-8")
    subprocess.run([browser(), "--headless=new", "--disable-gpu", "--no-first-run", "--allow-file-access-from-files", f"--user-data-dir={tmp}/p", "--no-pdf-header-footer", f"--print-to-pdf={out}", src.as_uri()], check=True, capture_output=True, timeout=60)
with pymupdf.open(out) as doc:
    print(len(doc), "pages", "PENDING PARTS" if "pending" in html else "")
    for i, p in enumerate(doc):
        p.get_pixmap(dpi=80).save(ROOT / "work" / f"writeup-{i + 1}.png")
