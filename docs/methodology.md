# Methodology

This document defends the analytical choices in the package and answers the
PDF's optional reflection questions.

## Scoring pipeline

The suspicion model in `src/review_integrity/suspicion.py` runs:

1. **Feature engineering** (`features.py`). ~15 per-contributor features,
   split into two groups documented in code:
   - **Prior signals** (profile-level, global to Google):
     `rating_removal_rate`, `review_removal_rate`, `level_minus_expected`.
   - **Evidence signals** (in our 10-CID sample): rating shape, posting
     cadence, near-duplicate text, CID footprint, edit-after-owner-reply.
2. **Rank-to-percentile transform.** For each feature we declare whether
   HIGH or LOW is suspicious and convert the column to a percentile in
   `[0, 1]`. The rank transform is robust to outliers, makes columns
   directly comparable, and immunises the score against the heavy tails
   that n=120 produces. NaNs are mapped to the median; all-NaN columns
   carry no information and are mapped to 0.5 uniformly.
3. **Correlation audit** (`correlation_audit`). Any pair of features whose
   percentile columns correlate at |r| >= 0.7 is reported for
   consolidation. On this dataset no such pair exists.
4. **Weighted sum.** Hand-picked weights (`DEFAULT_FEATURE_SPEC`). No
   model is *trained* - 120 contributors with no labels is well below the
   threshold at which supervised learning would be honest. Hand-weighting
   is auditable; "we trained a classifier" would not be.
5. **Population percentile.** The raw score is rank-transformed across
   the 120 contributors so the published number ("0.97") is a population
   statement, not a raw value.
6. **Tier mapping** (`tier_label`): clear (<=0.80), watch (0.80-0.95),
   suppress_pending_review (0.95-0.99), escalate (>=0.99). The most
   severe option in the action ladder ("ban outright") is intentionally
   NOT an automatic tier; reversibility cost is too high without
   external evidence.

## Two feature specs - why we ship both

- **PRODUCTION_FEATURE_SPEC.** What we would deploy against real Google
  data. Weighted to favour in-dataset behavioural signals over
  profile-level priors, because behavioural signals describe observable
  actions rather than borrowed risk.
- **SYNTHETIC_AWARE_FEATURE_SPEC.** What we actually use on this
  screener dataset. Notebook 04 (Q5) documents that this dataset is
  template-drawn (375 text reviews from only 48 distinct strings) and
  that ratings, CIDs and timestamps appear randomly assigned to those
  templates. Under that generation process, the following features
  collapse to sampler artefacts rather than reviewer behaviour:
  `duplicate_pair_count`, `sentiment_mismatch_count`, `posting_burst_24h`,
  `interpost_interval_cv`, `language_diversity`, `cid_count`,
  `same_cid_repeat_count`. The synthetic-aware spec drops or downweights
  them and leans on profile-level priors (removal rates,
  level-vs-expected) which are not visibly synthesised.

Notebook 03 runs both specs and reports the differences in the top-5.
The honest framing in the Q4 prose is that the model's confidence on
this dataset is meaningfully lower than the same model's confidence
would be against real Google data - and the synthetic-aware spec is
what makes the difference visible.

## Cross-validation against unsupervised baselines

For each of `IsolationForest(contamination=0.05)` and
`LocalOutlierFactor`, we compute the Jaccard overlap of the baseline's
top-10 with the hand-weighted top-10. The overlap is partial - the
baselines treat every feature equally including the
template-confounded ones, so disagreement is expected. The disagreement
is itself useful: it tells reviewers which contributors the
hand-weighting elevates and demotes versus a naive anomaly detector.

## Weight sensitivity analysis

`sensitivity_analysis(perturbation=0.5)` recomputes the top-3 picks with
each weight scaled by 0.5 and 1.5 in turn. If `stable=True` for every
perturbation, the picks survive a +/-50% change in any single weight.
The notebook reports stability per feature.

## Voluntary delete vs Google-enforced removal

The Total - Active gap cannot distinguish "Google removed it" from "the
contributor voluntarily deleted it." We acknowledge this in the
study guide and treat removal rates as a *prior* on risk rather than as
evidence of enforcement. A contributor flagged purely on high removal
rate gets at most "watch" or "flag for manual review" - never
suppression on its own.

## Selection bias

Our 10 CIDs are not a random sample of Google businesses. A review pod
active on businesses outside our 10 appears innocent here. Conversely a
contributor who happens to have multiple entries on our 10 CIDs may
look more suspicious than the same contributor's full footprint
warrants. The model output should always be interpreted as "relative to
contributors visible in our sample", not as a verdict on the
contributor across all of Google.

## Sample-size honesty

120 contributors. No labels. No precision/recall numbers are reported.
Any quantitative confidence is reported on the population-percentile
scale only, and the qualitative confidence in the per-contributor
write-up is calibrated in the 4-6/10 range deliberately. Higher
confidence claims would require external signals we do not have.

## Timezone handling

