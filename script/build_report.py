from __future__ import annotations

import json
from pathlib import Path

ANALYSIS_DIR = Path("data/processed/analysis")
TECHNICAL_DIR = Path("data/processed/technical")
DECISION_DIR = Path("data/processed/decision")
OUT_FILE = Path("reports/daily_report.md")


def load_latest_json(directory: Path, required: bool = False) -> dict:
    files = sorted(directory.glob("*.json")) if directory.exists() else []
    if not files and required:
        raise FileNotFoundError(
            f"No data found in {directory}. Run the preceding pipeline steps first."
        )
    return json.loads(files[-1].read_text(encoding="utf-8")) if files else {}


def ticker_judgement(items: list[dict]) -> str:
    score = sum(
        {"positive": 1, "negative": -1}.get(item.get("sentiment"), 0)
        for item in items
    )
    return "positive" if score >= 2 else "negative" if score <= -2 else "mixed/neutral"


def main() -> None:
    analysis = load_latest_json(ANALYSIS_DIR, required=True)
    technical = load_latest_json(TECHNICAL_DIR).get("tickers", {})
    decision = load_latest_json(DECISION_DIR)
    timestamp = analysis.get("batch", "unknown")
    date = (
        f"{timestamp[:4]}-{timestamp[4:6]}-{timestamp[6:8]}"
        if len(timestamp) >= 8
        else "unknown"
    )
    stats = analysis.get("stats", {})
    lines = [
        f"# Daily Stock Research Report ({date})",
        "",
        f"Data batch: `{timestamp}`",
        "",
        "## Pipeline statistics",
        "",
        f"- Raw items: {stats.get('raw_items', 0)}",
        f"- Analyzed items: {stats.get('analyzed_items', 0)}",
        f"- Dropped low-relevance items: {stats.get('dropped_items', 0)}",
        "",
    ]

    top_focus = decision.get("top_focus", [])
    if top_focus:
        lines.extend(["## Highest-priority symbols", ""])
        lines.extend(
            f"- {item['ticker']}: priority {item['priority']} — {item['reason']}"
            for item in top_focus
        )
        lines.append("")

    for ticker, items in sorted((analysis.get("tickers") or {}).items()):
        priority = decision.get("tickers", {}).get(ticker, {}).get("priority", "N/A")
        lines.extend([
            f"## {ticker}",
            "",
            f"**Daily assessment:** {ticker_judgement(items)} | **Priority:** {priority}",
            "",
        ])
        tech = technical.get(ticker, {})
        if tech.get("error"):
            lines.extend([f"- Technical analysis unavailable: {tech['error']}", ""])
        elif tech:
            lines.extend([
                f"- Technical bias: {tech.get('technical_bias', 'neutral')}",
                f"- Technical rationale: {tech.get('technical_reason', 'Unavailable')}",
                "",
            ])
        if not items:
            lines.extend(["- No sufficiently relevant news was found.", ""])
            continue
        for index, item in enumerate(items, 1):
            title = item.get("title") or "(untitled)"
            url = item.get("url") or ""
            link = f"[{title}]({url})" if url else title
            lines.extend([
                f"{index}. {link}",
                f"   - Category: {item.get('category', 'unknown')}",
                (
                    f"   - Relevance: {item.get('relevance', 'unknown')} "
                    f"(score={item.get('ticker_relevance_score', 'N/A')})"
                ),
                f"   - Impact: {item.get('impact', 'unknown')}",
                f"   - Sentiment: {item.get('sentiment', 'neutral')}",
                f"   - Rationale: {item.get('reason') or 'Unavailable'}",
                "",
            ])

    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUT_FILE.write_text("\n".join(lines), encoding="utf-8")
    print(f"[OK] Wrote {OUT_FILE}")


if __name__ == "__main__":
    main()

