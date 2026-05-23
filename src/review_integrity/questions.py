"""Deterministic answers to Q1, Q2, Q3.

Each question is implemented twice (a primary expression and a redundant
cross-check) and the two results are asserted to agree before being returned.
This catches off-by-one and groupby-bin-edge bugs that a single implementation
would hide.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from . import schema as S


# ---------- Q1 ----------
def q1_per_cid(df: pd.DataFrame) -> pd.DataFrame:
    """For each cid, count distinct contributors with one or more ratings removed.

    A contributor has a rating removed iff
    ``contributorTotalRatingCount > contributorActiveRatingCount``. Counts are
    profile-level, so the same contributorId on multiple CIDs is counted once
    per CID they appear on (the PDF spells this out explicitly).

    Returns
    -------
    DataFrame indexed by ``cid`` with column ``contributors_with_ratings_removed``.
    """
    removed = df[S.CONTRIB_TOTAL_RATING_COUNT] > df[S.CONTRIB_ACTIVE_RATING_COUNT]
    flagged = df.loc[removed, [S.CID, S.CONTRIBUTOR_ID]].drop_duplicates()

    primary = (
        flagged.groupby(S.CID)[S.CONTRIBUTOR_ID]
        .nunique()
        .rename("contributors_with_ratings_removed")
        .to_frame()
    )

    cross = {}
    for cid_value, group in df.groupby(S.CID):
        contrib_ids = group.loc[
            group[S.CONTRIB_TOTAL_RATING_COUNT] > group[S.CONTRIB_ACTIVE_RATING_COUNT],
            S.CONTRIBUTOR_ID,
        ].unique()
        cross[cid_value] = len(contrib_ids)
    cross_series = pd.Series(cross, name="contributors_with_ratings_removed")

    all_cids = df[S.CID].drop_duplicates()
    primary = primary.reindex(all_cids).fillna(0).astype(int)
    cross_series = cross_series.reindex(all_cids).fillna(0).astype(int)

    assert primary["contributors_with_ratings_removed"].equals(cross_series), (
        "Q1 cross-method check failed: groupby vs per-cid loop disagree"
    )
    return primary


# ---------- Q2 ----------
@dataclass(frozen=True)
class Q2Result:
    total_non_english: int
    by_language: dict[str, int]
    total_text_reviews: int


def q2_non_english(df: pd.DataFrame) -> Q2Result:
    """Count reviews in a language other than English (rating-only rows excluded).

    Definition (per PDF): a row is a text review iff ``review`` is non-blank
    AND ``reviewLanguage`` is non-blank. Anything else is a rating-only row
    and is excluded.
    """
    has_text = df[S.REVIEW].notna()
    has_lang = df[S.REVIEW_LANGUAGE].notna()
    text_reviews = df[has_text & has_lang].copy()

    inconsistencies = (has_text != has_lang).sum()
    assert inconsistencies == 0, (
        f"Q2: {inconsistencies} rows have review/reviewLanguage blank mismatch. "
        "Per PDF, both should be blank or both populated. Investigate before counting."
    )

    primary_total = int((text_reviews[S.REVIEW_LANGUAGE] != "en").sum())

    by_lang_counts = (
        text_reviews.loc[text_reviews[S.REVIEW_LANGUAGE] != "en", S.REVIEW_LANGUAGE]
        .value_counts()
        .to_dict()
    )

    cross_total = sum(by_lang_counts.values())
    assert primary_total == cross_total, (
        f"Q2 cross-method check failed: total={primary_total} vs sum-of-buckets={cross_total}"
    )

    by_language = {lang: int(by_lang_counts.get(lang, 0)) for lang in S.NON_ENGLISH_REPORT_KEYS}

    return Q2Result(
        total_non_english=primary_total,
        by_language=by_language,
        total_text_reviews=int(len(text_reviews)),
    )


# ---------- Q3 ----------
@dataclass(frozen=True)
class Q3Result:
    updated_count: int
    longest_gap_days: float
    longest_review_id: str
    longest_cid: str
    longest_contributor_name: str
    longest_review_created: pd.Timestamp
    longest_review_updated: pd.Timestamp


def q3_updates_and_longest_gap(df: pd.DataFrame) -> Q3Result:
    """Count edited reviews and find the longest create -> update gap."""
    edited = df[df[S.REVIEW_UPDATED].notna()].copy()

    primary_count = int(len(edited))
    cross_count = int(df[S.REVIEW_UPDATED].notna().sum())
    assert primary_count == cross_count, "Q3 cross-method count mismatch"

    edited["_gap_days"] = (
        (edited[S.REVIEW_UPDATED] - edited[S.REVIEW_CREATED]).dt.total_seconds() / 86400.0
    )

    assert (edited["_gap_days"] >= 0).all(), (
        "Q3: at least one review has reviewUpdated < reviewCreated. "
        "Inspect the data; treating absolute value would mask the anomaly."
    )

    edited = edited.sort_values(["_gap_days", S.REVIEW_CREATED], ascending=[False, True])
    top = edited.iloc[0]

    return Q3Result(
        updated_count=primary_count,
        longest_gap_days=float(top["_gap_days"]),
        longest_review_id=str(top[S.REVIEW_ID]),
        longest_cid=str(top[S.CID]),
        longest_contributor_name=str(top[S.CONTRIBUTOR_NAME]),
        longest_review_created=top[S.REVIEW_CREATED],
        longest_review_updated=top[S.REVIEW_UPDATED],
    )


# ---------- assembling the answer template ----------
def build_answers_csv(
    df: pd.DataFrame,
    template_path: str,
    out_path: str,
    *,
    gap_decimals: int = 2,
) -> pd.DataFrame:
    """Fill the answers_template.csv with computed values and write it out.

    Returns the filled DataFrame for inspection.
    """
    template = pd.read_csv(template_path, dtype=str, keep_default_na=False)
    assert list(template.columns) == ["question", "key", "value"], (
        f"Unexpected answers_template columns: {template.columns.tolist()}"
    )

    q1 = q1_per_cid(df)
    q2 = q2_non_english(df)
    q3 = q3_updates_and_longest_gap(df)

    values: dict[tuple[str, str], str] = {}

    for cid_value, row in q1.iterrows():
        values[("Q1", f"cid={cid_value}")] = str(int(row["contributors_with_ratings_removed"]))

    values[("Q2", "total")] = str(q2.total_non_english)
    for lang in S.NON_ENGLISH_REPORT_KEYS:
        values[("Q2", f"lang={lang}")] = str(q2.by_language[lang])

    values[("Q3", "count")] = str(q3.updated_count)
    values[("Q3", "longest_gap_days")] = f"{q3.longest_gap_days:.{gap_decimals}f}"
    values[("Q3", "longest_reviewId")] = q3.longest_review_id
    values[("Q3", "longest_cid")] = q3.longest_cid
    values[("Q3", "longest_contributorName")] = q3.longest_contributor_name

    filled = template.copy()
    filled["value"] = filled.apply(
        lambda row: values.get((row["question"], row["key"]), ""),
        axis=1,
    )

    missing = filled[filled["value"] == ""]
    assert missing.empty, (
        f"build_answers_csv left {len(missing)} value cells unfilled:\n{missing.to_string(index=False)}"
    )

    filled.to_csv(out_path, index=False)
    return filled
