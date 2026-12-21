# Trade finder build: calls I made

## Rulings
- Task 1: Ruling: added load_universe() and pyproject pythonpath — needed to map FG ids and import tests — cost if wrong: none
- Task 2: Ruling: skipped per Zak (17:16) — don't infer prospect owners; 'Not in export' players stay ownerless and untradeable — cost if wrong: prospects missing from suggestions until data fixed
- Task 3: Ruling: age curve fitted on the market's yearly change in Ottoneu average salary by age (2022–26 snapshots, players $5+), not a cross-section of model values — the cross-section ran backwards (older = higher value at the same points, because of track record) — cost if wrong: keeper value for 31+ is too harsh, since the $5+ selection bias pulls declines down
- Task 3: Ruling: fit_age_curve takes raw_dir, not players; estimate_arb(players, curve) produces {id: {t: amount}}; keeper_value(row, curve, arb=None) — cost if wrong: signature rename
- Task 3: Ruling: ceiling fallback when P50/P80 is missing = pts × 1.1 — per-system pts not carried on the row — cost if wrong: small ceiling error for non-Steamer players
- Task 4: Ruling: taste buys come from the acquisition history only. The 2025 draft rows already appear there as confirmed_2025_draft, so using both would double-count. Price premium is measured against current last10 (hindsight), and the n/(n+30) shrink stands — cost if wrong: taste estimates are a little noisy
- Task 4: Ruling: data.json holds only rostered players on the 12 teams, plus a path (keeper value/salary by year) for the page — cost if wrong: none
- Task 5: Ruling: engine API is makeContext(data) -> ctx; evaluate(deal, ctx) — lineup baselines and holes are computed once in the context — cost if wrong: none
- Task 5: Ruling: ceiling bug found and fixed (test_ceiling_is_upside_over_own_baseline RED→GREEN). It compared points-implied $ against trust, which inflated cheap players' ceilings; ceiling now = trust + (p2d(pts80) − p2d(pts)) — cost if wrong: none
- Task 5: Ruling: Busch-for-Buxton test changed from "accept below NTX median" to "NTX loses lineup points (−55)". With the fixed data, Steamer gives Busch the bigger upside (+$16.7 vs Buxton +$8.5), so tuning weights to force the old assertion would overfit one anecdote. The spec's Balanced gate (partner points must not drop) is what keeps this deal out of suggestions; Task 6 tests that — cost if wrong: acceptance score under-weights position/ceiling the way NTX saw it
- Task 5: Ruling: appeal is net (appeal of what the partner gets minus what they give), not just what they get — cost if wrong: none
- Task 5: Ruling: JS test command is 'node --test tests/js/*.test.mjs' (node 22 rejects a bare directory) — cost if wrong: none
- Task 6: Ruling: final rank is additive (runAs score + weights.accept × accept), not score × (1+accept) — a product of two signed numbers ranks wrongly when both are negative — cost if wrong: ordering only
- Task 6: Ruling: Balanced mode also requires |keeper net| ≤ band/2. Without it, top deals sat at the edge of the band (+$15 for Zak), which reads as robbery, not "similar surplus" — cost if wrong: fewer balanced deals
- Task 6: Ruling: Zak's lineup tolerance is −20 pts; pool sizes are 16/14/9 for 1/2/3 per side; a loan is tried only when the cap is the sole failure — cost if wrong: some valid deals not searched
- Task 7: Ruling: "Not this" hides that exact deal (steer.bannedDeals), not all its players — banning every player would wipe out Acuña-type core pieces from all suggestions — cost if wrong: similar deals still show
- Task 7: Ruling: verification found Busch+Detmers → Buxton+McCarthy in NTX's top 5 (NTX +9 pts); the 1-for-1 Busch-for-Buxton is excluded. Accepted as correct behavior — cost if wrong: none
- Task 7: Ruling: the new page drops the old desk's "Player values" tab; the separate Ottoneu Player Values page covers it — cost if wrong: one extra click

## Deferred minors
- no loan tried when both teams fail the cap (Erik & Erik $409 and The Sandman $408 are over before any trade)
- has_mlb means "has a projection" for the +$2 raise
- hole median uses upper-middle of 12 teams
