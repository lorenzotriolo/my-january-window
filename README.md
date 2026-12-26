# My January Window

**What if the transfer window started from each team's problems, and not from the names in the papers?**

I tried it on all 20 Serie A clubs, halfway through 2026/27. First I work out what is wrong with each team, then I
search 31 leagues for someone who fixes that specific thing, then I ask whether the deal could really happen.

| 20 clubs | 88 problems | 42 signings | 46 problems solved without buying |
|---|---|---|---|

**[Read the document (PDF, 24 pages)](my-january-window.pdf)** · [The 42 signings](data/signings.csv) · [How it works](#how-it-works) · [The data](#the-data) · [Run it](#run-it) · [Limits](#limits)

## Three questions for every club

1. **Is it a flaw or a bad spell?** In 17 cases the problem was goals far from expected goals. I bought nobody for
   those: finishing usually comes back. Flaws in the play and empty roles don't fix themselves.
2. **Who fixes it, according to the data?** Every need has its own recipe of metrics. A centre-back who has to play
   out is not judged like one who has to win duels.
3. **Can it really be done?** Budgets, contracts, non-EU slots and transfer blocks come last. Every signing has a
   plan B, and from 28 years old up I buy or sell, with no loans.

| Type of problem | Cases | Solved with a signing |
|---|---:|---:|
| Flaw in the play | 22 | 18 |
| Missing a player | 22 | 19 |
| Injuries | 17 | 5 |
| Goals far from xG | 17 | **0** |
| Club decisions | 10 | 0 |

## What a club page looks like

In the [full document](my-january-window.pdf) every club gets one page. This is Sassuolo: 15th, 34 goals conceded and three gaps to fill.

![The Sassuolo page: three signings with their numbers, touch maps, plan B, problems solved in house and departures](docs/sassuolo.png)

On the left, where the team stands and how it would line up after the window. In the middle, each problem with the
player I would sign for it (maps drawn from FotMob data). At the bottom, the plan B, what I would fix without buying, who leaves and what stays open.

## A great season in Denmark is not a great season in the Premier League

This is the heart of the project. The same numbers mean different things in different leagues, so each score is
corrected for the strength of the league.

![Score of twelve signings before and after the league adjustment](docs/adjusted.svg)

How big should the correction be? I measured it on **736 players who changed league**, comparing their score before
and after the move:

- one point of league strength is worth **0.082 score points** (95% interval 0.061 to 0.106)
- a player keeps a little under half of his advantage over his peers after a move
- knowing the leagues lowers the prediction error from 0.920 to 0.889. It helps, but it doesn't turn scouting into
  an exact science

## How it works

```mermaid
flowchart LR
    A[Team problem] --> B[Need, e.g. ball-winner]
    B --> C[Score against peers<br/>same role, same league]
    C --> D[Adjust for<br/>league strength]
    D --> E[Rank across 31 leagues]
    E --> F[Budget, contract,<br/>slots, age]
    F --> G[Signing + plan B]
```

- **Score:** each metric becomes a z-score against players in the same role and league. The z-scores are averaged with
  the weights of the need, then rescaled so that 1 means one standard deviation above the peers.
- **Adjusted:** `score + 0.082 × (league strength − Serie A strength)`.
- **Needs:** eight of them, from "attacking full-back" to "striker". Metrics and weights are in
  [`config.json`](january_window/config.json). The weights are my choice, not an estimate.
- **Rank:** when a role has two needs, I show the one where the player ranks higher. `need` in the data says which.
- **The final choice is mine.** The ranking builds the shortlist. Fit, price and common sense pick the name, so the
  signing is often not the top of the list.

## The data

Everything in `data/` is processed: my diagnoses, my choices, and the numbers behind them. Figures are as of
26 December 2026, after 16 games.

| File | What is inside |
|---|---|
| [`signings.csv`](data/signings.csv) | The 42 signings: problem, reason, player, deal, score, adjusted score, rank and plan B |
| [`player_numbers.csv`](data/player_numbers.csv) | The numbers behind each signing, with the percentile in his role and league (higher is always better) |
| [`clubs.csv`](data/clubs.csv) | Position, xG, target, plan and line-up after the window for each club |
| [`solved_without_buying.csv`](data/solved_without_buying.csv) | The main problems I would fix in house |
| [`departures.csv`](data/departures.csv) | Main players going out, and how |
| [`problem_types.csv`](data/problem_types.csv) | The 88 problems by type |
| [`league_moves.csv`](data/league_moves.csv) | The 736 moves used for the correction, anonymous: scores before and after, and the gap between leagues |

Under 500 league minutes there are no percentiles and no adjusted score: too little to judge.

**Sources:** Football-Data.co.uk and Sofascore for Serie A, FotMob (Opta data) for the other leagues, Transfermarkt
for contracts and injuries, Opta Power Rankings for league strength. Their raw data is not mine to share, so it isn't
here, and neither are the scripts that collected it.

## Run it

Python 3.13, two dependencies, less than a minute.

```
pip install -r requirements.txt
python reproduce.py
python -m unittest discover -s tests
```

`reproduce.py` estimates the league correction again from the 736 moves and prints the main tables. Add `--chart` to
redraw the figure.

To run the search on your own data, pass `search()` in [`scoring.py`](january_window/scoring.py) a table with one row
per player and a strength value for each league. The file lists the columns it needs.

## Limits

- **Sixteen games is a small sample**, and some players have few minutes.
- **The set of metrics is fairly small**, and coverage is thinner in minor leagues. No tracking data, no video.
- **Only part of it can be reproduced.** The league correction can; the full search needs the raw data.
- **Deals are assumptions.** Fees, wages and loan costs are rarely public.
- **Lazio and Monza** had a transfer block reported by the press at the time of writing. Their deals depend on it.

This is the window I would run, not a prediction. If you think I got your club wrong,
[open an issue](../../issues) and tell me who you would sign.

---

By **Lorenzo Triolo** · [lorenzotriolo.github.io](https://lorenzotriolo.github.io/)

Code under the [MIT License](LICENSE). The underlying statistics belong to their providers. Not affiliated with any
club, league or data provider.
