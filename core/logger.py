"""
Structured logging for Claw workflows.
Each execution produces a dedicated log file under outputs/<claw_name>/.
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime
from pathlib import Path

from config import OUTPUT_DIR


class ClawLogger:
    """Logger that writes structured entries to both console and a JSON-lines file."""

    def __init__(self, claw_name: str):
        self.claw_name = claw_name
        self.run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.log_dir = OUTPUT_DIR / claw_name
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.log_path = self.log_dir / f"log_{self.run_id}.jsonl"
        self._entries: list[dict] = []

        # Standard Python logger for console output
        self._logger = logging.getLogger(f"claw.{claw_name}.{self.run_id}")
        self._logger.setLevel(logging.DEBUG)
        if not self._logger.handlers:
            handler = logging.StreamHandler(sys.stdout)
            handler.setFormatter(
                logging.Formatter(f"[{claw_name}] %(levelname)s  %(message)s")
            )
            self._logger.addHandler(handler)

    def _write(self, level: str, message: str, data: dict | None = None):
        entry = {
            "timestamp": datetime.now().isoformat(),
            "claw": self.claw_name,
            "run_id": self.run_id,
            "level": level,
            "message": message,
        }
        if data:
            entry["data"] = data
        self._entries.append(entry)

        with open(self.log_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, default=str) + "\n")

    def info(self, message: str, data: dict | None = None):
        self._logger.info(message)
        self._write("INFO", message, data)

    def warn(self, message: str, data: dict | None = None):
        self._logger.warning(message)
        self._write("WARN", message, data)

    def error(self, message: str, data: dict | None = None):
        self._logger.error(message)
        self._write("ERROR", message, data)

    def step_start(self, step_name: str):
        self.info(f"Step started: {step_name}")

    def step_end(self, step_name: str, duration: float):
        self.info(f"Step completed: {step_name} ({duration:.2f}s)")

    def step_fail(self, step_name: str, error: str):
        self.error(f"Step failed: {step_name} — {error}")

    def escalation(self, level: str, reason: str):
        self.warn(f"ESCALATION [{level}]: {reason}")

    def get_entries(self) -> list[dict]:
        return list(self._entries)
