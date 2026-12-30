import unittest
from tests.test_dlt_structure_v2 import sample
from src.dlt_structure import experiment
from src.recommendations import next_issue


class Acceptance(unittest.TestCase):
    def test_new_year(self):
        self.assertEqual(next_issue(26149, "2026-12-28"), 26150)
        self.assertEqual(next_issue(26150, "2026-12-30"), 27001)
        with self.assertRaises(ValueError):
            next_issue(26150, "2025-12-30")

    def test_windows(self):
        d,r = sample(105)
        r[-1]["date"] = d[-1]["date"]
        board = experiment(d,r)["performance"]
        for n in (10,30,50,100):
            self.assertEqual(board["windows"][str(n)]["A"], [n,5*n,2*n])
            self.assertEqual(board["windows"][str(n)]["F"][0], n-1)
        self.assertEqual(len(board["blocks"]),3)
        self.assertIn("F",board["missing"])
        self.assertFalse(board["automatic_promotion"])
