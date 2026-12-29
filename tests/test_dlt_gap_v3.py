import unittest
from unittest.mock import patch

from src import analyzer, recommender
from src.dlt_structure import ACTIVE_REVIEW
from src.scorer import calculate_number_score


class GapTests(unittest.TestCase):
    def test_gap_counts_only_exposed_following_draws(self):
        rows = [{"back": [1, 2]}, {"back": [1, 3]}, {"back": [2, 3]}]
        rates = analyzer.gap_evidence(rows, "back", 1, 12)
        self.assertAlmostEqual(rates[1], (1 + 100 / 6) / 101)
        self.assertAlmostEqual(rates[2], (2 + 100 / 6) / 104)
        self.assertNotIn(4, rates)

    def test_zone_and_no_double_credit(self):
        overlap = dict(expected_front_overlap=1.0, expected_back_overlap=.25)
        for zone, expected in (("front", 20), ("back", 12.5)):
            s = calculate_number_score(1, {}, {"gap_rate": .95}, overlap, True, zone=zone)
            self.assertEqual(s["factors"]["inherit"], expected)
            self.assertEqual(s["factors"]["missing"], 50)

    def test_latest_not_in_trend(self):
        for previous in [True, False]:
            temp = dict(recent_30=4+previous, recent_100=15+previous)
            f = calculate_number_score(1, temp, {}, is_previous=previous)["factors"]
            self.assertEqual(f["heat"], 15.15)
            self.assertEqual(f["trend"], 49.32)

    def test_pair_trace(self):
        ticket = dict(front=[1, 2, 3, 8, 12], back=[3, 4])
        proposal = dict(front=[1, 4, 6, 8, 12], back=[3, 4])
        state = dict(target="42", text="", scorecard={
            k: {"adjusted": [.2, .2]} for k in "AB"})
        token = ACTIVE_REVIEW.set(state)
        self.addCleanup(ACTIVE_REVIEW.reset, token)
        with patch.object(recommender, "_STRATEGY_FUNCS",
                          {k: lambda *args: ticket for k in "AB"}), \
                patch.object(recommender, "_strategy_ai", return_value=None), \
                patch.object(recommender, "_strategy_trend", return_value=None), \
                patch("src.common.ai_pick.synthesize", return_value=proposal):
            recommender.recommend({}, {"recommend": {}}, target_issue="42")
        trace = state["decision"]["evidence"]["front_pairs"]
        self.assertEqual(trace, dict(inputs=[[1, 2], [1, 2]], proposal=[], weighted=[1, 2]))
