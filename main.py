"""
main.py — CLI entry point for equity_project.

Usage examples:
  python main.py mf-analyzer
  python main.py mf-analyzer --categories flexi_cap multi_asset
  python main.py mf-analyzer --skip-download
  python main.py mf-analyzer --dry-run
"""
import argparse
import logging
import sys
from pathlib import Path

# ── bootstrap path so we can import project modules when running from project root
sys.path.insert(0, str(Path(__file__).parent))

from config import cfg


def _setup_logging() -> None:
    logging.basicConfig(
        level=getattr(logging, cfg.LOG_LEVEL, logging.INFO),
        format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


# ─────────────────────────────────────────────
# Sub-command handlers
# ─────────────────────────────────────────────

def cmd_mf_analyzer(args: argparse.Namespace) -> None:
    from mf_analyzer import run as mf_run

    if args.dry_run:
        _dry_run_mf_analyzer(args)
        return

    report_path = mf_run(
        categories=args.categories or None,
        skip_download=args.skip_download,
    )
    if report_path and report_path.exists():
        print(f"\n✅  Report generated: {report_path}")
        if args.print_report:
            print("\n" + "─" * 70)
            print(report_path.read_text())
    else:
        print("\n⚠️  No report was generated. Check logs above for details.")


def _dry_run_mf_analyzer(args: argparse.Namespace) -> None:
    """Dry run: show what would be downloaded without actually fetching."""
    from mf_analyzer.sources import SOURCES, CATEGORY_DIRS
    from datetime import date
    from dateutil.relativedelta import relativedelta

    print("\n🔍  DRY RUN — MF Analyzer")
    print("=" * 60)

    categories = args.categories or list(CATEGORY_DIRS.keys())
    today = date.today()
    months = [(today - relativedelta(months=i)).strftime("%Y-%m") for i in range(1, 4)]

    print(f"Target months : {', '.join(months)}")
    print(f"Categories    : {', '.join(categories)}")
    print(f"Data dir      : {cfg.MF_DATA_DIR}")
    print(f"Reports dir   : {cfg.REPORTS_DIR / 'mf_analyzer'}")
    print()

    for src in SOURCES:
        if src["category"] not in categories:
            continue
        dest = cfg.MF_DATA_DIR / CATEGORY_DIRS[src["category"]]
        existing = list(dest.glob(f"{src['amc']}_*.pdf"))
        print(f"  [{src['amc'].upper()}]  {src['name']}")
        print(f"    URL      : {src['url']}")
        print(f"    Dest dir : {dest}")
        print(f"    Existing : {[p.name for p in existing] or 'None'}")
        for m in months:
            expected = dest / f"{src['amc']}_{m}.pdf"
            status = "✅ exists" if expected.exists() else "⬇ would download"
            print(f"    {m} → {status}")
        print()

    print("LLM model     :", cfg.LLM_MODEL)
    api_set = bool(cfg.LLM_API_KEY and not cfg.LLM_API_KEY.startswith("your_"))
    print("API key set   :", "✅ Yes" if api_set else "❌ No (fallback report will be used)")
    print("\nDry run complete. Run without --dry-run to execute.")


# ─────────────────────────────────────────────
# Argument parser
# ─────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="equity_project",
        description="Equity research toolkit — modular analysis of MFs and more.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # ── mf-analyzer sub-command
    mf_parser = subparsers.add_parser(
        "mf-analyzer",
        help="Download & analyse Mutual Fund portfolio disclosures.",
    )
    mf_parser.add_argument(
        "--categories",
        nargs="+",
        choices=["flexi_cap", "multi_asset"],
        default=None,
        help="Limit to specific fund categories. Default: all.",
    )
    mf_parser.add_argument(
        "--skip-download",
        action="store_true",
        help="Skip downloading; use PDFs already on disk.",
    )
    mf_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would happen without downloading or analysing.",
    )
    mf_parser.add_argument(
        "--print-report",
        action="store_true",
        help="Print the generated report to stdout after saving.",
    )
    mf_parser.set_defaults(func=cmd_mf_analyzer)

    # ── placeholder for future modules
    # e.g. subparsers.add_parser("stock-screener", ...)

    return parser


# ─────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────

def main() -> None:
    _setup_logging()
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
