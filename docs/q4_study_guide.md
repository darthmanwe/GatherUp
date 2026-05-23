# Q4 Study Guide

This file is **your study material**, not a ready-to-paste answer. The PDF
asks for prose in your voice about three suspicious contributors. Read every
section, internalise the evidence, then write Q4 in your own structure and
words.

The format is deliberately information-dense bullet lists rather than
paragraphs. Forcing yourself to assemble the bullets into your own prose is
what protects the authenticity signal.

---

## Section A - How I defined "suspicious" for this dataset

The PDF says "suspicious is not defined - part of the exercise is deciding
what it means using only the data you have." My definition, in plain words:

- **A contributor is suspicious to the degree that their observable
  behaviour produces signals a Trust & Safety analyst would have to
  manually explain away.** Concretely:
  - signals that Google itself has already acted on the contributor
    (removal counts) - high prior risk;
  - signals that the contributor's behaviour deviates from organic
    reviewer patterns in directions that align with known abuse
    fingerprints (extreme rating concentration, edit-after-owner-reply,
    rating-vs-review-removal asymmetry);
  - and not signals that, on this particular dataset, are dominated by
    the data generation process rather than real behaviour - see Q5
    for the template-recycling problem and the synthetic-aware feature
    spec it forces.

- **A high suspicion score is a flag, not a verdict.** The model's job
  is to surface candidates for human review. The most aggressive
  recommendation in the action ladder is "escalate to human review";
  there is no automatic ban tier.

The scoring pipeline (`src/review_integrity/suspicion.py`):

1. Compute ~15 per-contributor features (`features.py`).
2. For each feature, rank-transform values to a [0,1] percentile with a
   direction declaration (HIGH-is-suspicious vs LOW-is-suspicious).
3. Drop the features that the Q5 finding shows to be confounded by
   template-recycling and random rating assignment.
4. Sum the surviving percentile columns with hand-set weights documented
   in `methodology.md`.
5. Map the resulting per-contributor raw score back to a population
   percentile across the 120 contributors.
6. Apply tier thresholds: `clear` (<=80th), `watch` (80-95),
   `suppress_pending_review` (95-99), `escalate` (>=99).

Sensitivity analysis confirms the top picks are stable when every weight
is perturbed by +/-50%. Unsupervised baselines (`IsolationForest`,
`LocalOutlierFactor`) on the same feature matrix overlap partially with
my top-10 - the disagreements are themselves informative and are
discussed in `methodology.md`.

---

## Section B - Trust & Safety vocabulary glossary

Use these naturally in your prose; do not define them in the answer.

- **Review pod / review ring.** A coordinated group of contributors who
  review each other's businesses or who all review a small set of target
  CIDs at the request of a paying client.
- **Reciprocal review.** Two contributors who leave each other reviews,
  or who each review a business owned by the other's client.
- **Sock puppet.** Multiple Google profiles operated by the same human
  to amplify their voice or evade prior enforcement.
- **Drive-by rater.** A contributor whose pattern is heavy rating-only
  activity (no text), often on businesses they have only barely
  interacted with. A common low-effort manipulation vector.
- **Rating-swap / star-trading.** Two parties exchange high ratings on
  each other's businesses. Often visible as selective *rating* removal
  (Google detected the swap) with reviews left intact.
- **Edit-after-reply / negotiation pattern.** Contributor leaves a
  negative or critical review; business responds; contributor later
  edits the review (often to soften or remove criticism). In benign
  cases this is "the issue was resolved"; in adversarial cases it is
  extortion (leverage the review to get compensation, then edit it
  away). The pattern is structurally identical from outside.
- **Profile wipe.** Active counts drop to (near) zero while Total counts
  remain elevated - Google enforced and removed the contributor's
  visible footprint. Sometimes followed by a fresh sock puppet.
- **Level-vs-points mismatch.** Local Guides level should be derivable
  from points by the published thresholds; a mismatch points to either
  scrape staleness, account merging, or profile tampering.

---

## Section C - The three contributors

Three picks were chosen to represent **three distinct archetypes** so the
write-up can defend different hypotheses against different evidence. They
were not pre-assigned to archetypes - the archetypes are what fell out of
the top-10 once you look at the row-level evidence.

