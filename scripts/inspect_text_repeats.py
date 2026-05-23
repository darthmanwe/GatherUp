"""Quantify how many review strings repeat across the dataset."""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from review_integrity.io import load_dataset


def main() -> None:
    df = load_dataset(ROOT / "data" / "google_review_screener_data.csv")
    text = df.dropna(subset=["review"])
    print(f"Total text reviews: {len(text)}")
    print(f"Distinct review strings: {text['review'].nunique()}")

    c = Counter(text["review"].tolist())

    print("\nTop-15 most-repeated review strings:")
    for s, n in c.most_common(15):
        print(f"  {n}x : {s[:140]}")

    repeated_texts = {s for s, n in c.items() if n > 1}
    rows_repeated = text[text["review"].isin(repeated_texts)]
    print(
        f"\nRows sharing text with >=1 other row: {len(rows_repeated)} of {len(text)}"
    )
    print(
        f"Distinct contributors involved: "
        f"{rows_repeated['contributorId'].nunique()} of {text['contributorId'].nunique()}"
    )

    print("\nDistribution of n_copies-of-same-text:")
    copy_counts = Counter(c.values())
    for n, m in sorted(copy_counts.items()):
        print(f"  {m} unique strings appear {n}x each")

    # Per-contributor "share of reviews that are duplicates of someone else"
    text_with_dup = text.copy()
    text_with_dup["is_repeat"] = text_with_dup["review"].isin(repeated_texts)
    share = (
        text_with_dup.groupby("contributorId")["is_repeat"].mean().sort_values(ascending=False)
    )
    print("\nTop-10 contributors by share of repeated review text:")
    for cid, sh in share.head(10).items():
        n = (text_with_dup["contributorId"] == cid).sum()
        name = text_with_dup.loc[text_with_dup["contributorId"] == cid, "contributorName"].iloc[0]
        print(f"  {cid[:18]:<18}  {name:<20}  {sh:.2f}  ({n} text reviews)")


if __name__ == "__main__":
    main()
