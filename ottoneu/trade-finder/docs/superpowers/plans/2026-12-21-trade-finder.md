# Trade Finder Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A web page that generates ranked, steerable, multi-player trade suggestions for any team in Ottoneu league 1762. The suggestions look fair on surplus, add lineup points for both sides, and are ones the partner is likely to accept.

**Architecture:** A Python prep step (`prep/`) turns the uploaded CSVs into one `web/data.json`. It holds each player's values, rates, keeper value and ceiling, plus each team's roster and taste. A pure-JavaScript engine (`web/engine.js`) does lineups, gates, scoring, search and re-ranking in the browser, so "Run as", steering and "check a trade" are all live. `web/index.html` is the page. It's published as a new version of the existing Trade Desk artifact, with `engine.js` and `data.json` as supporting files.

**Tech Stack:** Python 3.12 + pandas/numpy (venv at `.venv`, made with `uv`), pytest. JavaScript ES modules with no dependencies, tested with `node --test` (Node 22 at `tools/node/bin/node`). Plain HTML/CSS.

**Spec:** `docs/superpowers/specs/2026-12-21-trade-finder-design.md` (Claude Doc: https://claude.ai/artifact/69ngsF4dnY6RCtAspcevNt)

## Global Constraints

- League 1762. 12 teams. SABR Points H2H. Lineup: C, 1B, 2B, SS, 3B, MI, 5 OF, Util, 5 SP, 5 RP. 10 starts a week, 26 weeks = **260 SP starts**. Hitter slots play 162 games each.
- Replacement: hitters **4.6 pts/G**, SP **22.2 pts/GS**, RP **352 pts** a season per slot.
- Source of truth: `trust_value`, `model_value` and the Steamer/OOPSY/DC 2027 points from `data/raw/player_values_latest.csv` (v2026-12-18.4). Nothing in acceptance or ranking changes a player's value.
- `salary_1762` is the final 2027 salary, since arb has run.
- Cap: **$400**. Roster: **40**. Loans in **$5** steps, up to **$20**.
- Keeper horizon: 3 seasons (2027–29). **15%** yearly discount. Raises: **+$2** a year for MLB players, **+$1** for players with no MLB projection.
- Fairness band = max(**$4**, **15%** × total trust_value moved). The league's trade history isn't in the uploaded files (the acquisition history holds only adds), so the band is hand-set.
- Ohtani is excluded. Default "Run as" team: **Even Baked Alaska**.
- Copy uses plain words. Money is shown as `$12.3`, negatives as `−$4.0`.

## Review Focus

1. **A deal involving a player with no projections** (prospect, `steamer27_pts` empty). He must not crash the lineup, must add 0 lineup points, and must carry keeper value from `model_value`. Test in Task 3 and Task 5.
2. **A team whose roster is short at a slot** (no catcher). Its lineup fills the slot at replacement rate, and its "hole" shows on the page. Test in Task 4.
3. **The same player on both sides, or duplicate rows for one player id.** The engine rejects the deal, and prep dedupes by `ottoneu_id`. Test in Task 2 and Task 5.
4. **Steering that leaves zero results** (everything excluded). The page shows "No deals match. Loosen a limit." and doesn't blank out. Test in Task 7.
5. **A loan making a cap-failing deal pass.** The loan is shown on the card and counted in the cap check for both teams. Test in Task 5.

---

### Task 1: Data loading and player table

**Files:**
- Create: `prep/__init__.py`, `prep/load.py`, `tests/test_load.py`

**Interfaces:**
- Produces:
  - `load_values(path) -> DataFrame`, the values CSV with Ohtani dropped, deduped on `ottoneu_id`
  - `load_projections(raw_dir) -> DataFrame` with columns `ottoneu_id, system ∈ {steamer, oopsy, dc}, kind ∈ {H, P}, pts, g, gs, p50, p80`
  - `build_players(values, projections, universe) -> DataFrame` with one row per player and columns `id, name, team, salary, positions (list[str]), age, trust, model, last10, has_mlb, pts, pts_per_g, pts_per_gs, g, gs, role ∈ {H, SP, RP}`

- [ ] **Step 1: Write failing tests** in `tests/test_load.py`:
  - `test_ohtani_dropped`: no row has name "Shohei Ohtani".
  - `test_ids_unique`: `players.id.is_unique`.
  - `test_projection_files_identified`: for 20 random players with `steamer27_pts`, the loaded steamer `pts` is within 1.0 of `steamer27_pts`. Same for oopsy and dc.
  - `test_rates`: for Bobby Witt Jr., `pts_per_g == mean over systems of pts / g`, within 0.01.
  - `test_no_projection_player`: a player with all three systems empty has `pts == 0`, `has_mlb == False` and `role` from positions.
- [ ] **Step 2: Run** `.venv/bin/pytest tests/test_load.py -v`. Expected: FAIL (module missing).
- [ ] **Step 3: Implement.** Identify each projection file by matching its `SPTS` to the values columns. Don't hard-code filenames. Join on FanGraphs `PlayerId` through `player_universe` (`FG ID` / `FG Minor ID` → `Ottoneu ID`), falling back to an exact name match.
  - Pitcher role: `SP` if the mean GS ≥ 5, else `RP`.
  - `pts_per_gs = (pts − 0) / gs` for SP. Relief points are ignored.
  - Hitter `g` comes from the projection `G`.
- [ ] **Step 4: Run tests.** Expected: PASS.
- [ ] **Step 5: Commit** `feat: load values and projections into player table`

### Task 2: Ownership for players missing from the export

**Files:**
- Create: `prep/owners.py`, `tests/test_owners.py`

**Interfaces:**
- Consumes: `build_players` output, plus `data/raw/*Acquisition_History*.csv`.
- Produces: `infer_owners(players, acq) -> DataFrame` with added columns `owner_inferred: bool` and `owner_source: str`.

- [ ] **Step 1: Failing tests:**
  - `test_westburg_inferred`: Jordan Westburg → team "Even Baked Alaska", `owner_inferred` True. His salary is the last add salary plus $2 if he has MLB stats, else plus $1 (expected $6).
  - `test_exported_rows_untouched`: a player whose team came from the export keeps his team and salary.
  - `test_unknown_stays_unowned`: a "Not in export" player with no add record → team `None`, excluded from rosters.
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.** Use the latest add per `ottoneu_player_id` by `transaction_datetime_site_local`. Apply it only to `team == "Not in export"` rows, and only when that add came after any export-listed ownership. One raise is applied for the 2026→27 offseason. Players with no add stay `team = None`.
- [ ] **Step 4: Run.** Expected: PASS.
- [ ] **Step 5: Commit** `feat: infer owners for prospects from acquisition history`

### Task 3: Keeper value and ceiling

**Files:**
- Create: `prep/keeper.py`, `tests/test_keeper.py`

**Interfaces:**
- Consumes: player table from Tasks 1–2.
- Produces:
  - `fit_age_curve(players) -> Callable[[float, str], float]`: age and role `H`/`P` → multiplier, normalized so age 27 = 1.0.
  - `keeper_value(row, age_curve, arb_by_team) -> dict` with keys `y0_surplus, keeper, path`, where `path` is a list of 3 `{value, salary}` entries.
  - `ceiling_value(row, pts_to_dollars) -> float`
  - `fit_pts_to_dollars(players) -> Callable[[float, str], float]`

- [ ] **Step 1: Failing tests:**
  - `test_y0_equals_surplus`: `y0_surplus == trust − salary` for any rostered player.
  - `test_cut_when_underwater`: a player with value $10, salary $30, age 34 → future years contribute 0. `keeper == y0_surplus` (negative allowed for y0 only).
  - `test_young_cheap_beats_old`: two synthetic players with the same `y0_surplus` = +$5. Age 23 at $3 has a higher keeper value than age 33 at $30.
  - `test_discount`: a flat age curve, value $20, salary $5, no arb → `keeper == 15 + 0.85·13 + 0.85²·11` (salary +$2 a year), within 0.01.
  - `test_ceiling_ge_trust`: `ceiling_value ≥ trust` for every player with projections.
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement:**
  - **Age curve:** OLS of `log(model+1)` on `log(pts+1)` plus piecewise-linear age with knots at 26, 30 and 33, separately for H and P. The multiplier is `exp(age terms)`. It's clipped to [0.5, 1.3] relative to age 27.
  - **Value path:** `v_t = trust × curve(age+t)/curve(age)`.
  - **Salary path:** `s_t = salary + raise·t + arb_t`.
  - **Arb (2028–29 only):** each team receives $25 a year, split across its players with positive `v_t − s_t` in proportion to that surplus, capped at $8 per player. This is computed in `arb_by_team` from the year-(t−1) surpluses.
  - **Keeper value:** `keeper = y0 + Σ_{t=1,2} 0.85^t · max(0, v_t − s_t)`.
  - **Ceiling:** pts80 = the Steamer `pts × (P80/P50)²` for hitters (P is wOBA) and `pts × (P50/P80)` for pitchers (P is ERA, lower is better). Fall back to the max over systems when P is missing. Then take `max(trust, pts_to_dollars(pts80))`.
  - **pts_to_dollars:** isotonic fit of `model` on `pts` per role.
- [ ] **Step 4: Run.** Expected: PASS.
- [ ] **Step 5: Commit** `feat: keeper value, age curve and ceiling`

### Task 4: Manager taste and export to data.json

**Files:**
- Create: `prep/taste.py`, `prep/build.py`, `tests/test_taste.py`, `tests/test_build.py`

**Interfaces:**
- Consumes: Tasks 1–3, plus `*1762_2025_Draft_Results.csv` and the acquisition history.
- Produces:
  - `fit_taste(buys, players) -> dict[team, {ceiling, youth, sp, vet, cheap, n}]`
  - `build_data(raw_dir, out_path)`, which writes `web/data.json`:

```json
{"version":"2026-12-18.4","built":"YYYY-MM-DD",
 "settings":{"cap":400,"roster":40,"hitterRepl":4.6,"spRepl":22.2,"rpRepl":352,"spStarts":260,"games":162,"bandMin":4,"bandPct":0.15,"loanStep":5,"loanMax":20},
 "players":[{"id":0,"name":"","team":"","salary":0,"pos":["SS"],"role":"H","age":0,"trust":0,"keeper":0,"ceiling":0,"ptsG":0,"g":0,"ptsGS":0,"gs":0,"pts":0,"projLight":false,"ownerInferred":false}],
 "teams":{"Even Baked Alaska":{"taste":{"ceiling":0,"youth":0,"sp":0,"vet":0,"cheap":0,"n":0}}}}
```

- [ ] **Step 1: Failing tests:**
  - `test_taste_shrunk`: with n = 5 buys, every taste coefficient's magnitude is ≤ 5/(5+30) times its raw value.
  - `test_taste_zero_without_data`: a team with no buys gets all zeros.
  - `test_data_json_shape`: the built file has 12 teams, each with ≥ 20 players, and every player has the keys listed above.
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement taste.** Take every buy (draft plus auction adds with a price). Compute `y = log((price+1)/(last10+1))`, using `last10` from the values file. Regress per team on features:
  - `ceiling_gap = (ceiling − trust)/(trust+1)`
  - `youth = age < 26`
  - `sp = role == SP`
  - `vet = age ≥ 31`
  - `cheap = last10 ≤ 5`

  Subtract the league-wide fit first, then shrink each team's raw coefficient by `n/(n+30)`.
- [ ] **Step 4: Run.** Expected: PASS. Then run `.venv/bin/python -m prep.build` and check that `web/data.json` exists.
- [ ] **Step 5: Commit** `feat: manager taste and data.json build`

### Task 5: JS engine (lineup, gates, scoring)

**Files:**
- Create: `web/engine.js`, `tests/js/engine.test.mjs`, `tests/js/fixture.json` (a small 3-team league)

**Interfaces:**
- Produces (ES module exports):
  - `lineupPoints(roster: Player[], s: Settings) -> {total: number, bySlot: Record<Slot, number>}`
  - `applyTrade(rosters, deal) -> rosters`, where `deal = {from: team, to: team, give: id[], get: id[], loan: number}` (loan > 0 means `from` pays part of the salary of what `to` receives)
  - `evaluate(deal, ctx) -> {ok: boolean, reasons: string[], net: {from, to}, pts: {from, to}, salary: {from, to}, band, accept, why: string}`
  - `capOk(roster, loanAdj, s) -> boolean`
  - `holes(rostersAll, s) -> Record<team, Slot[]>`

- [ ] **Step 1: Failing tests** (`node --test tests/js`):
  - `lineup fills replacement`: a roster with no C → `bySlot.C == 162 × 4.6`.
  - `lineup greedy order`: a 2B/SS player with the higher rate fills SS before a SS-only player with a lower rate fills MI.
  - `sp start cap`: 6 SP × 32 GS → only 260 starts are counted. The leftover starts are dropped from the lowest pts/GS.
  - `prospect adds no points`: adding a `projLight` player leaves `total` unchanged.
  - `same player both sides rejected`: `ok == false`, with reason "player on both sides".
  - `fairness band`: a trust move of $60 gives a band of $9. A net of −$10 for the partner fails with "unfair to partner", and +$10 for the requester fails with "too lopsided".
  - `cap with loan`: a team at $398 receiving +$10 salary fails. With a $10 loan it passes.
  - `busch for buxton`: in the fixture, NTX's `accept` for Busch→Buxton is below the median `accept` of NTX's other candidate deals.
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.**
  - **Hitter lineup:** sort hitters by `ptsG` descending. Assign each one's `g` games to eligible slots in the order C, SS, 2B, 3B, 1B, OF, MI, Util. Each slot holds 162 games (OF holds 5×162). Fill the remaining capacity at replacement.
  - **SP lineup:** sort by `ptsGS`, take starts up to 260, fill the rest at 22.2.
  - **RP lineup:** top 5 by `pts`, then fill at 352.
  - **Cap check:** the team keeps the players with `keeper > 0` or who start in its lineup. The sum of their salaries, ± loan, must be ≤ 400 and the count ≤ 40.
  - **Net:** for each side, Σ keeper received − Σ keeper given.
  - **Acceptance score:** `accept = 1.0·ptsGainPartner/100 + 0.5·holeFill + 0.5·Σ appeal·(1+tasteDot) − 1.0·|net|/band`. Here `appeal` = (ceiling − trust)/10 plus 0.3 for a C/SS player plus 0.3 if salary ≤ 5 and age < 27.
  - **`why`:** joins up to 2 phrases from {"fills their X hole", "high-ceiling", "cheap control", "+N pts for them"}.
- [ ] **Step 4: Run.** Expected: PASS.
- [ ] **Step 5: Commit** `feat: JS trade engine`

### Task 6: Search and steering

**Files:**
- Modify: `web/engine.js`
- Test: `tests/js/search.test.mjs`

**Interfaces:**
- Produces:
  - `search(ctx, {runAs, partner|null, mode: 'balanced'|'shed'|'take'|'position', position?, maxPerSide: 1..3, steer}) -> Deal[]` (top 25 per partner)
  - `steer = {lock: id[], exclude: id[], salaryRange: [lo, hi]|null, minPts: number|null, maxGive: number|null, weights: {surplus, pts, salary, keeper, accept}, liked: id[], banned: id[]}`

- [ ] **Step 1: Failing tests:**
  - `excluded never appears`
  - `locked always appears`
  - `shed mode only negative salary for runAs`
  - `position mode improves slot`: every deal raises runAs `bySlot[position]`.
  - `diversity`: no player appears in more than 3 deals for one partner.
  - `runs as any team`: `runAs = "NTX Gambit"` returns deals where NTX is `from`.
  - `empty is fine`: excluding everyone returns `[]` without throwing.
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.** Prune each roster to its 14 players with the highest `|keeper| + lineupContribution`, plus any locked players. Enumerate combos up to `maxPerSide` per side. Try a loan (0, 5, ..., 20) only when the cap check fails at 0. Apply the gates, then score `runAs` by mode with the weights, rank by `score × (1 + accept)`, and apply diversity.
  - "More like this" adds the deal's players to `lock` for the next run. "Not this" adds them to `banned`.
- [ ] **Step 4: Run.** Expected: PASS. Timing: a search for one runAs across all 11 partners at maxPerSide 2 finishes in under 5 s under node.
- [ ] **Step 5: Commit** `feat: search modes and steering`

### Task 7: The page and publish

**Files:**
- Create: `web/index.html`

**Interfaces:**
- Consumes: `engine.js` exports and `data.json`.

- [ ] **Step 1: Build the page.** Load the `artifact-design` guidance first.
  - Controls: Run as, Partner, Mode, Position (shown in position mode), Max per side.
  - Steering panel: lock/exclude chips, salary range, min points, weight sliders.
  - Cards: players out/in with salaries; four numbers (surplus each side, salary change, points each team, acceptance); a "why" line; "More like this" / "Not this" buttons.
  - Expand: keeper paths, ceiling, the partner's slot table before and after.
  - Team view: slot strength vs the league median, taste with n.
  - Check a trade: a free-form builder.
  - Empty state: "No deals match. Loosen a limit."
  - Footer: values version and build date. Players with an inferred owner or thin projections are marked.
- [ ] **Step 2: Verify.** Run `tools/node/bin/node -e` with a small harness that imports engine.js and data.json and runs a balanced search for Even Baked Alaska. Expect ≥ 10 deals, Busch/Buxton not in NTX's top 5, and no deal over the cap.
- [ ] **Step 3: Publish** to https://claude.ai/artifact/HUcCnxqLVkkaFStf3ZiG6c. Read it first. Publish `web/engine.js` and `web/data.json` as files.
- [ ] **Step 4: Commit** `feat: trade finder page`
