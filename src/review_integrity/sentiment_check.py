"""Rating-vs-text sentiment mismatch heuristic.

We deliberately avoid a black-box sentiment model. 375 rows do not justify the
inference risk, and a hand-curated keyword list is auditable - reviewers can
read it and decide whether they agree.

A mismatch is one of:
  * rating >= 4 AND review text contains a strong negative cue.
  * rating <= 2 AND review text contains a strong positive cue.

Both directions are flagged because both are evidence of low-effort or
adversarial review composition (mis-clicks, sarcasm, or rating-stuffing where
the reviewer focuses on a stat target and ignores their own text).
"""

from __future__ import annotations

import re

import pandas as pd

from . import schema as S

NEGATIVE_CUES = (
    "unacceptable",
    "disappointed",
    "disappointing",
    "rude",
    "terrible",
    "awful",
    "waste",
    "horrible",
    "avoid",
    "never again",
    "never coming back",
    "worst",
    "scam",
    "fraud",
    "stay away",
    "do not recommend",
    "don't recommend",
    "ripped off",
    "overpriced",
    "useless",
    "filthy",
    "disgusting",
)

POSITIVE_CUES = (
    "loved it",
    "loved this",
    "amazing",
    "fantastic",
    "wonderful",
    "perfect",
    "excellent",
    "best ever",
    "highly recommend",
    "five stars",
    "10/10",
    "outstanding",
    "exceptional",
    "delightful",
)


def _build_pattern(cues: tuple[str, ...]) -> re.Pattern:
    escaped = sorted({re.escape(c) for c in cues}, key=len, reverse=True)
    return re.compile(r"\b(?:" + "|".join(escaped) + r")\b", flags=re.IGNORECASE)


_NEG = _build_pattern(NEGATIVE_CUES)
_POS = _build_pattern(POSITIVE_CUES)


def flag_mismatches(df: pd.DataFrame) -> pd.DataFrame:
    """Return the subset of rows where text sentiment contradicts the rating.

    The returned DataFrame has two extra columns:
      * ``mismatch_direction``: ``"pos_text_low_rating"`` or ``"neg_text_high_rating"``
      * ``cues_hit``: comma-separated keywords that fired (for human review).
    """
    has_text = df[S.REVIEW].notna()
    text_only = df[has_text].copy()

    def _find_cues(text: str, pattern: re.Pattern) -> str:
        if not isinstance(text, str):
            return ""
        hits = pattern.findall(text)
        return ", ".join(sorted({h.lower() for h in hits}))

    text_only["_neg_hits"] = text_only[S.REVIEW].map(lambda t: _find_cues(t, _NEG))
    text_only["_pos_hits"] = text_only[S.REVIEW].map(lambda t: _find_cues(t, _POS))

    high_with_neg = (text_only[S.RATING] >= 4) & (text_only["_neg_hits"] != "")
    low_with_pos = (text_only[S.RATING] <= 2) & (text_only["_pos_hits"] != "")

    flagged = text_only[high_with_neg | low_with_pos].copy()
    flagged["mismatch_direction"] = ""
    flagged.loc[high_with_neg, "mismatch_direction"] = "neg_text_high_rating"
    flagged.loc[low_with_pos, "mismatch_direction"] = "pos_text_low_rating"
    flagged["cues_hit"] = flagged.apply(
        lambda row: row["_neg_hits"] if row["mismatch_direction"] == "neg_text_high_rating" else row["_pos_hits"],
        axis=1,
    )
    return flagged.drop(columns=["_neg_hits", "_pos_hits"])


def per_contributor_mismatch_count(df: pd.DataFrame) -> pd.Series:
    """Count of sentiment-rating mismatches per contributor."""
    flagged = flag_mismatches(df)
    counts = flagged.groupby(S.CONTRIBUTOR_ID).size()
    all_contribs = df[S.CONTRIBUTOR_ID].drop_duplicates()
    return counts.reindex(all_contribs, fill_value=0).rename("sentiment_mismatch_count")
