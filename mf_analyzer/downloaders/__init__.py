"""
mf_analyzer/downloaders/__init__.py
Orchestrates all AMC downloaders based on the sources registry.
"""
import importlib
import logging
from pathlib import Path

from mf_analyzer.sources import SOURCES, CATEGORY_DIRS
from config import cfg

logger = logging.getLogger(__name__)

# Map amc key → downloader module name
_DOWNLOADER_MAP = {
    "ppfas": "ppfas",
    "hdfc": "hdfc",
    "jio": "jio",
    # add new amc keys here as you add downloaders
}


def run_all(categories: list[str] | None = None) -> dict[str, list[Path]]:
    """
    Download PDFs for all sources (optionally filtered by category).
    Returns: {amc: [list of local file paths]}
    """
    cfg.ensure_dirs()
    results: dict[str, list[Path]] = {}

    for source in SOURCES:
        cat = source["category"]
        if categories and cat not in categories:
            continue

        amc = source["amc"]
        mod_name = _DOWNLOADER_MAP.get(amc)
        if not mod_name:
            logger.warning(f"No downloader registered for amc='{amc}', skipping.")
            continue

        dest_dir = cfg.MF_DATA_DIR / CATEGORY_DIRS[cat]
        try:
            mod = importlib.import_module(f"mf_analyzer.downloaders.{mod_name}")
            paths = mod.download(dest_dir=dest_dir, url=source["url"])
            results[amc] = paths
            logger.info(f"[{amc}] {len(paths)} file(s) ready.")
        except Exception as e:
            logger.error(f"[{amc}] Download failed: {e}")
            results[amc] = []

    return results
