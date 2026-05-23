"""Ad-hoc inspection script: how aggressive is the duplicate detector?"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from review_integrity.io import load_dataset
from review_integrity.text_similarity import find_near_duplicates


def main() -> None:
    df = load_dataset(ROOT / "data" / "google_review_screener_data.csv")
    for thr in (0.5, 0.6, 0.7, 0.8, 0.9):
        pairs = find_near_duplicates(df, shingle_size=5, threshold=thr)
        print(f"Threshold {thr}: {len(pairs)} pairs")

    pairs = find_near_duplicates(df, shingle_size=5, threshold=0.5)
    print("\nLowest-Jaccard pairs at threshold 0.5:")
    pairs.sort(key=lambda p: p.jaccard)
    for p in pairs[:5]:
        a = df[df["reviewId"] == p.review_id_a].iloc[0]
        b = df[df["reviewId"] == p.review_id_b].iloc[0]
        print(f"  jaccard={p.jaccard:.3f}  same_contrib={p.contributor_id_a == p.contributor_id_b}")
        print(f"    A: {a['review'][:140]}")
        print(f"    B: {b['review'][:140]}")

    print("\nHighest-Jaccard pairs at threshold 0.5:")
    pairs.sort(key=lambda p: -p.jaccard)
    for p in pairs[:5]:
        a = df[df["reviewId"] == p.review_id_a].iloc[0]
        b = df[df["reviewId"] == p.review_id_b].iloc[0]
        print(f"  jaccard={p.jaccard:.3f}  same_contrib={p.contributor_id_a == p.contributor_id_b}")
        print(f"    A: {a['review'][:140]}")
        print(f"    B: {b['review'][:140]}")


if __name__ == "__main__":
    main()
