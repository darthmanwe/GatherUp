"""Tests for the suspicion scoring pipeline.

The most important property of the scorer is *monotonicity*: if contributor A
is dominated by contributor B on every feature in the suspicious direction,
A's score must be <= B's. This catches sign-flip bugs in the rank transform
that real-data tests would miss.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from review_integrity.features import SCORING_FEATURES
from review_integrity.suspicion import (
    DEFAULT_FEATURE_SPEC,
    PRODUCTION_FEATURE_SPEC,
    SYNTHETIC_AWARE_FEATURE_SPEC,
    rank_to_percentile,
    score_contributors,
    tier_label,
)


def _synthetic_features(n: int = 30, seed: int = 0) -> pd.DataFrame:
    """Construct a synthetic feature matrix with known dominance structure."""
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(n):
        row = {"contributorId": f"C{i:03d}", "contributorName": f"Synth {i}"}
        for feat in SCORING_FEATURES:
            row[feat] = float(rng.uniform(0, 1))
        rows.append(row)
    df = pd.DataFrame(rows).set_index("contributorId")

    df.loc["C_low"] = {f: 0.0 for f in SCORING_FEATURES} | {"contributorName": "low"}
    df.loc["C_high"] = {f: 1.0 for f in SCORING_FEATURES} | {"contributorName": "high"}

    df["rating_variance"] = 1.0 - df["rating_variance"]
    df["interpost_interval_cv"] = 1.0 - df["interpost_interval_cv"]
    df.loc["C_low", "rating_variance"] = 1.0
    df.loc["C_low", "interpost_interval_cv"] = 1.0
    df.loc["C_high", "rating_variance"] = 0.0
    df.loc["C_high", "interpost_interval_cv"] = 0.0
    return df


def test_dominance_implies_higher_score():
    feats = _synthetic_features()
    result = score_contributors(feats)
    assert result.raw_scores.loc["C_high"] == pytest.approx(result.raw_scores.max())
    assert result.raw_scores.loc["C_low"] == pytest.approx(result.raw_scores.min())


def test_percentile_in_unit_interval():
    feats = _synthetic_features()
    result = score_contributors(feats)
    assert (result.percentile_scores >= 0).all()
    assert (result.percentile_scores <= 1).all()


def test_tier_thresholds():
    assert tier_label(1.0) == "escalate"
    assert tier_label(0.995) == "escalate"
    assert tier_label(0.98) == "suppress_pending_review"
    assert tier_label(0.95) == "suppress_pending_review"
    assert tier_label(0.85) == "watch"
    assert tier_label(0.5) == "clear"


def test_rank_to_percentile_direction_high():
    s = pd.Series([0.0, 1.0, 2.0, 3.0])
    p = rank_to_percentile(s, direction="high")
    assert p.iloc[0] < p.iloc[-1]


def test_rank_to_percentile_direction_low():
    s = pd.Series([0.0, 1.0, 2.0, 3.0])
    p = rank_to_percentile(s, direction="low")
    assert p.iloc[0] > p.iloc[-1]


def test_rank_to_percentile_handles_all_nan():
    s = pd.Series([np.nan, np.nan, np.nan])
    p = rank_to_percentile(s, direction="high")
    assert (p == 0.5).all()


def test_production_spec_covers_all_scoring_features():
    declared = set(PRODUCTION_FEATURE_SPEC.keys())
    expected = set(SCORING_FEATURES)
    missing = expected - declared
    extra = declared - expected
    assert not missing, f"Production spec missing features: {missing}"
    assert not extra, f"Production spec has unknown features: {extra}"


def test_synthetic_aware_spec_is_subset_of_features():
    declared = set(SYNTHETIC_AWARE_FEATURE_SPEC.keys())
    expected = set(SCORING_FEATURES)
    extra = declared - expected
    assert not extra, f"Synthetic-aware spec has unknown features: {extra}"


def test_default_spec_is_synthetic_aware():
    assert DEFAULT_FEATURE_SPEC is SYNTHETIC_AWARE_FEATURE_SPEC
