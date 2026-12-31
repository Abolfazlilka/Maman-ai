"""Local settings, backups and statistics. Never store window titles."""

import json
import re
from collections import Counter
from datetime import date, datetime, timedelta

from .history import valid_record

DEFAULTS = dict(
    name="",
    language="fa",
    theme="system",
    accent="mint",
    personality="kind",
    outfit=0,
    opacity=100,
    size=200,
    daily=60,
    rest=5,
    pomodoro=False,
    water=False,
    eyes=False,
    quiet=False,
    exam=False,
    remember=False,
    analytics=False,
    updates=False,
    allow="",
    deny="",
    tasks=[],
    learned={},
    animated=True,
    jalali=True,
)
OPTIONS = dict(
    language=("fa", "en"),
    theme=("system", "light", "dark"),
    accent=("mint", "blue", "plum"),
    personality=("kind", "strict", "fun", "calm", "buddy"),
    size=(130, 200, 290),
    outfit=(0, 1, 2),
)
LIMITS = dict(daily=(1, 720), opacity=(30, 100), rest=(1, 60))


def settings(data):
    if not isinstance(data, dict):
        raise ValueError("settings")
    result = {}
    for key, default in DEFAULTS.items():
        value = data.get(key, default)
        if type(value) is not type(default):
            raise ValueError(key)
        if key in OPTIONS and value not in OPTIONS[key]:
            raise ValueError(key)
        if key in LIMITS and not LIMITS[key][0] <= value <= LIMITS[key][1]:
            raise ValueError(key)
        if isinstance(value, str) and len(value) > (40 if key == "name" else 1024):
            raise ValueError(key)
        result[key] = value
    if len(result["tasks"]) > 200:
        raise ValueError("tasks")
    for task in result["tasks"]:
        if not (
            isinstance(task, list)
            and len(task) == 3
            and isinstance(task[0], str)
            and 0 < len(task[0]) <= 90
            and type(task[1]) is int
            and 1 <= task[1] <= 180
            and type(task[2]) is bool
        ):
            raise ValueError("task")
    rules = result["learned"]
    if len(rules) > 500 or any(
        not isinstance(k, str) or len(k) > 260 or v not in ("focus", "away")
        for k, v in rules.items()
    ):
        raise ValueError("learned")
    return {
        **result,
        "tasks": [t.copy() for t in result["tasks"]],
        "learned": rules.copy(),
    }


def read_json(path):
    if path.stat().st_size > 8_000_000:
        raise ValueError("file size")
    return json.loads(path.read_text(encoding="utf8"))


def write_json(path, data):
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf8")
    temp.replace(path)


def restore(path):
    data = read_json(path)
    if not isinstance(data, dict) or data.get("version") != 1:
        raise ValueError("version")
    rows = data.get("records")
    if (
        not isinstance(rows, list)
        or len(rows) > 500
        or not all(map(valid_record, rows))
    ):
        raise ValueError("records")
    return settings(data.get("settings")), rows


def classify(app, title, prefs):
    for key, choice in (("deny", "away"), ("allow", "focus")):
        for item in re.split(r"[,،\n]", prefs[key].casefold()):
            word = item.strip()
            if word and (app == word or word in title):
                return choice
    if prefs["remember"]:
        return prefs["learned"].get(app)


def stats(rows, today, daily):
    days, hours, apps = Counter(), Counter(), Counter()
    total = focused = best = perfect = completed = 0
    for r in rows:
        day = date.fromisoformat(r["day"])
        if day > today:
            continue
        f = r["focus"]
        duration = f + r["away"] + r["unknown"]
        days[day] += f
        focused += f
        best = max(best, f)
        if f:
            hours[datetime.fromisoformat(r["start"]).hour] += f
        if duration and duration >= r.get("target", 86401) - 1:
            completed += int(f > 0)
            perfect += int(f == duration)
        if (today - day).days < 7:
            total += duration
            apps.update(r.get("apps", {}))
    streak = longest = 0
    previous = None
    for d in sorted(days):
        if days[d]:
            streak = streak + 1 if previous and (d - previous).days == 1 else 1
            previous = d
            longest = max(streak, longest)
    series = [days[today - timedelta(days=i)] for i in range(91)]
    week = sum(series[:7])
    daily_wins = sum(v >= daily * 60 for v in days.values())
    xp = focused // 60 + completed * 10 + daily_wins * 5
    return dict(
        today=series[0],
        week=week,
        previous=sum(series[7:14]),
        month=sum(series[:30]),
        heat=series,
        grade=round(100 * week / total) if total else None,
        peak=hours.most_common(1)[0][0] if hours else None,
        apps=apps.most_common(3),
        best=best,
        xp=xp,
        level=1 + xp // 100,
        badges=[
            completed > 0,
            longest >= 7,
            focused >= 360000,
            daily_wins >= 30,
            perfect > 0,
        ],
    )
