"""Command-line workflows for private, reproducible capstone analysis."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

from .io import load_config, profile, read_export, write_csv
from .kb import exact_article_search, make_review_template, rank_articles, summarize_gaps
from .linking import link_intercom_jira, linkage_summary
from .process import assess_process
from .exploration import summarize_topics
from .visualization import plot_counts


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="travelwits-analysis", description=__doc__)
    parser.add_argument("--mapping", default="configs/column_mapping.example.json", help="Canonical-to-source JSON column mapping")
    sub = parser.add_subparsers(dest="command", required=True)

    def add_input(p: argparse.ArgumentParser, *kinds: str) -> None:
        for kind in kinds:
            p.add_argument(f"--{kind}", required=True, type=Path)
        p.add_argument("--out", required=True, type=Path)

    p = sub.add_parser("validate", help="Field-level completeness; no confidential text in report")
    add_input(p, "intercom", "jira", "articles")
    p = sub.add_parser("topics", help="Count pre-annotated topics without inferring labels")
    add_input(p, "intercom", "jira")
    p = sub.add_parser("plot", help="Plot aggregate counts from a CSV")
    p.add_argument("--input", required=True, type=Path)
    p.add_argument("--label", required=True)
    p.add_argument("--value", required=True)
    p.add_argument("--out", required=True, type=Path)
    p = sub.add_parser("link", help="Exact Intercom–Jira linkage")
    add_input(p, "intercom", "jira")
    p = sub.add_parser("assess", help="Four-area process metrics with explicit denominators")
    add_input(p, "intercom", "jira")
    p = sub.add_parser("kb-rank", help="Rank top-k candidate articles per Jira ticket")
    add_input(p, "jira", "articles")
    p.add_argument("--top-k", type=int, default=7)
    p = sub.add_parser("kb-search", help="Literal exact phrase search in articles")
    add_input(p, "articles")
    p.add_argument("--phrase", required=True)
    p = sub.add_parser("kb-summarize", help="Summarize evidence-backed, manually reviewed gap labels")
    p.add_argument("--jira", required=True, type=Path)
    p.add_argument("--reviews", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path, help="Output directory")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "plot":
            print(plot_counts(pd.read_csv(args.input), args.label, args.value, args.out))
            return 0
        mapping = load_config(args.mapping)
        if args.command == "kb-summarize":
            jira = read_export(args.jira, "jira", mapping)
            reviews = pd.read_csv(args.reviews, dtype="string", keep_default_na=False)
            categories, subcategories = summarize_gaps(reviews, jira)
            print(write_csv(categories, args.out / "gap_categories.csv"))
            print(write_csv(subcategories, args.out / "gap_subcategories.csv"))
            return 0

        data = {kind: read_export(getattr(args, kind), kind, mapping)
                for kind in ("intercom", "jira", "articles") if hasattr(args, kind)}
        if args.command == "validate":
            result = pd.concat([profile(frame, kind) for kind, frame in data.items()], ignore_index=True)
            print(write_csv(result, args.out))
        elif args.command == "topics":
            print(write_csv(summarize_topics(data), args.out))
        elif args.command == "link":
            linked = link_intercom_jira(data["intercom"], data["jira"])
            # Linkage audit only: avoid exporting joined customer text by default.
            print(write_csv(linkage_summary(linked), args.out))
        elif args.command == "assess":
            linked = link_intercom_jira(data["intercom"], data["jira"])
            print(write_csv(assess_process(linked), args.out))
        elif args.command == "kb-rank":
            candidates = rank_articles(data["jira"], data["articles"], top_k=args.top_k)
            print(write_csv(make_review_template(candidates), args.out))
        elif args.command == "kb-search":
            print(write_csv(exact_article_search(data["articles"], args.phrase), args.out))
    except (OSError, ValueError, KeyError, pd.errors.ParserError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
