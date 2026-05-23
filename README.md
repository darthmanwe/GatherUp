# Review Integrity — GatherUp Data Scientist Screener

Submission for the take-home exercise attached to the
[`Data_Scientist_Screening_-_Review_Integrity_Exercise.pdf`](Data_Scientist_Screening_-_Review_Integrity_Exercise.pdf).

## What the exercise asks for, and where to find each answer

| PDF question | Deliverable | Location |
| --- | --- | --- |
| Q1, Q2, Q3 | filled `answers_<name>.csv` | [`outputs/answers_kutlu.csv`](outputs/answers_kutlu.csv) |
| Q1, Q2, Q3 | code/notebook used to produce the numbers | [`notebooks/02_q1_to_q3.ipynb`](notebooks/02_q1_to_q3.ipynb) and [`src/review_integrity/questions.py`](src/review_integrity/questions.py) |
| Q4 | three flagged contributors with signals, hypothesis, confidence, recommended action | written by me in `q4_response.md` (TODO at submission time); evidence and study material in [`docs/q4_study_guide.md`](docs/q4_study_guide.md) and [`notebooks/03_q4_suspicion.ipynb`](notebooks/03_q4_suspicion.ipynb) |
| Q5 | 3-6 sentences on one pattern in the dataset | written by me in `q5_response.md` (TODO at submission time); evidence and study material in [`docs/q5_observation_brief.md`](docs/q5_observation_brief.md) and [`notebooks/04_q5_observation.ipynb`](notebooks/04_q5_observation.ipynb) |
| optional reflection (Qs 1-3 inside the PDF) | answered inside [`docs/methodology.md`](docs/methodology.md) |

## Required vs optional deliverables

The exercise asks for the filled CSV, Q4 / Q5 prose, and code. Everything
below those three artefacts is **optional Lead-level work**, shipped because
the role is a Lead Data Scientist position and the reflection section
explicitly asks "if you had to productionize one of these metrics …".

- Required:
  - `outputs/answers_kutlu.csv` (the auto-graded file)
  - `q4_response.md` and `q5_response.md` (written by me at submission time)
  - the notebooks and `src/review_integrity` package as the "code/files we
    may rerun to verify your numbers"
- Optional (Lead-level extras):
  - the per-contributor scoring model in
    [`src/review_integrity/suspicion.py`](src/review_integrity/suspicion.py)
    with a rank-percentile transform, hand-weighted scoring, and tier mapping
  - the unsupervised cross-validation against `IsolationForest` /
    `LocalOutlierFactor` baselines
  - the per-feature sensitivity analysis
  - the synthetic-aware feature spec (forced by the Q5 finding)
  - the test suite (`tests/`) pinning the Q1-Q3 numerics
  - the HTML mini Transparency Report ([`outputs/report.html`](outputs/report.html))
  - the CLI in [`src/review_integrity/cli.py`](src/review_integrity/cli.py)
    so any of the above can be reproduced from a clean clone

Q1-Q3 themselves took about half an hour. The package on top of them is the
work I would do if this exercise were a real production system.

## How to reproduce from a clean clone

```bash
make install   # editable install of the package + dev deps
make answers   # regenerates outputs/answers_kutlu.csv (Q1-Q3)
make score     # regenerates outputs/suspicion_scores.csv (Q4 model)
make test      # runs pytest; pins Q1-Q3 numerics, validates feature shapes, etc.
make report    # executes notebooks end-to-end and renders outputs/report.html
make all       # all of the above in sequence
```

The notebooks under `notebooks/` are tracked in git in their pre-executed
form; `make report` re-executes them via `jupyter nbconvert --execute` so
any stale-state hazards are caught before submission.

## Headline numerical results

- Q1 totals per CID: 11, 7, 7, 15, 11, 12, 5, 4, 10, 11 (sums to 93
  contributor-CID pairs where ratings were removed).
- Q2 total non-English reviews: **90**. Breakdown: `es`=27, `de`=15,
  `fr`=12, `ja`=12, `pt`=12, `it`=7, `zh`=5.
- Q3 updated reviews: **70**. Longest edit gap: **699.70 days**,
  contributor `Giulia Hernandez`, cid `3258728696626565719`, reviewId
  `Ci5Gb3NiZFJLemxLSHRLcEFRYkxzM2hiQ25ncG9HcWJsRFhNUDRNQUJBeXFEN0Z6EAE`.

## Where I'd take this next

The single highest-leverage extension would be adding external signals
not present in this CSV - IP/device hashes, account creation date,
cross-platform footprint. The reflection section in
[`docs/methodology.md`](docs/methodology.md) lays this out with starting
thresholds. The reflection also documents the three things I would worry
about most if a metric from this package was productionised on a
daily-refreshed dashboard.

## Repository layout

```
.
├── README.md                                 (this file)
├── Makefile
├── pyproject.toml / requirements.txt
├── answers_template.csv                      (the source template)
├── data/google_review_screener_data.csv      (the source data)
├── src/review_integrity/                     (the analysis package)
│   ├── io.py                                 (strict dtypes, timezone parsing, invariants)
│   ├── schema.py                             (column constants)
│   ├── questions.py                          (Q1/Q2/Q3 with cross-method sanity checks)
│   ├── features.py                           (~15 per-contributor features)
│   ├── text_similarity.py                    (shingled Jaccard near-duplicate detector)
│   ├── sentiment_check.py                    (auditable keyword rating mismatch)
│   ├── suspicion.py                          (rank-percentile scorer, two specs)
│   ├── cli.py                                (entry points used by Makefile)
│   └── report.py                             (HTML mini Transparency Report)
├── notebooks/
│   ├── 01_exploration.ipynb
│   ├── 02_q1_to_q3.ipynb
│   ├── 03_q4_suspicion.ipynb
│   └── 04_q5_observation.ipynb
├── tests/
│   ├── test_questions.py                     (pins Q1-Q3 numerics)
│   ├── test_features.py
│   └── test_suspicion.py                     (synthetic monotonicity fixtures)
├── docs/
│   ├── methodology.md                        (defends scoring choices, reflection answers)
│   ├── q4_study_guide.md                     (my study notes for Q4)
│   ├── q5_observation_brief.md               (my study notes for Q5)
│   └── submission_checklist.md
└── outputs/
    ├── answers_kutlu.csv
    ├── suspicion_scores.csv
    └── report.html
```
