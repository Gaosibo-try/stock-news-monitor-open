from __future__ import annotations

import json
from pathlib import Path

RAW_DIR = Path("data/raw/news")
OUT_DIR = Path("data/processed/analysis")
NEWS_PER_TICKER = 3
ANALYZE_MIN_RELEVANCE = 0.2
CATEGORY_KEYWORDS = {
    "analyst_rating": ["upgrade", "downgrade", "price target", "analyst", "rating"],
    "earnings": ["earnings", "revenue", "eps", "guidance", "quarter"],
    "institutional_holding": ["stake", "holding", "institutional", "fund", "13f"],
    "product": ["launch", "product", "chip", "ai", "platform", "service", "partnership"],
    "lawsuit": ["lawsuit", "sue", "settlement", "investigation", "sec", "regulator"],
    "macro": ["interest rate", "inflation", "fed", "tariff", "economy", "macro"],
}


def load_latest_news_files() -> tuple[str, list[tuple[str, Path]]]:
    files = sorted(RAW_DIR.glob("*.json")) if RAW_DIR.exists() else []
    if not files:
        raise FileNotFoundError(
            f"No news files found in {RAW_DIR}. Run scripts/fetch_news.py first."
        )
    groups: dict[str, list[tuple[str, Path]]] = {}
    for file in files:
        if "_" in file.stem:
            ticker, timestamp = file.stem.split("_", 1)
            groups.setdefault(timestamp, []).append((ticker, file))
    if not groups:
        raise FileNotFoundError(f"No valid news batch found in {RAW_DIR}.")
    latest = sorted(groups)[-1]
    return latest, sorted(groups[latest], key=lambda pair: pair[0])


def detect_category(title: str, summary: str) -> str:
    text = f"{title} {summary}".lower()
    for category, keywords in CATEGORY_KEYWORDS.items():
        if any(keyword in text for keyword in keywords):
            return category
    return "irrelevant"


def detect_sentiment(score: object) -> str:
    if not isinstance(score, (int, float)):
        return "neutral"
    if score >= 0.2:
        return "positive"
    if score <= -0.2:
        return "negative"
    return "neutral"


def extract_ticker_relevance(item: dict, ticker: str) -> float:
    for entry in item.get("ticker_sentiment") or []:
        if (entry.get("ticker") or "").upper() == ticker.upper():
            try:
                return float(entry.get("relevance_score"))
            except (TypeError, ValueError):
                return 0.0
    return 0.0


def analyze_item(ticker: str, item: dict) -> dict:
    title = (item.get("title") or "").strip()
    summary = (item.get("summary") or "").strip()
    category = detect_category(title, summary)
    ticker_relevance = extract_ticker_relevance(item, ticker)
    relevance = (
        "high" if ticker_relevance >= 0.6
        else "medium" if ticker_relevance >= ANALYZE_MIN_RELEVANCE
        and category != "irrelevant"
        else "low"
    )
    sentiment = detect_sentiment(item.get("overall_sentiment_score"))
    impact = (
        "high" if category in {"earnings", "analyst_rating", "lawsuit"}
        and relevance == "high"
        else "low" if relevance == "low"
        else "medium"
    )
    return {
        "ticker": ticker,
        "title": title,
        "source": (item.get("source") or "").strip(),
        "url": (item.get("url") or "").strip(),
        "time_published": (item.get("time_published") or "").strip(),
        "category": category,
        "relevance": relevance,
        "sentiment": sentiment,
        "impact": impact,
        "ticker_relevance_score": round(ticker_relevance, 3),
        "reason": (
            f"Category: {category}; sentiment: {sentiment}; "
            f"relevance: {relevance}; estimated impact: {impact}."
        ),
    }


def main() -> None:
    timestamp, ticker_files = load_latest_news_files()
    stats = {"raw_items": 0, "analyzed_items": 0, "dropped_items": 0}
    result = {"batch": timestamp, "stats": stats, "tickers": {}}
    for ticker, file in ticker_files:
        data = json.loads(file.read_text(encoding="utf-8"))
        feed = (data.get("feed") or [])[:NEWS_PER_TICKER]
        stats["raw_items"] += len(feed)
        items = []
        for item in feed:
            if extract_ticker_relevance(item, ticker) < ANALYZE_MIN_RELEVANCE:
                stats["dropped_items"] += 1
                continue
            items.append(analyze_item(ticker, item))
        stats["analyzed_items"] += len(items)
        result["tickers"][ticker] = items

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_file = OUT_DIR / f"{timestamp}.json"
    out_file.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[OK] Wrote {out_file}")


if __name__ == "__main__":
    main()

