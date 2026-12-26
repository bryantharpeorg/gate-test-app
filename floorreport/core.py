"""Load and summarize a software factory's attempt log."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

REQUIRED_KEYS = ("story", "attempt", "model", "verdict", "started", "ended")
PASS_VERDICT = "PASS"


def _parse_timestamp(value: str) -> datetime:
    """Parse a UTC timestamp like 2026-12-26T14:00:00Z (offsets also work)."""
    text = str(value).strip()
    if text.endswith(("Z", "z")):
        text = text[:-1] + "+00:00"
    return datetime.fromisoformat(text)


def load_attempts(path: str | Path) -> list[dict]:
    """Load attempt records from a JSON Lines file, in file order.

    Blank lines are skipped. Every other line must be a JSON object that
    has all of REQUIRED_KEYS; otherwise ValueError is raised with a message
    containing 'line N', where N is the 1-based line number in the file
    (blank lines count toward it).
    """
    attempts: list[dict] = []
    with Path(path).open("r", encoding="utf-8") as handle:
        for lineno, raw in enumerate(handle, start=1):
            if not raw.strip():
                continue
            try:
                record = json.loads(raw)
            except json.JSONDecodeError as exc:
                raise ValueError(f"line {lineno}: invalid JSON: {exc}") from exc
            if not isinstance(record, dict):
                raise ValueError(
                    f"line {lineno}: expected a JSON object, "
                    f"got {type(record).__name__}"
                )
            missing = [key for key in REQUIRED_KEYS if key not in record]
            if missing:
                raise ValueError(
                    f"line {lineno}: missing required key(s): {', '.join(missing)}"
                )
            attempts.append(record)
    return attempts


def summarize(attempts: list[dict]) -> dict:
    """Summarize loaded attempts.

    Returns a dict with:
      stories          - number of distinct stories (int)
      attempts         - total number of attempts (int)
      landed           - stories with at least one PASS verdict (int)
      seconds          - total of (ended - started) over all attempts (int)
      first_pass_rate  - share of stories whose attempt number 1 is PASS
                         (float in [0, 1]; 0.0 for an empty list)
      rework_rate      - share of attempts with attempt number above 1
                         (float in [0, 1]; 0.0 for an empty list)
      by_model         - {model: {"attempts": count, "passes": count}}
    """
    stories = {attempt["story"] for attempt in attempts}
    landed = {
        attempt["story"] for attempt in attempts
        if attempt["verdict"] == PASS_VERDICT
    }
    seconds = 0
    for attempt in attempts:
        started = _parse_timestamp(attempt["started"])
        ended = _parse_timestamp(attempt["ended"])
        seconds += int((ended - started).total_seconds())
    rework = sum(1 for attempt in attempts if attempt["attempt"] > 1)
    first_pass = {
        attempt["story"] for attempt in attempts
        if attempt["attempt"] == 1 and attempt["verdict"] == PASS_VERDICT
    }

    by_model: dict[str, dict[str, int]] = {}
    for attempt in attempts:
        entry = by_model.setdefault(attempt["model"], {"attempts": 0, "passes": 0})
        entry["attempts"] += 1
        if attempt["verdict"] == PASS_VERDICT:
            entry["passes"] += 1

    total = len(attempts)
    return {
        "stories": len(stories),
        "attempts": total,
        "landed": len(stories),
        "seconds": seconds,
        "first_pass_rate": len(first_pass) / len(stories) if stories else 0.0,
        "rework_rate": rework / total if total else 0.0,
        "by_model": by_model,
    }