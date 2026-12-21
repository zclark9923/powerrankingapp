# Trade finder rebuild: design (Ottoneu league 1762, SABR Points H2H, team "Even Baked Alaska")

## Intent
The new trade finder generates a ranked list of realistic multi-player trade offers, based on the salary model's values and 2027 projections, that the other manager would plausibly accept. The old Trade Desk scored one deal at a time on average value; it called Busch-for-Buxton fair to NTX (+$0.30) and NTX said no — they valued Buxton's ceiling and premium position at a low salary over Busch's safe floor. A good suggestion passes two checks: Looks fair (surplus each side gives up is about equal — that's how managers in this league judge trades) and They want it (both teams finish with more projected lineup points, and the deal fills the other team's weak spots or matches what that manager tends to pay for).

## Goals
- Generate many candidate trades, 1–3 players per side, cap loans allowed.
- Modes: Balanced, Shed salary, Take on salary, Position hunt. Filter to one partner or all teams.
- Read every opponent's lineup strength by position; favor deals filling their holes.
- Estimate each manager's taste (ceiling, youth, SP, vets, cheap players) from league history.
- Prefer deals where both teams gain projected lineup points.
- One-line explanation per suggestion.
Non-goals: re-deriving player values (salary model + projections are source of truth); auto-sending offers; in-season streaming.
Anti-goals: trades that leave either team unable to get under $400 at the keeper deadline; clear robbery; treating a cheap young upside player as worth only one season (he's a retainable asset — years of control at low salary arbitration can't push up much); overstating taste estimates.

## League rules
12 teams. Lineup C,1B,2B,SS,3B,MI,5 OF,Util,5 SP,5 RP; 10-start weekly cap; no games cap. $400 cap, 40-man roster, both lifted in offseason; must be legal at keeper deadline (late Jan) with penalty-free cuts. Offseason raises: +$2 MLB, +$1 minors; arbitration allocations: each manager spreads $25 across other teams' players. Loans: cap dollars can move in trades, expire end of regular season. It's the offseason now (Dec 21).

## Data sources
- Player values v2026-12-18.4 CSV (1,360 players): model_value, trust_value (model shrunk toward avg salary when above it), breakout_adj, surplus (=trust−salary), surplus_3yr (experimental), salary_1762, team, positions, age, last10, avg_salary, exp_league_price, Steamer/OOPSY/DC 2027 points.
- Projection files Steamer/OOPSY/DC 2027 (rates, PA/IP/GS).
- Replacement levels: 4.4–4.9 pts/G hitters, 22.2 pts/GS SP, 352 pts RP.
- League history: 2025 draft results and 2025–26 acquisition history CSVs (includes trades).
- Rosters: December FanGraphs export with one trade applied. Gap: 262 players "Not in export" (mostly minor leaguers) — no team known.

## Value and points model (source of truth)
- 1-year surplus = trust_value − 2027 salary.
- Keeper value: project 3 seasons; value via age curve fitted on model values; salary = current + $2/yr + expected arb (estimated from league's arb history); season counts only while value > salary; discount 15%/yr. Check against surplus_3yr.
- Ceiling: ~80th percentile season from spread between systems + player's best recent season, priced via points-to-$ curve. Appeal only.
- Lineup points: per-team lineup optimizer, hitters per game, SP per start under 10 GS cap, bench covers missed games. Trade points change = after − before.

## Acceptance model (ranks/filters only)
1. Fairness gate on keeper surplus gap, range from league's completed trades (~80th percentile imbalance); beyond = robbery.
2. Needs: slot well below league median = hole; need bonus = partner points gained there.
3. Appeal: ceiling above average, premium/thin position (C, SS, CF), cheap salary with control.
4. Manager taste from 2025 draft + acquisitions vs model value, heavily shrunk; confidence shown; only reorders passing deals.
Score combines partner points gain, need fill, appeal×taste, closeness to even surplus. Builder sets weights.

## Search and ranking
Python pipeline writes results file; page reads it. Prune to ~15–20 relevant players per team; enumerate 1-1, 2-1, 1-2, 2-2 (3-1/1-3 for consolidation), optional loans in $5 steps; gate (cap, fairness, Zak points not dropping more than tolerance, Balanced also partner points not dropping); score Zak's side by mode; rank by Zak score × acceptance; diversity (≤3 deals per player per partner). Top 25 per mode and partner.

## Page
New version of Ottoneu Trade Desk (HTML artifact). Controls: mode, partner, max players per side. Cards: players and salaries; surplus each side gives up; Zak salary change; points change each team; acceptance score; "why they'd like it" line; expandable details; team view of slot strength and taste; manual "check a trade".

## Validation
Busch-for-Buxton must rank below NTX's median candidate with reason shown. Completed trades should mostly pass the fairness gate (>~20% failing = too tight). Hand-made robbery fails. Cap check holds. Young cheap upside > old player with same 1-yr surplus. Unit tests TDD for optimizer, salary projection, cap check, fairness gate.
