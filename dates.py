"""Deterministic date resolution. The LLM supplies the phrase; code resolves it."""
import re
from datetime import datetime
from zoneinfo import ZoneInfo
import dateparser

_HAS_TIME = re.compile(r"\b\d{1,2}(:\d{2})?\s*(am|pm)\b|\b\d{1,2}:\d{2}\b|\bnoon\b|\bmidnight\b|\bEOD\b", re.I)


def resolve(phrase: str | None, sent_at_iso: str, tz: str = "Asia/Kolkata") -> dict:
    """Returns {resolved, precision, status}. Never invents a missing date or time."""
    if not phrase:
        return {"resolved": None, "precision": None, "status": "none"}
    zone = ZoneInfo(tz)
    base = datetime.fromisoformat(sent_at_iso).astimezone(zone).replace(tzinfo=None)
    dt = dateparser.parse(
        phrase,
        settings={
            "RELATIVE_BASE": base,
            "TIMEZONE": tz,
            "RETURN_AS_TIMEZONE_AWARE": True,
            "PREFER_DATES_FROM": "future",
            "DATE_ORDER": "DMY",           # India
            "PREFER_DAY_OF_MONTH": "first",
        },
    )
    if dt is None:
        return {"resolved": None, "precision": None, "status": "unresolved"}
    has_time = bool(_HAS_TIME.search(phrase))
    if not has_time:
        dt = dt.replace(hour=0, minute=0, second=0, microsecond=0)
    return {
        "resolved": dt.isoformat() if has_time else dt.date().isoformat(),
        "precision": "datetime" if has_time else "date",
        "status": "resolved",
    }
