import unittest
from unittest.mock import patch

from maman.core.coach import Sprint, Window, ask_local


class Sessions(unittest.TestCase):
    def setUp(self):
        self.s = Sprint("مرور مدار منطقی و C++", 5)
        self.video = Window("firefox.exe", "آموزش مدار منطقي - YouTube")
        self.chat = Window("Telegram.exe")

    def test_goal_overrides_site(self):
        self.assertEqual(self.s.assess(self.video)[0], "focus")
        self.assertEqual(
            self.s.assess(Window("chrome.exe", "C++ class - YouTube"))[0], "focus"
        )
        self.assertEqual(
            self.s.assess(Window("chrome.exe", "Music - YouTube"))[0], "away"
        )

    def test_correction_scoped_to_session(self):
        for i in range(10):
            self.s.update(self.chat, i)
        self.s.correct(self.chat, "focus")
        self.assertEqual(self.s.report()["focus"], 9)
        self.assertEqual(self.s.report()["away"], 0)
        self.assertEqual(Sprint("درس", 10).assess(self.chat)[0], "away")
        self.assertNotIn("Telegram", str(self.s.report()))

    def test_unrelated_tutorial_needs_confirmation(self):
        window = Window("chrome.exe", "Chemistry tutorial - YouTube")
        self.assertEqual(self.s.assess(window)[0], "unknown")

    def test_idle_and_resume(self):
        self.s.update(self.video, 1)
        self.s.update(Window("firefox.exe", "x", 200), 2)
        self.s.update(self.video, 1000)
        self.assertEqual(self.s.elapsed, 0)

    def test_unknown_doesnt_count_as_focus(self):
        for i in range(315):
            self.s.update(Window("Explorer.exe"), i)
        self.assertEqual(self.s.elapsed, 300)
        self.assertEqual(self.s.totals["focus"], 0)

    @patch("maman.core.coach.build_opener")
    def test_local_model(self, opener):
        self.assertIsNone(ask_local("goal", self.chat))
        opener.assert_not_called()
        opener.return_value.open.return_value.__enter__.return_value.read.return_value = b'{"message":{"content":"{\\"label\\":\\"focus\\"}"}}'
        self.assertEqual(ask_local("goal", self.video), "focus")
        self.assertEqual(
            opener.return_value.open.call_args.args[0].full_url,
            "http://127.0.0.1:11434/api/chat",
        )


class TypographyTests(unittest.TestCase):
    def test_priority(self):
        from maman.ui.typography import preferred

        self.assertEqual(
            preferred(["Peyda", "Kalameh FaNum", "Vazirmatn"]), "Kalameh FaNum"
        )
        self.assertEqual(preferred(["کلمه", "دانا"]), "کلمه")
        self.assertEqual(preferred(["Vazirmatn", "Tahoma"]), "Vazirmatn")
