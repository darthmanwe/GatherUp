# Q5 Observation Brief

This file is **your study material** for Q5, not a ready-to-paste answer. The
PDF asks for 3-6 sentences in your own words about ONE thing you noticed
that was not asked in Q1-Q4. Read this, internalise the evidence, then write
the answer in your own voice.

## The recommended observation

> **The dataset's text reviews appear to be drawn from a small, fixed bank
> of templates, and ratings appear to be randomly assigned to those templates
> regardless of the template's evident sentiment.**

This is the strongest observation because it is concrete, falsifiable from
the data alone, was not asked about anywhere in Q1-Q4, and has a direct
downstream consequence for any model built on this kind of data.

## WHAT - the evidence (cite these specifically in your prose)

- 375 text reviews; **only 48 distinct review strings**.
- **373 of the 375 text-review rows share their text with at least one other row.**
- 117 of the 117 contributors who left at least one text review reused at
  least one template string.
- Concrete examples to cite by template prefix:
  - `"Wait time was unacceptable, almost 45 minutes for a simple order."` -
    appears 17 times. Of those 17: 2 are 3-star, 4 are 4-star, **11 are 5-star**.
  - `"Terrible experience from start to finish, would not recommend to anyone."` -
    appears 15 times: 1 one-star, 3 two-star, 1 three-star, 2 four-star,
    **8 five-star**.
  - `"Genuinely disappointed after this visit..."` - appears 16 times,
    **9 of which are 5-star**.
  - The very first row of the source CSV is a representative case:
    Jordan Lopez (`163947268643939122473`), `cid=2287010195568088798`,
    `reviewId=CjBYbGROVXU5...`, 5-star rating, text = "Wait time was
    unacceptable, almost 45 minutes for a simple order."
- Language is template-bound: every unique template string appears in
  exactly one language across all its occurrences.
- For contributors with >=4 entries in our sample (n=79), the distinct CIDs
  touched is at minimum 4 (median 5), and the spread of `reviewCreated`
  timestamps is at minimum 222 days (median 805 days). No real user
  workflow produces that uniform a distribution.
- The same `(contributorId, cid, review-text)` tuple never appears more
  than once - the sampler draws without replacement on that triple, which
  is also not how organic reviews work.

## HOW - what you did to find it (cite the actual technique)

1. While building a near-duplicate detector for the suspicion model, I
   noticed the duplicate-pair count was identical at Jaccard thresholds
   0.5, 0.6, 0.7, 0.8 and 0.9 - which can only happen if every pair the
   detector finds is at Jaccard close to 1.0.
2. Followed up with a value_counts on the `review` column and saw the
   header repeats above.
3. Cross-tabulated each repeated template with `rating`, `reviewLanguage`,
   `cid`, and the timestamp spread per contributor.
4. The notebook `notebooks/04_q5_observation.ipynb` contains the full
   query trail and is the file to point at when you mention "show your work".

## WHY it stood out

This is not a subtle statistical anomaly. It is the structural shape of
the dataset itself. Three reasons it matters:

1. **It changes the model.** Any suspicion model that uses review-text
   similarity, sentiment-rating mismatch, language diversity, posting
   bursts, or in-dataset CID footprint as features will, on this dataset,
   be measuring sampler artefacts rather than reviewer behaviour. The
   `suspicion.SYNTHETIC_AWARE_FEATURE_SPEC` used by notebook 03 drops or
   downweights every such feature and leans on profile-level priors
   (removal rates, level-vs-points) which are not visibly synthesised.
2. **It would matter against real data too.** Coordinated automated
   review attacks leave roughly this kind of fingerprint - template
   recycling at high volume, with rating and template drawn from
   independent distributions. The same diagnostic that flags a synthetic
   screener dataset is what would flag a coordinated bot attack in
   production.
3. **It's a data quality question for the team.** If this dataset is
   production-shaped sample data, "why does it look this way" is the
   right thing to ask before downstream models are trained against it.

## Why this beats the other Q5 candidates I considered

Briefly, three alternatives I drafted and then rejected:

- **contributorLevel vs contributorPoints inconsistency.** Computed
  expected level from points using the published Local Guides thresholds
  and compared to the recorded level. The mismatches were sparse and
  the explanation (scrape staleness) was less interesting than the
  template finding.
- **Owner-response asymmetry.** Hoped reply rates would differ between
  positive and negative reviews. They do not - response rate sits at
  14-25% across all rating levels, no real asymmetry. Dead end.
- **Posting time-of-day clustering.** Almost nobody in the dataset has
  enough rows to compute a meaningful posting-hour standard deviation
  per contributor; the few who do are spread across the full 24h.

The template-and-randomised-rating finding is more honest, more
falsifiable, and has more downstream consequence than any of the above.

## When you write it up (3-6 sentences)

The PDF wants WHAT, HOW, WHY in your own voice. A skeleton you can fill in:

1. Sentence 1: **what** you noticed (the template-and-random-rating
   structure), with one concrete example pinned to a reviewId/cid.
2. Sentence 2-3: **how** you noticed it (the duplicate-detector tipped
   you off; the value_counts confirmed it; the per-template rating
   distributions sealed it).
3. Sentence 4: **why** it matters - the downstream consequence for
   any model that uses text-similarity or sentiment-mismatch features.
4. Sentence 5 (optional): the question you would put back to the
   producing team - is this how production data looks, or is this a
   synthetic screener artefact, because the answer changes which
   features are even usable.
