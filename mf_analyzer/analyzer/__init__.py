"""
mf_analyzer/analyzer/__init__.py
Collates parsed holdings across months and funds,
computes diffs, then calls the Anthropic API for trend analysis.
"""
import json
import logging
from collections import defaultdict
from pathlib import Path

try:
    import anthropic as _anthropic
    _HAS_ANTHROPIC = True
except ImportError:
    _anthropic = None
    _HAS_ANTHROPIC = False

from config import cfg

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────
# 1. Collation helpers
# ─────────────────────────────────────────────

def collate(parsed_reports: list) -> dict:
    """
    Build a nested dict: {amc → {month → {holding_name → pct}}}
    """
    data = defaultdict(lambda: defaultdict(dict))
    for report in parsed_reports:
        amc = report["amc"]
        month = report["month"]
        for h in report["holdings"]:
            data[amc][month][h["name"]] = h["pct"]
    return data


def compute_diffs(data: dict) -> dict:
    """
    For each AMC, compare consecutive months and produce addition/removal/delta data.
    """
    results = {}
    for amc, month_data in data.items():
        months = sorted(month_data.keys())
        amc_result = {
            "months_covered": months,
            "new_additions": {},
            "exits": {},
            "increased": {},
            "decreased": {},
        }
        for i in range(1, len(months)):
            prev_m, curr_m = months[i - 1], months[i]
            prev = month_data[prev_m]
            curr = month_data[curr_m]

            prev_names = set(prev.keys())
            curr_names = set(curr.keys())

            amc_result["new_additions"][curr_m] = sorted(curr_names - prev_names)
            amc_result["exits"][curr_m] = sorted(prev_names - curr_names)

            inc, dec = [], []
            for name in curr_names & prev_names:
                delta = round(curr[name] - prev[name], 4)
                if delta > 0.01:
                    inc.append({"name": name, "from": prev[name], "to": curr[name], "delta": delta})
                elif delta < -0.01:
                    dec.append({"name": name, "from": prev[name], "to": curr[name], "delta": delta})

            amc_result["increased"][curr_m] = sorted(inc, key=lambda x: -x["delta"])
            amc_result["decreased"][curr_m] = sorted(dec, key=lambda x: x["delta"])

        results[amc] = amc_result
    return results


# ─────────────────────────────────────────────
# 2. LLM analysis
# ─────────────────────────────────────────────

SYSTEM_PROMPT = """You are a quantitative research analyst reviewing mutual fund portfolio disclosures.

Your task: Analyse month-on-month allocation changes across multiple AMCs and produce a concise TREND REPORT.

Rules:
- NO narrative summaries or prose descriptions of what funds do.
- Focus only on NUMBERS: allocation percentages, delta values, entry/exit counts.
- Highlight cross-AMC convergence (same stock added/reduced by multiple funds).
- Flag any stock with >1% delta in a single month.
- Output format: Markdown with tables and bullet points of pure numbers.
- Section order: (1) Cross-AMC Convergence, (2) Top Additions by AMC, (3) Top Reductions by AMC, (4) New Entries, (5) Exits.
"""


def run_llm_analysis(diff_data: dict) -> str:
    """Send diff_data to Claude and return the trend report as markdown text."""
    if not _HAS_ANTHROPIC:
        logger.warning("anthropic package not installed — using fallback report.")
        return _fallback_report(diff_data)

    if not cfg.LLM_API_KEY or cfg.LLM_API_KEY.startswith("your_"):
        logger.warning("No valid LLM_API_KEY — using fallback report.")
        return _fallback_report(diff_data)

    client = _anthropic.Anthropic(api_key=cfg.LLM_API_KEY, base_url=cfg.LLM_BASE_URL)
    payload = json.dumps(diff_data, indent=2)

    user_msg = (
        "Here is the month-on-month portfolio diff data for multiple AMCs in JSON format.\n"
        "Generate the trend report per your instructions.\n\n"
        f"```json\n{payload}\n```"
    )

    logger.info("[analyzer] Calling Claude API for trend analysis...")
    response = client.messages.create(
        model=cfg.LLM_MODEL,
        max_tokens=cfg.LLM_MAX_TOKENS,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_msg}],
    )

    text = "".join(b.text for b in response.content if hasattr(b, "text"))
    logger.info("[analyzer] LLM analysis complete.")
    return text


def _fallback_report(diff_data: dict) -> str:
    """Generate a plain-text diff report when no API key or package is available."""
    lines = ["# MF Trend Report (Fallback — No LLM)\n"]
    for amc, d in diff_data.items():
        lines.append(f"## {amc.upper()}")
        lines.append(f"**Months covered:** {', '.join(d['months_covered'])}\n")
        for month in d.get("new_additions", {}):
            adds = d["new_additions"][month]
            exits = d["exits"].get(month, [])
            lines.append(f"### {month}")
            lines.append(f"- **New entries ({len(adds)}):** {', '.join(adds) or 'None'}")
            lines.append(f"- **Exits ({len(exits)}):** {', '.join(exits) or 'None'}")

            inc = d["increased"].get(month, [])
            if inc:
                lines.append(f"- **Top increases:** " +
                              ", ".join(f"{i['name']} +{i['delta']:.2f}%" for i in inc[:5]))
            dec = d["decreased"].get(month, [])
            if dec:
                lines.append(f"- **Top decreases:** " +
                              ", ".join(f"{i['name']} {i['delta']:.2f}%" for i in dec[:5]))
            lines.append("")
    return "\n".join(lines)


# ─────────────────────────────────────────────
# 3. Save report
# ─────────────────────────────────────────────

def save_report(report_text: str, report_dir: Path) -> Path:
    from datetime import date
    report_dir.mkdir(parents=True, exist_ok=True)
    fname = report_dir / f"trend_report_{date.today().isoformat()}.md"
    fname.write_text(report_text, encoding="utf-8")
    logger.info(f"Report saved: {fname}")
    return fname


# ─────────────────────────────────────────────
# 4. Main entry point
# ─────────────────────────────────────────────

def run(parsed_reports: list) -> Path:
    """Full pipeline: collate → diff → LLM → save."""
    data = collate(parsed_reports)
    diff_data = compute_diffs(data)
    report_text = run_llm_analysis(diff_data)
    report_path = save_report(report_text, cfg.REPORTS_DIR / "mf_analyzer")
    return report_path
