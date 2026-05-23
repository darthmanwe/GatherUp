"""Check whether ratings and other fields are independent of the review template.

If reviews are template-drawn and ratings appear random with respect to the
template's evident sentiment, then any rating-based or text-based suspicion
feature will be confounded by the data generation process.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from review_integrity.io import load_dataset


NEGATIVE_TEMPLATES = (
    "Wait time was unacceptable",
    "Terrible experience from start to finish",
    "Genuinely disappointed",
    "Okay experience but overpriced",
    "Fair warning to anyone",
)

POSITIVE_TEMPLATES = (
    "Great service overall",
    "Fantastic atmosphere",
    "Top-tier experience",
    "They went above and beyond",
    "Manager personally came over",
)


def main() -> None:
    df = load_dataset(ROOT / "data" / "google_review_screener_data.csv")
    text = df.dropna(subset=["review"]).copy()

    print("=" * 60)
    print("For each negative-sentiment template, distribution of ratings:")
    print("=" * 60)
    for prefix in NEGATIVE_TEMPLATES:
        subset = text[text["review"].str.startswith(prefix, na=False)]
        if subset.empty:
            continue
        counts = subset["rating"].value_counts().sort_index()
        print(f"\n  {prefix[:60]!r}  (n={len(subset)})")
        for r, n in counts.items():
            print(f"    {r}-star: {n}")

    print("\n" + "=" * 60)
    print("For each positive-sentiment template, distribution of ratings:")
    print("=" * 60)
    for prefix in POSITIVE_TEMPLATES:
        subset = text[text["review"].str.startswith(prefix, na=False)]
        if subset.empty:
            continue
        counts = subset["rating"].value_counts().sort_index()
        print(f"\n  {prefix[:60]!r}  (n={len(subset)})")
        for r, n in counts.items():
            print(f"    {r}-star: {n}")

    print("\n" + "=" * 60)
    print("Template -> CID assignment (is the same template used across multiple CIDs?):")
    print("=" * 60)
    template_per_cid = (
        text.groupby("review")["cid"].nunique().sort_values(ascending=False)
    )
    print(f"\nDistinct CIDs per unique template: min={template_per_cid.min()}, "
          f"median={template_per_cid.median()}, max={template_per_cid.max()}")
    print(f"Templates used across >=5 CIDs: {(template_per_cid >= 5).sum()} of {len(template_per_cid)}")

    print("\n" + "=" * 60)
    print("Same template assigned different languages? (would suggest random language tag)")
    print("=" * 60)
    template_per_lang = (
        text.groupby("review")["reviewLanguage"].nunique().sort_values(ascending=False)
    )
    print(f"Distinct languages per unique template: min={template_per_lang.min()}, "
          f"median={template_per_lang.median()}, max={template_per_lang.max()}")


if __name__ == "__main__":
    main()
