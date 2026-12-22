// Trade finder engine: lineups, gates, scoring, search. Pure functions, no DOM.

const HIT_SLOTS = ['C', 'SS', '2B', '3B', '1B', 'OF', 'MI', 'Util'];
const SLOT_COUNT = { C: 1, SS: 1, '2B': 1, '3B': 1, '1B': 1, OF: 5, MI: 1, Util: 1 };
export const SLOTS = [...HIT_SLOTS, 'SP', 'RP'];
const SCARCE = new Set(['C', 'SS']);

function eligible(p, slot) {
  if (p.role !== 'H') return false;
  if (slot === 'Util') return true;
  if (slot === 'MI') return p.pos.includes('2B') || p.pos.includes('SS');
  return p.pos.includes(slot);
}

export function lineupPoints(roster, s) {
  const bySlot = Object.fromEntries(SLOTS.map(k => [k, 0]));
  const used = new Set();
  const cap = Object.fromEntries(HIT_SLOTS.map(k => [k, SLOT_COUNT[k] * s.games]));
  const hitters = roster.filter(p => p.role === 'H' && !p.projLight && p.ptsG > s.hitterRepl && p.g > 0)
    .sort((a, b) => b.ptsG - a.ptsG || a.id - b.id);
  for (const p of hitters) {
    let left = p.g;
    for (const slot of HIT_SLOTS) {
      if (left <= 0) break;
      if (!eligible(p, slot) || cap[slot] <= 0) continue;
      const take = Math.min(left, cap[slot]);
      bySlot[slot] += take * p.ptsG; cap[slot] -= take; left -= take; used.add(p.id);
    }
  }
  for (const slot of HIT_SLOTS) bySlot[slot] += cap[slot] * s.hitterRepl;
  let starts = s.spStarts;
  const sps = roster.filter(p => p.role === 'SP' && !p.projLight && p.ptsGS > s.spRepl && p.gs > 0)
    .sort((a, b) => b.ptsGS - a.ptsGS || a.id - b.id);
  for (const p of sps) {
    if (starts <= 0) break;
    const take = Math.min(p.gs, starts);
    bySlot.SP += take * p.ptsGS; starts -= take; used.add(p.id);
  }
  bySlot.SP += starts * s.spRepl;
  const rps = roster.filter(p => p.role === 'RP' && !p.projLight && p.pts > s.rpRepl)
    .sort((a, b) => b.pts - a.pts || a.id - b.id).slice(0, 5);
  rps.forEach(p => used.add(p.id));
  bySlot.RP = rps.reduce((t, p) => t + p.pts, 0) + (5 - rps.length) * s.rpRepl;
  const total = SLOTS.reduce((t, k) => t + bySlot[k], 0);
  return { total, bySlot, used };
}

// Salary the team must carry at the keeper deadline: players worth keeping or who start.
export function capOk(roster, loanAdj, s, used = null) {
  const u = used ?? lineupPoints(roster, s).used;
  const kept = roster.filter(p => p.keeper > 0 || u.has(p.id));
  const sal = kept.reduce((t, p) => t + p.salary, 0) + loanAdj;
  return sal <= s.cap + 1e-9 && kept.length <= s.roster;
}

const perSlot = (bySlot, k) => k === 'OF' ? bySlot[k] / 5 : bySlot[k];

export function holes(byTeam, s) {
  const lines = Object.fromEntries(Object.entries(byTeam).map(([t, r]) => [t, lineupPoints(r, s)]));
  const out = {};
  const groups = ['C', 'SS', '2B', '3B', '1B', 'OF', 'SP', 'RP'];
  const med = {};
  for (const k of groups) {
    const v = Object.values(lines).map(l => perSlot(l.bySlot, k)).sort((a, b) => a - b);
    med[k] = v[Math.floor(v.length / 2)];
  }
  for (const [t, l] of Object.entries(lines)) out[t] = groups.filter(k => perSlot(l.bySlot, k) < med[k] * 0.95);
  return { holes: out, lines, median: med };
}

