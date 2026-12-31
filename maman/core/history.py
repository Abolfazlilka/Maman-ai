import json
from collections import Counter
from datetime import date, datetime, timedelta


def valid_record(row):
    if not isinstance(row, dict):
        return False
    try:
        date.fromisoformat(row["day"])
        datetime.fromisoformat(row["start"])
    except (KeyError, TypeError, ValueError):
        return False
    return all(
        type(row.get(key)) is int and 0 <= row[key] <= 86400
        for key in ("focus", "away", "unknown")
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
