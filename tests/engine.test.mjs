// Unit tests for js/engine.js against the built data (node --test tests/)
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createEngine, normalize, API_VERSION } from '../js/engine.js';

const ROOT = new URL('../data/', import.meta.url);
const read = (p) => JSON.parse(readFileSync(new URL(p, ROOT)));
const geo = read('geo.json');
const E = createEngine(read('engine/engine.json'), { load: async (p) => read('engine/' + p), layers: geo.layers });

test('schema and counts', () => {
  assert.equal(API_VERSION, '1.0');
  assert.equal(E.schema, 'scripture-atlas-engine');
  assert.equal(E.list('place').length, 202);
  assert.equal(E.list('journey').length, 13);
  for (const t of ['person', 'event', 'period', 'polity', 'site']) assert.ok(E.list(t).length > 0, t);
  // every relation endpoint exists
  for (const e of E.list()) for (const r of E.relations(e.id)) assert.ok(E.get(r.o), `${r.s} ${r.p} -> missing ${r.o}`);
});

test('stable ids: places keep the Atlas slugs', () => {
  for (const id of ['jerusalem', 'babylon', 'haran', 'canaan', 'succoth-jordan', 'galilee-region']) assert.equal(E.get(id)?.id, 'place:' + id);
});

test('search Daniel finds the person, the book, events and passages', () => {
  const r = E.search('Daniel', { limit: 14 });
  assert.equal(r[0].id, 'person:daniel');
  const types = new Set(r.map((x) => x.type));
  for (const t of ['person', 'book', 'event']) assert.ok(types.has(t), t);
  assert.equal(E.search('Daniel 1:1')[0].type, 'passage');
  assert.equal(E.search('Daniel 1:1')[0].ref.id, 'dan.1.1');
});

test('Daniel context: places, rulers, periods, territories', () => {
  const c = E.getPersonContext('daniel');
  const places = c.places.map((p) => p.place.id);
  for (const p of ['place:babylon', 'place:jerusalem', 'place:shushan']) if (E.get(p)) assert.ok(places.includes(p), p);
  const rulers = c.rulers.map((r) => r.person.name);
  for (const k of ['Nebuchadnezzar', 'Belshazzar', 'Cyrus', 'Darius']) assert.ok(rulers.includes(k), k);
  assert.deepEqual(c.periods.map((p) => p.id), ['period:exile', 'period:persian']);
  assert.ok(c.territories.length >= 2);
  assert.ok(c.events.length >= 3);
});

test('getPassageContext(gen.12.1): Haran, Canaan, lekh lekha, Abraham, Patriarchs', async () => {
  const c = await E.getPassageContext('gen.12.1');
  assert.match(c.verses[0].text, /Get thee out of thy country/);
  const places = c.places.map((p) => p.place.id);
  assert.ok(places.includes('place:haran') && places.includes('place:canaan'));
  assert.equal(c.original[0].lang, 'hebrew');
  assert.match(c.original[0].translit, /lekh lekha/);
  assert.ok(c.journeys.some((j) => j.journey.id === 'journey:abraham'));
  assert.ok(c.periods.some((p) => p.id === 'period:patriarchs'));
  assert.ok(c.sources.some((s) => s.id === 'tahot'));
  const md = await E.exportLesson('gen.12.1', 'markdown');
  assert.match(md, /^# Genesis 12:1/); assert.match(md, /Haran/); assert.match(md, /lekh lekha/);
  const js = JSON.parse(await E.exportLesson('Genesis 12:1', 'json'));
  assert.equal(js.schema, 'hive-academy-lesson-seed'); assert.equal(js.passage.id, 'gen.12.1');
});

test('parseRef accepts common forms and rejects bad chapters', () => {
  assert.equal(E.parseRef('Gen 12:1').id, 'gen.12.1');
  assert.equal(E.parseRef('1 Kings 6').id, '1kgs.6');
  assert.equal(E.parseRef('Ps 23:1').book, 'ps');
  assert.equal(E.parseRef('Genesis 51:1'), null);
  assert.equal(E.parseRef('nonsense 1:1'), null);
});

test('time: periods, layers and names change with the year', () => {
  assert.equal(E.atYear(-160).layer, 'maccabean');
  assert.ok(E.atYear(-160).periods.some((p) => p.id === 'period:maccabean'));
  assert.ok(E.atYear(-160).canonGap);
  assert.equal(E.atYear(30).layer, 'rome');
  assert.equal(E.nameAt('jerusalem', -1100), 'Jebus');
  assert.equal(E.nameAt('jerusalem', -900), 'Jerusalem');
  assert.equal(E.nameAt('hebron', -1900), 'Kirjath-arba');
  for (const l of geo.layers) assert.ok(l.uncertainty && l.from < l.to, l.id);
});

test('no generated facts: every event cites verified verses or a Wikidata item', () => {
  for (const e of E.list('event')) assert.ok(e.refs.length || (e.links && e.links.wikidata), e.id);
});

test('normalize folds diacritics and Hebrew points', () => {
  assert.equal(normalize('Bēth-el'), normalize('Beth el'));
  assert.equal(normalize('חָרָן'), normalize('חרן'));
});
