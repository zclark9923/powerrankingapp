# Ottoneu trade finder (league 1762)

Generates fair, win-win, steerable multi-player trade offers for any team. The live page is the "Ottoneu Trade Desk" artifact.

- `prep/`: Python that turns the uploaded CSVs into `web/data.json` (values, rates, 3-year surplus value, ceiling, manager taste).
- `web/engine.js`: lineups, fairness/cap gates, acceptance score, search and steering (pure JS).
- `web/index.html`: the page.
- `docs/`: design, plan and the build decisions.

## Rebuild the data

Put the raw exports in `data/raw/`. They aren't committed (75 MB of personal league and FanGraphs exports). You need:
- `player_values_latest.csv` from the salary model
- the 2027 Steamer/OOPSY/Depth Charts projection exports
- the player universe
- the historical average salaries
- the 1762 acquisition history

Then run:

```
uv venv .venv && uv pip install --python .venv/bin/python pandas numpy scipy pytest
.venv/bin/python -m prep.build
.venv/bin/pytest tests -q
node --test tests/js/*.test.mjs
```

The pytest suite and `web/data.json`-based JS tests need `data/raw/`.
