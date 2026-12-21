# Ottoneu salary model (SABR Points H2H, league 1762)

Predicts what each player should cost in Ottoneu SABR Points H2H, and turns that into keeper, trade and auction numbers. It produces the canonical player value table (`player_values_<version>.csv`). The latest version is 2026-12-18.4.

No data is committed. Put the raw exports in `data/` and `data27/` (see "Inputs") and run the scripts from this folder.

## What the model does

- **model_value**: an XGBoost model trained on sqrt(SABR H2H average salary), scored out of fold. It uses fundamentals only: Steamer, OOPSY and FanGraphs Depth Charts 2027 projections, the 2026 Steamer projection, actual SABR points for 2024–26, prospect boards, age and positions. It uses no market inputs and no stale ZiPS 2026. Cross-validated R² is 0.87 in dollars. Ohtani is excluded.
- **breakout_adj**: an adjustment for players aged 27 or under with two or fewer full MLB seasons and 650+ projected points. It is 80% of the gap between the model's value and what the model would pay an established player with the same projections. In the 2025–26 backtest these players beat the model by about $6 each.
- **trust_value**: equals model_value when the model is below the market (average salary). When the model is above, it is the average salary plus 40% of the gap, plus breakout_adj. The 2023, 2025 and 2026 backtests showed the model's overpriced calls lose about 65 cents per $1 of gap, while its underpriced calls were weaker.
- **exp_league_price**: what league 1762 is likely to pay at auction, fitted on its own 2025–26 auctions: 1.18 × e^0.273 × Last10^0.799 × e^(−0.018 × (age − 28)).
- **surplus** = trust_value − 2027 salary. This is the decision metric. `surplus_3yr` is in the file but is experimental and not used.

## Inputs (not committed)

| Folder | Files |
|---|---|
| `data/` | FanGraphs hitter and pitcher leaderboards 2023–26 (with the league 1762 Fantasy and $ columns), fielding, Steamer projections 2022–27, ZiPS projections 2022–26, The Board 2021–27, the Ottoneu SABR H2H average values CSV, the player universe, historical average salaries 2022–26, injury reports |
| `data27/` | OOPSY and Depth Charts 2027 hitter and pitcher projections, historical bullpen roles, league 1762 acquisition history and 2025 draft results |

The scripts look up files by the upload id prefixes used in the original project (for example `STH`/`STP`/`ZH`/`ZP` in `build.py` map projection years to files). Change those maps if you re-export.

## Run order

```
pip install -r requirements.txt
python src/build.py      # parse raw exports -> proj/act/av/board/hist pickles
python src/cur.py        # current fundamentals model + ADP/P90 tests
python src/noz.py        # drop stale ZiPS 2026
python src/ens.py        # add OOPSY + Depth Charts (current model_value)
python src/backtest.py   # model vs market backtest (2023, 2025, 2026)
python src/league.py     # league 1762 auction price curve
python src/asif.py       # breakout "as if established" values
python src/sheet.py && python src/xl.py   # keeper/auction workbook + free agents
```

The canonical table was assembled from these outputs with the version steps described in `web/value_table.html`. Other scripts are one-off analyses: `bt2.py` (closer tag), `bp.py` (bullpen roles backtest), `brk.py` (breakout backtest), `l10.py` / `l10model.py` (Last 10 tests), `shap2.py` (per-player attributions), `star.py` (star-uplift tests, shared CV helper).

## Web pages

- `web/value_table.html`: the searchable value table page. It loads `data/player_values_latest.csv` next to it.
- `web/free_agent_board_template.html`: the free-agent board. Replace `__DATA__` with the free-agent JSON from `xl.py`.
