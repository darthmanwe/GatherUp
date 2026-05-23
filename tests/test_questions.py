"""Pin the Q1-Q3 numeric answers as regression tests.

These tests freeze the values produced against the supplied dataset. Any code
change that perturbs them fails CI loudly, which is exactly what we want before
the answer CSV is auto-graded.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from review_integrity.io import load_dataset, assert_dataset_invariants
from review_integrity.questions import (
    q1_per_cid,
    q2_non_english,
    q3_updates_and_longest_gap,
)

DATA = Path(__file__).resolve().parents[1] / "data" / "google_review_screener_data.csv"


@pytest.fixture(scope="module")
def df():
    return load_dataset(DATA)


def test_dataset_invariants(df):
    d = assert_dataset_invariants(df)
    assert d["rows"] == 500
    assert d["distinct_cids"] == 10
    assert d["distinct_contributors"] == 120
    assert d["text_reviews"] == 375
    assert d["rating_only_rows"] == 125
    assert d["review_lang_inconsistencies"] == 0
    assert d["edited_reviews"] == 70
    assert d["unexpected_languages"] == []


def test_q1_per_cid_values(df):
    q1 = q1_per_cid(df)
    expected = {
        "2287010195568088798": 11,
        "3258728696626565719": 12,
        "2026847926404610461": 15,
        "7831454145019129197": 10,
        "6030118478018109776": 5,
        "1945351111358374057": 7,
        "6446332115853614978": 4,
        "1293143515607798169": 11,
        "7839596180442651345": 11,
        "1864186096263678574": 7,
    }
    got = q1["contributors_with_ratings_removed"].to_dict()
    assert {str(k): int(v) for k, v in got.items()} == expected


def test_q2_totals_and_breakdown(df):
    q2 = q2_non_english(df)
    assert q2.total_non_english == 90
    assert q2.total_text_reviews == 375
    assert q2.by_language == {
        "es": 27,
        "de": 15,
        "fr": 12,
        "ja": 12,
        "pt": 12,
        "it": 7,
        "zh": 5,
    }


def test_q3_count_and_longest(df):
    q3 = q3_updates_and_longest_gap(df)
    assert q3.updated_count == 70
    assert round(q3.longest_gap_days, 2) == 699.70
    assert q3.longest_review_id == (
        "Ci5Gb3NiZFJLemxLSHRLcEFRYkxzM2hiQ25ncG9HcWJsRFhNUDRNQUJBeXFEN0Z6EAE"
    )
    assert q3.longest_cid == "3258728696626565719"
    assert q3.longest_contributor_name == "Giulia Hernandez"


def test_q3_no_negative_gaps(df):
    edited = df.dropna(subset=["reviewUpdated"])
    deltas = edited["reviewUpdated"] - edited["reviewCreated"]
    assert (deltas >= pd.Timedelta(0)).all(), "Found reviewUpdated < reviewCreated"
