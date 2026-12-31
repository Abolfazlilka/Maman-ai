import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication

from maman.app import Companion, Mood
from maman.core.coach import Window


class InterfaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_start_review_pause_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            pet = Companion(
                lambda: Window("firefox.exe", "مدار منطقی - YouTube"), folder
            )
            pet.timer.stop()
            pet.panel.goal.setText("مدار منطقی")
            pet.panel.start.click()
            pet.tick()
            self.assertEqual(pet.session.state, "focus")
            pet.session.last -= 1
            pet.tick()
            pet.panel.no.click()
            self.assertEqual(pet.session.state, "away")
            pet.panel.start.click()
            self.assertTrue(pet.paused)
            self.assertEqual(pet.mood, Mood.BREAK)
            pet.panel.start.click()
            pet.tick()
            previous = pet.session.totals["away"]
            pet.session.correct(pet.window, "focus")
            self.assertGreater(previous, 0)
            self.assertEqual(pet.session.totals["away"], previous)
            pet.panel.stop.click()
            self.assertTrue(pet.file.is_file())
            self.assertNotIn("YouTube", pet.file.read_text())
            pet.panel.fonts.setCurrentIndex(1)
            self.assertEqual(
                pet.pref.read_text(encoding="utf8"), pet.panel.fonts.currentData()
            )
            pet.panel.hide()
            pet.bubble.hide()
            pet.tray.hide()
            pet.close()
