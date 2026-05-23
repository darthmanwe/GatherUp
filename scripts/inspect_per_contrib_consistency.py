"""Check whether per-contributor signals are meaningful or purely random.

If timestamps, CIDs and templates assigned to a contributor are drawn
independently of each other, then in-dataset behavioural features collapse
to noise + counting. We need to know this before claiming the model finds
real patterns.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from review_integrity.io import load_dataset


def main() -> None:
    df = load_dataset(ROOT / "data" / "google_review_screener_data.csv")

    n_rows_per_contrib = df.groupby("contributorId").size()
    print("Rows per contributor distribution:")
    print(n_rows_per_contrib.value_counts().sort_index())
    print()

    # For contributors with >= 4 rows, look at the variance of their CID assignments
    # and timestamp spreads.
    busy = n_rows_per_contrib[n_rows_per_contrib >= 4].index
    print(f"Contributors with >=4 entries in our 10-CID sample: {len(busy)}")

    spreads = []
    for cid in busy:
        sub = df[df["contributorId"] == cid]
        ts = sub["reviewCreated"].dropna().sort_values()
        if len(ts) < 2:
            continue
        spread_days = (ts.max() - ts.min()).total_seconds() / 86400
        spreads.append(spread_days)
    spreads = pd.Series(spreads)
    print(f"\nTimestamp spread (days) across rows for >=4-row contributors:")
    print(f"  min={spreads.min():.0f}  median={spreads.median():.0f}  max={spreads.max():.0f}")
    print(f"  share >=180 days: {(spreads >= 180).mean():.2f}")
    print("  -> if median is ~600+ days, timestamps were spread evenly across the data window")
    print("  -> which is consistent with random independent date assignment.")

    print("\n  Same check: distinct CIDs per contributor (for >=4-row contribs):")
    distinct_cids = df[df["contributorId"].isin(busy)].groupby("contributorId")["cid"].nunique()
    print(f"  min={distinct_cids.min()}  median={distinct_cids.median():.0f}  max={distinct_cids.max()}")
    print(f"  share at >=4 distinct CIDs: {(distinct_cids >= 4).mean():.2f}")

    # is the same template ever repeated by the SAME contributor on the SAME CID?
    dup_rows = (
        df.dropna(subset=["review"])
        .groupby(["contributorId", "cid", "review"])
        .size()
        .reset_index(name="n")
    )
    contrib_cid_template_dup = dup_rows[dup_rows["n"] > 1]
    print(f"\n(contributor, cid, template) tuples that occur more than once: "
          f"{len(contrib_cid_template_dup)}")

    # Rating-only entries: what's the rating distribution?
    rating_only = df[df["review"].isna()]
    print(f"\nRating-only rows: {len(rating_only)}")
    print("Rating-only distribution:")
    print(rating_only["rating"].value_counts().sort_index())

    print("\nText-review rating distribution:")
    text = df[df["review"].notna()]
    print(text["rating"].value_counts().sort_index())

    # Owner response coverage
    print(f"\nResponse text present on {df['response'].notna().sum()} of {len(df)} rows")
    print("  By rating (any response):")
    by_rating = df.assign(has_response=df["response"].notna()).groupby("rating")["has_response"].mean()
    print(by_rating)


if __name__ == "__main__":
    main()
