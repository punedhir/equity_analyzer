"""
mf_analyzer/parsers/__init__.py
Extracts holdings data from portfolio disclosure PDFs.
Returns a normalised structure:
  {
    "amc": "ppfas",
    "month": "2025-03",
    "holdings": [
      {"name": "Infosys Ltd", "isin": "INE009A01021", "pct": 8.52, "value_cr": 4321.5},
      ...
    ]
  }
"""
import re
import logging
from pathlib import Path

import pdfplumber

logger = logging.getLogger(__name__)

# Regex patterns for common data points
_PCT_RE = re.compile(r"(\d{1,3}\.\d{1,4})\s*%?")
_ISIN_RE = re.compile(r"\b(INE[A-Z0-9]{9}|US[0-9]{9}[0-9])\b")
_MONTH_RE = re.compile(r"(\d{4})[_\-](\d{2})")


def _infer_month_from_filename(path: Path) -> str:
    m = _MONTH_RE.search(path.stem)
    if m:
        return f"{m.group(1)}-{m.group(2)}"
    return "unknown"


def _infer_amc_from_filename(path: Path) -> str:
    name = path.stem.lower()
    for amc in ["ppfas", "hdfc", "jio"]:
        if name.startswith(amc):
            return amc
    return "unknown"


def parse_pdf(pdf_path: Path) -> dict:
    """
    Parse a single portfolio PDF and return normalised holdings dict.
    Strategy: extract all text tables, look for rows with stock names + numbers.
    """
    amc = _infer_amc_from_filename(pdf_path)
    month = _infer_month_from_filename(pdf_path)

    holdings = []
    try:
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                tables = page.extract_tables()
                for table in tables:
                    for row in table:
                        row = [str(c).strip() if c else "" for c in row]
                        holding = _parse_row(row)
                        if holding:
                            holdings.append(holding)
    except Exception as e:
        logger.error(f"Failed to parse {pdf_path.name}: {e}")

    # Deduplicate by name
    seen = set()
    unique = []
    for h in holdings:
        key = h["name"].lower()
        if key not in seen:
            seen.add(key)
            unique.append(h)

    logger.info(f"[{amc}] {month}: extracted {len(unique)} holdings from {pdf_path.name}")
    return {"amc": amc, "month": month, "holdings": unique}


def _parse_row(row: list[str]) -> dict | None:
    """
    Heuristic: a valid holding row has a non-empty name-like cell
    and at least one percentage-looking number.
    """
    if len(row) < 2:
        return None

    # First non-empty cell that looks like a company/instrument name
    name = ""
    for cell in row:
        stripped = cell.strip()
        if len(stripped) > 4 and not stripped.replace(".", "").replace(",", "").isdigit():
            name = stripped
            break

    if not name or name.lower() in ("name", "security", "instrument", "scrip", "stock"):
        return None

    # Extract ISIN if present
    isin = ""
    for cell in row:
        m = _ISIN_RE.search(cell)
        if m:
            isin = m.group(1)
            break

    # Extract percentage allocation (last % looking number in the row)
    pct = 0.0
    value_cr = 0.0
    nums = []
    for cell in row:
        clean = cell.replace(",", "").strip()
        try:
            nums.append(float(clean))
        except ValueError:
            pass

    if nums:
        # Heuristic: values < 100 are likely %, larger values are amounts in Cr
        small = [n for n in nums if 0 < n < 100]
        large = [n for n in nums if n >= 100]
        if small:
            pct = small[-1]
        if large:
            value_cr = large[0]

    if pct == 0.0 and value_cr == 0.0:
        return None

    return {"name": name, "isin": isin, "pct": pct, "value_cr": value_cr}


def parse_all(file_paths: list[Path]) -> list[dict]:
    """Parse a list of PDF paths and return list of holding dicts."""
    results = []
    for p in file_paths:
        if p.suffix.lower() != ".pdf":
            continue
        result = parse_pdf(p)
        if result["holdings"]:
            results.append(result)
    return results
