from __future__ import annotations

import os
from pathlib import Path

import yaml
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
WATCHLIST_FILE = PROJECT_ROOT / "watchlist.yaml"

load_dotenv(PROJECT_ROOT / ".env")


def require_env(name: str, purpose: str) -> str:
    value = os.getenv(name, "").strip()
    if value:
        return value
    raise RuntimeError(
        f"Missing required environment variable {name}. "
        f"It is needed for {purpose}. Copy .env.example to .env and set {name}, "
        "or add it as a GitHub Actions repository secret."
    )


def load_watchlist() -> list[str]:
    if not WATCHLIST_FILE.exists():
        raise FileNotFoundError(
            f"Watchlist not found: {WATCHLIST_FILE}. "
            "Create it from the example documented in README.md."
        )
    data = yaml.safe_load(WATCHLIST_FILE.read_text(encoding="utf-8")) or {}
    raw_tickers = data.get("tickers")
    if not isinstance(raw_tickers, list) or not raw_tickers:
        raise ValueError("watchlist.yaml must contain a non-empty 'tickers' list.")

    tickers: list[str] = []
    for raw in raw_tickers:
        ticker = str(raw).strip().upper()
        if not ticker or not all(char.isalnum() or char in ".-" for char in ticker):
            raise ValueError(f"Invalid ticker in watchlist.yaml: {raw!r}")
        if ticker not in tickers:
            tickers.append(ticker)
    return tickers

