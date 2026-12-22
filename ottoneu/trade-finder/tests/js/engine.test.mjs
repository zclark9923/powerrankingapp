import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { lineupPoints, capOk, makeContext, evaluate } from '../../web/engine.js';
import { S, P, league } from './helpers.mjs';

test('lineup fills replacement', () => {
  const r = lineupPoints([P({ pos: ['OF'], ptsG: 6, g: 150 })], S);
  assert.equal(Math.round(r.bySlot.C), Math.round(162 * 4.6));
});

test('lineup greedy order', () => {
  const ms = P({ pos: ['2B', 'SS'], ptsG: 7, g: 162 });
  const ss = P({ pos: ['SS'], ptsG: 6, g: 162 });
  const r = lineupPoints([ms, ss], S);
  assert.equal(Math.round(r.bySlot.SS), 162 * 7);
  assert.equal(Math.round(r.bySlot.MI), 162 * 6);
});

test('sp start cap', () => {
  const sps = [30, 29, 28, 27, 26, 25, 24, 23, 23].map(x => P({ role: 'SP', pos: ['SP'], ptsGS: x, gs: 32 }));
  const r = lineupPoints(sps, S);
  const expected = 32 * (30 + 29 + 28 + 27 + 26 + 25 + 24 + 23) + 4 * 23;
  assert.equal(Math.round(r.bySlot.SP), expected);
});

test('prospect adds no points', () => {
  const base = [P({ ptsG: 6, g: 150 })];
  const a = lineupPoints(base, S).total;
  const b = lineupPoints([...base, P({ projLight: true, pos: ['SS'] })], S).total;
  assert.equal(a, b);
});

function twoTeams() {
  const A = [P({ team: 'A', name: 'a1', trust: 30, keeper: 0, salary: 30, ptsG: 6, g: 150 }), P({ team: 'A', name: 'a2', trust: 30, keeper: 10, salary: 20, pos: ['SS'], ptsG: 5.5, g: 150 })];
  const B = [P({ team: 'B', name: 'b1', trust: 30, keeper: 10, salary: 20, ptsG: 6, g: 150 }), P({ team: 'B', name: 'b2', trust: 30, keeper: 0, salary: 30, pos: ['C'], ptsG: 5, g: 130 })];
  return makeContext(league([...A, ...B]));
}

test('same player both sides rejected', () => {
  const ctx = twoTeams(); const a1 = ctx.byTeam.A[0];
  const r = evaluate({ from: 'A', to: 'B', give: [a1.id], get: [a1.id], loan: 0 }, ctx);
  assert.equal(r.ok, false); assert.ok(r.reasons.includes('player on both sides'));
});

test('fairness band', () => {
  const ctx = twoTeams(); const [a1] = ctx.byTeam.A; const [b1] = ctx.byTeam.B;
  // a1 keeper 0 for b1 keeper 10; trust moved 60 → band 9; A nets +10
  const r = evaluate({ from: 'A', to: 'B', give: [a1.id], get: [b1.id], loan: 0 }, ctx);
  assert.equal(r.band, 9);
  assert.equal(r.ok, false);
  assert.ok(r.reasons.includes('unfair to partner'));
  assert.ok(r.reasons.includes('too lopsided'));
});

test('cap with loan', () => {
  const filler = Array.from({ length: 10 }, () => P({ team: 'A', salary: 39.8, keeper: 1, trust: 41 }));
  const t = P({ team: 'B', salary: 10, keeper: 2, trust: 12 });
  assert.equal(capOk([...filler, t], 0, S), false);
  assert.equal(capOk([...filler, t], -10, S), true);
});

test('busch for buxton costs NTX lineup points', () => {
  const data = JSON.parse(readFileSync(new URL('../../web/data.json', import.meta.url)));
  const ctx = makeContext(data);
  const find = n => data.players.find(p => p.name.includes(n)).id;
  const r = evaluate({ from: 'Even Baked Alaska', to: 'NTX Gambit', give: [find('Michael Busch')], get: [find('Byron Buxton')], loan: 0 }, ctx);
  assert.ok(Math.abs(r.net.to) < 1, 'roughly even on keeper surplus');
  assert.ok(r.pts.to < -25, `NTX should lose lineup points, got ${r.pts.to}`);
});

