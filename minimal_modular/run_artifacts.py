"""Run-artifact naming rules."""

from __future__ import annotations

import re

from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE


def export_status_suffix(status: str) -> str:
    """Return a filename-safe suffix that never labels a failed run complete."""
    normalized = str(status or "unknown").strip().casefold()
    if normalized in {"completed", "completed_with_review"}:
        return "complete" if normalized == "completed" else "complete_with_review"
    if normalized in {"failed", "aborted"}:
        return normalized
    safe = re.sub(r"[^a-z0-9]+", "_", normalized).strip("_")
    return safe or "unknown"


def excel_safe_value(value, max_length: int = 32767):
    """Return an Excel-compatible scalar without altering original artifacts."""
    if value is None:
        return ""
    if isinstance(value, (int, float, bool)):
        return value
    text = ILLEGAL_CHARACTERS_RE.sub("", str(value))
    return text[: int(max_length)]
