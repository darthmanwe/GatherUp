"""Definitive row-by-row dump for Sawyer Thomas."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from review_integrity.io import load_dataset

df = load_dataset(ROOT / "data" / "google_review_screener_data.csv")
sub = df[df["contributorId"] == "127468134154255093218"].sort_values("reviewCreated").reset_index(drop=True)
for i, r in sub.iterrows():
    text_present = pd.notna(r["review"])
    text_preview = str(r["review"])[:100] if text_present else "<rating-only>"
    print(f"Row {i}: cid={r['cid']} created={str(r['reviewCreated'])[:10]} rating={r['rating']} text={text_present} preview={text_preview!r}")
