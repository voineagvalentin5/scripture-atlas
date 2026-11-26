"""Mutation test for tools/check_data.py: re-introduce each round-2 review problem in a scratch copy of the data
and confirm the matching regression check fails. Run: python3 tests/check_data_mutation.py"""
import json, pathlib, shutil, subprocess, sys, tempfile
ROOT = pathlib.Path(__file__).resolve().parent.parent

def run_with(mutate):
    with tempfile.TemporaryDirectory() as td:
        t = pathlib.Path(td); (t / 'tools').mkdir()
        shutil.copy(ROOT / 'tools/check_data.py', t / 'tools/check_data.py'); shutil.copytree(ROOT / 'data', t / 'data')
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
fails = 0
for name, item, f in [('Gethsemane removed', 'R2-M1', m1), ('Elijah taking-up cites 2:1', 'R2-M2', m2), ('Rome last stop Acts 28:16', 'R2-M3', m3),
                      ('Laban cites 31:23', 'R2-M4', m4), ('bad certainty value', 'R2-S5', s5), ('return breaks removed', 'R2-S', brk)]:
    code, out = run_with(f)
    ok = code == 1 and item in out
    print(('PASS' if ok else 'FAIL'), name, '->', item, 'caught' if ok else f'NOT caught (exit {code})')
    fails += not ok
code, out = run_with(lambda d: None)
print('PASS' if code == 0 else 'FAIL', 'unmutated data passes'); fails += code != 0
sys.exit(1 if fails else 0)
