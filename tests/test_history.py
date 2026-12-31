import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from maman.core.history import focus_summary, load_records


class HistoryTests(unittest.TestCase):
    def test_skip_broken_entries(self):
        row = dict(
            day="2026-01-01", start="2026-01-01T11:00:00", focus=60, away=0, unknown=0
        )
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "sessions.json"
            path.write_text(json.dumps([None, {}, row, dict(row, focus=-1)]))
            self.assertEqual(load_records(path), [row])
            path.write_text("[")
            self.assertEqual(load_records(path), [])

    def test_streak_and_week_boundary(self):
        rows = [
            dict(day=day, focus=30)
            for day in ("2026-01-01", "2026-01-01", "2025-12-31", "2025-12-25")
        ]
        week, streak = focus_summary(rows, date(2026, 1, 1))
        self.assertEqual(week, [60, 30, 0, 0, 0, 0, 0])
        self.assertEqual(streak, 2)
        self.assertEqual(focus_summary(rows, date(2026, 1, 2))[1], 0)
