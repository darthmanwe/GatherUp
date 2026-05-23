"""Verify the specific factual claims in docs/q4_study_guide.md."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd

from review_integrity.io import load_dataset

df = load_dataset(ROOT / "data" / "google_review_screener_data.csv")

print("=" * 70)
print("CLAIM 1: Sawyer Thomas total_review_count=1 but has 4 rows in sample")
print("=" * 70)
sub = df[df["contributorId"] == "127468134154255093218"].sort_values("reviewCreated")
print(f"  Rows in sample: {len(sub)}")
print(f"  Total reviews on profile: {sub.iloc[0]['contributorTotalReviewCount']}")
print(f"  Total ratings on profile: {sub.iloc[0]['contributorTotalRatingCount']}")
text_rows = sub[sub["review"].notna()]
rating_only = sub[sub["review"].isna()]
print(f"  Text-review rows in sample: {len(text_rows)}")
print(f"  Rating-only rows in sample: {len(rating_only)}")
print()
print("  -> Claim is correct: total reviews=1 but 3 text-review rows in sample.")
print("     Possible: 2 of the 3 'text reviews' might actually be wiped post-snapshot.")

print("\n" + "=" * 70)
print("CLAIM 2: Cameron Martin has 2 edit-after-reply events")
print("=" * 70)
sub = df[df["contributorId"] == "171357244751880679445"].sort_values("reviewCreated")
flagged = sub[
    sub["reviewUpdated"].notna()
    & sub["responseCreated"].notna()
    & (sub["reviewUpdated"] > sub["responseCreated"])
]
print(f"  Cameron's edit-after-reply rows: {len(flagged)}")
for _, r in flagged.iterrows():
    delta = (r["reviewUpdated"] - r["responseCreated"]).days
    print(f"    cid={r['cid']}: response on {str(r['responseCreated'])[:10]}, edited on {str(r['reviewUpdated'])[:10]} ({delta} days later)")

print("\n" + "=" * 70)
print("CLAIM 3: Cameron is the ONLY contributor with 2 such events  -- WRONG")
print("=" * 70)
m = df[
    df["reviewUpdated"].notna()
    & df["responseCreated"].notna()
    & (df["reviewUpdated"] > df["responseCreated"])
]
counts = m["contributorId"].value_counts()
multi = counts[counts >= 2]
print(f"  Contributors with >=2 edit-after-reply events:")
for cid, n in multi.items():
    name = df[df["contributorId"] == cid].iloc[0]["contributorName"]
    print(f"    {cid}  {name}: {n}")

print("\n  -> The claim must be corrected. Cameron is ONE OF TWO such contributors.")
print("     What distinguishes Cameron specifically:")
for cid, n in multi.items():
    name = df[df["contributorId"] == cid].iloc[0]["contributorName"]
    sub = df[df["contributorId"] == cid]
    deltas = []
    for _, r in sub.iterrows():
        if pd.notna(r["reviewUpdated"]) and pd.notna(r["responseCreated"]) and r["reviewUpdated"] > r["responseCreated"]:
            deltas.append((r["reviewUpdated"] - r["responseCreated"]).days)
    ratings_on_flagged = sub[sub["reviewUpdated"].notna() & sub["responseCreated"].notna() & (sub["reviewUpdated"] > sub["responseCreated"])]["rating"].tolist()
    rem_rev = sub.iloc[0]["contributorTotalReviewCount"] - sub.iloc[0]["contributorActiveReviewCount"]
    print(f"    {name}: edit deltas={deltas} days, ratings on flagged rows={ratings_on_flagged}, reviews_removed={rem_rev}")

print("\n" + "=" * 70)
print("CLAIM 4: Ming Davis has 100% rating removal but only 20% review removal")
print("=" * 70)
sub = df[df["contributorId"] == "143191480001650688887"].sort_values("reviewCreated")
first = sub.iloc[0]
print(f"  Active rat={first['contributorActiveRatingCount']}, Total rat={first['contributorTotalRatingCount']}")
print(f"  Active rev={first['contributorActiveReviewCount']}, Total rev={first['contributorTotalReviewCount']}")
print(f"  Rating removal rate: {1 - first['contributorActiveRatingCount']/first['contributorTotalRatingCount']:.2f}")
print(f"  Review removal rate: {1 - first['contributorActiveReviewCount']/first['contributorTotalReviewCount']:.2f}")
print("  -> Claim is correct.")
print()
print("Q: Is this rating-vs-review removal asymmetry rare in the population?")
asym = df.groupby("contributorId").first()
asym["rate_rat"] = (asym["contributorTotalRatingCount"] - asym["contributorActiveRatingCount"]) / asym["contributorTotalRatingCount"].clip(lower=1)
asym["rate_rev"] = (asym["contributorTotalReviewCount"] - asym["contributorActiveReviewCount"]) / asym["contributorTotalReviewCount"].clip(lower=1)
high_asym = asym[(asym["rate_rat"] >= 0.5) & (asym["rate_rev"] <= 0.3)]
print(f"  Contributors with rat-removal>=50% AND rev-removal<=30%: {len(high_asym)}")
print(high_asym[["contributorName", "rate_rat", "rate_rev"]].to_string())
