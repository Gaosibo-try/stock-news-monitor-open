from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

from config import load_watchlist, require_env

BASE_URL = "https://www.alphavantage.co/query"
NEWS_PER_TICKER = 3
RELEVANCE_MIN_SCORE = 0.2


def extract_ticker_relevance(news_item: dict, ticker: str) -> float:
    for entry in news_item.get("ticker_sentiment") or []:
        if (entry.get("ticker") or "").upper() == ticker.upper():
            try:
                return float(entry.get("relevance_score"))
            except (TypeError, ValueError):
                return 0.0
    return 0.0


def keep_most_relevant(feed: list[dict], ticker: str) -> list[dict]:
    scored = [
        (extract_ticker_relevance(item, ticker), item)
        for item in feed
    ]
    relevant = [(score, item) for score, item in scored if score >= RELEVANCE_MIN_SCORE]
    if not relevant:
        return feed[:NEWS_PER_TICKER]
    relevant.sort(key=lambda pair: pair[0], reverse=True)
    return [item for _, item in relevant[:NEWS_PER_TICKER]]


def fetch_news_for_ticker(ticker: str, api_key: str) -> dict:
    try:
        response = requests.get(
            BASE_URL,
            params={
                "function": "NEWS_SENTIMENT",
                "tickers": ticker,
                "apikey": api_key,
                "limit": 50,
                "sort": "LATEST",
            },
            timeout=30,
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        raise RuntimeError(
            f"Alpha Vantage request failed for {ticker} "
            f"({type(exc).__name__}); credentials were omitted from this error."
        ) from None
    data = response.json()
    if "Note" in data:
        raise RuntimeError(f"Alpha Vantage rate limit: {data['Note']}")
    if "Information" in data:
        raise RuntimeError(f"Alpha Vantage response: {data['Information']}")
    if "feed" not in data:
        raise RuntimeError(f"Alpha Vantage returned no news feed for {ticker}.")
    data["feed"] = keep_most_relevant(data["feed"], ticker)
    return data


def main() -> None:
    api_key = require_env("ALPHAVANTAGE_API_KEY", "Alpha Vantage news data")
    tickers = load_watchlist()
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_dir = Path("data/raw/news")
    out_dir.mkdir(parents=True, exist_ok=True)

    failures = 0
    for index, ticker in enumerate(tickers):
        try:
            data = fetch_news_for_ticker(ticker, api_key)
            out_file = out_dir / f"{ticker}_{timestamp}.json"
            out_file.write_text(
                json.dumps(data, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            print(f"[OK] {ticker} -> {out_file}")
        except Exception as exc:
            failures += 1
            print(f"[ERROR] {ticker}: {exc}")
        if index < len(tickers) - 1:
            print("Waiting 15 seconds before the next request...")
            time.sleep(15)

    if failures == len(tickers):
        raise RuntimeError("News download failed for every ticker; no usable batch was created.")


if __name__ == "__main__":
    main()
