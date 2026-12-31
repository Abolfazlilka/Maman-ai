import tempfile
import unittest
from datetime import date
from pathlib import Path

from maman.core.coach import Sprint, Window
from maman.core.progress import restore, settings, stats, write_json


class Progress(unittest.TestCase):
    def test_private_by_default(self):
        s = Sprint("math", 5, settings({"deny": "games"}))
        w = Window("chrome.exe", "games - secret")
        s.update(w, 0)
        s.update(w, 3)
        self.assertEqual(s.state, "away")
        self.assertNotIn("apps", s.report())
        self.assertNotIn("secret", str(s.report()))

    def test_optional_counts_follow_corrections(self):
        s = Sprint("reading", 5, settings({"analytics": True, "deny": "games.exe"}))
        w = Window("games.exe")
        s.update(w, 0)
        s.update(w, 2)
        self.assertEqual(s.report()["apps"], {"games.exe": 2})
        s.correct(w, "focus")
        self.assertEqual(s.report()["apps"], {})

    def test_progress(self):
        rows = [
            dict(
                start=f"2026-01-{i:02}T11:00:00",
                day=f"2026-01-{i:02}",
                focus=300,
                unknown=0,
                away=0,
                target=300,
            )
            for i in range(1, 9)
        ]
        s = stats(rows, date(2026, 1, 8), 5)
        self.assertEqual(s["badges"], [True, True, False, False, True])
        self.assertEqual((s["week"], s["previous"], s["level"]), (2100, 300, 2))
        self.assertEqual(s["peak"], 11)

    def test_invalid_backup(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "backup.json"
            write_json(file, dict(version=1, settings={}, records=[{}]))
            with self.assertRaises(ValueError):
                restore(file)
            write_json(file, dict(version=1, settings={"rest": -2}, records=[]))
            with self.assertRaises(ValueError):
                restore(file)
