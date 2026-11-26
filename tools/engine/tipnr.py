"""Parser for STEPBible TIPNR (Translators Individualised Proper Names with all References), CC BY 4.0,
STEPBible.org / Tyndale House Cambridge. https://github.com/STEPBible/STEPBible-Data
Only the structured columns are used (names, Strong's numbers, Hebrew/Greek forms, references, family links,
the short 'Description' category and gender). The @Brief/@Short/@Article prose is NOT used."""
import re, pathlib, urllib.request, collections
URL = ('https://raw.githubusercontent.com/STEPBible/STEPBible-Data/master/Proper%20Nouns/'
       'TIPNR%20-%20Translators%20Individualised%20Proper%20Names%20with%20all%20References%20-%20STEPBible.org%20CC%20BY.txt')
BOOKS = ['Gen','Exo','Lev','Num','Deu','Jos','Jdg','Rut','1Sa','2Sa','1Ki','2Ki','1Ch','2Ch','Ezr','Neh','Est','Job','Psa','Pro','Ecc','Sng',
         'Isa','Jer','Lam','Ezk','Dan','Hos','Jol','Amo','Oba','Jon','Mic','Nam','Hab','Zep','Hag','Zec','Mal','Mat','Mrk','Luk','Jhn','Act',
         'Rom','1Co','2Co','Gal','Eph','Php','Col','1Th','2Th','1Ti','2Ti','Tit','Phm','Heb','Jas','1Pe','2Pe','1Jn','2Jn','3Jn','Jud','Rev']
BIDX = {b: i for i, b in enumerate(BOOKS)}
REF = re.compile(r'^([1-3]?[A-Z][a-z]{1,2})\.(\d+)\.(\d+)[a-z]?$')

def load(path):
    p = pathlib.Path(path)
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True); urllib.request.urlretrieve(URL, p)
    return p.read_text(encoding='utf-8')

def vkey(ref):
    """'Gen.17.23a' -> (0, 17, 23) or None"""
    m = REF.match(ref.strip())
    if not m or m.group(1) not in BIDX: return None
    return (BIDX[m.group(1)], int(m.group(2)), int(m.group(3)))

def parse(text):
    recs = []
    for chunk in text.split('\n$'):
        lines = chunk.split('\n')
        if len(lines) < 2: continue
        kind = lines[0].strip('=\t ').strip()
        if kind not in ('PERSON(s)', 'PLACE', 'PLACE+PERSON', 'OTHER'): continue
        head = lines[1].split('\t')
        if '@' not in head[0]: continue
        uname, _, ustrong = head[0].partition('=')
        r = {'kind': kind, 'uname': uname.strip(), 'ustrong': ustrong.strip(), 'desc': head[1].strip() if len(head) > 1 else '',
             'forms': [], 'refs': set()}
        if kind.startswith('PERSON'):
            def names(col): return [x.strip() for x in (head[col] if len(head) > col else '').replace(' + ', ',').split(',') if '@' in x]
            r.update(parents=names(2), siblings=names(3), partners=names(4), offspring=names(5),
                     tribe=(head[6].strip() if len(head) > 6 else ''), gender=(head[8].strip() if len(head) > 8 else ''))
        else:
            r['gmap'] = head[4].strip() if len(head) > 4 else ''
        for ln in lines[2:]:
            if not ln.startswith('– ') or ln.startswith('– Total'): continue
            c = ln.split('\t')
            if len(c) < 5: continue
            sig = c[0][2:].strip(); ds, _, orig = c[2].partition('=')
            dstrong = ds.split('«')[0].strip()
            refs = [x.strip() for x in c[4].split(';') if x.strip()]
            keys = [k for k in map(vkey, refs) if k]
            r['forms'].append({'sig': sig, 'name': c[1].split('|')[0].split('@')[0], 'strong': dstrong, 'orig': orig.strip(),
                               'translated': c[3].strip(), 'refs': keys})
            r['refs'].update(keys)
        recs.append(r)
    return recs

def by_name(recs):
    idx = collections.defaultdict(list)
    for r in recs: idx[r['uname'].split('@')[0]].append(r)
    return idx

def resolve(idx, name, ref):
    """The individual called `name` whose references include `ref` ('Gen.12.1'). Raises if none or ambiguous."""
    k = vkey(ref); hits = [r for r in idx.get(name, []) if k in r['refs'] and r['kind'].startswith('PERSON')]
    if len(hits) != 1: raise KeyError(f'TIPNR person {name}@{ref}: {len(hits)} matches')
    return hits[0]
