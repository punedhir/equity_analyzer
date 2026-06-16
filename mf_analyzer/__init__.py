"""
mf_analyzer/__init__.py
High-level API for the MF Analyzer module.
"""
import logging
from pathlib import Path

from mf_analyzer import downloaders, parsers, analyzer
from config import cfg

logger = logging.getLogger(__name__)


def run(categories: list[str] | None = None, skip_download: bool = False) -> Path:
    """
    Full MF Analyzer pipeline:
      1. Download PDFs for the last 3 months (all sources, or filtered by category).
      2. Parse PDFs to extract holdings.
      3. Run LLM trend analysis on diffs.
      4. Save and return the report path.

    Args:
        categories: e.g. ["flexi_cap"] — None means all.
        skip_download: If True, use whatever PDFs are already on disk.
    """
    cfg.ensure_dirs()

    # Step 1 — Download
    if not skip_download:
        logger.info("=== Step 1: Downloading PDFs ===")
        download_results = downloaders.run_all(categories=categories)
        all_paths: list[Path] = [p for paths in download_results.values() for p in paths]
    else:
        logger.info("=== Step 1: Skipping download (--skip-download flag) ===")
        all_paths = _collect_existing_pdfs(categories)

    if not all_paths:
        logger.warning("No PDFs available. Exiting MF Analyzer.")
        return Path()

    # Step 2 — Parse
    logger.info(f"=== Step 2: Parsing {len(all_paths)} PDF(s) ===")
    parsed_reports = parsers.parse_all(all_paths)

    if not parsed_reports:
        logger.warning("No holdings extracted from PDFs. Check parser logs.")
        return Path()

    # Step 3 & 4 — Analyze + Save
    logger.info("=== Step 3: Running LLM Trend Analysis ===")
    report_path = analyzer.run(parsed_reports)

    logger.info(f"=== Done. Report: {report_path} ===")
    return report_path


def _collect_existing_pdfs(categories: list[str] | None) -> list[Path]:
    """Collect all PDFs already downloaded to mf_data subdirectories."""
    from mf_analyzer.sources import CATEGORY_DIRS
    paths = []
    dirs_to_scan = (
        [cfg.MF_DATA_DIR / CATEGORY_DIRS[c] for c in categories if c in CATEGORY_DIRS]
        if categories
        else [cfg.MF_DATA_DIR / d for d in CATEGORY_DIRS.values()]
    )
    for d in dirs_to_scan:
        paths.extend(sorted(d.glob("*.pdf")))
    return paths
