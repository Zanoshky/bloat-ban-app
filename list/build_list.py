"""Builds data/packages.json for the app from UAD-ng's list (research/data/uad_lists.json) and our overrides.json.
Labels: Recommended to Safe, Advanced to Careful, Expert to Expert, Unsafe to Keep; overrides win.
Entries that overrides.json sets carry "o": 1, which the app's list refresh never changes.
Run: python3 -I data/build_list.py (from the repo root)."""
import json, os, re, sys
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
uad = json.load(open(os.path.join(root, 'research/data/uad_lists.json')))
ov = json.load(open(os.path.join(root, 'data/overrides.json')))
LABEL = {'Recommended': 's', 'Advanced': 'c', 'Expert': 'e', 'Unsafe': 'k'}
WHO = {'Google': 'g', 'Oem': 'o', 'Carrier': 'c', 'Aosp': 'a', 'Misc': 'm'}
out = {}
for pkg, v in uad.items():
    e = {'l': LABEL[v['removal']], 'w': WHO[v['list']], 'd': re.sub(r'REMINDER\s*:\s*', 'Note: ', v['description']).strip()}  # UAD's shouted REMINDER reads as a bug in the app
    if v.get('dependencies'): e['n'] = v['dependencies']
    if v.get('neededBy'): e['b'] = v['neededBy']
    out[pkg] = e
for pkg, (who, lab, desc) in ov['add'].items():
    out[pkg] = {'o': 1, 'l': LABEL.get({'Safe': 'Recommended', 'Careful': 'Advanced', 'Expert': 'Expert', 'Keep': 'Unsafe'}[lab]), 'w': WHO[who if who != 'Google' else 'Google'], 'd': desc}
for pkg, why in ov['careful'].items():
    e = out.setdefault(pkg, {'w': 'm', 'd': why}); e['l'] = 'c'; e['x'] = why; e['o'] = 1
for pkg, why in ov['keep'].items():
    e = out.setdefault(pkg, {'w': 'a', 'd': why}); e['l'] = 'k'; e['x'] = why; e['o'] = 1
path = os.path.join(root, 'data/packages.json')
json.dump(out, open(path, 'w'), separators=(',', ':'), ensure_ascii=False, sort_keys=True)
from collections import Counter
print(len(out), 'packages', dict(Counter(e['l'] for e in out.values())), os.path.getsize(path), 'bytes')
