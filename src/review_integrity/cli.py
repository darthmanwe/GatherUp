"""Command-line entry point.

Usage::

    python -m review_integrity.cli answers --data <csv> --template <csv> --out <csv>
    python -m review_integrity.cli score   --data <csv> --out <csv>
    python -m review_integrity.cli report  --scores <csv> --out <html>

These are thin wrappers so the Makefile and CI have a single shell-friendly
interface; all logic lives in the library modules.
"""

from __future__ import annotations

import click

from .io import load_dataset
from .questions import build_answers_csv
from .features import build_contributor_features
from .suspicion import score_contributors


@click.group()
def main() -> None:
    """Review integrity screener."""


@main.command()
@click.option("--data", required=True, type=click.Path(exists=True, dir_okay=False))
@click.option("--template", required=True, type=click.Path(exists=True, dir_okay=False))
@click.option("--out", required=True, type=click.Path(dir_okay=False))
def answers(data: str, template: str, out: str) -> None:
    """Compute Q1-Q3 and write the filled answers CSV."""
    df = load_dataset(data)
    filled = build_answers_csv(df, template, out)
    click.echo(f"Wrote {out} ({len(filled)} rows)")


@main.command()
@click.option("--data", required=True, type=click.Path(exists=True, dir_okay=False))
@click.option("--out", required=True, type=click.Path(dir_okay=False))
def score(data: str, out: str) -> None:
    """Compute per-contributor suspicion scores and write to CSV."""
    df = load_dataset(data)
    feats = build_contributor_features(df)
    result = score_contributors(feats)

    output = feats.copy()
    output["raw_score"] = result.raw_scores
    output["percentile"] = result.percentile_scores
    output["tier"] = result.tiers
    output = output.sort_values("percentile", ascending=False)
    output.to_csv(out)
    click.echo(f"Wrote {out} ({len(output)} contributors)")


@main.command()
@click.option("--scores", required=True, type=click.Path(exists=True, dir_okay=False))
@click.option("--out", required=True, type=click.Path(dir_okay=False))
def report(scores: str, out: str) -> None:
    """Render the HTML mini-Transparency-Report."""
    from .report import render_report

    render_report(scores_csv=scores, output_html=out)
    click.echo(f"Wrote {out}")


if __name__ == "__main__":
    main()
