// Scripture Atlas — biblical intelligence engine, query module (v0.4, API 1.0).
// Pure ES module: no DOM, no network of its own, no language model. Works in browsers and Node 18+.
// Data: data/engine/engine.json (+ lazy data/engine/kjv/<book>.json and data/engine/original/<book>.json).
// Usage:  const eng = createEngine(await (await fetch('data/engine/engine.json')).json(), { load: (p) => fetch('data/engine/' + p).then(r => r.ok ? r.json() : null) });
//         eng.search('Daniel'); eng.getPersonContext('person:daniel'); await eng.getPassageContext('gen.12.1');
// Docs: docs/ENGINE.md
export const API_VERSION = '1.0';

const BOOK_ALIASES = {
  gen: ['genesis', 'gen', 'ge', 'gn'], exod: ['exodus', 'exod', 'exo', 'ex'], lev: ['leviticus', 'lev', 'lv'], num: ['numbers', 'num', 'nu', 'nm'],
  deut: ['deuteronomy', 'deut', 'deu', 'dt'], josh: ['joshua', 'josh', 'jos'], judg: ['judges', 'judg', 'jdg', 'jg'], ruth: ['ruth', 'rut', 'ru'],
  '1sam': ['1 samuel', '1samuel', '1 sam', '1sam', '1sa'], '2sam': ['2 samuel', '2samuel', '2 sam', '2sam', '2sa'], '1kgs': ['1 kings', '1kings', '1 kgs', '1kgs', '1ki'],
  '2kgs': ['2 kings', '2kings', '2 kgs', '2kgs', '2ki'], '1chr': ['1 chronicles', '1chronicles', '1 chr', '1chr', '1ch'], '2chr': ['2 chronicles', '2chronicles', '2 chr', '2chr', '2ch'],
  ezra: ['ezra', 'ezr'], neh: ['nehemiah', 'neh', 'ne'], esth: ['esther', 'esth', 'est'], job: ['job', 'jb'], ps: ['psalms', 'psalm', 'ps', 'psa', 'pss'],
  prov: ['proverbs', 'prov', 'pro', 'pr'], eccl: ['ecclesiastes', 'eccl', 'ecc', 'qoh'], song: ['song of solomon', 'song of songs', 'song', 'sng', 'sos', 'canticles'],
  isa: ['isaiah', 'isa', 'is'], jer: ['jeremiah', 'jer', 'je'], lam: ['lamentations', 'lam', 'la'], ezek: ['ezekiel', 'ezek', 'ezk', 'eze'], dan: ['daniel', 'dan', 'da', 'dn'],
  hos: ['hosea', 'hos', 'ho'], joel: ['joel', 'jol', 'joe'], amos: ['amos', 'amo', 'am'], obad: ['obadiah', 'obad', 'oba', 'ob'], jonah: ['jonah', 'jon', 'jnh'],
  mic: ['micah', 'mic', 'mi'], nah: ['nahum', 'nah', 'nam', 'na'], hab: ['habakkuk', 'hab'], zeph: ['zephaniah', 'zeph', 'zep'], hag: ['haggai', 'hag'],
  zech: ['zechariah', 'zech', 'zec'], mal: ['malachi', 'mal'], matt: ['matthew', 'matt', 'mat', 'mt'], mark: ['mark', 'mrk', 'mk', 'mar'], luke: ['luke', 'luk', 'lk'],
  john: ['john', 'jhn', 'jn', 'joh'], acts: ['acts', 'act', 'ac'], rom: ['romans', 'rom', 'ro'], '1cor': ['1 corinthians', '1corinthians', '1 cor', '1cor', '1co'],
  '2cor': ['2 corinthians', '2corinthians', '2 cor', '2cor', '2co'], gal: ['galatians', 'gal', 'ga'], eph: ['ephesians', 'eph'], phil: ['philippians', 'phil', 'php'],
  col: ['colossians', 'col'], '1thess': ['1 thessalonians', '1thessalonians', '1 thess', '1thess', '1th'], '2thess': ['2 thessalonians', '2thessalonians', '2 thess', '2thess', '2th'],
  '1tim': ['1 timothy', '1timothy', '1 tim', '1tim', '1ti'], '2tim': ['2 timothy', '2timothy', '2 tim', '2tim', '2ti'], titus: ['titus', 'tit'], phlm: ['philemon', 'phlm', 'phm'],
  heb: ['hebrews', 'heb'], jas: ['james', 'jas', 'jam'], '1pet': ['1 peter', '1peter', '1 pet', '1pet', '1pe'], '2pet': ['2 peter', '2peter', '2 pet', '2pet', '2pe'],
  '1john': ['1 john', '1john', '1 jn', '1jn', '1jo'], '2john': ['2 john', '2john', '2 jn', '2jn', '2jo'], '3john': ['3 john', '3john', '3 jn', '3jn', '3jo'],
  jude: ['jude', 'jud'], rev: ['revelation', 'rev', 're', 'apocalypse'],
};
const PRED_LABEL = { named_with: 'named in the same verse', ruled: 'called king of', parent_of: 'parent of', spouse_of: 'married to', participant_in: 'took part in',
  at: 'happened at', in_period: 'in period', within: 'within', visits: 'visits', travelled: 'travelled', identified_with: 'identified with', active_in: 'active in' };

