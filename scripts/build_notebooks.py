"""Generate the four deliverable notebooks via nbformat.

Notebooks are kept deliberately code-heavy and prose-light. Section titles
only; rationale and discussion live in docs/methodology.md,
docs/q4_study_guide.md, and docs/q5_observation_brief.md. Re-run this script
any time the notebook structure changes.
"""

from __future__ import annotations

from pathlib import Path

import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]
NB_DIR = ROOT / "notebooks"
NB_DIR.mkdir(exist_ok=True)


def make_notebook(path: Path, cells: list[nbf.NotebookNode]) -> None:
    nb = nbf.v4.new_notebook()
    nb.cells = cells
    nb.metadata.kernelspec = {"name": "python3", "display_name": "Python 3"}
    nb.metadata.language_info = {"name": "python"}
    nbf.write(nb, path)


def md(text: str) -> nbf.NotebookNode:
    return nbf.v4.new_markdown_cell(text)


def code(text: str) -> nbf.NotebookNode:
    return nbf.v4.new_code_cell(text)


# ---------------------------------------------------------------------------
# 01 - exploration
# ---------------------------------------------------------------------------
nb01 = [
    md("# 01 - Exploration"),
    code(
        """from pathlib import Path
import sys
ROOT = Path.cwd().parent
sys.path.insert(0, str(ROOT / 'src'))

import pandas as pd
import numpy as np

from review_integrity.io import load_dataset, assert_dataset_invariants

DATA = ROOT / 'data' / 'google_review_screener_data.csv'
df = load_dataset(DATA)
df.head(3)"""
    ),
    md("## Schema and invariants"),
    code("diagnostics = assert_dataset_invariants(df)\ndiagnostics"),
    md("## Dtypes"),
    code("df.dtypes"),
    md("## CID and contributor coverage"),
    code(
        """print('Rows per CID:')
print(df.groupby('cid').size().rename('rows'))
print()
print('Rows per contributor (distribution):')
print(df.groupby('contributorId').size().value_counts().sort_index().rename('n_contributors'))"""
    ),
    md("## Rating distribution"),
    code(
        """text = df[df['review'].notna()]
rating_only = df[df['review'].isna()]
print('Text reviews rating distribution:')
print(text['rating'].value_counts().sort_index())
print()
print('Rating-only rows rating distribution:')
print(rating_only['rating'].value_counts().sort_index())"""
    ),
    md("## Removal headcounts"),
    code(
        """print('Distinct contributors with any rating removed:', df.loc[df['contributorTotalRatingCount']>df['contributorActiveRatingCount'], 'contributorId'].nunique())
print('Distinct contributors with any review removed:', df.loc[df['contributorTotalReviewCount']>df['contributorActiveReviewCount'], 'contributorId'].nunique())"""
    ),
]
make_notebook(NB_DIR / "01_exploration.ipynb", nb01)

# ---------------------------------------------------------------------------
# 02 - Q1 to Q3
# ---------------------------------------------------------------------------
nb02 = [
    md("# 02 - Q1, Q2, Q3"),
    code(
        """from pathlib import Path
import sys
ROOT = Path.cwd().parent
sys.path.insert(0, str(ROOT / 'src'))

import pandas as pd
from review_integrity.io import load_dataset
from review_integrity.questions import (
    q1_per_cid,
    q2_non_english,
    q3_updates_and_longest_gap,
    build_answers_csv,
)

df = load_dataset(ROOT / 'data' / 'google_review_screener_data.csv')"""
    ),
    md("## Q1"),
    code("q1 = q1_per_cid(df)\nq1"),
    md("## Q2"),
    code(
        """q2 = q2_non_english(df)
print('total non-English:', q2.total_non_english)
print('total text reviews:', q2.total_text_reviews)
print('by language:')
for lang, n in q2.by_language.items():
    print(f'  {lang}: {n}')"""
    ),
    md("## Q3"),
    code(
        """q3 = q3_updates_and_longest_gap(df)
print('updated count:', q3.updated_count)
print('longest gap (days):', round(q3.longest_gap_days, 4))
print('reviewId:', q3.longest_review_id)
print('cid:', q3.longest_cid)
print('contributorName:', q3.longest_contributor_name)
print('created:', q3.longest_review_created)
print('updated:', q3.longest_review_updated)"""
    ),
    md("## Write the answers CSV"),
    code(
        """out_path = ROOT / 'outputs' / 'answers_kutlu.csv'
filled = build_answers_csv(df, ROOT / 'answers_template.csv', out_path)
print(f'Wrote {out_path}')
filled"""
    ),
]
make_notebook(NB_DIR / "02_q1_to_q3.ipynb", nb02)