export const CUT_DEFAULTS = { cutGap: 5, cutRatio: 0.65 };

// Offseason cut: worth $cutGap+ less than salary AND worth under cutRatio of salary.
export function isCut(p, rule = CUT_DEFAULTS) {
  return p.trust - p.salary <= -rule.cutGap && p.trust < rule.cutRatio * p.salary;
}

export function makeContext(data, rule = {}) {
  const s = data.settings;
  const cutRule = { ...CUT_DEFAULTS, ...rule };
  const byId = new Map(data.players.map(p => [p.id, p]));
  const byTeam = {}, cuts = {};
  for (const t of Object.keys(data.teams)) { byTeam[t] = []; cuts[t] = []; }
  for (const p of data.players) if (byTeam[p.team]) (isCut(p, cutRule) ? cuts : byTeam)[p.team].push(p);
  const h = holes(byTeam, s);
  return { s, data, byId, byTeam, cuts, cutRule, teams: data.teams, holes: h.holes, base: h.lines, median: h.median };
}

export function applyTrade(byTeam, deal) {
  const give = new Set(deal.give), get = new Set(deal.get);
  const from = byTeam[deal.from].filter(p => !give.has(p.id)).concat(byTeam[deal.to].filter(p => get.has(p.id)));
  const to = byTeam[deal.to].filter(p => !get.has(p.id)).concat(byTeam[deal.from].filter(p => give.has(p.id)));
  return { ...byTeam, [deal.from]: from, [deal.to]: to };
}

function appeal(p, taste) {
  const feats = {
    ceiling: (p.ceiling - p.trust) / (Math.max(p.trust, 0) + 1), youth: p.age < 26 ? 1 : 0,
    sp: p.role === 'SP' ? 1 : 0, vet: p.age >= 31 ? 1 : 0, cheap: p.salary <= 5 ? 1 : 0,
  };
  const tasteDot = taste ? Object.keys(feats).reduce((t, k) => t + (taste[k] || 0) * feats[k], 0) : 0;
  const base = (p.ceiling - p.trust) / 40 + (p.pos.some(x => SCARCE.has(x)) ? 0.3 : 0) + (p.salary <= 5 && p.age < 27 ? 0.3 : 0);
  return base * (1 + tasteDot);
}

const sum = (xs, f) => xs.reduce((t, x) => t + f(x), 0);

