from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

from config import load_watchlist, require_env

BASE_URL = "https://www.alphavantage.co/query"
OUT_DIR = Path("data/processed/technical")


def fetch_daily_series(ticker: str, api_key: str) -> list[float]:
    try:
        response = requests.get(
            BASE_URL,
            params={
                "function": "TIME_SERIES_DAILY",
                "symbol": ticker,
                "apikey": api_key,
                "outputsize": "compact",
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
    series = data.get("Time Series (Daily)")
    if not series:
        raise RuntimeError(f"No daily price series returned for {ticker}.")
    return [float(series[day]["4. close"]) for day in sorted(series)]


def sma(values: list[float], window: int) -> float | None:
    return sum(values[-window:]) / window if len(values) >= window else None


def rsi(values: list[float], window: int = 14) -> float | None:
    if len(values) < window + 1:
        return None
    changes = [values[index] - values[index - 1] for index in range(-window, 0)]
    avg_gain = sum(max(change, 0) for change in changes) / window
    avg_loss = sum(max(-change, 0) for change in changes) / window
    if avg_loss == 0:
        return 100.0
    relative_strength = avg_gain / avg_loss
    return 100 - 100 / (1 + relative_strength)


def ema_series(values: list[float], window: int) -> list[float]:
    if not values:
        return []
    multiplier = 2 / (window + 1)
    output = [values[0]]
    for price in values[1:]:
        output.append(price * multiplier + output[-1] * (1 - multiplier))
    return output


def macd(values: list[float]) -> tuple[float | None, float | None, float | None]:
    if len(values) < 35:
        return None, None, None
    ema12 = ema_series(values, 12)
    ema26 = ema_series(values, 26)
    line = [short - long for short, long in zip(ema12, ema26)]
    signal = ema_series(line, 9)
    return line[-1], signal[-1], line[-1] - signal[-1]


def technical_bias(
    close: float,
    ma20: float | None,
    rsi_value: float | None,
    macd_histogram: float | None,
) -> tuple[str, str]:
    score = 0
    reasons: list[str] = []
    if ma20 is not None:
        score += 1 if close > ma20 else -1
        reasons.append("price is above MA20" if close > ma20 else "price is below MA20")
    if rsi_value is not None:
        if 45 <= rsi_value <= 65:
            score += 1
            reasons.append("RSI is in a balanced range")
        elif rsi_value > 75:
            score -= 1
            reasons.append("RSI may indicate an overbought market")
        elif rsi_value < 30:
            reasons.append("RSI may indicate an oversold market")
    if macd_histogram is not None:
        score += 1 if macd_histogram > 0 else -1
        reasons.append(
            "MACD histogram is positive"
            if macd_histogram > 0
            else "MACD histogram is negative"
        )
    bias = "bullish" if score >= 2 else "bearish" if score <= -1 else "neutral"
    return bias, "; ".join(reasons) or "Not enough data for a technical assessment."


def main() -> None:
    api_key = require_env("ALPHAVANTAGE_API_KEY", "Alpha Vantage market data")
    tickers = load_watchlist()
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    result = {"batch": timestamp, "tickers": {}}
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    for index, ticker in enumerate(tickers):
        try:
            closes = fetch_daily_series(ticker, api_key)
            close = closes[-1]
            ma5 = sma(closes, 5)
            ma20 = sma(closes, 20)
            rsi14 = rsi(closes, 14)
            macd_line, signal_line, histogram = macd(closes)
            bias, reason = technical_bias(close, ma20, rsi14, histogram)
            result["tickers"][ticker] = {
                "close": round(close, 3),
                "ma5": round(ma5, 3) if ma5 is not None else None,
                "ma20": round(ma20, 3) if ma20 is not None else None,
                "rsi14": round(rsi14, 3) if rsi14 is not None else None,
                "macd": round(macd_line, 4) if macd_line is not None else None,
                "macd_signal": round(signal_line, 4) if signal_line is not None else None,
                "macd_hist": round(histogram, 4) if histogram is not None else None,
                "technical_bias": bias,
                "technical_reason": reason,
            }
            print(f"[OK] {ticker} technical indicators computed")
        except Exception as exc:
            result["tickers"][ticker] = {"error": str(exc)}
            print(f"[ERROR] {ticker}: {exc}")
        if index < len(tickers) - 1:
            time.sleep(15)

    out_file = OUT_DIR / f"{timestamp}.json"
    out_file.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[OK] Wrote {out_file}")


if __name__ == "__main__":
    main()
