# Haq

**Finds the people a land record left out.**

Many families in India live in forests and farm small plots there. Since the Forest Rights Act of 2006, a family can get an official paper, called a title or patta, that names everyone who holds the land. These papers are now being entered in digital land records, and names get lost. In [one reported case](https://www.theindiaforum.in/forum/agristack-leaves-out-many-adivasi-farmers-ap), four Adivasi brothers in Andhra Pradesh were on one title and the digital record kept one name. The other three are left out of the farmer registry and may lose farm payments and bank credit.

Haq reads a photo of the title and the land record with [Patram 1.5](https://huggingface.co/bharatgenai/Patram1.5-7B), compares them, shows who or what was lost, and drafts the correction request in Hindi and English.

[See the demo](https://vidhaankhare16.github.io/haq/). It shows invented files with the answers Patram gave.

Built for the Patram Innovision Hackathon, Track 4 (Built for Bharat). It is for staff in district forest rights cells and for groups that help title holders.

## Results

<!-- results -->

**All 72 final files together**

| | Patram asked once | Haq |
|---|---|---|
| Right verdict, reason and names | 45 of 72 | 46 of 72 |
| Right verdict | 54 of 72 | 51 of 72 |
| Lost rights found | 25 of 36 | 24 of 36 |
| Lost rights found or sent to a person | 36 of 36 | 36 of 36 |
| Problem files passed as fine | 3 | 1 |
| False alarms | 1 | 0 |
| People wrongly named as lost | 11 | 5 |
| Files sent to a person | 17 | 26 |
| Holder names stated wrongly | 32 | 20 |
| Area stated wrongly | 9 | 1 |

**Real handwriting: 30 files**

| | Patram asked once | Haq |
|---|---|---|
| Right verdict, reason and names | 11 of 30 | 12 of 30 |
| Right verdict | 19 of 30 | 15 of 30 |
| Lost rights found | 7 of 17 | 8 of 17 |
| Lost rights found or sent to a person | 17 of 17 | 17 of 17 |
| Problem files passed as fine | 0 | 0 |
| False alarms | 0 | 0 |
| People wrongly named as lost | 9 | 4 |
| Files sent to a person | 11 | 17 |
| Field accuracy on the title | 63.0% | 60.0% |
| Seconds per file (2 pages, Kaggle T4 x2) | 35.4 | 59.5 |

**Typed and handwriting fonts: 42 files**

| | Patram asked once | Haq |
|---|---|---|
| Right verdict, reason and names | 34 of 42 | 34 of 42 |
| Right verdict | 35 of 42 | 36 of 42 |
| Lost rights found | 18 of 19 | 16 of 19 |
| Lost rights found or sent to a person | 19 of 19 | 19 of 19 |
| Problem files passed as fine | 3 | 1 |
| False alarms | 1 | 0 |
| People wrongly named as lost | 2 | 1 |
| Files sent to a person | 6 | 9 |
| Field accuracy on the title | 91.4% | 89.8% |
| Seconds per file (2 pages, Kaggle T4 x2) | 34.4 | 57.3 |

**Public benchmark, TORQUE Hindi tables: 113 questions**

| | Patram asked once | With the second look |
|---|---|---|
| Accuracy on answered questions | 69.9% | 74.5% |
| Questions answered | 100% | 90.3% |

<!-- /results -->

**What the results mean**

- Haq is right about as often as Patram asked once: 46 of 72 files against 45. The second look does not make Patram read better.
- It claims less when it is unsure. It wrongly reported 5 people as lost instead of 11, stated wrong holder names on 20 files instead of 32, and passed 1 problem file as fine instead of 3.
- The price is more checking and more time: 26 files went to a person instead of 17.
- On real handwriting, Patram got every holder right on only 6 of 30 files. Haq flagged 29 of those 30 files, including 8 of the 9 with nothing wrong. It is careful there, but does not save much work yet.
- On typed and handwriting-font pages, Haq was fully right on 20 of 21 English files and 14 of 21 Hindi files. The single prompt did better on Hindi, with 16 of 21.

A file is **right** only if the verdict, the reason and the people named are all correct. A given name must match by sound, and a surname may be one letter off. Exact spelling is measured by field accuracy.

"Patram asked once" is the fair baseline: the same model, the same page and the same comparison rules, with one prompt that asks for every field as JSON.

## How it works

1. **Read.** Patram returns the eleven fields of the title form (Forest Rights Rules, Annexure II), and the holders, area, plot and village from the land record.
2. **Look again.** Patram is asked separately about the three answers that decide a right: names, area and plot. It is also asked separately about the three signatures. If two readings disagree, the field becomes UNCLEAR.
3. **Check.** Plain rules, with no model, compare the two papers. They look for lost holders, a smaller area, a different plot, an area above the 4 hectare limit in section 4(6), and missing signatures.
4. **Match names by sound, and count people.** If both papers list two people but the names differ, Haq asks a person to compare them. It reports someone as lost only when the title lists more people than the record. सीता बाई and Sita Bai are the same person. Sita and Rita are not. Acres and hectares are converted.
5. **Act.** A lost right produces a correction request. Anything unclear goes to a person and is never guessed.

The second look matters because a single question can invent an answer. On a tuning page with a stain over the names, Patram listed the dependents as the holders. Asked only about that line, it replied UNCLEAR.

### An idea we tested and removed

When a handwritten name did not match, we asked Patram to pick the names on the page from a list: the record's names plus two invented decoys. It looked good until we ran a control with the names of a different file. Patram said 20 of 41 names were there when none were, and the decoys exposed none of the 17 pages where it did this. Showing a model the expected answer makes it agree, so Haq never does that. `python scripts/decoy_experiment.py` prints the result from the saved replies.

## Run it

Python 3.11 or later.

```
git clone https://github.com/Vidhaankhare16/haq
cd haq
pip install -r requirements.txt
python app/server.py            # open http://localhost:8010
```

The sample files open without a GPU, because they use Patram's saved replies. To check new photos, start Patram behind any OpenAI-compatible server (the model page has a vLLM script), copy `.env.example` to `.env`, set the address and restart the app.

### Reproduce every number

```
python scripts/evaluate_all.py  # scores the saved raw replies in results/, no GPU, a few seconds
python -m pytest -q tests
```

To produce the raw replies again, run `kaggle/live/worker.py` on Kaggle (GPU T4 x2, internet on, an `HF_TOKEN` secret). `scripts/make_live.py queue NAME=SPLIT` sends it the job lists. Decoding is greedy. We ran 338 of the questions twice, in separate Kaggle sessions, and every answer was identical (`python scripts/compare_reruns.py`).

## Test data

| Set | What it is | Used for |
|---|---|---|
| `data/dev` | 16 invented titles, typed and in handwriting fonts | Tuning |
| `data/realdev` | 8 titles filled in with real handwriting | Tuning |
| `data/test` | 42 invented titles with planted problems, Hindi and English | Final test |
| `data/real` | 30 titles filled in with real handwriting | Final test |
| TORQUE subset | 60 public Hindi tables, 113 questions | Public benchmark, test only |

- **Every person, village and plot is invented.** No real title is used, because real titles hold private details.
- **The answer key comes from the planted problem**, not from the checking code.
- **The prompts and rules were fixed before the final tests were read.** `results/frozen.sha256` records the file hashes and the time.
- **Real handwriting** comes word by word from IIIT-INDIC-HW-WORDS (Gongidi and Jawahar, IIIT Hyderabad) and digits from MNIST. One form therefore mixes several writers. The page images are not in this repository, because we could not confirm the original licence. `scripts/make_real_cases.py` rebuilds them.
- TORQUE is by BharatGen, CC-BY-4.0. `scripts/torque_subset.py` downloads the same 60 tables.

## Limits

- Hindi and English only. Titles in Odia, Telugu, Marathi and other languages are not tested.
- The land record in our tests is a clean printed extract. Real records vary by state.
- No genuine title has been tested. A pilot with permission from holders is the next step.
- The Hindi form labels are our own translation.
- Haq points out differences. It does not decide who holds a right.

## Licence

Code: Apache 2.0. Fonts: SIL Open Font Licence. Patram 1.5: Apache 2.0.