export function normalize(s) {
  return String(s || '').normalize('NFD').replace(/[\u0300-\u036f\u0591-\u05c7]/g, '').replace(/[’'`.\u05be-]/g, ' ').toLowerCase().replace(/\s+/g, ' ').trim();
}
function dlev(a, b, max) {   // Damerau–Levenshtein with early exit
  if (Math.abs(a.length - b.length) > max) return max + 1;
  const d = Array.from({ length: a.length + 1 }, (_, i) => [i]);
  for (let j = 1; j <= b.length; j++) d[0][j] = j;
  for (let i = 1; i <= a.length; i++) {
    let rowMin = Infinity;
    for (let j = 1; j <= b.length; j++) {
      const c = a[i - 1] === b[j - 1] ? 0 : 1;
      d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + c);
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) d[i][j] = Math.min(d[i][j], d[i - 2][j - 2] + 1);
      rowMin = Math.min(rowMin, d[i][j]);
    }
    if (rowMin > max) return max + 1;
  }
  return d[a.length][b.length];
}

export function createEngine(data, opts = {}) {
  if (!data || data.schema !== 'scripture-atlas-engine') throw new Error('not a Scripture Atlas engine file');
  const load = opts.load || (async () => null);
  const E = data.entities, books = data.books;
  const bookById = new Map(books.map((b, i) => [b.id, { ...b, index: i }]));
  const bookAlias = new Map();
  for (const [id, al] of Object.entries(BOOK_ALIASES)) for (const a of al) bookAlias.set(a.replace(/\s+/g, ''), id);
  for (const b of books) { bookAlias.set(b.id, b.id); bookAlias.set(b.tipnr.toLowerCase(), b.id); bookAlias.set(normalize(b.name).replace(/\s+/g, ''), b.id); }

  // ---------- indexes ----------
  const out = new Map(), inc = new Map();
  for (const r of data.relations) {
    const [s, p, o, kw] = r, rr = { s, p, o, ...kw };
    if (!out.has(s)) out.set(s, []); out.get(s).push(rr);
    if (!inc.has(o)) inc.set(o, []); inc.get(o).push(rr);
  }
  const byType = {};
  for (const e of Object.values(E)) (byType[e.type] ||= []).push(e);
  const verseIdx = new Map();   // verse id -> {places:Set, persons:Set, events:Set, stops:[]}
  const vslot = (v) => { let x = verseIdx.get(v); if (!x) verseIdx.set(v, (x = { places: new Set(), persons: new Set(), events: new Set(), stops: [] })); return x; };
  for (const e of byType.place || []) for (const v of e.refs) vslot(v).places.add(e.id);
  for (const e of byType.person || []) for (const v of e.refs) vslot(v).persons.add(e.id);
  for (const e of byType.event || []) for (const v of e.refs) vslot(v).events.add(e.id);
  for (const j of byType.journey || []) j.stops.forEach((s, i) => { if (s.vid) vslot(s.vid).stops.push({ journey: j.id, step: i }); });
  const slugIdx = new Map();
  for (const e of Object.values(E)) { const sl = e.id.split(':')[1]; if (!slugIdx.has(sl) || e.type === 'place') slugIdx.set(sl, e.id); }

  function get(id) {
    if (!id) return null;
    if (E[id]) return E[id];
    if (slugIdx.has(id)) return E[slugIdx.get(id)];
    return null;
  }
  const rels = (id, { predicate, dir = 'out' } = {}) => {
    const a = dir === 'in' ? inc.get(id) || [] : dir === 'both' ? [...(out.get(id) || []), ...(inc.get(id) || [])] : out.get(id) || [];
    return predicate ? a.filter((r) => (Array.isArray(predicate) ? predicate.includes(r.p) : r.p === predicate)) : a;
  };
  const displayName = (e) => (e ? e.label || e.name : '');

  // ---------- references ----------
  function parseRef(q) {
    const s = String(q || '').trim();
    let m = /^([1-3]?[a-z]+)\.(\d+)(?:\.(\d+))?$/i.exec(s);   // scribe / TIPNR style: gen.12.1, Gen.12.1
    if (!m) m = /^([1-3]?\s*[a-z][a-z ]*?)\.?\s+(\d+)(?:\s*[:.]\s*(\d+)(?:\s*[-–]\s*(\d+))?)?$/i.exec(s);   // Genesis 12:1-5, Dan 1:1, 1 Kings 6, Ps 23
    if (!m) return null;
    const bid = bookAlias.get(m[1].toLowerCase().replace(/\s+/g, ''));
    if (!bid) return null;
    const b = bookById.get(bid), ch = +m[2], v = m[3] ? +m[3] : null, v2 = m[4] ? +m[4] : null;
    if (ch < 1 || ch > b.chapters) return null;
    const id = v ? `${bid}.${ch}.${v}` : `${bid}.${ch}`;
    return { book: bid, bookName: b.name, chapter: ch, verse: v, verseEnd: v2, id, label: `${b.name} ${ch}${v ? ':' + v : ''}${v2 ? '–' + v2 : ''}`, testament: b.testament };
  }
  const vidLabel = (vid) => { const [b, c, v] = vid.split('.'); const bk = bookById.get(b); return bk ? `${bk.name} ${c}:${v}` : vid; };
  const vidKey = (vid) => { const [b, c, v] = vid.split('.'); return [bookById.get(b)?.index ?? 99, +c, +v]; };
  const cmpVid = (a, b) => { const x = vidKey(a), y = vidKey(b); return x[0] - y[0] || x[1] - y[1] || x[2] - y[2]; };
  const sameChapter = (a, b) => a.split('.').slice(0, 2).join('.') === b.split('.').slice(0, 2).join('.');

  // ---------- time ----------
  const periods = (byType.period || []).filter((p) => p.start != null).sort((a, b) => a.start - b.start);
  const periodsAt = (y) => periods.filter((p) => y >= p.start && y < p.end);
  const layers = (opts.layers || []).slice().sort((a, b) => a.from - b.from);
  const layerAt = (y) => (layers.find((l) => y >= l.from && y < l.to) || null);
  function nameAt(placeId, year) {
    const p = get(placeId); if (!p) return null;
    if (year == null || !p.names) return p.name;
    const n = p.names.find((x) => x.before != null && year < x.before);
    return n ? n.name : p.name;
  }
  function atYear(year) {
    const y = +year, ps = periodsAt(y), pids = new Set(ps.map((p) => p.id));
    const evs = (byType.event || []).filter((e) => e.start != null && e.start - 40 <= y && (e.end ?? e.start) + 40 >= y).sort((a, b) => a.start - b.start);
    const js = (byType.journey || []).filter((j) => Math.abs(j.year - y) <= 60);
    const people = (byType.person || []).filter((p) => (p.periods || []).some((x) => pids.has('period:' + x))).sort((a, b) => b.refs.length - a.refs.length);
    const names = (byType.place || []).filter((p) => p.names && nameAt(p.id, y) !== p.name).map((p) => ({ place: p.id, name: nameAt(p.id, y), note: p.names.find((n) => n.name === nameAt(p.id, y))?.note }));
    const lay = layerAt(y);
    return { year: y, periods: ps, layer: lay && lay.id, events: evs, journeys: js, people: people.slice(0, 24), peopleCount: people.length, names, canonGap: ps.some((p) => !p.books.length) };
  }

  // ---------- search ----------
  const docs = [];
  const add = (e, text, kind, w = 1) => { const n = normalize(text); if (n) docs.push({ id: e.id, n, kind, w, text }); };
  for (const e of Object.values(E)) {
    if (e.type === 'site') continue;
    add(e, displayName(e), 'name', 1);
    if (e.label && e.name !== e.label) add(e, e.name, 'name', 0.95);
    if (e.type === 'place') { for (const a of e.aliases || []) add(e, a.name, 'alias', 0.9); for (const t of e.kjvTerms || []) add(e, t, 'alias', 0.85); for (const n of e.names || []) add(e, n.name, 'former name', 0.85); }
    if (e.type === 'person') for (const n of e.kjvNames || []) add(e, n, 'alias', 0.9);
    if (e.type === 'polity') for (const l of e.labels || []) add(e, l, 'alias', 0.9);
    for (const o of e.orig || []) { add(e, o.text, o.lang === 'grc' ? 'greek' : 'hebrew', 0.9); if (o.translit) add(e, o.translit, 'transliteration', 0.8); if (o.strong) docs.push({ id: e.id, n: o.strong.toLowerCase(), kind: 'strong', w: 0.9, text: o.strong }); }
  }
  for (const b of books) docs.push({ id: 'book:' + b.id, n: normalize(b.name), kind: 'book', w: 0.97, text: b.name });
  const pop = (e) => (e ? Math.log10(2 + (e.refs ? e.refs.length : 0) + (e.type === 'place' ? 30 : e.type === 'event' ? 40 : e.type === 'journey' ? 40 : 0)) : 1);
  function search(q, { limit = 12, types = null } = {}) {
    const raw = String(q || '').trim(); if (!raw) return [];
    const res = new Map();
    const put = (id, score, match, hint) => { const cur = res.get(id); if (!cur || cur.score < score) res.set(id, { id, score, match, hint }); };
    const ref = parseRef(raw);
    if (ref) put('passage:' + ref.id, 1000, 'reference', ref.label);
    const nq = normalize(raw), strongQ = /^[hg]\d{1,4}[a-z]?$/i.test(raw) ? raw.toLowerCase().replace(/^([hg])(\d+)/, (_, a, d) => a + d.padStart(4, '0')) : null;
    for (const d of docs) {
      let s = 0;
      if (strongQ && d.kind === 'strong') { if (d.n === strongQ || d.n.startsWith(strongQ)) s = 95; }
      else if (d.n === nq) s = 100;
      else if (d.n.startsWith(nq)) s = 82 - Math.min(10, d.n.length - nq.length) * 0.5;
      else if (nq.length >= 2 && d.n.split(' ').some((w) => w.startsWith(nq))) s = 70;
      else if (nq.length >= 3 && d.n.includes(nq)) s = 55;
      else if (nq.length >= 4 && d.kind !== 'strong') {
        const max = nq.length >= 7 ? 2 : 1;
        const best = Math.min(dlev(nq, d.n, max), ...d.n.split(' ').filter((w) => w.length >= 3).map((w) => dlev(nq, w, max)));
        if (best <= max) s = 46 - best * 6;
      }
      if (!s) continue;
      const e = E[d.id];
      const score = s * d.w + (e ? pop(e) * 4 : 6);
      put(d.id, score, s >= 99 ? (d.kind === 'name' ? 'name' : d.kind) : s < 50 ? 'fuzzy' : d.kind, d.kind === 'name' || d.kind === 'book' ? null : d.text);
    }
    let arr = [...res.values()].map((r) => {
      if (r.id.startsWith('passage:')) return { ...r, type: 'passage', name: r.hint, ref: ref };
      if (r.id.startsWith('book:')) { const b = bookById.get(r.id.slice(5)); return { ...r, type: 'book', name: b.name, ref: parseRef(b.id + ' 1:1') }; }
      const e = E[r.id]; return { ...r, type: e.type, name: displayName(e), sub: subtitle(e) };
    });
    if (types) arr = arr.filter((r) => types.includes(r.type));
    arr.sort((a, b) => b.score - a.score || a.name.localeCompare(b.name));
    return arr.slice(0, limit);
  }
  function subtitle(e) {
    if (e.type === 'person') return [e.description, e.refs.length + ' verses'].filter(Boolean).join(' · ');
    if (e.type === 'place') return [e.kind !== 'place' ? e.kind : '', e.site].filter(Boolean).join(' · ');
    if (e.type === 'event') return e.dateLabel;
    if (e.type === 'journey') return e.date;
    if (e.type === 'period') return e.start == null ? 'undated' : `${fmtY(e.start)} – ${fmtY(e.end)}`;
    if (e.type === 'polity') return 'map layers: ' + e.snapshots.map((s) => s.layer).join(', ');
    return '';
  }
  const fmtY = (y) => (y < 0 ? `${-y} BC` : `AD ${y}`);

  // ---------- contexts ----------
  function getPlaceContext(id, { year = null } = {}) {
    const p = get(id); if (!p || p.type !== 'place') return null;
    const people = rels(p.id, { predicate: 'named_with', dir: 'in' }).map((r) => ({ person: E[r.s], n: r.n, refs: r.refs })).sort((a, b) => b.n - a.n);
    const rulers = rels(p.id, { predicate: 'ruled', dir: 'in' }).map((r) => ({ person: E[r.s], n: r.n, refs: r.refs })).sort((a, b) => b.n - a.n);
    const events = rels(p.id, { predicate: 'at', dir: 'in' }).map((r) => E[r.s]).sort((a, b) => (a.start ?? 0) - (b.start ?? 0));
    const journeys = [...new Set(rels(p.id, { predicate: 'visits', dir: 'in' }).map((r) => r.s))].map((j) => E[j]);
    const within = rels(p.id, { predicate: 'within' }).map((r) => ({ polity: E[r.o], layer: r.layer, from: r.from, to: r.to })).sort((a, b) => a.from - b.from);
    const sites = rels(p.id, { predicate: 'identified_with' }).map((r) => ({ site: E[r.o], score: r.score, level: r.level }));
    return { place: p, name: nameAt(p.id, year), names: p.names || [], people, rulers, events, journeys, within, withinAt: year == null ? null : within.find((w) => year >= w.from && year < w.to) || null, sites, candidates: p.candidates || [] };
  }
  function getPersonContext(id) {
    const p = get(id); if (!p || p.type !== 'person') return null;
    const places = rels(p.id, { predicate: 'named_with' }).map((r) => ({ place: E[r.o], n: r.n, refs: r.refs })).sort((a, b) => b.n - a.n);
    const events = rels(p.id, { predicate: 'participant_in' }).map((r) => E[r.o]).sort((a, b) => (a.start ?? 0) - (b.start ?? 0));
    const journeys = rels(p.id, { predicate: 'travelled' }).map((r) => E[r.o]);
    for (const ev of events) for (const pl of ev.places) if (!places.some((x) => x.place.id === pl.id)) places.push({ place: E[pl.id], n: 0, viaEvent: ev.id, refs: pl.named || [] });
    // rulers: people named in this person's verses who are called king somewhere in Scripture
    const shared = new Map();
    for (const v of p.refs) for (const q of verseIdx.get(v)?.persons || []) if (q !== p.id) { if (!shared.has(q)) shared.set(q, []); shared.get(q).push(v); }
    // ... or who share one of this person's events; "ruler" = called king of a place in a verse, or TIPNR describes them as king/emperor/ruler/queen
    const coEvent = new Map();
    for (const ev of events) for (const q of ev.people) if (q !== p.id) { if (!coEvent.has(q)) coEvent.set(q, []); coEvent.get(q).push(ev.id); }
    const isRulerDesc = (x) => /^(King|Emperor|Ruler|Queen|Pharaoh)\b/.test(x.description || '') || /King .* Ruler/.test(x.description || '');
    const rulers = [...new Set([...shared.keys(), ...coEvent.keys()])].map((q) => ({ person: E[q], refs: shared.get(q) || [], events: coEvent.get(q) || [],
      ruled: rels(q, { predicate: 'ruled' }).map((r) => ({ target: E[r.o], refs: r.refs })) }))
      .filter((x) => x.ruled.length || isRulerDesc(x.person)).sort((a, b) => (b.refs.length + b.events.length * 2) - (a.refs.length + a.events.length * 2));
    const associates = [...shared].map(([q, vs]) => ({ person: E[q], n: vs.length, refs: vs.slice(0, 6) })).sort((a, b) => b.n - a.n).slice(0, 12);
    const ruled = rels(p.id, { predicate: 'ruled' }).map((r) => ({ target: E[r.o], n: r.n, refs: r.refs }));
    const family = { parents: rels(p.id, { predicate: 'parent_of', dir: 'in' }).map((r) => E[r.s]), children: rels(p.id, { predicate: 'parent_of' }).map((r) => E[r.o]),
      spouses: [...rels(p.id, { predicate: 'spouse_of' }).map((r) => E[r.o]), ...rels(p.id, { predicate: 'spouse_of', dir: 'in' }).map((r) => E[r.s])] };
    const periodsE = (p.periods || []).map((x) => E['period:' + x]).filter(Boolean);
    const byBook = new Map();
    for (const v of p.refs.slice().sort(cmpVid)) { const b = v.split('.')[0]; if (!byBook.has(b)) byBook.set(b, []); byBook.get(b).push(v); }
    const passages = [...byBook].map(([b, vs]) => ({ book: b, bookName: bookById.get(b)?.name, refs: vs }));
    // territories: the polities containing this person's places in the map layers of his periods
    const layerIds = periodsE.map((x) => x.layer).filter(Boolean);
    const territories = [];
    for (const lid of [...new Set(layerIds)]) for (const pl of places) {
      const w = rels(pl.place.id, { predicate: 'within' }).find((r) => r.layer === lid);
      if (w && !territories.some((t) => t.layer === lid && t.polity.id === w.o)) territories.push({ layer: lid, polity: E[w.o], places: [pl.place.id] });
      else if (w) territories.find((t) => t.layer === lid && t.polity.id === w.o).places.push(pl.place.id);
    }
    return { person: p, name: displayName(p), periods: periodsE, places, events, journeys, rulers, ruled, associates, family, passages, territories, layer: layerIds[0] || null, verseCount: p.refs.length };
  }
  function getEventContext(id) {
    const e = get(id); if (!e || e.type !== 'event') return null;
    return { event: e, period: E[e.period], places: e.places.map((p) => ({ ...p, place: E[p.id] })), people: e.people.map((x) => E[x]), refs: e.refs };
  }
  async function verseText(vid) {
    const [b, c, v] = vid.split('.'); const bk = await bookText(b);
    return bk && bk[c] ? bk[c][v] || null : null;
  }
  const kjvCache = new Map(), origCache = new Map();
  function bookText(b) { if (!kjvCache.has(b)) kjvCache.set(b, load(`kjv/${b}.json`).catch(() => null)); return kjvCache.get(b); }
  function bookOrig(b) { if (!origCache.has(b)) origCache.set(b, load(`original/${b}.json`).catch(() => null)); return origCache.get(b); }
  async function getPassageContext(q) {
    const r = parseRef(q); if (!r) return null;
    const v1 = r.verse || 1, v2 = r.verseEnd || r.verse || v1;
    const vids = []; for (let v = v1; v <= v2; v++) vids.push(`${r.book}.${r.chapter}.${v}`);
    const texts = await Promise.all(vids.map(verseText));
    if (r.verse && texts.every((t) => t == null)) return null;
    const ob = await bookOrig(r.book);
    const original = vids.map((v) => { const w = ob && ob[v.split('.').slice(1).join('.')]; return w ? { verse: v, lang: bookById.get(r.book).testament === 'OT' ? 'hebrew' : 'greek', words: w.map(([text, translit, gloss, strong]) => ({ text, translit, gloss, strong })) } : null; }).filter(Boolean);
    for (const o of original) o.translit = o.words.map((w) => w.translit.replace(/[.\-]/g, '').replace(/^'/, '')).join(' ').toLowerCase();
    const places = new Map(), people = new Map(), events = new Set(), journeys = new Map();
    const addPlace = (pid, how, ref) => { if (!places.has(pid)) places.set(pid, { place: E[pid], how, refs: [] }); if (ref) places.get(pid).refs.push(ref); };
    for (const v of vids) { const x = verseIdx.get(v); if (!x) continue; x.places.forEach((p) => addPlace(p, 'named', v)); x.persons.forEach((p) => people.set(p, { person: E[p], how: 'named' })); x.events.forEach((e) => events.add(e)); }
    // events whose range covers the passage
    for (const e of byType.event || []) if (e.refs.some((x) => vids.includes(x))) events.add(e.id);
    for (const eid of events) { const ev = E[eid]; for (const p of ev.places) addPlace(p.id, 'event', null); for (const q of ev.people) if (!people.has(q)) people.set(q, { person: E[q], how: 'event' }); }
    // journeys with a stop in this verse or within 5 verses of it in the same chapter
    for (const j of byType.journey || []) j.stops.forEach((s, i) => {
      if (!s.vid || !sameChapter(s.vid, vids[0])) return;
      const dv = Math.abs(+s.vid.split('.')[2] - v1);
      if (vids.includes(s.vid) || dv <= 5 || [...events].some((eid) => E[eid].refs.includes(s.vid))) { if (!journeys.has(j.id)) journeys.set(j.id, { journey: j, steps: [] }); journeys.get(j.id).steps.push(i); }
    });
    const pers = [...events].map((e) => E[E[e].period]).filter(Boolean);
    if (!pers.length) for (const p of periods) if (p.books.includes(r.book) && !pers.includes(p)) pers.push(p);
    const per = pers[0] || null, lay = per && per.layer;
    const polities = lay ? [...places.values()].map((pl) => { const w = rels(pl.place.id, { predicate: 'within' }).find((x) => x.layer === lay); return w ? { place: pl.place.id, polity: E[w.o], layer: lay } : null; }).filter(Boolean) : [];
    return { ref: r, id: r.id, label: r.label, scribe: `https://scribe.codex-hive.com/#${r.verse ? r.id : r.id + '.1'}`, verses: vids.map((v, i) => ({ id: v, label: vidLabel(v), text: texts[i] })),
      original, places: [...places.values()], people: [...people.values()], events: [...events].map((e) => E[e]).sort((a, b) => (a.start ?? 0) - (b.start ?? 0)),
      journeys: [...journeys.values()], periods: pers, layer: lay, polities, sources: ['kjv', original.length ? (r.testament === 'OT' ? 'tahot' : 'tagnt') : null, 'tipnr', 'openbible'].filter(Boolean).map((s) => ({ id: s, ...data.sources[s] })) };
  }
  async function exportLesson(q, format = 'markdown') {
    const c = await getPassageContext(q); if (!c) return null;
    const lesson = {
      schema: 'hive-academy-lesson-seed', version: '0.1', generatedBy: 'Scripture Atlas engine ' + data.version + ' (deterministic; no generated prose)',
      passage: { id: c.id, label: c.label, scribe: c.scribe, text: c.verses.map((v) => ({ ref: v.label, kjv: v.text })) },
      original: c.original.map((o) => ({ ref: vidLabel(o.verse), language: o.lang, transliteration: o.translit, words: o.words })),
      places: c.places.map((p) => ({ id: p.place.id, name: p.place.name, lat: p.place.lat, lng: p.place.lng, confidence: p.place.confidence, site: p.place.site, link: p.how })),
      people: c.people.map((p) => ({ id: p.person.id, name: displayName(p.person), description: p.person.description })),
      events: c.events.map((e) => ({ id: e.id, name: e.name, date: e.dateLabel, refs: e.refLabels })),
      journeys: c.journeys.map((j) => ({ id: j.journey.id, name: j.journey.name, date: j.journey.date, stops: j.steps.map((i) => j.journey.stops[i].title) })),
      context: c.periods.map((p) => ({ id: p.id, name: p.name, start: p.start, end: p.end, certainty: p.certainty, note: p.note })),
      territories: c.polities.map((t) => ({ place: t.place, polity: t.polity.name, layer: t.layer })),
      sources: c.sources.map((s) => `${s.name} (${s.license})`),
    };
    if (format === 'json') return JSON.stringify(lesson, null, 2);
    const L = [];
    L.push(`# ${c.label}`, '', `Scripture Atlas lesson outline · engine ${data.version}`, '', '## Passage (KJV)', '');
    for (const v of c.verses) L.push(`> **${v.label}** ${v.text || ''}`);
    if (c.original.length) {
      L.push('', '## Original language', '');
      for (const o of c.original) L.push(`**${vidLabel(o.verse)}** (${o.lang}): ${o.words.map((w) => w.text).join(' ')}`, '', `Transliteration: *${o.translit}*`, '', o.words.map((w) => `- ${w.text} · ${w.translit} · “${w.gloss}” (${w.strong})`).join('\n'), '');
    }
    if (lesson.places.length) { L.push('## Places', ''); for (const p of lesson.places) L.push(`- **${p.name}** (${p.lat}, ${p.lng}); ${p.site}; location confidence: ${p.confidence || 'n/a'}${p.link === 'event' ? ' (named in the surrounding event)' : ''}`); L.push(''); }
    if (lesson.people.length) { L.push('## People', ''); for (const p of lesson.people) L.push(`- **${p.name}**: ${p.description || ''}`); L.push(''); }
    if (lesson.events.length) { L.push('## Events', ''); for (const e of lesson.events) L.push(`- **${e.name}** (${e.date}): ${e.refs.join('; ')}`); L.push(''); }
    if (lesson.journeys.length) { L.push('## Journeys', ''); for (const j of lesson.journeys) L.push(`- **${j.name}** (${j.date}): ${j.stops.join(' → ')}`); L.push(''); }
    if (lesson.context.length) { L.push('## Historical context', ''); for (const p of lesson.context) L.push(`- **${p.name}** (${p.start == null ? 'undated' : fmtY(p.start) + '–' + fmtY(p.end)}, ${p.certainty}): ${p.note}`); L.push(''); }
    if (lesson.territories.length) { L.push('## Territories (map layer ' + c.layer + ')', ''); for (const t of lesson.territories) L.push(`- ${E[t.place]?.name}: ${t.polity}`); L.push(''); }
    L.push('## Sources', '', ...lesson.sources.map((s) => `- ${s}`), '', `Read the chapter in Hive Scribe: ${c.scribe}`);
    return L.join('\n');
  }

  return {
    API_VERSION, version: data.version, schema: data.schema, built: data.built, counts: data.counts, sources: data.sources, books,
    get, list: (type) => (type ? byType[type] || [] : Object.values(E)), relations: rels, displayName, predicateLabel: (p) => PRED_LABEL[p] || p,
    parseRef, vidLabel, search, atYear, nameAt, periodsAt, layerAt,
    getPlaceContext, getPersonContext, getEventContext, getPassageContext, exportLesson, verseText,
    versesFor: (vid) => verseIdx.get(vid) || null,
  };
}