export function evaluate(deal, ctx) {
  const { s } = ctx;
  const reasons = [];
  const give = deal.give.map(id => ctx.byId.get(id)), get = deal.get.map(id => ctx.byId.get(id));
  if (deal.from === deal.to) reasons.push('pick two different teams');
  if (deal.give.some(id => deal.get.includes(id))) reasons.push('player on both sides');
  if (new Set(deal.give).size !== deal.give.length || new Set(deal.get).size !== deal.get.length) reasons.push('player listed twice');
  if (give.some(p => !p || p.team !== deal.from) || get.some(p => !p || p.team !== deal.to)) reasons.push('player not on that team');
  else if ([...give, ...get].some(p => !ctx.byTeam[p.team].includes(p))) reasons.push('includes a player who should be cut');
  if (!give.length || !get.length) reasons.push('empty side');
  if (reasons.length) return { ok: false, reasons, deal };
  const loan = deal.loan || 0;
  const netFrom = sum(get, p => p.keeper) - sum(give, p => p.keeper);
  const moved = sum(give, p => p.trust) + sum(get, p => p.trust);
  const band = Math.max(s.bandMin, s.bandPct * moved);
  if (netFrom > band) reasons.push('unfair to partner', 'too lopsided');
  if (netFrom < -band) reasons.push('too costly for you');
  const salFrom = sum(get, p => p.salary) - sum(give, p => p.salary) + loan;
  const after = applyTrade(ctx.byTeam, deal);
  const lf = lineupPoints(after[deal.from], s), lt = lineupPoints(after[deal.to], s);
  if (!capOk(after[deal.from], loan, s, lf.used)) reasons.push(`over the cap for ${deal.from}`);
  if (!capOk(after[deal.to], -loan, s, lt.used)) reasons.push(`over the cap for ${deal.to}`);
  const ptsFrom = lf.total - ctx.base[deal.from].total, ptsTo = lt.total - ctx.base[deal.to].total;
  const toHoles = ctx.holes[deal.to] || [];
  const filled = toHoles.filter(k => perSlot(lt.bySlot, k) > perSlot(ctx.base[deal.to].bySlot, k) + 1);
  const taste = ctx.teams[deal.to]?.taste;
  const appealNet = sum(give, p => appeal(p, taste)) - sum(get, p => appeal(p, taste));
  const accept = 1.0 * ptsTo / 100 + 0.5 * filled.length + 0.5 * appealNet - 1.0 * Math.max(0, netFrom) / band; // only a gap against the partner lowers it
  const why = [];
  if (filled.length) why.push(`fills their ${filled.join('/')} hole`);
  const star = give.slice().sort((a, b) => (b.ceiling - b.trust) - (a.ceiling - a.trust))[0];
  if (star && star.ceiling - star.trust >= 10) why.push(`high-ceiling ${star.name}`);
  else if (give.some(p => p.salary <= 5 && p.age < 27)) why.push('cheap control');
  if (ptsTo > 0) why.push(`+${Math.round(ptsTo)} pts for them`);
  return {
    ok: reasons.length === 0, reasons, deal, band, accept,
    net: { from: netFrom, to: -netFrom }, pts: { from: ptsFrom, to: ptsTo },
    salary: { from: salFrom, to: -salFrom }, moved, filled, after: { from: lf, to: lt },
    why: why.slice(0, 2).join(', '),
  };
}

// ---------- search and steering ----------

export function defaultSteer() {
  return { lock: [], exclude: [], salaryRange: null, minPts: null, maxGive: null,
    weights: { surplus: 1, pts: 1, salary: 1, keeper: 1, accept: 1 }, liked: [], banned: [], bannedDeals: [] };
}

const POOL = { 1: 16, 2: 14, 3: 9 };
const PTS_TOLERANCE = -20;

function combos(arr, k) {
  const out = [];
  const rec = (start, cur) => {
    if (cur.length) out.push(cur.slice());
    if (cur.length === k) return;
    for (let i = start; i < arr.length; i++) { cur.push(arr[i]); rec(i + 1, cur); cur.pop(); }
  };
  rec(0, []);
  return out;
}

function pool(ctx, team, n, steer) {
  const block = new Set([...steer.exclude, ...steer.banned]);
  const used = ctx.base[team].used;
  const ranked = ctx.byTeam[team].filter(p => !block.has(p.id))
    .map(p => ({ p, w: Math.abs(p.keeper) + (used.has(p.id) ? 5 : 0) + p.trust / 10 }))
    .sort((a, b) => b.w - a.w).map(x => x.p);
  const locked = ranked.filter(p => steer.lock.includes(p.id));
  return [...locked, ...ranked.filter(p => !steer.lock.includes(p.id)).slice(0, Math.max(0, n - locked.length))];
}

function modeOk(e, opts, ctx) {
  if (opts.mode === 'shed') return e.salary.from < 0;
  if (opts.mode === 'take') return e.salary.from > 0;
  if (opts.mode === 'position') return perSlot(e.after.from.bySlot, opts.position) > perSlot(ctx.base[opts.runAs].bySlot, opts.position) + 1;
  return e.pts.to >= 0 && Math.abs(e.net.from) <= e.band / 2; // balanced: similar surplus, partner keeps points
}

