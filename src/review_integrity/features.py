"""Per-contributor feature engineering for the suspicion model.

The output is a DataFrame indexed by ``contributorId`` with one row per
contributor and approximately 15 numeric feature columns. Each feature is
documented inline with the behaviour it tries to capture so a reviewer can
audit the choices without reading the rest of the package.

A feature being "high" does not mean the contributor is bad. The features are
inputs to a downstream rank-percentile scorer; the score is the verdict and
the features are evidence.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import schema as S
from .sentiment_check import per_contributor_mismatch_count
from .text_similarity import find_near_duplicates, per_contributor_duplicate_count


# Local Guides published point->level thresholds (as of 2024-2025).
# Sources: https://support.google.com/maps/answer/6225851
# Used to detect contributors whose published level disagrees with their
# points - either profile-tampering, a stale scrape, or an account-merge
# artifact, all worth flagging.
LEVEL_THRESHOLDS = [
    (1, 0),
    (2, 15),
    (3, 75),
    (4, 250),
    (5, 500),
    (6, 1500),
    (7, 5000),
    (8, 15000),
    (9, 50000),
    (10, 100000),
]


def expected_level(points: float | int) -> int:
    """Return the Local Guides level Google's table assigns to ``points``."""
    if pd.isna(points):
        return 0
    level = 1
    for threshold_level, threshold_points in LEVEL_THRESHOLDS:
        if points >= threshold_points:
            level = threshold_level
        else:
            break
    return level


def _interpost_interval_cv(timestamps: pd.Series) -> float:
    """Coefficient of variation of inter-post intervals for one contributor.

    Bots and farms often post at suspiciously regular cadence; their CV is low.
    Returns NaN if fewer than 3 posts (too short to estimate dispersion).
    """
    sorted_ts = timestamps.dropna().sort_values()
    if len(sorted_ts) < 3:
        return np.nan
    intervals = sorted_ts.diff().dropna().dt.total_seconds()
    if intervals.mean() == 0:
        return 0.0
    return float(intervals.std() / intervals.mean())


def _posting_burst_24h(timestamps: pd.Series) -> int:
    """Maximum number of posts in any rolling 24-hour window for this contributor."""
    sorted_ts = timestamps.dropna().sort_values().reset_index(drop=True)
    if sorted_ts.empty:
        return 0
    best = 1
    left = 0
    window = pd.Timedelta(hours=24)
    for right in range(len(sorted_ts)):
        while sorted_ts.iloc[right] - sorted_ts.iloc[left] > window:
            left += 1
        best = max(best, right - left + 1)
    return int(best)


def build_contributor_features(df: pd.DataFrame) -> pd.DataFrame:
    """Build the per-contributor feature matrix."""
    out_rows: list[dict] = []

    duplicate_pairs = find_near_duplicates(df, shingle_size=5, threshold=0.5)
    dup_counts = per_contributor_duplicate_count(
        duplicate_pairs, df[S.CONTRIBUTOR_ID]
    )
    sentiment_counts = per_contributor_mismatch_count(df)

    grouped = df.groupby(S.CONTRIBUTOR_ID, sort=False)
    for contributor_id, group in grouped:
        first = group.iloc[0]

        total_review = int(first[S.CONTRIB_TOTAL_REVIEW_COUNT])
        active_review = int(first[S.CONTRIB_ACTIVE_REVIEW_COUNT])
        total_rating = int(first[S.CONTRIB_TOTAL_RATING_COUNT])
        active_rating = int(first[S.CONTRIB_ACTIVE_RATING_COUNT])
        total_activity = total_review + total_rating
        points = int(first[S.CONTRIBUTOR_POINTS])
        level = int(first[S.CONTRIBUTOR_LEVEL])

        ratings = group[S.RATING].dropna()
        text_rows = group[group[S.REVIEW].notna()]
        rating_only_rows = group[group[S.REVIEW].isna()]

        review_lengths = text_rows[S.REVIEW].str.len()
        edit_after_reply = (
            group.dropna(subset=[S.REVIEW_UPDATED, S.RESPONSE_CREATED]).pipe(
                lambda d: (d[S.REVIEW_UPDATED] > d[S.RESPONSE_CREATED]).sum()
            )
        )

        timestamps = group[S.REVIEW_CREATED]

        n_dataset_rows = len(group)

        out_rows.append(
            {
                "contributorId": str(contributor_id),
                "contributorName": str(first[S.CONTRIBUTOR_NAME]),
                # --- prior signals (profile-level, global to Google) ---
                "rating_removal_rate": (
                    (total_rating - active_rating) / total_rating if total_rating else 0.0
                ),
                "review_removal_rate": (
                    (total_review - active_review) / total_review if total_review else 0.0
                ),
                "total_activity": total_activity,
                "points_per_action": points / total_activity if total_activity else 0.0,
                "level_minus_expected": level - expected_level(points),
                # --- evidence signals (in this 10-CID dataset) ---
                "cid_count": int(group[S.CID].nunique()),
                "same_cid_repeat_count": int(n_dataset_rows - group[S.CID].nunique()),
                "n_dataset_rows": n_dataset_rows,
                "rating_variance": float(ratings.var(ddof=0)) if len(ratings) >= 2 else 0.0,
                "extreme_rating_share": (
                    float(((ratings == 1) | (ratings == 5)).sum() / len(ratings))
                    if len(ratings)
                    else 0.0
                ),
                "rating_only_share": (
                    len(rating_only_rows) / n_dataset_rows if n_dataset_rows else 0.0
                ),
                "mean_review_chars": float(review_lengths.mean()) if len(review_lengths) else 0.0,
                "length_variance": (
                    float(review_lengths.var(ddof=0)) if len(review_lengths) >= 2 else 0.0
                ),
                "duplicate_pair_count": int(dup_counts.get(str(contributor_id), 0)),
                "sentiment_mismatch_count": int(sentiment_counts.get(str(contributor_id), 0)),
                "posting_burst_24h": _posting_burst_24h(timestamps),
                "interpost_interval_cv": _interpost_interval_cv(timestamps),
                "language_diversity": int(
                    text_rows[S.REVIEW_LANGUAGE].dropna().nunique()
                ),
                "edit_after_owner_reply": int(edit_after_reply),
                "photo_share": float(group[S.HAS_PHOTOS].sum() / n_dataset_rows)
                if n_dataset_rows
                else 0.0,
            }
        )

    feats = pd.DataFrame(out_rows).set_index("contributorId")
    return feats


PRIOR_FEATURES = (
    "rating_removal_rate",
    "review_removal_rate",
    "level_minus_expected",
)

EVIDENCE_FEATURES = (
    "cid_count",
    "same_cid_repeat_count",
    "rating_variance",
    "extreme_rating_share",
    "rating_only_share",
    "duplicate_pair_count",
    "sentiment_mismatch_count",
    "posting_burst_24h",
    "interpost_interval_cv",
    "language_diversity",
    "edit_after_owner_reply",
)

SCORING_FEATURES = PRIOR_FEATURES + EVIDENCE_FEATURES
