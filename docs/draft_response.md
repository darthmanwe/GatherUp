# Draft Response (the "if I wrote it" version)

This file is a complete first-draft answer in a natural voice. Read it
through end-to-end to see the overall flow, then write your own version.
Whole sentences will sound like you because you wrote them; do not paste
this verbatim.

The structure mirrors the PDF:

- Q1, Q2, Q3 numeric answers go into `answers_kutlu.csv` (already
  filled). Below I include the headline numbers in case the email body
  benefits from a one-line summary.
- Q4 has an "overall approach" paragraph and three contributor write-ups
  (each touching the four sub-questions the PDF asks: signals,
  behavioural hypothesis, confidence, production recommendation).
- Q5 is 3-6 sentences total.
- Optional reflection answers at the end.

---

## Q1, Q2, Q3 (numerics live in `answers_kutlu.csv`)

If you want a sentence to drop in the email body summarising the
numerics, something like:

> Q1 totals per CID came out to 11, 7, 7, 15, 11, 12, 5, 4, 10, 11
> (in the template's CID order) - a total of 93 contributor-CID pairs
> where ratings had been removed from the contributor's profile. Q2
> yielded 90 non-English reviews, with Spanish the largest bucket at
> 27 and Chinese the smallest at 5. Q3 found 70 reviews updated after
> creation; the longest create-to-update gap was 699.7 days, on the
> review left by Giulia Hernandez under
> `cid=3258728696626565719`, reviewId
> `Ci5Gb3NiZFJLemxLSHRLcEFRYkxzM2hiQ25ncG9HcWJsRFhNUDRNQUJBeXFEN0Z6EAE`.

Otherwise the CSV speaks for itself.

---

## Q4 - Suspicion hunt

### Overall approach

I defined "suspicious" as the degree to which a contributor produces
signals that a Trust and Safety analyst would have to manually explain
away - signals that Google has already acted on the profile (removal
counts), or signals whose pattern aligns with known abuse fingerprints
(rating-only-removal asymmetry, edit-after-owner-reply, extreme rating
concentration). What I deliberately did not lean on were the in-dataset
behavioural features that the data itself confounds - more on that in
Q5.

The model is straightforward and on purpose. I compute roughly fifteen
per-contributor features, rank each one into a percentile so the score
is robust to outliers at n=120, and sum the survivors with hand-set
weights. The output for each contributor is a population percentile
across the 120 in the sample and an action tier - clear (below the
80th), watch (80-95), suppress pending review (95-99), or escalate
(top 1%). I deliberately did not include "ban outright" as an automatic
tier; reversibility cost is too high without external evidence.

I cross-checked the top 10 against IsolationForest and Local Outlier
Factor on the same feature matrix; partial overlap, with the
disagreements telling me which contributors my hand-weights elevate
versus a naive anomaly detector. I also ran a +/-50% perturbation on
every weight and the top three picks were stable. The final filter was
a row-level qualitative read of each candidate - which is what shifted
me away from a couple of high-percentile contributors whose score was
sample-noise on a small footprint.

The three I am writing up are deliberately of different archetypes,
so the panel can see the model picking up more than one kind of
problem rather than re-finding the same fingerprint three times.

### Contributor #1 - Sawyer Thomas, `127468134154255093218`

**Signals.** Across both buckets, this contributor's profile is fully
wiped: `contributorActiveReviewCount = 0` and
`contributorActiveRatingCount = 0`, against `contributorTotal` counts
of 1 and 1. That is a 100% removal rate on both, the only contributor
in the sample at that level. What makes the case interesting beyond
the rates is the row-level inconsistency: in our 10-CID sample they
appear four times - one text review on `cid=7839596180442651345`
(2024-02-03, 5-star, photos attached) and three rating-only entries
on `cid=2287010195568088798` (2023-02-27, 2-star),
`cid=1293143515607798169` (2024-01-20, 5-star), and
`cid=1864186096263678574` (2024-03-31, 5-star). The text-review count
is consistent with the profile counter (1 lifetime, 1 in our sample),
but the rating-only count is not: their profile says one lifetime
rating, while our sample holds three rating-only entries across three
different CIDs. If "Total" is the lifetime count the PDF describes,
those two numbers cannot both be true.

**Behavioural hypothesis.** The reading that fits cleanest is that
this contributor's profile was sanitised after enforcement, but our
row-level snapshot predates the cleanup and still holds the removed
entries. That kind of caught-and-wiped pattern is what we would expect
from a sock-puppet account that was identified and stripped. A weaker
reading is that two of the three rating-only rows were voluntary
deletes by the contributor; possible, but voluntary deletes do not
usually concentrate this completely or this fast.

**Confidence.** Around 5/10. The strength of the removal signal is
hard to argue with, but the explanation is ambiguous between
enforcement-on-bad-actor and an entirely benign account-abandonment
scenario, and I cannot tell those two apart from this dataset alone.
What would lift confidence above 7: the account creation date relative
to those four rows, whether the contributor's IP or device fingerprint
shows up against other contributors in our sample, and the timestamp
of the actual rating-only removal (which would let me check whether
the enforcement happened before or after our snapshot).

**Production recommendation.** Flag for manual review, not suppress.
The signal is loud, but the explanation we land on changes the
appropriate action by a lot - if it really is enforcement-on-bad-actor
the analyst should look at the network around this profile, while if
it is account abandonment we should do nothing.

### Contributor #2 - Cameron Martin, `171357244751880679445`

**Signals.** This contributor sits at the 95th percentile rather than
the 99th, but the *behavioural* signal is what justifies including him
ahead of higher-percentile contributors. Across his six rows in our
sample (six distinct CIDs, all rated 5 stars), there are two rows
where the review was edited a long time after the business owner
replied:

- On `cid=7831454145019129197`, review created 2023-01-21, response
  posted 2023-01-24, **review edited 2023-09-09 - 227 days after the
  reply**.
- On `cid=1293143515607798169`, review created 2023-07-20, response
  posted 2023-08-15, **review edited 2024-06-07 - 296 days after the
  reply**.

Across the whole 120-contributor sample, twelve edit-after-reply
events occur in total, distributed across ten contributors - and
only *two* of those ten contributors have more than one such event:
Cameron, and a second contributor named Ingrid Nguyen
(`122830134590818557719`). I picked Cameron over Ingrid because the
delay pattern is genuinely different - Ingrid's two events sit at
2 days and 221 days (only one of which is long enough to rule out
"the business made it right and I updated the review"), while
Cameron's two events are both 7-10 months after the reply, both on
5-star ratings against negative-template review text, and he has one
review removed from his profile (Ingrid has zero).

**Behavioural hypothesis.** The cadence is consistent with a
deliberate post-resolution edit, which in production data sometimes
indicates negotiation or extortion: leave a review that pressures the
business, get a response, return months later to soften or rewrite
once whatever the contributor wanted has been delivered. A benign
alternative is that the business did slowly fix the issue and Cameron
came back to update the rating - possible for a single event, less
plausible across two events with delays of this magnitude on
unrelated CIDs.

**Confidence.** Around 5/10. The structural signal (delay magnitude,
exclusivity to one other contributor) is real; the inference that it
indicates negotiation rather than slow benign resolution is one step
removed and I cannot verify it from the dataset. What would raise
confidence to 7-8 is the pre-edit text of those two reviews, which we
do not have - if the edit lowered the rating it argues against
negotiation; if it softened the text while keeping the 5-star rating
it strongly supports negotiation.

**Production recommendation.** Flag for manual review, with the
specific instruction to retrieve the pre-edit text of those two
reviews. That single extra data point changes the appropriate action
materially.

### Contributor #3 - Ming Davis, `143191480001650688887`

**Signals.** What stands out on Ming's profile is the asymmetry
between rating-only and text-review enforcement. Their lifetime
counters are `contributorTotalRatingCount = 1` with
`contributorActiveRatingCount = 0` (100% rating removal), against
`contributorTotalReviewCount = 5` and `contributorActiveReviewCount =
4` (only 20% review removal). In our sample they have four rows
across four CIDs, with ratings of 5, 1, 5, and 2 - very high
variance, in three different languages (German, Italian, English).
Two of the four rows were edited within a few days of creation.

**Honesty check.** Ming is a representative case rather than a unique
one. Ten of the 120 contributors share the broad shape of this
fingerprint (rating-removal at or above 50%, review-removal at or
below 30%); eight of those have 100% rating removal paired with 0%
review removal, while Ming is one of the two with non-zero review
removal as well. The reason that distinction matters in production
is that a cohort of ten contributors with the same fingerprint is
much harder to explain away as ten independent benign events than
the same fingerprint on one contributor. A real-world response
would pick the whole cohort up at once and put Ming forward as one
analyst-review case.

**Behavioural hypothesis.** Selective rating-only removal is the
fingerprint of rating-swap or star-trading enforcement: Google
detected something specific about the rating-only entries and
cleaned them while leaving the text-reviewed activity in place. The
fact that ten contributors carry the same shape lifts this above
"single unlucky enforcement event" and is consistent with a real
rating-pod that Google partially caught. The competing reading is
that the small lifetime ratings count (1) makes the 100% removal a
sample-of-one statistic - which is exactly the point, except that
Ming's review removal is non-zero too, so we are not relying on the
single rating-only data point in isolation.

**Confidence.** Around 5/10 - I would put this higher if the
asymmetry signature were truly rare (more like 1 in 120) but the
cohort of ten lowers it. What would raise confidence to 7-8 is
identifying the other side of the rating-swap (which businesses
benefited from the removed rating-only entries) and seeing whether
the same cohort of ten contributors shows IP or device-fingerprint
overlap.

**Production recommendation.** Suppress pending investigation for the
rating-only activity, flag the text reviews for manual review. The
rating-only side is where the enforcement signal is concentrated and
where the most efficient action lives; suppressing the text reviews
would over-act on an indirect signal.

### Rejected high-scoring candidates (optional but recommended)

Two contributors who scored in the top 10 but who I did not flag,
because the rating-shape signal that lifted them is sample noise on
this dataset:

- Hayden Garcia (`153905579397435570896`). Percentile 0.992 driven
  almost entirely by 100% extreme-rating share. Three rows in our
  sample, all 5-star. On a dataset where ratings are randomly assigned
  to templates (Q5), "all 5-star at n=3" is normal sampling
  variation. Profile-level removals are unremarkable for an active
  contributor at level 2.
- Harper Clark (`125401388030276460013`). Percentile 0.983, same
  reasoning - 5 rows, all 5-star, including templates whose
  sentiment does not match an extreme-positive reviewer hypothesis.
  Net: the rating-shape signal is not strong enough to override the
  synthetic-data caveat on this footprint.

I include the rejections because the suspicion score is a directional
signal, not a verdict, and a Lead-level analyst would never just
forward the top three from the model without doing this sanity pass.

---

## Q5 - One pattern, what you noticed

The PDF has Q5 split into two boxes - the observation itself, and a
separate "show your work" box for the procedural trail. Drafts for
each are below.

### Your observation (3-6 sentences)

> The dataset's text reviews appear to be drawn from a small bank of
> template strings rather than authored independently by each
> contributor: the 375 non-empty `review` rows come from only 48
> distinct strings, 373 of the 375 share their text with at least
> one other row, and each template appears across multiple
> contributors and multiple CIDs while staying in a single language
> (median 4 CIDs per template, max 9). The stranger half of the
> finding is that the explicitly negative templates - "Wait time was
> unacceptable, almost 45 minutes for a simple order." (17 rows) and
> "Terrible experience from start to finish, would not recommend to
> anyone." (15 rows) - are rated 5-star 11 and 8 times respectively,
> a sentiment/rating decoupling that does not occur in real reviewer
> behaviour. I noticed it while building the near-duplicate detector
> for Q4: pairwise-Jaccard returned exactly 2,030 pairs at every
> threshold from 0.5 to 0.9, which only happens if every duplicate
> pair is essentially exact-match, and a `value_counts` on `review`
> plus a template-by-rating cross-tab then confirmed both the
> template bank and the rating-independent-of-text assignment. This
> matters downstream because any suspicion model that uses text
> similarity, sentiment/rating mismatch, language diversity, or
> in-dataset CID footprint as features will be measuring sampler
> artefacts on this data rather than reviewer behaviour - my Q4
> model drops those features and leans on profile-level priors that
> are not visibly affected by the same generation process. The
> honest question back to the team that produced the data is whether
> this template-bank shape is what production review data actually
> looks like or whether it is screener-specific, because the answer
> changes which features are even usable in a real Trust & Safety
> model.

### Show your work - what you did to find it

This is the separate box. It should be a procedural narrative, not a
restatement of the conclusion. Here is the trail in the order I
actually walked it:

> 1. Building a near-duplicate detector for the Q4 suspicion model
>    (`src/review_integrity/text_similarity.py`). Shingled the
>    review text into 5-grams of tokens and computed pairwise
>    Jaccard similarity across the 375 text reviews. The pair count
>    came out to **2,030 pairs at threshold 0.5**, which felt high
>    for a 375-review corpus.
> 2. Recomputed at thresholds 0.6, 0.7, 0.8, 0.9 to find a reasonable
>    cutoff. **Every threshold returned exactly 2,030 pairs**, which
>    can only happen if every pair the detector finds is at Jaccard
>    close to 1.0. That was the first "huh" moment.
> 3. Confirmed with a `collections.Counter` on the `review` column:
>    375 text reviews, only 48 distinct strings. Top template
>    "Ordered online and everything arrived correctly and on time,
>    zero complaints." appears 20 times, second-top 20 times,
>    and the distribution stays heavy through the long tail.
> 4. Asked the natural follow-up: are templates assigned at random,
>    or does each contributor have their own template style?
>    Computed the share of each contributor's text reviews that
>    repeat another row's exact text - **373 of 375 rows share text
>    with at least one other row**, and all 117 contributors with
>    text reviews use at least one repeated template. So the
>    sampling is not contributor-bound.
> 5. Asked whether ratings honour the template's sentiment. For each
>    of the negative-sentiment template prefixes I cross-tabulated
>    `rating` against the template. "Wait time was unacceptable":
>    11 of 17 rated 5-star. "Terrible experience from start to
>    finish": 8 of 15 rated 5-star. "Genuinely disappointed": 9 of
>    16 rated 5-star. The ratings are clearly not the contributor's
>    reaction to the template they were assigned.
> 6. Checked the natural escape hatches - is the *language*
>    template-bound, or randomly assigned? Each unique template
>    appears in exactly one language across all its instances, so
>    language is a property of the template string, consistent with
>    a template bank rather than authored translation. Are
>    timestamps and CIDs per-contributor coherent, or independently
>    drawn? For contributors with at least 4 rows in our sample
>    (n=79), every one of them spans at least 4 distinct CIDs
>    (median 5) and at least 222 days of timestamp range (median
>    805). That uniform spread is also consistent with independent
>    random assignment, not an organic reviewer footprint.
> 7. Looked for an in-dataset signal that *would* survive this
>    generation process and could anchor the Q4 model - the
>    profile-level removal counts and the response/edit timestamps
>    are the only fields that the sampler did not visibly touch.
>    Q4's `synthetic-aware` feature spec is the result of that
>    survey.
>
> Notebook `notebooks/04_q5_observation.ipynb` contains the full
> query trail with output cells, and the per-template rating
> cross-tab is the most direct evidence in case anyone wants to
> reproduce the finding from one block of code.

---

## Optional reflection (PDF's questions 1-3)

You can include these in the PDF or skip - they are explicitly
optional.

### 1. Additional signals and starting thresholds

The single highest-value signal not in this CSV is IP / device
fingerprint or its hash - a feature like "number of other contributors
sharing an IP within N days" would dominate the model in any real
production setting. Beyond that I would want account creation date
(to flag young accounts reviewing high-value CIDs), inter-contributor
proximity (the share of business CIDs two contributors have both
reviewed in a short window, which is the review-pod fingerprint),
cross-platform footprint (sock puppets typically exist on only one
platform), photo EXIF metadata, and edit history rather than just
last-updated.

Reasonable starting thresholds, calibrated to a target of roughly
5% of the population flagged on day one:

- Shared-IP share with another contributor in the prior 30 days >=
  30%: flag for manual review.
- Account age below 30 days AND >=3 distinct high-value CIDs in the
  first 7 days: suppress pending review.
- Edit-after-reply count >=2 in any rolling 6 months: flag for manual
  review.
- Removal rate above 80% on a profile with >=5 lifetime entries:
  escalate.

All thresholds should be revisited after the first month of labelled
review outcomes, where an analyst confirms or rejects each flagged
contributor.

### 2. Data quality issues, edge cases, ambiguities

The biggest one is in Q5 above - the dataset is template-drawn. After
that, the two that bit me: Sawyer Thomas's profile counters being
internally inconsistent with the row records (3 rating-only rows in
our sample versus 1 lifetime rating on the profile), which I had to
treat as a signal in itself rather than an explanation; and naive
timestamps with no timezone marker, which I parsed consistently as
UTC under the working assumption that the offset cancels in any
subtraction. `hasPhotos` being a boolean rather than a count cost me
the ability to distinguish "one photo" from "twenty", which would
have been a useful sub-signal.

### 3. Productionisation worries

Three, in order. First, survivorship bias on the removal-rate
features - once a screener like this starts suppressing reviews, the
population's `rating_removal_rate` distribution shifts because *our*
enforcement is contributing to it, and the synthetic-aware spec
already leans hard on removal rates. Mitigation is to track "removed
by us" versus "removed by Google" separately and keep the model
focused on the latter. Second, threshold drift - "top 1%" is a
moving target if the population's behaviour evolves, so the raw-score
distribution needs daily monitoring and a fall-back to absolute
thresholds if drift exceeds a documented bound. Third, false-positive
brand asymmetry - suppressing a legitimate small business's reviews
is far more visible than failing to suppress an illegitimate one,
which is why the most aggressive automatic action in this prototype
caps at "suppress pending review" and there is no automatic ban tier.