# ---------------------------------------------------------------------------
# 03 - Q4 suspicion model
# ---------------------------------------------------------------------------
nb03 = [
    md("# 03 - Q4 Suspicion Scoring"),
    code(
        """from pathlib import Path
import sys
ROOT = Path.cwd().parent
sys.path.insert(0, str(ROOT / 'src'))

import pandas as pd
import numpy as np

from review_integrity.io import load_dataset
from review_integrity.features import build_contributor_features, SCORING_FEATURES
from review_integrity.suspicion import (
    DEFAULT_FEATURE_SPEC,
    SYNTHETIC_AWARE_FEATURE_SPEC,
    PRODUCTION_FEATURE_SPEC,
    score_contributors,
    correlation_audit,
    sensitivity_analysis,
    unsupervised_baseline_overlap,
)

pd.set_option('display.width', 220)
pd.set_option('display.max_colwidth', 80)

df = load_dataset(ROOT / 'data' / 'google_review_screener_data.csv')
features = build_contributor_features(df)
features.shape"""
    ),
    md("## Feature spec in use"),
    code(
        """spec_table = pd.DataFrame(
    [(name, dir_, w) for name, (dir_, w) in SYNTHETIC_AWARE_FEATURE_SPEC.items()],
    columns=['feature', 'direction', 'weight'],
)
spec_table"""
    ),
    md("## Score the population"),
    code(
        """result = score_contributors(features, SYNTHETIC_AWARE_FEATURE_SPEC)

scored = features.copy()
scored['raw_score'] = result.raw_scores
scored['percentile'] = result.percentile_scores
scored['tier'] = result.tiers
scored = scored.sort_values('percentile', ascending=False)
scored['tier'].value_counts()"""
    ),
    md("## Top 12 contributors"),
    code(
        """cols = ['contributorName','percentile','tier','rating_removal_rate','review_removal_rate',
        'level_minus_expected','extreme_rating_share','rating_variance','edit_after_owner_reply',
        'total_activity']
scored[cols].head(12)"""
    ),
    md("## Pairwise correlation audit"),
    code("correlation_audit(result.percentile_matrix, threshold=0.5)"),
    md("## Unsupervised baselines"),
    code("baseline = unsupervised_baseline_overlap(features, top_k=10)\nbaseline"),
    md("## Sensitivity analysis"),
    code(
        """sens = sensitivity_analysis(features, SYNTHETIC_AWARE_FEATURE_SPEC, top_k=3, perturbation=0.5)
sens"""
    ),
    md("## Production-spec comparison"),
    code(
        """prod = score_contributors(features, PRODUCTION_FEATURE_SPEC)
prod_scored = features.copy()
prod_scored['percentile'] = prod.percentile_scores
prod_scored['tier'] = prod.tiers
prod_scored = prod_scored.sort_values('percentile', ascending=False)

print('Synthetic-aware top-5:')
print(scored[['contributorName','percentile','tier']].head(5).to_string())
print()
print('Production-spec top-5:')
print(prod_scored[['contributorName','percentile','tier']].head(5).to_string())"""
    ),
    md("## Row-level evidence for the three picks"),
    code(
        """picks = ['127468134154255093218', '171357244751880679445', '143191480001650688887']

for cid in picks:
    sub = df[df['contributorId'] == cid].sort_values('reviewCreated')
    first = sub.iloc[0]
    print('=' * 100)
    print(f"{first['contributorName']}  contributorId={cid}")
    print(f"  Level={int(first['contributorLevel'])} Points={int(first['contributorPoints'])}")
    print(f"  Active rev/rat={int(first['contributorActiveReviewCount'])}/{int(first['contributorActiveRatingCount'])}  Total rev/rat={int(first['contributorTotalReviewCount'])}/{int(first['contributorTotalRatingCount'])}")
    print(f"  Rows in sample: {len(sub)} across {sub['cid'].nunique()} CIDs")
    for _, r in sub.iterrows():
        review_preview = (str(r['review']) if pd.notna(r['review']) else '<rating-only>')[:70]
        upd = str(r['reviewUpdated'])[:19] if pd.notna(r['reviewUpdated']) else ''
        resp = str(r['responseCreated'])[:19] if pd.notna(r['responseCreated']) else ''
        print(f"   cid={str(r['cid'])[:18]} created={str(r['reviewCreated'])[:19]} upd={upd:<19} {int(r['rating'])}* photos={r['hasPhotos']} resp@{resp:<19} {review_preview}")
    print()"""
    ),
    md("## Edit-after-reply population context"),
    code(
        """m = df[df['reviewUpdated'].notna() & df['responseCreated'].notna() & (df['reviewUpdated'] > df['responseCreated'])].copy()
m['delay_days'] = (m['reviewUpdated'] - m['responseCreated']).dt.days
per_contrib = m.groupby('contributorId').agg(events=('cid','size'), max_delay=('delay_days','max')).sort_values(['events','max_delay'], ascending=False)
per_contrib.head(10)"""
    ),
    md("## Rating-vs-review removal asymmetry cohort"),
    code(
        """asym = df.groupby('contributorId').first().copy()
asym['rate_rat'] = (asym['contributorTotalRatingCount'] - asym['contributorActiveRatingCount']) / asym['contributorTotalRatingCount'].clip(lower=1)
asym['rate_rev'] = (asym['contributorTotalReviewCount'] - asym['contributorActiveReviewCount']) / asym['contributorTotalReviewCount'].clip(lower=1)
high_asym = asym[(asym['rate_rat'] >= 0.5) & (asym['rate_rev'] <= 0.3)][['contributorName','rate_rat','rate_rev']]
high_asym"""
    ),
    md("## Rejected high-scoring candidates"),
    code(
        """rejected = ['153905579397435570896','125401388030276460013']
for cid in rejected:
    sub = df[df['contributorId'] == cid].sort_values('reviewCreated')
    first = sub.iloc[0]
    rem_rat = int(first['contributorTotalRatingCount']) - int(first['contributorActiveRatingCount'])
    rem_rev = int(first['contributorTotalReviewCount']) - int(first['contributorActiveReviewCount'])
    print(f"{first['contributorName']}  rows={len(sub)}  ratings removed={rem_rat}/{int(first['contributorTotalRatingCount'])}  reviews removed={rem_rev}/{int(first['contributorTotalReviewCount'])}")"""
    ),
]
make_notebook(NB_DIR / "03_q4_suspicion.ipynb", nb03)