test('duplicate id on one side rejected', () => {
  const ctx = twoTeams(); const [a1] = ctx.byTeam.A; const [b1] = ctx.byTeam.B;
  const r = evaluate({ from: 'A', to: 'B', give: [a1.id, a1.id], get: [b1.id], loan: 0 }, ctx);
  assert.equal(r.ok, false); assert.ok(r.reasons.includes('player listed twice'));
});

test('same team on both sides rejected', () => {
  const ctx = twoTeams(); const [a1, a2] = ctx.byTeam.A;
  const r = evaluate({ from: 'A', to: 'A', give: [a1.id], get: [a2.id], loan: 0 }, ctx);
  assert.equal(r.ok, false); assert.ok(r.reasons.includes('pick two different teams'));
});

test('badly overpaid players are treated as offseason cuts', () => {
  const peralta = P({ team: 'A', name: 'Peralta', trust: 10.3, salary: 22, keeper: -11.7, role: 'SP', pos: ['SP'], ptsGS: 25, gs: 30 });
  const soto = P({ team: 'A', name: 'Soto', trust: 51, salary: 73, keeper: -22, ptsG: 7, g: 150 });
  const b1 = P({ team: 'B', trust: 10, salary: 5, keeper: 5, ptsG: 5, g: 150 });
  const ctx = makeContext(league([peralta, soto, b1]));
  assert.ok(!ctx.byTeam.A.includes(peralta), 'Peralta cut (value 47% of salary, -$11.7)');
  assert.ok(ctx.byTeam.A.includes(soto), 'Soto kept (value 70% of salary)');
  assert.deepEqual(ctx.cuts.A.map(p => p.name), ['Peralta']);
  const r = evaluate({ from: 'A', to: 'B', give: [peralta.id], get: [b1.id], loan: 0 }, ctx);
  assert.equal(r.ok, false);
});

test('cut rule is adjustable', () => {
  const p = P({ team: 'A', trust: 10.3, salary: 22, keeper: -11.7 });
  const ctx = makeContext(league([p, P({ team: 'B' })]), { cutGap: 5, cutRatio: 0 });
  assert.ok(ctx.byTeam.A.includes(p));
});

test('ceiling counts modestly in acceptance', () => {
  const mk = ceiling => {
    const give = P({ team: 'A', trust: 15, ceiling, salary: 10, keeper: 5, ptsG: 5, g: 150, age: 29 });
    const get = P({ team: 'B', trust: 15, ceiling: 15, salary: 10, keeper: 5, ptsG: 5, g: 150, age: 29 });
    const ctx = makeContext(league([give, get]));
    return evaluate({ from: 'A', to: 'B', give: [give.id], get: [get.id], loan: 0 }, ctx).accept;
  };
  assert.ok(mk(35) - mk(15) <= 0.35, `+$20 of ceiling moved accept by ${mk(35) - mk(15)}`);
});

test('a gap in the partner\'s favor does not lower their acceptance', () => {
  const mk = (gk, hk) => {
    const g = P({ team: 'A', trust: 15, ceiling: 15, salary: 10, keeper: gk, ptsG: 5, g: 150, age: 29 });
    const h = P({ team: 'B', trust: 15, ceiling: 15, salary: 10, keeper: hk, ptsG: 5, g: 150, age: 29 });
    const ctx = makeContext(league([g, h]));
    return evaluate({ from: 'A', to: 'B', give: [g.id], get: [h.id], loan: 0 }, ctx).accept;
  };
  const even = mk(5, 5), theyGain = mk(8, 5), theyLose = mk(2, 5);
  assert.ok(theyGain >= even, `they gain: ${theyGain} vs even ${even}`);
  assert.ok(theyLose < even);
});
