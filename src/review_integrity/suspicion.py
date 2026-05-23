"""Suspicion scoring: rank transform -> weighted sum -> percentile calibration.

Why rank instead of z-score: at n=120 with the heavy-tailed features used
here (counts, removal rates, duplicate-pair counts), a single outlier can
dominate a z-score sum and produce an uninterpretable raw number. Ranking
each feature to a percentile in [0, 1] gives outlier-robust, comparable units
that a reviewer can read directly.

The final ``percentile`` column ranks contributors within the population so
"top 5%" is a population statement, not an absolute threshold.

The signal direction matters: for every feature we declare whether HIGH is
suspicious (most of them) or LOW is suspicious (e.g. ``interpost_interval_cv``,
where unnaturally regular cadence is the suspect signal, or
``rating_variance``, where always-5-stars is suspect). The transform flips
LOW-suspect features so the percentile is always "fraction of contributors
this looks more suspicious than".
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

import numpy as np
import pandas as pd

from .features import EVIDENCE_FEATURES, PRIOR_FEATURES, SCORING_FEATURES


# Two feature specs are exposed:
#
#   PRODUCTION_FEATURE_SPEC: the spec we would deploy against real Google data,
#       weighting in-dataset behavioural signals higher because they describe
#       observable behaviour rather than borrowed prior risk.
#
#   SYNTHETIC_AWARE_FEATURE_SPEC: the spec we actually use for THIS dataset.
#       Notebook 04 documents that the supplied screener data is template-drawn:
#       375 text reviews come from only 48 distinct strings, ratings appear
#       randomly assigned to templates, every busy contributor's CIDs and
#       timestamps spread uniformly over the available pool. Under that
#       generation process, text-similarity, sentiment-mismatch, posting-burst,
#       and language-diversity features collapse to artefacts of the sampler.
#       We downweight or zero them and lean on profile-level priors
#       (removal rates, level-vs-expected) which are NOT obviously synthesized.
#       This is the honest spec for this specific test data; methodology.md
#       defends both choices.
#
# DEFAULT_FEATURE_SPEC points at the synthetic-aware version because that's the
# spec the assignment is being run against.

PRODUCTION_FEATURE_SPEC: dict[str, tuple[Literal["high", "low"], float]] = {
    "rating_removal_rate": ("high", 1.0),
    "review_removal_rate": ("high", 1.0),
    "level_minus_expected": ("low", 0.5),
    "cid_count": ("high", 1.0),
    "same_cid_repeat_count": ("high", 1.0),
    "rating_variance": ("low", 1.0),
    "extreme_rating_share": ("high", 1.0),
    "rating_only_share": ("high", 0.5),
    "duplicate_pair_count": ("high", 2.0),
    "sentiment_mismatch_count": ("high", 1.5),
    "posting_burst_24h": ("high", 1.0),
    "interpost_interval_cv": ("low", 0.5),
    "language_diversity": ("high", 0.5),
    "edit_after_owner_reply": ("high", 1.5),
}

SYNTHETIC_AWARE_FEATURE_SPEC: dict[str, tuple[Literal["high", "low"], float]] = {
    # profile-level priors - the only signals not obviously synthesised
    "rating_removal_rate": ("high", 2.0),
    "review_removal_rate": ("high", 2.0),
    "level_minus_expected": ("low", 1.0),
    # in-dataset signals kept at low weight; act as weak cross-checks
    "extreme_rating_share": ("high", 0.5),
    "rating_variance": ("low", 0.5),
    "rating_only_share": ("high", 0.5),
    "edit_after_owner_reply": ("high", 1.0),
    # features that collapse to template/sampler artefacts on this dataset:
    #   duplicate_pair_count, sentiment_mismatch_count, posting_burst_24h,
    #   interpost_interval_cv, language_diversity, cid_count, same_cid_repeat_count
    # are intentionally excluded. See notebook 04 and methodology.md.
}

DEFAULT_FEATURE_SPEC = SYNTHETIC_AWARE_FEATURE_SPEC


def rank_to_percentile(values: pd.Series, *, direction: Literal["high", "low"]) -> pd.Series:
    """Convert raw feature values to a percentile in [0, 1].

    Higher percentile means "more suspicious than this fraction of contributors".
    NaNs are mapped to 0.5 (neutral) - we don't know, we don't penalise.
    If every value is NaN the column carries no information; return 0.5 across
    the board so the weighted sum is unaffected by it.
    """
    if not values.notna().any():
        return pd.Series(0.5, index=values.index, name=values.name)
    filled = values.fillna(values.median())
    if direction == "high":
        ranks = filled.rank(method="average", pct=True)
    else:
        ranks = (-filled).rank(method="average", pct=True)
    return ranks.fillna(0.5)


@dataclass(frozen=True)
class ScoringResult:
    feature_matrix: pd.DataFrame
    percentile_matrix: pd.DataFrame
    raw_scores: pd.Series
    percentile_scores: pd.Series
    tiers: pd.Series
    weights: dict[str, float] = field(default_factory=dict)


def tier_label(percentile: float) -> str:
    """Map a population percentile to an action tier."""
    if percentile >= 0.99:
        return "escalate"
    if percentile >= 0.95:
        return "suppress_pending_review"
    if percentile >= 0.80:
        return "watch"
    return "clear"


def score_contributors(
    features: pd.DataFrame,
    spec: dict[str, tuple[Literal["high", "low"], float]] | None = None,
) -> ScoringResult:
    """Compute suspicion scores from a feature matrix.

    Parameters
    ----------
    features
        Output of :func:`features.build_contributor_features`.
    spec
        Per-feature ``(direction, weight)``. Defaults to ``DEFAULT_FEATURE_SPEC``.
    """
    spec = spec or DEFAULT_FEATURE_SPEC

    used_features = [f for f in spec if f in features.columns]
    feature_matrix = features[used_features].copy()

    percentile_matrix = pd.DataFrame(index=features.index)
    weights = {name: spec[name][1] for name in used_features}
    for name in used_features:
        direction, _ = spec[name]
        percentile_matrix[name] = rank_to_percentile(feature_matrix[name], direction=direction)

    weight_vec = pd.Series(weights)
    raw_scores = (percentile_matrix * weight_vec).sum(axis=1)
    raw_scores.name = "raw_score"

    percentile_scores = raw_scores.rank(method="average", pct=True)
    percentile_scores.name = "percentile"

    tiers = percentile_scores.map(tier_label).rename("tier")

    return ScoringResult(
        feature_matrix=feature_matrix,
        percentile_matrix=percentile_matrix,
        raw_scores=raw_scores,
        percentile_scores=percentile_scores,
        tiers=tiers,
        weights=weights,
    )


def correlation_audit(percentile_matrix: pd.DataFrame, threshold: float = 0.7) -> pd.DataFrame:
    """Return pairs of features with absolute correlation >= ``threshold``.

    The percentile matrix is what's actually used by the scorer; that's the
    correlation reviewers care about, not the raw-feature correlation.
    """
    corr = percentile_matrix.corr().abs()
    high = []
    cols = corr.columns.tolist()
    for i in range(len(cols)):
        for j in range(i + 1, len(cols)):
            r = corr.iloc[i, j]
            if r >= threshold:
                high.append({"feature_a": cols[i], "feature_b": cols[j], "abs_corr": float(r)})
    if not high:
        return pd.DataFrame(columns=["feature_a", "feature_b", "abs_corr"])
    return pd.DataFrame(high).sort_values("abs_corr", ascending=False).reset_index(drop=True)


def sensitivity_analysis(
    features: pd.DataFrame,
    spec: dict[str, tuple[Literal["high", "low"], float]] | None = None,
    *,
    top_k: int = 3,
    perturbation: float = 0.5,
) -> pd.DataFrame:
    """For each feature, perturb its weight by +/- ``perturbation`` and report
    whether the top-k picks change.

    Returns a DataFrame with one row per feature describing the perturbation
    effect, plus the symmetric difference of the top-k set.
    """
    spec = spec or DEFAULT_FEATURE_SPEC
    base = score_contributors(features, spec)
    base_top = set(base.percentile_scores.sort_values(ascending=False).head(top_k).index)

    rows = []
    for feature_name in spec:
        if feature_name not in features.columns:
            continue
        direction, original_weight = spec[feature_name]

        for factor, label in ((1 - perturbation, "down"), (1 + perturbation, "up")):
            perturbed = dict(spec)
            perturbed[feature_name] = (direction, original_weight * factor)
            result = score_contributors(features, perturbed)
            new_top = set(
                result.percentile_scores.sort_values(ascending=False).head(top_k).index
            )
            rows.append(
                {
                    "feature": feature_name,
                    "direction": label,
                    "factor": factor,
                    "stable": new_top == base_top,
                    "added_to_topk": sorted(new_top - base_top),
                    "removed_from_topk": sorted(base_top - new_top),
                }
            )

    return pd.DataFrame(rows)


def unsupervised_baseline_overlap(
    features: pd.DataFrame,
    top_k: int = 10,
    *,
    random_state: int = 0,
) -> pd.DataFrame:
    """Compare the hand-weighted top-k against unsupervised baselines.

    Returns a DataFrame with one row per baseline reporting Jaccard overlap
    and the disagreeing contributor IDs in either direction.
    """
    from sklearn.ensemble import IsolationForest
    from sklearn.neighbors import LocalOutlierFactor

    used = [f for f in DEFAULT_FEATURE_SPEC if f in features.columns]
    matrix = features[used].fillna(features[used].median(numeric_only=True))

    base = score_contributors(features)
    handcrafted_top = set(
        base.percentile_scores.sort_values(ascending=False).head(top_k).index.tolist()
    )

    rows = []

    iso = IsolationForest(
        contamination=0.05, random_state=random_state, n_estimators=200
    )
    iso.fit(matrix.values)
    iso_scores = pd.Series(-iso.score_samples(matrix.values), index=matrix.index)
    iso_top = set(iso_scores.sort_values(ascending=False).head(top_k).index.tolist())
    inter = handcrafted_top & iso_top
    union = handcrafted_top | iso_top
    rows.append(
        {
            "baseline": "IsolationForest",
            "jaccard": len(inter) / len(union) if union else 0.0,
            "in_handcrafted_only": sorted(handcrafted_top - iso_top),
            "in_baseline_only": sorted(iso_top - handcrafted_top),
        }
    )

    lof = LocalOutlierFactor(n_neighbors=20, contamination=0.05)
    lof.fit_predict(matrix.values)
    lof_scores = pd.Series(-lof.negative_outlier_factor_, index=matrix.index)
    lof_top = set(lof_scores.sort_values(ascending=False).head(top_k).index.tolist())
    inter = handcrafted_top & lof_top
    union = handcrafted_top | lof_top
    rows.append(
        {
            "baseline": "LocalOutlierFactor",
            "jaccard": len(inter) / len(union) if union else 0.0,
            "in_handcrafted_only": sorted(handcrafted_top - lof_top),
            "in_baseline_only": sorted(lof_top - handcrafted_top),
        }
    )

    return pd.DataFrame(rows)


__all__ = [
    "DEFAULT_FEATURE_SPEC",
    "PRODUCTION_FEATURE_SPEC",
    "SYNTHETIC_AWARE_FEATURE_SPEC",
    "ScoringResult",
    "score_contributors",
    "tier_label",
    "rank_to_percentile",
    "correlation_audit",
    "sensitivity_analysis",
    "unsupervised_baseline_overlap",
]
