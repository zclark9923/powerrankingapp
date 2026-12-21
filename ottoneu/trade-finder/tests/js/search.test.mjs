import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { makeContext, search, defaultSteer } from '../../web/engine.js';

const data = JSON.parse(readFileSync(new URL('../../web/data.json', import.meta.url)));
const ctx = makeContext(data);
const EBA = 'Even Baked Alaska';
const id = n => data.players.find(p => p.name.includes(n)).id;
const ids = d => [...d.deal.give, ...d.deal.get];

test('balanced returns deals and keeps partner points up', () => {
  const r = search(ctx, { runAs: EBA, partner: null, mode: 'balanced', maxPerSide: 2, steer: defaultSteer() });
  assert.ok(r.length >= 10);
  for (const d of r) { assert.ok(d.ok); assert.ok(d.pts.to >= 0); assert.equal(d.deal.from, EBA); }
});

test('busch for buxton not suggested in balanced', () => {
  const r = search(ctx, { runAs: EBA, partner: 'NTX Gambit', mode: 'balanced', maxPerSide: 1, steer: defaultSteer() });
  assert.ok(!r.some(d => d.deal.give.includes(id('Michael Busch')) && d.deal.get.includes(id('Byron Buxton'))));
});

test('excluded never appears', () => {
  const x = id('Michael Busch');
  const r = search(ctx, { runAs: EBA, partner: null, mode: 'balanced', maxPerSide: 2, steer: { ...defaultSteer(), exclude: [x] } });
  assert.ok(r.every(d => !ids(d).includes(x)));
});

test('locked always appears', () => {
  const x = id('Ronald Acuña');
  const r = search(ctx, { runAs: EBA, partner: null, mode: 'shed', maxPerSide: 2, steer: { ...defaultSteer(), lock: [x] } });
  assert.ok(r.length > 0);
  assert.ok(r.every(d => ids(d).includes(x)));
});

test('shed mode only negative salary for runAs', () => {
  const r = search(ctx, { runAs: EBA, partner: null, mode: 'shed', maxPerSide: 2, steer: defaultSteer() });
  assert.ok(r.length > 0 && r.every(d => d.salary.from < 0));
});

test('position mode improves slot', () => {
  const r = search(ctx, { runAs: EBA, partner: null, mode: 'position', position: 'SS', maxPerSide: 2, steer: defaultSteer() });
  const base = ctx.base[EBA].bySlot.SS;
  assert.ok(r.length > 0 && r.every(d => d.after.from.bySlot.SS > base));
});

test('diversity', () => {
  const r = search(ctx, { runAs: EBA, partner: 'NTX Gambit', mode: 'balanced', maxPerSide: 2, steer: defaultSteer() });
  const count = {};
  for (const d of r) for (const p of ids(d)) count[p] = (count[p] || 0) + 1;
  assert.ok(Object.values(count).every(c => c <= 3));
});

test('runs as any team', () => {
  const r = search(ctx, { runAs: 'NTX Gambit', partner: null, mode: 'balanced', maxPerSide: 1, steer: defaultSteer() });
  assert.ok(r.length > 0 && r.every(d => d.deal.from === 'NTX Gambit'));
});

test('empty is fine', () => {
  const all = ctx.byTeam[EBA].map(p => p.id);
  const r = search(ctx, { runAs: EBA, partner: null, mode: 'balanced', maxPerSide: 2, steer: { ...defaultSteer(), exclude: all } });
  assert.deepEqual(r, []);
});

test('loan rescues a cap failure and is reported', () => {
  const r = search(ctx, { runAs: EBA, partner: null, mode: 'take', maxPerSide: 2, steer: defaultSteer() });
  for (const d of r) assert.ok(d.ok);
  for (const d of r.filter(d => d.deal.loan)) assert.ok(Math.abs(d.deal.loan) % 5 === 0 && Math.abs(d.deal.loan) <= 20);
});

test('speed', () => {
  const t = Date.now();
  search(ctx, { runAs: EBA, partner: null, mode: 'balanced', maxPerSide: 2, steer: defaultSteer() });
  assert.ok(Date.now() - t < 5000, `took ${Date.now() - t} ms`);
});

test('balanced keeps surplus similar (within half the band)', () => {
  const r = search(ctx, { runAs: EBA, partner: null, mode: 'balanced', maxPerSide: 2, steer: defaultSteer() });
  assert.ok(r.every(d => Math.abs(d.net.from) <= d.band / 2 + 1e-9));
});

test('not this hides that exact deal only', () => {
  const base = search(ctx, { runAs: EBA, partner: 'NTX Gambit', mode: 'balanced', maxPerSide: 2, steer: defaultSteer() });
  const top = base[0];
  const key = [...top.deal.give, ...top.deal.get].sort().join(',');
  const r = search(ctx, { runAs: EBA, partner: 'NTX Gambit', mode: 'balanced', maxPerSide: 2, steer: { ...defaultSteer(), bannedDeals: [key] } });
  assert.ok(!r.some(d => [...d.deal.give, ...d.deal.get].sort().join(',') === key));
  assert.ok(r.length >= base.length - 1);
});
