"""Dump full row-level evidence for the top suspicion-percentile contributors.

This supports the 'blind qualitative re-read' step from the plan: read every
row a candidate produced, write a one-paragraph impression, override the model
when qualitative disagrees.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from review_integrity.io import load_dataset

pd.set_option("display.width", 220)
pd.set_option("display.max_colwidth", 90)


def main() -> None:
    df = load_dataset(ROOT / "data" / "google_review_screener_data.csv")
    scores = pd.read_csv(ROOT / "outputs" / "suspicion_scores.csv", dtype={"contributorId": str})

    top = scores.head(10)
    for _, row in top.iterrows():
        cid = row["contributorId"]
        name = row["contributorName"]
        pct = row["percentile"]
        tier = row["tier"]
        sub = df[df["contributorId"] == cid].sort_values("reviewCreated")
        print("=" * 100)
        print(f"{name}  {cid}  percentile={pct:.3f}  tier={tier}")
        print(
            f"  ProfileLevel={int(sub.iloc[0]['contributorLevel'])} "
            f"Points={int(sub.iloc[0]['contributorPoints'])}  "
            f"Active rev/rat={int(sub.iloc[0]['contributorActiveReviewCount'])}/"
            f"{int(sub.iloc[0]['contributorActiveRatingCount'])}  "
            f"Total rev/rat={int(sub.iloc[0]['contributorTotalReviewCount'])}/"
            f"{int(sub.iloc[0]['contributorTotalRatingCount'])}"
        )
        print(f"  Rows in our 10-CID sample: {len(sub)} across {sub['cid'].nunique()} CIDs")
        cols = ["cid", "reviewCreated", "reviewUpdated", "rating", "hasPhotos", "review", "responseCreated"]
        present = [c for c in cols if c in sub.columns]
        for _, r in sub[present].iterrows():
            review_preview = (str(r.get("review", "")) or "")[:80]
            updated = r.get("reviewUpdated", "")
            updated_str = str(updated)[:19] if pd.notna(updated) else ""
            resp = r.get("responseCreated", "")
            resp_str = str(resp)[:19] if pd.notna(resp) else ""
            print(
                f"   {str(r['cid'])[:18]} {str(r['reviewCreated'])[:19]} "
                f"upd={updated_str:<19} {int(r['rating'])}* photos={r['hasPhotos']} "
                f"resp@{resp_str:<19} {review_preview}"
            )
        print()


if __name__ == "__main__":
    main()
