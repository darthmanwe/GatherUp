"""Render a mini "Transparency Report" HTML file from suspicion_scores.csv.

This is one of the optional Lead-level extras described in the README. It is
intentionally tiny - one Jinja2 template, no JS, no external assets - so it
opens directly in any browser without a server. The contents mirror the
column structure of `outputs/suspicion_scores.csv` plus a per-tier headline
summary.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from jinja2 import Template


_HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Review Integrity Mini-Transparency Report</title>
<style>
  body { font-family: -apple-system, system-ui, sans-serif; margin: 2rem auto; max-width: 1100px; color: #222; line-height: 1.45; }
  h1 { margin-bottom: 0.2rem; }
  .subtitle { color: #666; margin-bottom: 1.5rem; }
  .tier-summary { display: flex; gap: 1rem; margin: 1.5rem 0; }
  .tier { padding: 0.8rem 1rem; border-radius: 6px; flex: 1; }
  .tier-clear { background: #eef7ee; border-left: 4px solid #6ea36e; }
  .tier-watch { background: #fff7e6; border-left: 4px solid #d29c2f; }
  .tier-suppress_pending_review { background: #fde8d8; border-left: 4px solid #c5680b; }
  .tier-escalate { background: #fbe1e1; border-left: 4px solid #b03030; }
  .tier h3 { margin: 0 0 0.3rem; font-size: 1rem; }
  .tier .n { font-size: 1.7rem; font-weight: 600; }
  table { border-collapse: collapse; width: 100%; margin-top: 1rem; font-size: 0.92rem; }
  th, td { border-bottom: 1px solid #e5e5e5; padding: 0.45rem 0.6rem; text-align: left; }
  th { background: #f7f7f7; font-weight: 600; }
  tr.escalate { background: #fdf3f3; }
  tr.suppress_pending_review { background: #fdf6ee; }
  tr.watch { background: #fefcf2; }
  .small { font-size: 0.8rem; color: #777; margin-top: 2rem; }
  code { background: #f3f3f3; padding: 0 0.3rem; border-radius: 3px; }
</style>
</head>
<body>
<h1>Review Integrity - Mini Transparency Report</h1>
<div class="subtitle">
  Per-contributor suspicion scores from the GatherUp screener exercise.
  Generated from <code>{{ scores_path }}</code> on {{ generated_at }}.
</div>

<div class="tier-summary">
{% for tier in tier_order %}
  <div class="tier tier-{{ tier }}">
    <h3>{{ tier_labels[tier] }}</h3>
    <div class="n">{{ tier_counts.get(tier, 0) }}</div>
    <div class="small">{{ tier_descriptions[tier] }}</div>
  </div>
{% endfor %}
</div>

<h2>Top {{ top_n }} contributors by suspicion percentile</h2>
<table>
  <tr>
    <th>#</th>
    <th>contributorName</th>
    <th>contributorId</th>
    <th>percentile</th>
    <th>tier</th>
    <th>rating removal</th>
    <th>review removal</th>
    <th>extreme rating share</th>
    <th>edit-after-reply</th>
    <th>activity</th>
  </tr>
{% for row in top_rows %}
  <tr class="{{ row['tier'] }}">
    <td>{{ loop.index }}</td>
    <td>{{ row['contributorName'] }}</td>
    <td><code>{{ row['contributorId'] }}</code></td>
    <td>{{ "%.3f"|format(row['percentile']) }}</td>
    <td>{{ row['tier'] }}</td>
    <td>{{ "%.2f"|format(row['rating_removal_rate']) }}</td>
    <td>{{ "%.2f"|format(row['review_removal_rate']) }}</td>
    <td>{{ "%.2f"|format(row['extreme_rating_share']) }}</td>
    <td>{{ row['edit_after_owner_reply'] }}</td>
    <td>{{ row['total_activity'] }}</td>
  </tr>
{% endfor %}
</table>

<div class="small">
  Tiers are defined by population percentile: clear (&le;80th), watch (80-95),
  suppress_pending_review (95-99), escalate (&ge;99). See
  <code>docs/methodology.md</code> for feature weights, limitations, and the
  synthetic-data caveats that motivate the synthetic-aware spec.
</div>

</body>
</html>
"""


_TIER_LABELS = {
    "clear": "Clear",
    "watch": "Watch",
    "suppress_pending_review": "Suppress pending review",
    "escalate": "Escalate to human review",
}

_TIER_DESCRIPTIONS = {
    "clear": "Below the 80th percentile; no automatic action.",
    "watch": "Between the 80th and 95th percentile; passive monitoring only.",
    "suppress_pending_review": "Between the 95th and 99th percentile; recent reviews hidden until investigated.",
    "escalate": "Top 1% of the population; manual analyst review required.",
}


def render_report(
    scores_csv: str | Path,
    output_html: str | Path,
    *,
    top_n: int = 15,
) -> None:
    scores = pd.read_csv(scores_csv, dtype={"contributorId": str})
    scores = scores.sort_values("percentile", ascending=False).reset_index(drop=True)
    top_rows = scores.head(top_n).to_dict(orient="records")
    tier_counts = scores["tier"].value_counts().to_dict()

    rendered = Template(_HTML_TEMPLATE).render(
        scores_path=str(scores_csv),
        generated_at=pd.Timestamp.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
        tier_order=("clear", "watch", "suppress_pending_review", "escalate"),
        tier_labels=_TIER_LABELS,
        tier_descriptions=_TIER_DESCRIPTIONS,
        tier_counts=tier_counts,
        top_rows=top_rows,
        top_n=top_n,
    )
    Path(output_html).write_text(rendered, encoding="utf-8")