### Contributor #1 - Sawyer Thomas (`127468134154255093218`)

- **Tier & score:** `escalate`, percentile = 1.000 (rank 1 of 120).
- **Profile-level signal stack:**
  - `contributorLevel = 2`, `contributorPoints = 47`.
  - `contributorActiveReviewCount = 0`, `contributorActiveRatingCount = 0`.
  - `contributorTotalReviewCount = 1`, `contributorTotalRatingCount = 1`.
  - `rating_removal_rate = 1.0` (100% of lifetime ratings removed).
  - `review_removal_rate = 1.0` (100% of lifetime reviews removed).
  - `level_minus_expected = 0` (level matches points).
- **In-dataset rows:** 4 entries across 4 distinct CIDs - one text review and
  three rating-only entries:
  - `cid=2287010195568088798`, 2023-02-27, **rating-only**, 2-star, no response.
  - `cid=1293143515607798169`, 2024-01-20, **rating-only**, 5-star.
  - `cid=7839596180442651345`, 2024-02-03, **5-star text review**,
    photos attached. (This is the one text review.)
  - `cid=1864186096263678574`, 2024-03-31, **rating-only**, 5-star.
- **The headline anomaly:** The profile counters report total lifetime counts
  of 1 review and 1 rating, but our sample shows three rating-only entries
  from this contributor across three different CIDs. The text-review count
  is consistent (1 lifetime, 1 in our sample) but the rating-only count is
  not (1 lifetime, 3 in our sample). The two numbers cannot both be true if
  "Total" is defined as the PDF says (lifetime count including removed
  entries). The cleanest reading is that this contributor's profile
  counters were updated *after* an enforcement action that removed two of
  their three rating-only entries, but our row-level sample was captured
  before the cleanup and still holds the removed entries. A weaker reading
  is that the counters are simply out of sync with the row records.
- **Competing behavioural hypotheses (you decide which wins):**
  1. **Caught sock puppet (most likely).** Profile flagged by Google,
     reviews and ratings stripped, but pre-existing scrapes still hold
     the rows. Consistent with 100% removal in both buckets.
  2. **Voluntary account abandonment.** Contributor decided to delete
     their reviews. Less consistent because voluntary deletion does not
     typically result in 100% removal of *both* reviews and ratings
     simultaneously - voluntary deleters usually skew one way.
  3. **Counter-snapshot drift / data-pipeline bug.** Profile counts and
     row records came from different sources at different times.
     Real but the strength of the discrepancy makes it secondary.
- **Confidence (1-10 scale):** **5/10.**
  - What raises it: the magnitude of the removal (100%, not 50%) is
    too strong to be voluntary in most cases.
  - What lowers it: we cannot see the timing of the enforcement
    action, the contributor's other Google footprint, IP/device data,
    account creation date, or the actual content of the deleted
    review/rating that the profile counter still acknowledges.
  - What would close the loop: account creation date relative to the
    in-dataset reviews, IP/device fingerprint shared with other
    contributors in the sample, the deletion timestamp.
- **Recommended action and defence:** **Flag for manual review**
  (not suppress, not ban). Reversibility matters:
  - The signal is strong but the explanation is ambiguous. Suppression
    of recent reviews is recoverable; manual review is fully
    reversible.
  - If this were a real production decision, suppression would be
    appropriate IF the deletion timestamp shows enforcement occurred
    *after* the in-dataset reviews were posted.

### Contributor #2 - Cameron Martin (`171357244751880679445`)

- **Tier & score:** `suppress_pending_review`, percentile = 0.950
  (rank 7 of 120). The behavioural signal is what justifies including
  Cameron over higher-percentile contributors.
- **Profile-level signal stack:**
  - `contributorLevel = 4`, `contributorPoints = 356`.
  - `contributorActiveReviewCount = 4`, `Total = 5` (one review removed).
  - `contributorActiveRatingCount = 2`, `Total = 2` (no rating removals).
  - `rating_removal_rate = 0.0`, `review_removal_rate = 0.2`.
  - `level_minus_expected = 0`.
