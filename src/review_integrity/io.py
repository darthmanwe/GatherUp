"""Data loading with strict dtypes and timezone-aware timestamp parsing.

Why strict dtypes matter: ``cid`` and ``contributorId`` are 19+ digit identifiers.
Pandas will silently infer ``int64`` and on some systems coerce to ``float64`` on
join, which truncates the trailing digits. Forcing ``str`` at read time
prevents that class of bug entirely.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from . import schema as S


def load_dataset(path: str | Path) -> pd.DataFrame:
    """Load the screener CSV with hardened dtypes and parsed timestamps.

    Parameters
    ----------
    path
        Path to ``google_review_screener_data.csv``.

    Returns
    -------
    DataFrame with:
      * ``cid``, ``contributorId``, ``reviewId`` as strings (no precision loss).
      * Timestamp columns as ``datetime64[ns, UTC]`` (or NaT for blanks).
      * Empty strings in text columns coerced to ``pd.NA`` so ``.notna()`` works
        the way a reader of the code expects.
      * ``hasPhotos`` cast to bool.
      * ``reviewLanguage`` normalised (stripped + lower-cased).
    """
    path = Path(path)
    df = pd.read_csv(
        path,
        dtype={
            S.CID: "string",
            S.CONTRIBUTOR_ID: "string",
            S.REVIEW_ID: "string",
            S.CONTRIBUTOR_NAME: "string",
            S.REVIEW: "string",
            S.REVIEW_LANGUAGE: "string",
            S.RESPONSE: "string",
            S.HAS_PHOTOS: "string",
        },
        keep_default_na=False,
        na_values=[""],
    )

    for col in S.TIMESTAMP_COLUMNS:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce", utc=True)

    if S.HAS_PHOTOS in df.columns:
        df[S.HAS_PHOTOS] = df[S.HAS_PHOTOS].fillna("FALSE").str.upper().eq("TRUE")

    if S.REVIEW_LANGUAGE in df.columns:
        normalised = df[S.REVIEW_LANGUAGE].str.strip().str.lower()
        df[S.REVIEW_LANGUAGE] = normalised.where(normalised.notna() & (normalised != ""), pd.NA)

    if S.REVIEW in df.columns:
        df[S.REVIEW] = df[S.REVIEW].where(df[S.REVIEW].notna() & (df[S.REVIEW].str.len() > 0), pd.NA)

    for numeric_col in (
        S.CONTRIBUTOR_LEVEL,
        S.CONTRIBUTOR_POINTS,
        S.CONTRIB_ACTIVE_REVIEW_COUNT,
        S.CONTRIB_ACTIVE_RATING_COUNT,
        S.CONTRIB_TOTAL_REVIEW_COUNT,
        S.CONTRIB_TOTAL_RATING_COUNT,
        S.RATING,
    ):
        if numeric_col in df.columns:
            df[numeric_col] = pd.to_numeric(df[numeric_col], errors="coerce").astype("Int64")

    return df


def assert_dataset_invariants(df: pd.DataFrame) -> dict[str, object]:
    """Run the sanity checks the PDF implies. Raises ``AssertionError`` on failure.

    Returns a dict of diagnostic stats useful for the exploration notebook.
    """
    diagnostics: dict[str, object] = {}

    diagnostics["rows"] = len(df)
    diagnostics["distinct_cids"] = df[S.CID].nunique()
    diagnostics["distinct_contributors"] = df[S.CONTRIBUTOR_ID].nunique()

    review_blank = df[S.REVIEW].isna()
    lang_blank = df[S.REVIEW_LANGUAGE].isna()
    diagnostics["text_reviews"] = int((~review_blank).sum())
    diagnostics["rating_only_rows"] = int(review_blank.sum())

    inconsistent = (review_blank != lang_blank).sum()
    diagnostics["review_lang_inconsistencies"] = int(inconsistent)

    present_langs = set(df[S.REVIEW_LANGUAGE].dropna().unique())
    unexpected = present_langs - S.EXPECTED_LANGUAGES
    diagnostics["present_languages"] = sorted(present_langs)
    diagnostics["unexpected_languages"] = sorted(unexpected)
    assert not unexpected, f"Unexpected language codes appeared: {unexpected}"

    diagnostics["edited_reviews"] = int(df[S.REVIEW_UPDATED].notna().sum())

    return diagnostics
