import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from january_window.scoring import adjust, load_config, score_group
from reproduce import league_effect, read


class Formula(unittest.TestCase):
    """Arithmetic checks on a few hand-written numbers."""

    def test_score_is_standardised_and_scale_free(self):
        peers = pd.DataFrame({"a": [1.0, 2, 4, 9], "b": [50.0, 70, 40, 90]})
        score = score_group(peers, {"a": 2, "b": 1})
        self.assertAlmostEqual(score.mean(), 0)
        self.assertAlmostEqual(score.std(), 1)
        np.testing.assert_allclose(score, score_group(peers * [10, 3], {"a": 2, "b": 1}))

    def test_metric_not_covered_in_a_league_is_dropped(self):
        peers = pd.DataFrame({"a": [1.0, 2, 3], "b": [np.nan] * 3})
        np.testing.assert_allclose(score_group(peers, {"a": 1, "b": 5}), score_group(peers, {"a": 1}))

    def test_adjustment(self):
        scores = pd.DataFrame({"league": ["ref", "weak"], "score": [1.0, 1.0]})
        out = adjust(scores, {"ref": 87.0, "weak": 77.0}, 0.082, "ref")
        np.testing.assert_allclose(out["adjusted"], [1.0, 0.18])

    def test_unknown_league_stops(self):
        with self.assertRaises(KeyError):
            adjust(pd.DataFrame({"league": ["x"], "score": [1.0]}), {"ref": 87.0}, 0.082, "ref")


class PublishedData(unittest.TestCase):
    def test_league_effect_matches_the_config(self):
        effect, error = league_effect()
        self.assertEqual(effect["n"], 736)
        self.assertAlmostEqual(effect["adjustment"], load_config()["points_per_strength"], delta=0.0006)
        self.assertLess(error["score_and_league"], error["score"])

    def test_signings(self):
        signings = read("signings")
        self.assertEqual(len(signings), 42)
        self.assertEqual(signings["club"].nunique(), 20)
        self.assertEqual(len(signings), read("problem_types")["solved_with_a_signing"].sum())
        self.assertFalse(signings["plan_b"].isna().any())

    def test_no_loans_from_28_up(self):
        signings = read("signings")
        self.assertFalse((signings["age"].ge(28) & signings["deal"].str.contains("loan", case=False)).any())

    def test_no_percentiles_under_500_minutes(self):
        signings = read("signings")
        few = signings[~signings["league_minutes"].ge(500)]
        self.assertTrue(few["adjusted"].isna().all())
        self.assertFalse(set(few["signing"]) & set(read("player_numbers")["player"]))

    def test_same_league_same_adjustment(self):
        shift = read("signings").dropna(subset=["adjusted"]).assign(d=lambda t: t["adjusted"] - t["score"])
        self.assertLessEqual(shift.groupby("league")["d"].agg(np.ptp).max(), 0.0101)


if __name__ == "__main__":
    unittest.main()