function scoreFor(e, opts, ctx) {
  const w = opts.steer.weights;
  const give = e.deal.give.map(id => ctx.byId.get(id)), get = e.deal.get.map(id => ctx.byId.get(id));
  const y0 = sum(get, p => p.trust - p.salary) - sum(give, p => p.trust - p.salary);
  let s = w.surplus * y0 / 5 + w.keeper * e.net.from / 5 + w.pts * e.pts.from / 50 + w.accept * e.accept;
  if (opts.mode === 'shed') s += w.salary * -e.salary.from / 5;
  if (opts.mode === 'take') s += w.salary * e.salary.from / 5;
  if (opts.mode === 'position') s += (perSlot(e.after.from.bySlot, opts.position) - perSlot(ctx.base[opts.runAs].bySlot, opts.position)) / 50;
  if ([...e.deal.give, ...e.deal.get].some(id => opts.steer.liked.includes(id))) s += 0.5;
  return s;
}

function steerOk(e, steer, ctx) {
  if (steer.salaryRange && (e.salary.from < steer.salaryRange[0] || e.salary.from > steer.salaryRange[1])) return false;
  if (steer.minPts != null && e.pts.from < steer.minPts) return false;
  if (steer.maxGive != null && sum(e.deal.give, id => ctx.byId.get(id).trust) > steer.maxGive) return false;
  return true;
}

function tryDeal(ctx, deal) {
  let e = evaluate(deal, ctx);
  if (e.ok || !e.reasons.every(r => r.startsWith('over the cap'))) return e;
  const fromOver = e.reasons.some(r => r.endsWith(deal.from));
  for (let l = ctx.s.loanStep; l <= ctx.s.loanMax; l += ctx.s.loanStep) {
    const e2 = evaluate({ ...deal, loan: fromOver ? -l : l }, ctx);
    if (e2.ok) return e2;
  }
  return e;
}

export function search(ctx, opts) {
  const steer = { ...defaultSteer(), ...opts.steer };
  opts = { ...opts, steer };
  const { s } = ctx;
  const k = opts.maxPerSide || 2;
  const partners = opts.partner ? [opts.partner] : Object.keys(ctx.byTeam).filter(t => t !== opts.runAs);
  const lockSet = new Set(steer.lock);
  const bannedDeals = new Set(steer.bannedDeals || []);
  const mine = combos(pool(ctx, opts.runAs, POOL[k], steer), k);
  const results = [];
  for (const partner of partners) {
    const theirs = combos(pool(ctx, partner, POOL[k], steer), k);
    const lockedHere = steer.lock.filter(id => [opts.runAs, partner].includes(ctx.byId.get(id)?.team));
    if (steer.lock.length && lockedHere.length < steer.lock.length) continue;
    const found = [];
    for (const g of mine) {
      const gk = sum(g, p => p.keeper), gt = sum(g, p => p.trust);
      for (const h of theirs) {
        const net = sum(h, p => p.keeper) - gk;
        const band = Math.max(s.bandMin, s.bandPct * (gt + sum(h, p => p.trust)));
        if (Math.abs(net) > band) continue;
        const dealIds = new Set([...g, ...h].map(p => p.id));
        if ([...lockSet].some(id => !dealIds.has(id))) continue;
        if (bannedDeals.size && bannedDeals.has([...dealIds].sort().join(','))) continue;
        const e = tryDeal(ctx, { from: opts.runAs, to: partner, give: g.map(p => p.id), get: h.map(p => p.id), loan: 0 });
        if (!e.ok || e.pts.from < PTS_TOLERANCE || !modeOk(e, opts, ctx) || !steerOk(e, steer, ctx)) continue;
        e.score = scoreFor(e, opts, ctx);
        found.push(e);
      }
    }
    found.sort((a, b) => b.score - a.score);
    const count = {};
    let kept = 0;
    for (const e of found) {
      const ids = [...e.deal.give, ...e.deal.get];
      if (ids.some(id => (count[id] || 0) >= 3)) continue;
      ids.forEach(id => { count[id] = (count[id] || 0) + 1; });
      results.push(e);
      if (++kept >= 25) break;
    }
  }
  return results.sort((a, b) => b.score - a.score);
}
