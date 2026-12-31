import json
from collections import Counter
from datetime import date, datetime, timedelta


def valid_record(row):
    if not isinstance(row, dict):
        return False
    try:
        if date.fromisoformat(row["day"]).isoformat() != row["day"]:
            return False
        if (
            datetime.fromisoformat(row["start"]).isoformat(timespec="seconds")
            != row["start"]
        ):
            return False
    except (KeyError, TypeError, ValueError):
        return False
    apps = row.get("apps", {})
    return (
        isinstance(apps, dict)
        and len(apps) <= 50
        and all(
            isinstance(k, str) and len(k) <= 260 and type(v) is int and 0 <= v <= 86400
            for k, v in apps.items()
        )
        and all(
            type(row.get(k, 0)) is int and 0 <= row.get(k, 0) <= 86400
            for k in ("alerts", "target")
        )
        and all(
            type(row.get(key)) is int and 0 <= row[key] <= 86400
            for key in ("focus", "away", "unknown")
        )
    )


def load_records(path):
    try:
        rows = json.loads(path.read_text("utf8"))
    except (OSError, ValueError):
        return []
    if not isinstance(rows, list):
        return []
    return [row for row in rows if valid_record(row)][-500:]


def focus_summary(records, today):
    totals = Counter()
    for row in records:
        totals[date.fromisoformat(row["day"])] += row["focus"]
    week = [totals[today - timedelta(days=i)] for i in range(7)]
    streak = 0
    while totals[today - timedelta(days=streak)] > 0:
        streak += 1
    return week, streak