All four timestamp columns (`reviewCreated`, `reviewUpdated`,
`responseCreated`, `responseUpdated`) are parsed as UTC. Source strings
are naive but visually consistent across columns - any common offset
cancels in `Created` vs `Updated` subtractions, which is the only
operation we perform. This is the safest choice short of asking the
data team for the source timezone.

## Q1-Q3 robustness

Each answer is computed two ways and asserted to agree before the CSV
is written. Tests pin the numeric answers so any code change that
perturbs them fails CI loudly. `cid`, `contributorId` and `reviewId`
are forced to string dtype at load time to prevent silent 19-digit
precision loss.

---

## Reflection answers (PDF's optional questions 1-3)

### 1. If you were using this data to flag suspicious contributors, what additional signals would you derive? What thresholds would you start with?

The signals I would want next, all of which are absent from the
supplied schema:

- **Account creation date.** Trivial to derive a "new-account suspicion
  modifier" - reviewers whose accounts are <90 days old when they post
  reviews on multiple high-value businesses fit a sock-puppet
  fingerprint.
- **IP address and device fingerprint (or hash thereof).** The most
  decisive signal in this domain. A "shared device cluster" feature
  (number of other contributors sharing an IP or device hash within
  N days) would dominate the suspicion model.
- **Inter-contributor proximity.** For each pair of contributors, the
  share of business CIDs they have BOTH reviewed within a short window.
  High proximity for >2-3 contributors is a review-pod fingerprint.
- **Reviewer cross-platform footprint.** Does this Google profile
  exist on Trustpilot, Yelp, TripAdvisor? Sock puppets typically
  appear on only one platform.
- **Photo EXIF.** When a review has `hasPhotos=True`, the photo
  metadata (or absence of metadata) is a strong signal.
- **Edit history** (not just last-updated). Reviewers who edit a 1-star
  to a 5-star after a business reply trigger a different action than
  reviewers who edit text but keep the rating.
- **Burst velocity in the population.** "Did the business under review
  receive an unusually high volume of reviews in the 48h around this
  one?" - shifts the question from "is this contributor suspicious"
  to "is this contributor part of a coordinated burst".

Starting thresholds (calibrated to what produces ~5% population
flagged in early production):

- Share of business reviews with same IP as another contributor in
  prior 30 days >= 30%: flag.
- Account age <30 days AND reviewed >=3 distinct high-value CIDs in
  first 7 days: suppress pending review.
- Edit-after-reply count >=2 in any rolling 6 months: flag for manual
  review.
- Removal rate (rating or review) >=80% on profile with >=5 lifetime
  entries: escalate.

All thresholds should be revisited after the first month of labelled
review outcomes (analyst confirms or rejects each flagged contributor).

### 2. What data quality issues, edge cases, or ambiguities did you hit?

- **The dataset is template-drawn** (see Q5). The largest single
  finding of the exercise.
- **`contributorTotalReviewCount` < count of rows in our sample for
  some contributors** (notably Sawyer Thomas - profile reports 1
  lifetime review, dataset shows 4 rows). Two possible explanations:
  the profile counts were captured *after* an enforcement action,
  or the data pipeline has a stale snapshot. Either way it must be
  acknowledged before any model trains on the counts.
- **Timestamps are naive.** Working assumption is "consistent across
  columns, so subtractions are valid"; the assumption should be
  verified with the team.
- **`hasPhotos` is a boolean, not a count.** Reasonable per the PDF
  but means we lose the ability to distinguish "one photo" from "20
  photos" - real review-farm activity often shows zero photos despite
  detailed reviews, while real visitors often attach several.
- **Owner response text content is provided but `responseUpdated` is
  often blank even when the response was clearly templated.** We
  cannot distinguish a never-edited templated reply from one that was
  re-issued after the contributor edited their review.

### 3. If you had to productionize one of these metrics as a daily-refreshed dashboard, what would you be most worried about?

Three concrete worries, in order:

1. **Survivorship bias on the removal-rate feature.** Once we start
   suppressing reviews, the population's `rating_removal_rate`
   distribution shifts because *our* enforcement contributes to it.
   The synthetic-aware spec already leans hard on removal rates; in
   a daily-refreshed system this feature drifts every day. Mitigation:
   measure "removed by us" vs "removed by Google" separately and
   keep the model focused on the latter (or on rates measured before
   our enforcement window).
2. **Threshold drift on the population percentile.** "Top 1%" of a
   shifting population is not a stable definition of "escalate". As
   the population's behaviour evolves, the absolute threshold for
   escalation can move - which means a contributor who was at the
   95th percentile yesterday can be at the 89th percentile today
   without changing their behaviour at all. Mitigation: monitor the
   raw-score distribution daily and switch to an absolute threshold
   if drift exceeds a documented bound.
3. **False positives carry brand-risk asymmetrically.** Suppressing a
   legitimate small business's reviews is far more visible than
   failing to suppress an illegitimate one. The dashboard needs an
   appeals path and an analyst-overturn rate metric prominently
   displayed; the most aggressive automatic action should never go
   past "suppress pending review", as in this prototype.
