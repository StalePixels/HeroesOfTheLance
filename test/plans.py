"""Checks play.txt of a run of play.lua: plans.py NAME FILE."""
import re
import sys
name, path = sys.argv[1:3]
rows = []
for l in open(path):
    w = l.split()
    d = {'t': float(w[0]), 'keys': w[-1] if w[-2] == 'keys' else ''}
    for k, v in re.findall(r'(\w+) ([-\d,]+)', l):
        d[k] = [int(x) for x in v.split(',')] if ',' in v else int(v)
    rows.append(d)
bad = []
last = rows[-1]
if last['drawn'] and last['late'] * 100 > last['drawn']:
    bad.append(f"{last['late']} of {last['drawn']} pictures were late")
steady = [b['t'] - a['t'] for a, b in zip(rows, rows[1:]) if b['passes'] == a['passes'] + 1 and a['scroll'] == b['scroll'] and b['frame'] < 5]
if name in ('walk', 'hz60'):
    middle = sorted(steady)[len(steady) // 2]
    if not 0.25 < middle < 0.27:
        bad.append(f'a pass takes {middle:.3f} s, not 0.26')
    if not any(r['scroll'] for r in rows):
        bad.append('the view did not scroll')
if name == 'fight' and not any(r['foe'][0] for r in rows):
    bad.append('no monster came')
if name == 'shoot' and not any(r['shot'][0] == 255 for r in rows):
    bad.append('no arrow flew')
if name == 'door' and not any(r['room'] == 4 for r in rows):
    bad.append('the door did not open')
want = {'dragon': 5, 'lost': 3, 'disks': 4}.get(name)
if want and not any(r['ended'] == want for r in rows):
    bad.append(f'the ending {want} did not come')
print(f"{name}: {last['drawn']} pictures, {last['late']} late" + ''.join('; ' + b for b in bad))
sys.exit(bool(bad))
