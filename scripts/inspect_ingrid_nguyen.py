"""Inspect the second contributor that also has 2 edit-after-reply events."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd

from review_integrity.io import load_dataset

df = load_dataset(ROOT / "data" / "google_review_screener_data.csv")
cid_id = "122830134590818557719"
sub = df[df["contributorId"] == cid_id].sort_values("reviewCreated")
first = sub.iloc[0]
print(f"contributorId: {cid_id}")
print(f"Name: {first['contributorName']}")
print(f"Level: {first['contributorLevel']}, Points: {first['contributorPoints']}")
print(
    f"Active rev/rat: {first['contributorActiveReviewCount']}/{first['contributorActiveRatingCount']}, "
    f"Total rev/rat: {first['contributorTotalReviewCount']}/{first['contributorTotalRatingCount']}"
)
print(f"Rows in sample: {len(sub)}")
print()
cols = ["cid", "reviewCreated", "responseCreated", "reviewUpdated", "rating", "hasPhotos"]
print(sub[cols].to_string(index=False))
print()
scores = pd.read_csv(ROOT / "outputs" / "suspicion_scores.csv", dtype={"contributorId": str})
row = scores[scores["contributorId"] == cid_id].iloc[0]
print(f"Suspicion percentile: {row['percentile']:.3f}  tier: {row['tier']}")
print(f"Rating removal rate: {row['rating_removal_rate']:.3f}")
print(f"Review removal rate: {row['review_removal_rate']:.3f}")
