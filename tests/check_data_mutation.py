"""Mutation test for tools/check_data.py: re-introduce each round-2 review problem in a scratch copy of the data
and confirm the matching regression check fails. Run: python3 tests/check_data_mutation.py"""
import json, pathlib, shutil, subprocess, sys, tempfile
ROOT = pathlib.Path(__file__).resolve().parent.parent

def run_with(mutate):
    with tempfile.TemporaryDirectory() as td:
        t = pathlib.Path(td); (t / 'tools').mkdir()
        shutil.copy(ROOT / 'tools/check_data.py', t / 'tools/check_data.py'); shutil.copytree(ROOT / 'data', t / 'data'); (t / 'js').mkdir(); shutil.copy(ROOT / 'js/app.js', t / 'js/app.js')
        d = json.loads((t / 'data/locations.json').read_text()); mutate(d); (t / 'data/locations.json').write_text(json.dumps(d))
        r = subprocess.run([sys.executable, str(t / 'tools/check_data.py')], capture_output=True, text=True)
        return r.returncode, r.stdout

J = lambda d, i: next(j for j in d['journeys'] if j['id'] == i)
def m1(d): J(d, 'jesus')['stops'] = [s for s in J(d, 'jesus')['stops'] if s['place'] != 'gethsemane']
def m2(d): J(d, 'elijah')['stops'][-1]['ref'] = '2 Kings 2:1'
def m3(d): J(d, 'rome')['stops'][-1]['ref'] = 'Acts 28:16'
def m4(d): next(s for s in J(d, 'jacob')['stops'] if s['ref'] == 'Genesis 31:25')['ref'] = 'Genesis 31:23'
def s5(d): J(d, 'jesus')['stops'][1]['certainty'] = 'definitely'
def brk(d): [s.pop('breakBefore', None) for s in J(d, 'return')['stops']]
P = lambda d, i: next(l for l in d['locations'] if l['id'] == i)
def rc15(d): P(d, 'malta')['conf'] = {'score': 1000, 'level': 'high'}
def rcs4(d): next(s for s in J(d, 'elijah')['stops'] if s['place'] == 'carmel')['ref'] = '1 Kings 18:20'
def rcs5(d): next(s for s in J(d, 'paul1')['stops'] if 'elders' in s['title'])['ref'] = 'Acts 14:21'
def rcs2(d): P(d, 'mesopotamia')['site'] = 'Identified with Aram-naharaim'
def rcn5(d): J(d, 'abraham')['stops'][0]['certainty'] = 'secure'
def rcn6(d): P(d, 'media')['site'] = 'Identified with Media'
def apo(d): J(d, 'jesus')['apostles'] = True
def n13(d): P(d, 'ephesus')['description'] = P(d, 'ephesus')['description'].replace('the Holy Ghost came on them', 'the Holy Spirit came upon them')
def n10(d): J(d, 'paul2')['stops'] = [s for s in J(d, 'paul2')['stops'] if s['ref'] != 'Acts 16:15']
fails = 0
def jon(d): st = next(s for s in J(d, 'jonah')['stops'] if s['place'] == 'nineveh'); st['ref'] = 'Jonah 3:3'
def sam(d): P(d, 'samaria')['description'] = P(d, 'samaria')['description'].replace('Peter and John came down, and “then laid', 'Then Peter and John “laid')
def gup(d): st = next(s for s in J(d, 'paul2')['stops'] if s['ref'] == 'Acts 18:22' and s['place'] == 'jerusalem'); st['title'] = st['title'].replace('“gone up”', '“Gone up”')
def tq(d): J(d, 'jesus')['stops'][0]['title'] += ' “words not in the verse”'
for name, item, f in [('Jonah back to 3:3', 'V042-JONAH', jon), ('Samaria sentence reverted', 'V042-SAMARIA', sam), ('Gone up capitalized', 'V042-GONEUP', gup), ('non-verbatim title quote', 'V042-TITLEQ', tq),
                      ('Gethsemane removed', 'R2-M1', m1), ('Elijah taking-up cites 2:1', 'R2-M2', m2), ('Rome last stop Acts 28:16', 'R2-M3', m3),
                      ('Laban cites 31:23', 'R2-M4', m4), ('bad certainty value', 'R2-S5', s5), ('return breaks removed', 'R2-S', brk),
                      ('Melita back to high', 'RC-S15', rc15), ('Carmel cites 18:20', 'RC-S4', rcs4), ('elders cite 14:21', 'RC-S5', rcs5), ('Mesopotamia site line', 'RC-S2', rcs2),
                      ('Ur secure', 'RC-N5', rcn5), ('generic Media line', 'RC-N6', rcn6), ('Jesus flagged apostolic', 'APOSTLES', apo), ('Ephesus quote paraphrased', 'R1-N13', n13), ('Philippi baptism stop removed', 'R2-N10', n10)]:
    code, out = run_with(f)
    ok = code == 1 and item in out
    print(('PASS' if ok else 'FAIL'), name, '->', item, 'caught' if ok else f'NOT caught (exit {code})')
    fails += not ok
code, out = run_with(lambda d: None)
print('PASS' if code == 0 else 'FAIL', 'unmutated data passes'); fails += code != 0
sys.exit(1 if fails else 0)
