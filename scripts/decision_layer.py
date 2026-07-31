from __future__ import annotations

import json
from pathlib import Path

ANALYSIS_DIR = Path("data/processed/analysis")
TECHNICAL_DIR = Path("data/processed/technical")
OUT_DIR = Path("data/processed/decision")


def load_latest_json(directory: Path) -> dict:
    files = sorted(directory.glob("*.json")) if directory.exists() else []
    return json.loads(files[-1].read_text(encoding="utf-8")) if files else {}


def score_news(items: list[dict]) -> int:
    score = 0
    for item in items:
        score += {"high": 2, "medium": 1}.get(item.get("impact"), 0)
        score += 1 if item.get("relevance") == "high" else 0
        score += {"positive": 1, "negative": -1}.get(item.get("sentiment"), 0)
    return score


def score_technical(item: dict) -> int:
    if not item or item.get("error"):
        return 0
    return {"bullish": 2, "bearish": -1}.get(item.get("technical_bias"), 0)


def priority_level(score: int) -> str:
    return "A" if score >= 6 else "B" if score >= 3 else "C" if score >= 1 else "D"


def main() -> None:
    analysis = load_latest_json(ANALYSIS_DIR)
    if not analysis:
        raise FileNotFoundError(
            f"No analysis data found in {ANALYSIS_DIR}. "
            "Run scripts/analysis_agent.py first."
        )
    technical = load_latest_json(TECHNICAL_DIR)
    batch = analysis.get("batch") or technical.get("batch") or "unknown"
    result = {"batch": batch, "tickers": {}, "top_focus": []}
    technical_tickers = technical.get("tickers", {})

    for ticker, items in sorted((analysis.get("tickers") or {}).items()):
        news_score = score_news(items)
        technical_score = score_technical(technical_tickers.get(ticker, {}))
        total = news_score + technical_score
        level = priority_level(total)
        result["tickers"][ticker] = {
            "priority": level,
            "news_score": news_score,
            "technical_score": technical_score,
            "total_score": total,
            "reason": (
                f"News score {news_score}; technical score {technical_score}; "
                f"total {total}; priority {level}."
            ),
        }

    ranked = sorted(
        result["tickers"].items(),
        key=lambda pair: (-pair[1]["total_score"], pair[0]),
    )
    result["top_focus"] = [
        {"ticker": ticker, **details}
        for ticker, details in ranked
        if details["priority"] in {"A", "B"}
    ]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_file = OUT_DIR / f"{batch}.json"
    out_file.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[OK] Wrote {out_file}")


if __name__ == "__main__":
    main()

