"""Rebuild the main numbers of the project from the processed data in data/.

    python reproduce.py            print the results
    python reproduce.py --chart    also redraw docs/adjusted.svg
"""
import sys
from html import escape
from pathlib import Path

import pandas as pd

from january_window.calibration import calibrate, cross_validate

ROOT = Path(__file__).parent


def read(name):
    return pd.read_csv(ROOT / "data" / f"{name}.csv")


def league_effect():
    moves = read("league_moves")
    return calibrate(moves, seed=1, resamples=1000), cross_validate(moves, seed=1, folds=10)


def draw_chart(signings, path):
    """Score in his own league (hollow) against adjusted score (solid)."""
    rows = signings.dropna(subset=["adjusted"]).sort_values("adjusted", ascending=False).head(12)
    left, right, top, step = 330, 860, 92, 34
    height = top + step * len(rows) + 40
    x = lambda v: left + (right - left) * v / 4
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 {height}" font-family="Segoe UI, Helvetica, Arial, sans-serif">',
           f'<rect width="920" height="{height}" rx="8" fill="#ffffff"/>',
           '<text x="24" y="34" font-size="20" font-weight="600" fill="#0f2747">Same player, before and after the league adjustment</text>',
           '<circle cx="32" cy="58" r="5" fill="#fff" stroke="#8291a5" stroke-width="2"/><text x="44" y="63" font-size="14" fill="#44546a">against peers in his league</text>',
           '<circle cx="244" cy="58" r="6" fill="#1d5fd1"/><text x="256" y="63" font-size="14" fill="#44546a">adjusted. The 12 highest of my signings</text>']
    for v in range(5):
        out.append(f'<path d="M{x(v)} {top - 12}V{height - 34}" stroke="#e3e8ef"/><text x="{x(v)}" y="{height - 14}" font-size="13" text-anchor="middle" fill="#44546a">{v}</text>')
    for i, r in enumerate(rows.itertuples()):
        y = top + step * i + 6
        out.append(f'<text x="24" y="{y + 5}" font-size="14" fill="#0f2747">{escape(r.signing)}<tspan fill="#5b6b80">, {escape(r.league)}</tspan></text>'
                   f'<path d="M{x(r.score):.1f} {y}H{x(r.adjusted):.1f}" stroke="#b9c4d2" stroke-width="2"/>'
                   f'<circle cx="{x(r.score):.1f}" cy="{y}" r="5" fill="#fff" stroke="#8291a5" stroke-width="2"/>'
                   f'<circle cx="{x(r.adjusted):.1f}" cy="{y}" r="6" fill="#1d5fd1"/>')
    path.write_text("\n".join(out + ["</svg>\n"]), encoding="utf-8", newline="\n")


def main():
    effect, error = league_effect()
    print(f"{effect['n']} players changed league")
    print(f"one point of league strength = {effect['adjustment']:.3f} score points "
          f"(95% interval {effect['low']:.3f} to {effect['high']:.3f})")
    print("out-of-sample error (RMSE):", ", ".join(f"{k} {v:.3f}" for k, v in error.items()))
    kinds, signings = read("problem_types"), read("signings")
    print(f"\n{kinds['problems'].sum()} problems, {kinds['solved_with_a_signing'].sum()} solved with a signing")
    print(kinds.to_string(index=False))
    best = signings.sort_values("adjusted", ascending=False).head(5)
    print("\nHighest adjusted scores among the signings")
    print(best[["signing", "club", "need", "score", "adjusted", "rank", "ranked_players"]].to_string(index=False))
    if "--chart" in sys.argv:
        draw_chart(signings, ROOT / "docs" / "adjusted.svg")


if __name__ == "__main__":
    main()
