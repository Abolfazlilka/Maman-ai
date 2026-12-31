import os
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QFileDialog

from maman.app import Companion
from maman.core.coach import Window
from maman.core.progress import restore
from maman.ui.studio import Studio, calendar_day


class StudioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.pet = Companion(lambda: Window("code.exe", "test"), self.root / "data")
        self.pet.timer.stop()
        self.addCleanup(self.pet.deleteLater)
        self.addCleanup(self.pet.bubble.hide)
        self.addCleanup(self.pet.tray.hide)

    def test_calendar(self):
        self.assertEqual(calendar_day(date(2025, 3, 21), True), "1404/01/01")

    def test_navigation(self):
        for language in ("fa", "en"):
            self.pet.prefs["language"] = language
            dialog = Studio(self.pet)
            dialog.show()
            self.app.processEvents()
            controls = dialog.buttons.buttons()
            self.assertEqual(len(controls), 6)
            self.assertEqual(controls[0].x() > controls[-1].x(), language == "fa")
            for i, button in enumerate(controls):
                button.click()
                self.assertEqual(dialog.tabs.currentIndex(), i)
                self.assertEqual(dialog.buttons.checkedId(), i)
                self.assertGreater(
                    button.width(),
                    button.fontMetrics().horizontalAdvance(button.text()),
                )
            dialog.close()

    def test_planner_and_exports(self):
        pet = self.pet
        pet.prefs.update(language="en", theme="dark")
        pet.apply_settings()
        dialog = Studio(pet)
        self.assertEqual(dialog.tabs.count(), 6)
        dialog.subject.setText("Reading")
        dialog.add()
        dialog.tasks.item(0).setCheckState(Qt.Checked)
        self.assertEqual(dialog.p["tasks"], [["Reading", 25, True]])
        for ext in ("json", "csv", "pdf"):
            path = self.root / ("report." + ext)
            with patch.object(
                QFileDialog, "getSaveFileName", return_value=(str(path), "")
            ):
                dialog.transfer(ext)
            self.assertTrue(path.stat().st_size)
        self.assertEqual(restore(self.root / "report.json")[0], dialog.p)
        self.assertTrue(path.read_bytes().startswith(b"%PDF"))
        dialog.close()

    def test_break_and_remember(self):
        p = self.pet
        p.prefs.update(pomodoro=True, remember=True, quiet=True)
        p.panel.quickstart("test", 1)
        p.tick()
        p.mark("focus")
        self.assertEqual(p.prefs["learned"], {"code.exe": "focus"})
        p.session.elapsed = 60
        p.session.totals["focus"] = 60
        p.tick()
        self.assertIsNone(p.session)
        self.assertTrue(p.break_until)
        p.run_pause()
        self.assertFalse(p.break_until)
