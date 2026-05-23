"""Smoke tests for the feature engineering layer.

Coverage goal: catch shape regressions, missing-value handling, and obvious
unit-of-measurement bugs. We do not pin the exact numeric values of features
because they can legitimately shift if the duplicate-detection threshold or
sentiment keyword list is tuned.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from review_integrity.io import load_dataset
from review_integrity.features import (
    SCORING_FEATURES,
    build_contributor_features,
    expected_level,
)

DATA = Path(__file__).resolve().parents[1] / "data" / "google_review_screener_data.csv"


@pytest.fixture(scope="module")
def feats():
    df = load_dataset(DATA)
    return build_contributor_features(df)


def test_one_row_per_contributor(feats):
    assert feats.index.is_unique
    assert len(feats) == 120


def test_all_scoring_features_present(feats):
    missing = [f for f in SCORING_FEATURES if f not in feats.columns]
    assert not missing, f"Missing scoring features: {missing}"


def test_no_infs_or_unexpected_nans(feats):
    for col in SCORING_FEATURES:
        s = feats[col]
        assert not np.isinf(s.to_numpy(dtype=float)).any(), f"{col} has inf"
        if col != "interpost_interval_cv":
            assert s.notna().all(), f"Unexpected NaNs in {col}"


def test_rates_in_unit_interval(feats):
    for col in ("rating_removal_rate", "review_removal_rate", "extreme_rating_share", "rating_only_share", "photo_share"):
        s = feats[col]
        assert (s >= 0).all() and (s <= 1).all(), f"{col} out of [0,1]"


def test_counts_non_negative(feats):
    for col in (
        "cid_count",
        "same_cid_repeat_count",
        "duplicate_pair_count",
        "sentiment_mismatch_count",
        "posting_burst_24h",
        "edit_after_owner_reply",
        "language_diversity",
    ):
        assert (feats[col] >= 0).all(), f"{col} has negative values"


def test_cid_count_bounded_by_dataset_universe(feats):
    assert (feats["cid_count"] <= 10).all()
    assert (feats["cid_count"] >= 1).all()


def test_expected_level_monotone():
    points_grid = [0, 14, 15, 74, 75, 250, 500, 1500, 5000, 15000, 50000, 100000, 200000]
    levels = [expected_level(p) for p in points_grid]
    assert levels == sorted(levels), f"expected_level not monotone: {levels}"


def test_expected_level_thresholds():
    assert expected_level(0) == 1
    assert expected_level(14) == 1
    assert expected_level(15) == 2
    assert expected_level(75) == 3
    assert expected_level(250) == 4
    assert expected_level(500) == 5
    assert expected_level(100000) == 10
