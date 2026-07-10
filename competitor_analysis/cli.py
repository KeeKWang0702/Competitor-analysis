from __future__ import annotations

import argparse
from pathlib import Path

from .config import load_config
from .scraper import analyze_sku


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="competitor-analysis",
        description="Find competitor product URLs for a Home Depot SKU and write a report.",
    )
    parser.add_argument("sku", help="Home Depot SKU or item number to analyze")
    parser.add_argument("--config", help="Path to JSON config defining home company and competitors")
    parser.add_argument("--output", default="competitor_report.csv", help="CSV report path")
    parser.add_argument("--html", dest="html_output", help="Optional HTML report path")
    parser.add_argument("--delay", type=float, default=1.0, help="Delay in seconds between competitor searches")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    config = load_config(args.config)
    output = Path(args.output)
    html_output = Path(args.html_output) if args.html_output else None
    seed = analyze_sku(args.sku, config, output, html_output=html_output, delay=args.delay)
    print(f"Analyzed SKU {seed.sku}: {seed.title}")
    print(f"CSV report written to {output}")
    if html_output:
        print(f"HTML report written to {html_output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
