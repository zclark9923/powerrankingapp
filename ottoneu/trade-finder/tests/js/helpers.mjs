export const S = { cap: 400, roster: 40, hitterRepl: 4.6, spRepl: 22.2, rpRepl: 352, spStarts: 260, games: 162, bandMin: 4, bandPct: 0.15, loanStep: 5, loanMax: 20 };
let next = 1;
export function P(o) {
  return { id: next++, name: o.name || `p${next}`, team: o.team || 'A', salary: 5, pos: ['OF'], role: 'H', age: 27,
    trust: 10, keeper: 5, ceiling: 10, ptsG: 0, g: 0, ptsGS: 0, gs: 0, pts: 0, projLight: false, ...o };
}
export function league(players, taste = {}) {
  const teams = {};
  for (const p of players) teams[p.team] ??= { taste: { ceiling: 0, youth: 0, sp: 0, vet: 0, cheap: 0, n: 0, ...(taste[p.team] || {}) } };
  return { settings: S, players, teams };
}
