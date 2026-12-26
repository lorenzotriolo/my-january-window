"""How much is a league worth? Estimated on players who changed league.

Model: score_after = kept * score_before + slope * (strength_before - strength_after) + constant
The adjustment used in the search is slope / kept: score points per point of league strength.
"""
import numpy as np

from .scoring import score_league_players


def transfer_pairs(before, after, config, league_strength):
    """Players scored in one league last season and in another this season, same position."""
    weights = {p: dict.fromkeys(m, 1) for p, m in config["calibration_metrics"].items()}
    old = score_league_players(before, weights, config["before_min_minutes"], config["min_peers"])
    new = score_league_players(after, weights, config["after_min_minutes"], config["min_peers"])
    pairs = old.merge(new, on=["player_id", "position"], suffixes=("_before", "_after"))
    pairs = pairs[pairs["league_before"] != pairs["league_after"]].reset_index(drop=True)
    pairs["strength_gap"] = pairs["league_before"].map(league_strength) - pairs["league_after"].map(league_strength)
    if pairs["strength_gap"].isna().any():
        raise KeyError("a league has no strength value")
    return pairs


def _design(before, gap):
    return np.column_stack([before, gap, np.ones(len(before))])


def fit(before, gap, after):
    """Least squares. Returns (kept, slope, constant)."""
    return np.linalg.lstsq(_design(before, gap), after, rcond=None)[0]


def calibrate(pairs, seed, resamples):
    """Point estimate and 95% bootstrap interval of the adjustment (players resampled)."""
    x, gap, y = (pairs[c].to_numpy(float) for c in ("score_before", "strength_gap", "score_after"))
    kept, slope, _ = fit(x, gap, y)
    rng = np.random.default_rng(seed)
    draws = []
    for _ in range(resamples):
        i = rng.integers(0, len(x), len(x))
        k, s, _ = fit(x[i], gap[i], y[i])
        draws.append(s / k)
    low, high = np.percentile(draws, [2.5, 97.5])
    return {"n": len(x), "kept": kept, "slope": slope, "adjustment": slope / kept, "low": low, "high": high}


def cross_validate(pairs, seed, folds):
    """Out-of-sample RMSE: guessing the mean, last season's score alone, score plus league gap."""
    x, gap, y = (pairs[c].to_numpy(float) for c in ("score_before", "strength_gap", "score_after"))
    order = np.random.default_rng(seed).permutation(len(x))
    errors = {"mean": [], "score": [], "score_and_league": []}
    for k in range(folds):
        test = order[k::folds]
        train = np.setdiff1d(order, test)
        line = np.polyfit(x[train], y[train], 1)
        full = fit(x[train], gap[train], y[train])
        errors["mean"].extend(y[test] - y[train].mean())
        errors["score"].extend(y[test] - np.polyval(line, x[test]))
        errors["score_and_league"].extend(y[test] - _design(x[test], gap[test]) @ full)
    return {name: float(np.sqrt(np.mean(np.square(e)))) for name, e in errors.items()}