# ---------------------------------------------------------------------------
# 04 - Q5 observation
# ---------------------------------------------------------------------------
nb04 = [
    md("# 04 - Q5 Observation"),
    code(
        """from pathlib import Path
import sys
ROOT = Path.cwd().parent
sys.path.insert(0, str(ROOT / 'src'))

from collections import Counter
import pandas as pd
import numpy as np

from review_integrity.io import load_dataset

df = load_dataset(ROOT / 'data' / 'google_review_screener_data.csv')
text = df.dropna(subset=['review']).copy()
print(f'Text reviews: {len(text)}')
print(f'Distinct review strings: {text[\"review\"].nunique()}')"""
    ),
    md("## Template reuse counts"),
    code(
        """c = Counter(text['review'].tolist())
print('Top-10 most-repeated review strings:')
for s, n in c.most_common(10):
    print(f'  {n}x : {s[:110]}')"""
    ),
    md("## Ratings within each template"),
    code(
        """negative_prefixes = ['Wait time was unacceptable','Terrible experience from start','Genuinely disappointed','Okay experience but overpriced','Fair warning']
positive_prefixes = ['Great service overall','Fantastic atmosphere','Top-tier experience','They went above and beyond','Manager personally']

print('NEGATIVE-sentiment templates:')
for p in negative_prefixes:
    sub = text[text['review'].str.startswith(p, na=False)]
    if sub.empty: continue
    ratings = sub['rating'].value_counts().sort_index().to_dict()
    print(f'  n={len(sub):3d}  ratings={ratings}  prefix={p!r}')

print()
print('POSITIVE-sentiment templates:')
for p in positive_prefixes:
    sub = text[text['review'].str.startswith(p, na=False)]
    if sub.empty: continue
    ratings = sub['rating'].value_counts().sort_index().to_dict()
    print(f'  n={len(sub):3d}  ratings={ratings}  prefix={p!r}')"""
    ),
    md("## Languages per template"),
    code(
        """lang_per_template = text.groupby('review')['reviewLanguage'].nunique()
print(f'min={lang_per_template.min()}, median={lang_per_template.median():.0f}, max={lang_per_template.max()}')"""
    ),
    md("## CID and timestamp spread per busy contributor"),
    code(
        """busy = df.groupby('contributorId').size()
busy = busy[busy >= 4].index
distinct_cids = df[df['contributorId'].isin(busy)].groupby('contributorId')['cid'].nunique()
print(f'Contributors with >=4 rows: n={len(busy)}')
print(f'  distinct CIDs: min={distinct_cids.min()}, median={distinct_cids.median():.0f}, max={distinct_cids.max()}')

spreads = []
for cid in busy:
    ts = df.loc[df['contributorId']==cid, 'reviewCreated'].dropna().sort_values()
    if len(ts) >= 2:
        spreads.append((ts.max()-ts.min()).total_seconds()/86400)
spreads = pd.Series(spreads)
print(f'  timestamp spread (days): min={spreads.min():.0f}, median={spreads.median():.0f}, max={spreads.max():.0f}')"""
    ),
    md("## Rating-text mismatch counts"),
    code(
        """from review_integrity.sentiment_check import flag_mismatches
flagged = flag_mismatches(df)
print(f'Mismatched rows: {len(flagged)} of {len(df.dropna(subset=[\"review\"]))}')
print(flagged['mismatch_direction'].value_counts())"""
    ),
]
make_notebook(NB_DIR / "04_q5_observation.ipynb", nb04)

print("Wrote all four notebooks")