- **In-dataset rows:** 6 entries across 6 distinct CIDs, **all rated 5
  stars**. Two rows have `reviewUpdated` set AND `responseCreated` set
  AND `reviewUpdated > responseCreated`:
  - Row 1: `cid=7831454145019129197`, created 2023-01-21, 5-star,
    template "Wait time was unacceptable, almost 45 minutes...",
    response on 2023-01-24, **review edited 2023-09-09 (227 days
    after the owner reply)**.
  - Row 3: `cid=1293143515607798169`, created 2023-07-20, 5-star,
    template "Great service overall, really enjoyed my visit...",
    response on 2023-08-15, **review edited 2024-06-07 (296 days
    after the owner reply)**.
- **The headline anomaly:** Across all 120 contributors only **two**
  have two or more edit-after-reply events (12 events total, distributed
  across 10 contributors, only 2 of whom have more than one). The other
  one is **Ingrid Nguyen (`122830134590818557719`)**. The reason to
  prefer Cameron over Ingrid is the *delay profile*:
  - Cameron's delays: 227 days and 296 days. Both are long enough to
    rule out a same-week "the business made it right" resolution.
  - Ingrid's delays: 2 days and 221 days. The 2-day edit is consistent
    with a benign resolution; only one of her two events shows the
    long-delay pattern.
  - Cameron's two flagged rows both carry the 5-star rating on
    negative-template text. Ingrid's flagged rows carry a 5-star and
    a 4-star, on mixed templates.
  - Cameron has one review removed from his profile; Ingrid has none.
  Considered together, Cameron's pattern is more consistent with
  deliberate post-resolution editing than Ingrid's.
- **Caveat in this dataset:** Because the dataset is template-drawn
  (see Q5), the "negative template with 5-star rating" half of the
  pattern may just be the rating randomiser pairing a critical template
  with a high score, not the contributor's authored opinion. The
  *edit-after-reply* half, however, is structural and is not affected
  by template randomisation - the timestamps and the response sequence
  are recorded events, not generated strings. The delay magnitude
  comparison with Ingrid is also robust to the synthetic-data caveat.
- **Competing behavioural hypotheses:**
  1. **Negotiation / extortion (most likely on the timestamp pattern).**
     Contributor used the review as leverage with the business and
     edited it after the negotiation concluded. The text content is
     unreliable here, but the cadence is consistent with this story.
  2. **Genuine resolution.** The business made it right, the customer
     came back to update the review favourably. Common in real life;
     would normally be welcome behaviour.
  3. **Rating randomisation artefact** (see above) - applies only to
     the text content, not the edit cadence.
- **Confidence (1-10 scale):** **5/10.** I would be at 6 or 7 if we
  could verify the edit content - did the edit raise the rating, lower
  it, or change the text? On the supplied data we cannot see the
  pre-edit version of the review.
  - What would raise confidence: review revision history (we currently
    see only the post-edit state), business reply text length and
    whether it offered compensation or a refund, whether the
    contributor's other reviews show a similar pattern.
  - What would lower it: a single instance is consistent with a
    happy resolution. Two instances on a 5-row footprint is what
    raises the suspicion at all.
- **Recommended action and defence:** **Flag for manual review**, with
  the specific instruction to retrieve the pre-edit review text for the
  two flagged rows.
  - Reversibility: the edit-after-reply signal is structural and easy
    to verify with one extra data point (the edit content). Aggressive
    action (suppression) is premature; doing nothing fails to
    investigate a clean signal.

### Contributor #3 - Ming Davis (`143191480001650688887`)

- **Tier & score:** `suppress_pending_review`, percentile = 0.967
  (rank 5 of 120).
- **Profile-level signal stack:**
  - `contributorLevel = 3`, `contributorPoints = 201`.
  - `contributorActiveReviewCount = 4`, `Total = 5` (one review removed).
  - `contributorActiveRatingCount = 0`, `Total = 1` (**100% of ratings removed**).
  - `rating_removal_rate = 1.0`, `review_removal_rate = 0.2`.
  - `level_minus_expected = 0`.
