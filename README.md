# Haq

**Gets paper land titles onto the land record.**

Many families in India live in forests and farm small plots there. Since the Forest Rights Act of 2006, a family can get an official paper, called a title or patta, that proves its right to the land. The paper is only half the job. The right must also be entered in the government's land record, and often it is not.

India's government auditor [checked six districts of Odisha](https://cag.gov.in/uploads/download_audit_report/2024/20.Chapter-7---Copy-066e27b7becfd88.73496908.pdf). By March 2022, 1,29,205 of 2,20,494 titles (59%) had still not been entered. One family got a title for 1.25 acres in 2009. In 2019, 0.55 acre of it was taken for an irrigation project, and the family was paid nothing, because the record still said the land was the government's.

Haq turns a photo of the paper into a draft land record. [Patram 1.5](https://huggingface.co/bharatgenai/Patram1.5-7B) reads the form. Haq fills in what Patram reads reliably, asks a person to confirm names and places beside the photo, and says what would block the entry, such as a missing plot number. If the family is already in the record, Haq compares the two and shows who was left out.

[See the demo](https://vidhaankhare16.github.io/haq/). It shows invented files with the answers Patram gave.

Built for the Patram Innovision Hackathon, Track 4 (Built for Bharat). It is for staff in district forest rights cells and for groups that help title holders.

## Results

<!-- results -->

**The draft land record: Patram's answers that were right, before a person looks**

| | Final test, 72 titles | Tuning, 24 titles |
|---|---|---|
| **Filled by Haq without asking** | **403 of 410** | **140 of 141** |
| Category | 70 of 72 | 24 of 24 |
| Area | 54 of 55 | 23 of 23 |
| Plot number | 65 of 67 | 21 of 22 |
| Signatures | 214 of 216 | 72 of 72 |
| **Always confirmed by a person** | **360 of 489** | **115 of 164** |
| Holder names | 38 of 58 | 13 of 20 |
| Dependents | 46 of 72 | 13 of 24 |
| Father or mother | 50 of 72 | 11 of 24 |
| Village | 49 of 72 | 19 of 24 |
| Gram Panchayat | 57 of 72 | 19 of 24 |
| Tehsil | 63 of 72 | 21 of 24 |
| District | 57 of 71 | 19 of 24 |

**Comparing the title with an existing land record**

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

**4-bit weights against half precision: the same 24 tuning files, asked with Haq's questions**

| | GPU | Files right | Field accuracy on the title | Seconds per file (2 pages) | Peak GPU memory |
|---|---|---|---|---|---|
| Half precision (fp16) | two T4s | 21 of 24 | 77.9% | 58.1 | 18.2 GB |
| 4-bit (NF4) | one T4 | 18 of 24 | 75.8% | 50.3 | 8.3 GB |

<!-- /results -->

**What the results mean**

- **Patram can fill the numbers.** The category, area, plot number and signatures that Haq fills without asking were right 403 of 410 times. On the 30 titles in real handwriting alone it was 162 of 167.
- **It cannot be left alone with names.** Names and places were right 360 of 489 times, and on real handwriting every holder was right on only 6 of 30 titles. So a person always confirms them.
- We chose this split after seeing the final results. The tuning files show the same pattern (140 of 141 against 115 of 164), but the split has not been tested on new files. We have not measured how much time it saves an office.
- **Blocked titles.** 9 of the 72 titles had a missing plot number, a missing signature or an area above the limit. Haq found 7 and raised no false alarm. It missed 2 of the 5 missing signatures.

- **4-bit weights are cheaper and less accurate.** On the 24 tuning files, 4-bit Patram ran on one T4 instead of two and was a little faster, but 18 files were right instead of 21. The image encoder must stay in half precision, because the model fails if it is quantised too. We report every other result at half precision.

For the comparison with an existing record:

- Haq is right about as often as Patram asked once: 46 of 72 files against 45. The second look does not make Patram read better.
- It claims less when it is unsure. It wrongly reported 5 people as lost instead of 11, stated wrong holder names on 20 files instead of 32, and passed 1 problem file as fine instead of 3.
- The price is more checking and more time: 26 files went to a person instead of 17.
- On real handwriting, Patram got every holder right on only 6 of 30 files. Haq flagged 29 of those 30 files, including 8 of the 9 with nothing wrong. It is careful there, but does not save much work yet.
- On typed and handwriting-font pages, Haq was fully right on 20 of 21 English files and 14 of 21 Hindi files. The single prompt did better on Hindi, with 16 of 21.

A file is **right** only if the verdict, the reason and the people named are all correct. A given name must match by sound, and a surname may be one letter off. Exact spelling is measured by field accuracy.

"Patram asked once" is the fair baseline: the same model, the same page and the same comparison rules, with one prompt that asks for every field as JSON.

## How it works

1. **Read.** Patram returns the eleven fields of the title form (Forest Rights Rules, Annexure II).
2. **Look again.** Patram is asked separately about the names, area and plot, and about the three signatures. If two readings disagree, the field becomes UNCLEAR and is left empty for a person.
3. **Fill and confirm.** The category, area, plot and signatures are filled in. Names and places are shown beside the photo, and a person confirms or corrects each one.
4. **Find what blocks the entry.** Plain rules, with no model, look for a missing plot number, a missing signature and an area above the 4 hectare limit in section 4(6). In one audited district, 55% of titles had no plot number, so their records could not be corrected. Haq drafts the request to the issuing office.
5. **Hand over.** Haq makes a draft Record of Rights, with the area in acres and hectares, and a request to enter it. The fields follow the [draft template Odisha published in 2021](https://stsc.odisha.gov.in/sites/default/files/2021-06/10427_Draft%20Template%20of%20RoRs%20for%20the%20titles%20vested%20in%20forest%20land%20of%20Forest%20%26%20Env.%20Deptt.%20under%20FRA%2C%202006..pdf). The draft can be printed or downloaded as a CSV file. Rule 12A(9) says recognised rights must be entered within three months at most. An officer must still approve the entry.

**If the family is already in the record**, Haq reads that too and compares them. It looks for lost holders, a smaller area and a different plot. In [one reported case](https://www.theindiaforum.in/forum/agristack-leaves-out-many-adivasi-farmers-ap), four brothers in Andhra Pradesh were on one title and the digital record kept one name. Names are matched by sound, so सीता बाई and Sita Bai are the same person, and Sita and Rita are not. Haq reports someone as lost only when the title lists more people than the record. Otherwise it asks a person to compare the names.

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

To produce the raw replies again, run `kaggle/live/worker.py` on Kaggle (GPU T4 x2, internet on, an `HF_TOKEN` secret). `scripts/make_live.py queue NAME=SPLIT` sends it the job lists. `kaggle/live/nf4.py` runs the 4-bit test. Decoding is greedy. We ran 338 of the questions twice, in separate Kaggle sessions, and every answer was identical (`python scripts/compare_reruns.py`).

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
- Haq prepares an entry. It does not decide who holds a right, and it is not connected to any government system.
- The audit figures cover six districts of Odisha. We found no national count of titles missing from land records.

## Licence

Code: Apache 2.0. Fonts: SIL Open Font Licence. Patram 1.5: Apache 2.0.
