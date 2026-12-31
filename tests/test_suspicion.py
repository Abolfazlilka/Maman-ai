import unittest

from maman.core.suspicion import suspect


class SuspicionTests(unittest.TestCase):
    def test_desktop_messenger(self):
        self.assertEqual(suspect("Telegram.EXE", ""), "تلگرام")

    def test_browser_depends_on_tab(self):
        self.assertEqual(suspect("firefox.exe", "Lecture - YouTube"), "YouTube")
        self.assertIsNone(suspect("firefox.exe", "C++ reference"))

    def test_code_filename_is_not_a_website(self):
        self.assertIsNone(suspect("Code.exe", "instagram.py"))
