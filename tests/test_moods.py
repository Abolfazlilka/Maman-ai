import unittest

from maman.core.moods import Mood, Reactions


class MoodTests(unittest.TestCase):
    def setUp(self):
        self.mom = Reactions()

    def test_day_and_night(self):
        self.assertEqual(self.mom.observe(None, 0, 12), Mood.TEA)
        self.assertEqual(self.mom.observe(None, 6, 12), Mood.KNIT)
        self.assertEqual(self.mom.observe(None, 7, 23), Mood.SLEEP)

    def test_suspicion_builds_and_clears(self):
        for second in range(91):
            expected = (
                Mood.LOOK
                if second < 30
                else Mood.STERN
                if second < 90
                else Mood.SLIPPER
            )
            self.assertEqual(self.mom.observe("Telegram", second, 13), expected)
        self.assertEqual(self.mom.observe(None, 91, 13), Mood.PROUD)
        self.assertEqual(self.mom.observe(None, 98, 13), Mood.KNIT)

    def test_sleep_gap_resets_warning(self):
        for i in range(40):
            self.mom.observe("YouTube", i, 12)
        self.assertEqual(self.mom.observe("YouTube", 3600, 12), Mood.LOOK)
