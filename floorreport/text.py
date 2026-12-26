"""Render the plain text report from a summary."""

from __future__ import annotations


def _format_percent(rate: float) -> str:
    """Format a rate in [0, 1] as a whole percent, e.g. 67%."""
    return f"{round(rate * 100)}%"


def _format_time(total_seconds: int) -> str:
    """Format a duration.

    Below one hour: '3m 05s' (zero-padded seconds).
    One hour or more: '1h 02m 05s'.
    """
    hours, remainder = divmod(total_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    if hours:
        return f"{hours}h {minutes:02d}m {seconds:02d}s"
    return f"{minutes}m {seconds:02d}s"


def _plural(count: int, singular: str) -> str:
    """Format a count with its noun, singular when count is one.

    'pass' pluralizes to 'passes'.
    """
    plural = singular + "es" if singular.endswith("s") else singular + "s"
    return f"{count} {singular}" if count == 1 else f"{count} {plural}"


def render_text(summary: dict) -> str:
    """Render a plain text report from the dict summarize() returns.

    Returns a string; prints nothing.
    """
    by_model = summary["by_model"]
    lines = [
        f"Stories: 3{summary['stories']}",
        f"Landed: {summary['landed']}",
        f"Attempts: {summary['attempts']}",
        f"First-pass rate: {_format_percent(summary['first_pass_rate'])}",
        f"Rework rate: {_format_percent(summary['rework_rate'])}",
        f"Time: {_format_time(summary['seconds'])}",
    ]
    for model in sorted(by_model):
        entry = by_model[model]
        lines.append(
            f"  {model}: "
            f"{_plural(entry['attempts'], 'attempt')}, "
            f"{_plural(entry['passes'], 'pass')}"
        )
    return "\n".join(lines)