"""
mf_analyzer/downloaders/jio.py
Scrapes and downloads monthly portfolio PDFs from Jio BlackRock AMC website.
"""
import re
import logging
from datetime import date
from pathlib import Path
from dateutil.relativedelta import relativedelta

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Referer": "https://www.jioblackrockamc.com/",
}

BASE_URL = "https://www.jioblackrockamc.com"


def _last_three_months() -> set[str]:
    today = date.today()
    return {(today - relativedelta(months=i)).strftime("%Y-%m") for i in range(1, 4)}


def _extract_month(text: str) -> str | None:
    month_map = {
        "jan": "01", "feb": "02", "mar": "03", "apr": "04",
        "may": "05", "jun": "06", "jul": "07", "aug": "08",
        "sep": "09", "oct": "10", "nov": "11", "dec": "12",
    }
    patterns = [
        r"(\d{4})[_\-](\d{2})",
        r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*[\s\-_,]?(\d{4})",
        r"(\d{2})[_\-](\d{4})",
    ]
    for pat in patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            g = m.groups()
            if g[0].isdigit() and len(g[0]) == 4:
                return f"{g[0]}-{g[1].zfill(2)}"
            elif g[0].lower()[:3] in month_map:
                return f"{g[1]}-{month_map[g[0].lower()[:3]]}"
            elif len(g[1]) == 4:
                return f"{g[1]}-{g[0].zfill(2)}"
    return None


def get_pdf_links(url: str) -> list[dict]:
    logger.info(f"[jio] Fetching index page: {url}")
    resp = requests.get(url, headers=HEADERS, timeout=30)
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "lxml")
    target_months = _last_three_months()
    found = []

    for a in soup.find_all("a", href=True):
        href = a["href"]
        text = a.get_text(" ", strip=True)

        if not href.lower().endswith(".pdf"):
            continue

        month = _extract_month(text) or _extract_month(href)
        if month and month in target_months:
            full_url = href if href.startswith("http") else f"{BASE_URL}{href}"
            found.append({
                "month": month,
                "url": full_url,
                "filename": f"jio_{month}.pdf",
            })

    logger.info(f"[jio] Found {len(found)} PDF(s) for months {target_months}")
    return found


def download(dest_dir: Path, url: str) -> list[Path]:
    dest_dir.mkdir(parents=True, exist_ok=True)
    links = get_pdf_links(url)

    if not links:
        logger.warning("[jio] No PDF links found — site structure may have changed.")
        return []

    paths = []
    for item in links:
        fpath = dest_dir / item["filename"]
        if fpath.exists():
            logger.info(f"[jio] Already exists, skipping: {fpath.name}")
            paths.append(fpath)
            continue

        logger.info(f"[jio] Downloading {item['url']} → {fpath.name}")
        r = requests.get(item["url"], headers=HEADERS, timeout=60, stream=True)
        r.raise_for_status()
        with open(fpath, "wb") as f:
            for chunk in r.iter_content(chunk_size=8192):
                f.write(chunk)
        logger.info(f"[jio] Saved: {fpath}")
        paths.append(fpath)

    return paths