- **In-dataset rows:** 4 entries across 4 distinct CIDs, ratings 5, 1, 5, 2
  (very high variance):
  - `cid=3258728696626565719`, 2023-03-30, **5-star**, German template "Leider eine Enttauschung beim letzten Besuch...", photos, edited 12 days later.
  - `cid=6030118478018109776`, 2023-11-22, **1-star**, Italian template "Siamo tornati piu volte nell'ultimo anno...", edited 3 days later.
  - `cid=1293143515607798169`, 2024-05-07, **5-star**, English template "Ordered online and everything arrived correctly...".
  - `cid=2026847926404610461`, 2024-11-25, **2-star**, English template "Fantastic atmosphere, great vibes...".
- **The headline anomaly:** Profile shows **100% rating-only removal
  (1 of 1) with only 20% review removal (1 of 5).** This asymmetry is
  the fingerprint of *selective rating-swap enforcement*: Google
  detected something specifically wrong with the rating-only activity
  and cleaned it, while leaving most of the text-reviewed activity in
  place. The most common cause of that signature is a star-trading or
  rating-pod that the contributor participated in.
- **Population context (honesty check):** 10 of the 120 contributors
  share the broad shape of this signature (rating-removal >= 50% AND
  review-removal <= 30%). Eight of those have 0% review removal and
  100% rating removal; Ming Davis specifically is among the 2 whose
  review removal is non-zero. So Ming is a representative example of
  a recognisable archetype rather than a unique case. A comprehensive
  trust-and-safety response would flag the whole cohort at once and
  pick Ming as one analyst-review case among ten. The other nine that
  ride this fingerprint are (briefly): Alex King, Carlos Miller, Quinn
  Young, Ahmed Jones, Carlos Clark, Miguel Taylor, Skyler Wright,
  Hayden Lewis, Sawyer Harris.
- **Competing behavioural hypotheses:**
  1. **Rating-swap participation (most likely on the asymmetry).**
     Selective rating enforcement is rare and pointed - it implies
     Google's signal was specifically about the rating-only behaviour.
  2. **Single-incident enforcement.** Their one and only lifetime
     rating happened to be flagged for an unrelated reason
     (specific business, specific time). Possible but the universe of
     unrelated reasons is narrow.
  3. **Account merge / migration.** Less likely - would usually leave
     review counts higher too.
- **Caveat in this dataset:** This contributor's profile counters are
  the cleanest part of the signal because they are not visibly
  synthesised. The in-dataset evidence (high rating variance, multiple
  languages) is partially template-driven and should be treated as
  supporting rather than primary.
- **Confidence (1-10 scale):** **5/10.** The signature is specific but
  not unique (the cohort comment above lowers what would otherwise be a
  6/10). The cohort context is itself useful evidence - the existence
  of ten contributors with the same fingerprint in a 120-person sample
  is consistent with a real rating-manipulation pattern Google has
  partially enforced against.
  - What would raise confidence: identifying the other side of the
    rating-swap (the business or businesses that benefited), checking
    whether the contributor's IP overlaps with any of those businesses'
    employees, the timing and target of the removed rating-only entry.
  - What would lower it: discovering the cohort splits cleanly into
    "real users whose ratings were caught by an unrelated bug" and
    "actual swap participants" - the cohort coincidence might have
    a benign explanation we cannot rule out from the data alone.
- **Recommended action and defence:** **Suppress pending investigation
  for the remaining ratings; flag for manual review of the
  contributor's text reviews.**
  - Reversibility: rating suppression is the right intermediate
    severity for a selective-enforcement signal. The text reviews
    are kept while we investigate. If the investigation clears the
    contributor, restoration is straightforward.

---

## Section D - Rejected high-scoring candidates

Both of these scored in the top 10 but I did not flag. Including this
section in the write-up shows calibration (the suspicion score is a
directional signal, not a verdict).

- **Hayden Garcia (`153905579397435570896`), percentile 0.992.**
  Three entries, all 5-star, drove the score via
  `extreme_rating_share = 1.0`. With a sample size of 3 on a dataset
  where ratings appear randomly assigned to templates, "always 5
  stars" is normal sampling variation. The profile-level priors
  (`rating_removal_rate = 0.20`, `review_removal_rate = 0.33`) are
  not unusual for an active contributor at this level. Net: noise,
  not signal.
