from __future__ import annotations

import os
from pathlib import Path

import requests

from config import require_env

REPORT_FILE = Path("reports/daily_report.md")


def build_telegram_messages(report: str, limit: int = 3800) -> list[str]:
    messages: list[str] = []
    current: list[str] = []
    current_length = 0
    for line in report.splitlines():
        if line.startswith("Data batch:"):
            continue
        line_length = len(line) + 1
        if current and current_length + line_length > limit:
            messages.append("\n".join(current))
            current, current_length = [], 0
        current.append(line)
        current_length += line_length
    if current:
        messages.append("\n".join(current))
    return messages


def send_message(token: str, chat_id: str, text: str) -> None:
    try:
        response = requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={
                "chat_id": chat_id,
                "text": text,
                "disable_web_page_preview": True,
            },
            timeout=30,
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        raise RuntimeError(
            "Telegram request failed "
            f"({type(exc).__name__}); the bot token was omitted from this error."
        ) from None
    payload = response.json()
    if not payload.get("ok"):
        raise RuntimeError(f"Telegram rejected the message: {payload}")


def main() -> None:
    dry_run = os.getenv("DRY_RUN", "0").strip() == "1"
    if not REPORT_FILE.exists():
        raise FileNotFoundError(
            f"{REPORT_FILE} does not exist. Run scripts/build_report.py first."
        )
    token = chat_id = ""
    if not dry_run:
        token = require_env("TELEGRAM_BOT_TOKEN", "sending the report to Telegram")
        chat_id = require_env("TELEGRAM_CHAT_ID", "choosing the Telegram destination")

    messages = build_telegram_messages(REPORT_FILE.read_text(encoding="utf-8"))
    if dry_run:
        print(f"[DRY RUN] Built {len(messages)} Telegram message(s); nothing was sent.")
        return
    for index, message in enumerate(messages, 1):
        send_message(token, chat_id, message)
        print(f"[OK] Sent Telegram message {index}/{len(messages)}")


if __name__ == "__main__":
    main()
