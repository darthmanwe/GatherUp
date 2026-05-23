"""Near-duplicate review detection via shingled Jaccard similarity.

We use word-level 5-shingles (sequences of 5 consecutive tokens) which is the
standard cheap-but-robust trick for catching paraphrased or copy-pasted text.
Jaccard on shingle sets is symmetric and bounded in [0, 1] which makes
thresholding straightforward.

For a 375-review corpus the O(N^2) comparison is fine (70k pairs).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

import pandas as pd

from . import schema as S

_TOKEN_RE = re.compile(r"[a-zA-Z0-9']+")


def _tokenise(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


def _shingles(tokens: list[str], k: int = 5) -> frozenset[tuple[str, ...]]:
    if len(tokens) < k:
        return frozenset({tuple(tokens)}) if tokens else frozenset()
    return frozenset(tuple(tokens[i : i + k]) for i in range(len(tokens) - k + 1))


def _jaccard(a: frozenset, b: frozenset) -> float:
    if not a or not b:
        return 0.0
    inter = len(a & b)
    union = len(a | b)
    return inter / union if union else 0.0


@dataclass(frozen=True)
class DuplicatePair:
    review_id_a: str
    review_id_b: str
    contributor_id_a: str
    contributor_id_b: str
    jaccard: float


def find_near_duplicates(
    df: pd.DataFrame,
    *,
    shingle_size: int = 5,
    threshold: float = 0.5,
) -> list[DuplicatePair]:
    """Return all (a, b) review pairs with Jaccard >= threshold.

    The default threshold of 0.5 is intentionally permissive because we want a
    signal, not a verdict; downstream code converts the pairwise list into a
    per-contributor count and that count is then ranked across the population.
    """
    text_rows = df[df[S.REVIEW].notna()][[S.REVIEW_ID, S.CONTRIBUTOR_ID, S.REVIEW]].copy()
    text_rows = text_rows.reset_index(drop=True)
    shingles = [_shingles(_tokenise(t), k=shingle_size) for t in text_rows[S.REVIEW]]

    pairs: list[DuplicatePair] = []
    n = len(text_rows)
    for i in range(n):
        if not shingles[i]:
            continue
        for j in range(i + 1, n):
            if not shingles[j]:
                continue
            sim = _jaccard(shingles[i], shingles[j])
            if sim >= threshold:
                pairs.append(
                    DuplicatePair(
                        review_id_a=str(text_rows.iloc[i][S.REVIEW_ID]),
                        review_id_b=str(text_rows.iloc[j][S.REVIEW_ID]),
                        contributor_id_a=str(text_rows.iloc[i][S.CONTRIBUTOR_ID]),
                        contributor_id_b=str(text_rows.iloc[j][S.CONTRIBUTOR_ID]),
                        jaccard=sim,
                    )
                )
    return pairs


def per_contributor_duplicate_count(
    pairs: list[DuplicatePair],
    contributor_ids: pd.Series,
) -> pd.Series:
    """Count, for each contributor, how many near-duplicate review-pairs they sit in.

    A contributor whose review pairs with N other reviews scores N. Self-pairs
    (where the same contributor wrote both reviews) are counted because
    self-recycling is also a signal.
    """
    counts: dict[str, int] = {cid: 0 for cid in contributor_ids.unique()}
    for p in pairs:
        counts[p.contributor_id_a] = counts.get(p.contributor_id_a, 0) + 1
        counts[p.contributor_id_b] = counts.get(p.contributor_id_b, 0) + 1
    return pd.Series(counts, name="duplicate_pair_count").astype(int)