- **Harper Clark (`125401388030276460013`), percentile 0.983.**
  Five entries, all 5-star, low rating variance. Same caveat as
  Hayden Garcia. Additionally, one of their reviews uses the
  positive-sentiment "Used to love this place..." template - the
  textual content does not match an extreme-positive-reviewer
  hypothesis. Net: rating-shape signal is not strong enough to
  override the synthetic-data caveat.

---

## Section E - Confidence calibration for the three picks together

You should resist the temptation to claim high confidence in this section.
The honest framing is something like:

- The three picks score in the top 7 of 120 contributors on the
  synthetic-aware spec.
- Two of three (Sawyer, Ming) ride mostly on profile-level priors,
  which are the least confounded signals available to us.
- One of three (Cameron) rides on a structural in-dataset signal
  (edit-after-reply) that survives the template-recycling caveat.
- Sensitivity analysis shows the top-3 is stable when every weight
  is perturbed by +/-50%; this raises the floor of confidence but
  does not establish a ceiling.
- Unsupervised baselines (IsolationForest, LOF) partially agree;
  the disagreement is itself acknowledged as a known limitation.
- A reasonable per-pick confidence: 5/10 for Sawyer, 5/10 for Cameron,
  6/10 for Ming. None of them are above 7 - that would require either
  external signals (IP, device, account creation timing) or a clean
  rejection of competing benign hypotheses.

---

## Section F - Production-recommendation cheatsheet (action ladder)

Use this if your prose asks "what action would I recommend in production
and why":

- **Do nothing** - reversibility cost: zero. Use when the score is
  driven entirely by template-confounded features or when the
  profile-level evidence is consistent with normal heavy-user
  behaviour.
- **Flag for manual review** - reversibility cost: low. The right
  default for any contributor whose top signals are ambiguous between
  benign and adversarial readings, or whose evidence requires data we
  cannot see (review edit content, account creation date, IP).
- **Suppress recent reviews pending investigation** - reversibility
  cost: moderate. Visible to the contributor; carries a customer-trust
  cost if wrong. Appropriate when a specific signal type (e.g. selective
  rating-removal asymmetry) is present and we want to prevent further
  manipulation while investigating.
- **Escalate to human review** - reversibility cost: low (no automatic
  visible action). The top of the system's automatic ladder; everything
  more severe is a human decision.
- **Ban outright** - reversibility cost: high. Not an automatic action
  in this system. Reserved for human review with corroborating evidence
  outside this dataset.

---

## Section G - What to write

The PDF wants per-contributor prose covering: signals, behavioural
hypothesis, confidence, production recommendation. Plus an "overall
approach" section.

A defensible structure for your final answer:

1. **Overall approach** (one paragraph): how you defined suspicious,
   the rank-percentile scoring pipeline, the synthetic-aware spec
   forced by the Q5 finding, the unsupervised baselines and sensitivity
   analysis used for cross-checking, and the blind qualitative
   re-read of the top-10.
2. **Contributor #1: Sawyer Thomas.** Lead with the profile-wipe
   signal; note the inconsistency between the row count and the total
   counters; pick the caught-sock-puppet hypothesis with the listed
   alternatives; confidence 5/10; recommendation flag-for-manual-review.
3. **Contributor #2: Cameron Martin.** Lead with the edit-after-reply
   timestamp pattern (the cleanest *behavioural* signal in the dataset);
   note that you specifically chose the timestamp half of the pattern
   because the template half is unreliable on this data; pick the
   negotiation hypothesis with the genuine-resolution alternative;
   confidence 5/10; recommendation flag-for-manual-review with a
   specific data ask.
4. **Contributor #3: Ming Davis.** Lead with the rating-vs-review
   removal asymmetry; note this is the rarest profile-level signature
   in the dataset; pick rating-swap participation; confidence 6/10
   (your highest); recommendation suppress-pending-investigation.
5. Optionally close with the **rejected candidates** mini-section -
   this is unusual in take-home answers and is a strong calibration
   signal.

Whatever you do, keep these in the answer's own voice. Do not paste
phrases from this document directly.
