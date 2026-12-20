import unittest
from datetime import timedelta
from modules.sentinel import detect, scenario


class DetectionTests(unittest.TestCase):
    def test_timeline(self):
        self.assertEqual(detect(scenario()), [scenario()[21:27]])

    def test_different_user(self):
        rows = scenario()
        rows[21]["user"] = "other"
        self.assertFalse(detect(rows))

    def test_boundary(self):
        rows = scenario()
        rows[21]["time"] -= timedelta(seconds=10)
        self.assertTrue(detect(rows))
        rows[21]["time"] -= timedelta(seconds=1)
        self.assertFalse(detect(rows))

    def test_context_separation(self):
        for field in ('domain', 'logon_type'):
            rows = scenario()[21:27]
            rows[0][field] = 'other'
            self.assertFalse(detect(rows))
