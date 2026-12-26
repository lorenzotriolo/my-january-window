"""Score players against peers in their own league, then adjust for league strength.

Input: one row per player and league, with columns
    player_id, league, position, minutes, and one column per metric (per 90 minutes, or %).
`position` is one of the codes in config.json (CB, FB, MF, AM, ST).
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

CONFIG = Path(__file__).with_name("config.json")


def load_config(path=CONFIG):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def score_group(peers, weights):
    """Weighted mean of z-scores, rescaled to unit variance, for one position in one league.

    A metric the source doesn't cover in this league (all NaN) is dropped for everyone.
    A single missing value counts as zero: sources leave out players who never recorded the event.
    """
    covered = {m: w for m, w in weights.items() if peers[m].notna().any()}
    if not covered:
        raise ValueError("none of the metrics is available for this group")
    total = np.zeros(len(peers))
    for metric, weight in covered.items():
        values = peers[metric].fillna(0).to_numpy(float)
        spread = values.std()
        if spread > 0:  # a constant metric says nothing about who is better
            total += weight * (values - values.mean()) / spread
    if total.std() == 0:
        raise ValueError("all players in this group are identical")
    return total / total.std()


def score_league_players(players, weights_by_position, min_minutes, min_peers):
    """Score every player with enough minutes. Groups smaller than `min_peers` are skipped."""
    if players.duplicated(["player_id", "league"]).any():
        raise ValueError("a player appears twice in the same league")
    eligible = players[players["minutes"] >= min_minutes]
    parts = []
    for (_, position), peers in eligible.groupby(["league", "position"]):
        if position not in weights_by_position or len(peers) < min_peers:
            continue
        columns = [c for c in ("player_id", "name", "league", "position", "minutes") if c in peers]
        parts.append(peers[columns].assign(score=score_group(peers, weights_by_position[position])))
    if not parts:
        raise ValueError("no group has enough players: check minutes and positions")
    return pd.concat(parts, ignore_index=True)


def adjust(scores, league_strength, points_per_strength, reference):
    """Adjusted = score + points_per_strength * (league strength - reference strength)."""
    unknown = set(scores["league"]) - set(league_strength)
    if unknown:
        raise KeyError(f"no strength for: {sorted(unknown)}")
    gap = scores["league"].map(league_strength) - league_strength[reference]
    return scores.assign(adjusted=scores["score"] + points_per_strength * gap)


def search(players, need, config, league_strength, reference):
    """Rank players for one need (a key of config['needs']) across all leagues."""
    spec = config["needs"][need]
    pool = players[players["league"] != reference]
    scores = score_league_players(
        pool, {spec["position"]: spec["weights"]}, config["search_min_minutes"], config["min_peers"]
    )
    ranked = adjust(scores, league_strength, config["points_per_strength"], reference)
    return ranked.sort_values("adjusted", ascending=False, ignore_index=True)
