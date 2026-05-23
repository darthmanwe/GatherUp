"""Column-name constants and dtype declarations.

Keeping every magic string out of the rest of the code so renames in the source
CSV only need a single edit here.
"""

from __future__ import annotations

# ---------- column names ----------
CID = "cid"
CONTRIBUTOR_ID = "contributorId"
CONTRIBUTOR_NAME = "contributorName"
CONTRIBUTOR_LEVEL = "contributorLevel"
CONTRIBUTOR_POINTS = "contributorPoints"
CONTRIB_ACTIVE_REVIEW_COUNT = "contributorActiveReviewCount"
CONTRIB_ACTIVE_RATING_COUNT = "contributorActiveRatingCount"
CONTRIB_TOTAL_REVIEW_COUNT = "contributorTotalReviewCount"
CONTRIB_TOTAL_RATING_COUNT = "contributorTotalRatingCount"
REVIEW_ID = "reviewId"
REVIEW = "review"
RATING = "rating"
HAS_PHOTOS = "hasPhotos"
REVIEW_CREATED = "reviewCreated"
REVIEW_UPDATED = "reviewUpdated"
REVIEW_LANGUAGE = "reviewLanguage"
RESPONSE = "response"
RESPONSE_CREATED = "responseCreated"
RESPONSE_UPDATED = "responseUpdated"

# ---------- column groups ----------
ID_COLUMNS = (CID, CONTRIBUTOR_ID, REVIEW_ID)
TIMESTAMP_COLUMNS = (REVIEW_CREATED, REVIEW_UPDATED, RESPONSE_CREATED, RESPONSE_UPDATED)
TEXT_COLUMNS = (REVIEW, RESPONSE, CONTRIBUTOR_NAME)

# ---------- expected languages (asserted at load time) ----------
# Verified during exploration: en, de, es, fr, it, ja, pt, zh.
EXPECTED_LANGUAGES = frozenset({"en", "de", "es", "fr", "it", "ja", "pt", "zh"})

NON_ENGLISH_REPORT_KEYS = ("es", "de", "fr", "ja", "pt", "it", "zh")
