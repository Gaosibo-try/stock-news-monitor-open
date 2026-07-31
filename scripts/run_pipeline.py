from __future__ import annotations

import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
STEPS = [
    "fetch_news.py",
    "analysis_agent.py",
    "technical_agent.py",
    "decision_layer.py",
    "build_report.py",
    "notify_telegram.py",
]


def main() -> None:
    for script in STEPS:
        command = [sys.executable, str(PROJECT_ROOT / "scripts" / script)]
        print(f"[RUN] {script}")
        try:
            subprocess.run(command, cwd=PROJECT_ROOT, check=True)
        except subprocess.CalledProcessError as exc:
            raise SystemExit(
                f"Pipeline stopped at {script} (exit code {exc.returncode}). "
                "Review the error above and README.md configuration instructions."
            ) from exc
    print("[OK] Pipeline completed")


if __name__ == "__main__":
    main()

