// Data tests for the v0.4 geography / archaeology / journey-leg files (node --test tests/*.test.mjs)
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const read = (p) => JSON.parse(readFileSync(new URL('../data/' + p, import.meta.url)));
const G = read('geography.json'), A = read('archaeology.json'), L = read('locations.json');

test('elevation is never invented: each value has a source, regions and waters say why there is none', () => {
  assert.equal(Object.keys(G.places).length, 202);
  for (const [id, g] of Object.entries(G.places)) {
    if (g.elevation) { assert.equal(g.elevation.source, 'terrain-tiles', id); assert.ok(Number.isInteger(g.elevation.m), id); assert.ok(g.elevation.m > -450 && g.elevation.m < 5200, id); }   // Dead Sea shore to the summit of Ararat
    else assert.match(g.elevationNote, /no (reliable data|single elevation)/, id);
    if (g.kind === 'region' || g.kind === 'water') assert.equal(g.elevation, null, id);
  }
  // spot checks against well-known heights (± 60 m on a ~150 m grid)
  for (const [id, m] of [['jerusalem', 754], ['jericho', -250], ['nazareth', 347], ['rome', 21]]) assert.ok(Math.abs(G.places[id].elevation.m - m) < 60, id);
});

test('terrain profiles follow the journey legs; sea and break legs have no land profile', () => {
  for (const j of L.journeys) {
    const legs = G.profiles[j.id]; assert.ok(Array.isArray(legs), j.id);
    for (const leg of legs) {
      const b = j.stops[leg.to];
      if (b.breakBefore) assert.equal(leg.mode, 'none');
      else if (b.via === 'sea') assert.equal(leg.mode, 'sea');
      if (leg.mode === 'sea' || leg.mode === 'none') assert.equal(leg.profile, undefined);
      if (leg.profile) assert.equal(leg.max, Math.max(...leg.profile));
    }
  }
  // round-2 review: the return journey has two breaks (no line for trips that were not made)
  assert.equal(G.profiles.return.filter((l) => l.mode === 'none').length, 2);
  assert.ok(G.profiles.elijah.some((l) => l.mode === 'none'));
});

test('archaeology records only cite their sources', () => {
  for (const [id, a] of Object.entries(A.places)) {
    for (const c of a.candidates) { assert.ok(c.label && (typeof c.lat === 'number' || c.class === 'special'), id); assert.ok(['high', 'medium', 'low'].includes(c.level), id); }
    if (a.pleiades) assert.match(a.pleiades.rights, /CC BY/);
  }
  assert.ok(Object.values(A.places).filter((a) => a.pleiades).length >= 50);
});
