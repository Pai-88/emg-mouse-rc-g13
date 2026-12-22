"""Turn the checked 3-board layout export into the 3-board bench layout, using the PRINTED hole numbers.

Input : boards3d.json (hole list exported from the checked netlist layout)
Output: bench_layout.json  {boards: {B1..B3: {chips, parts, wires}}, links, leads}
Holes are "<row><column>": rows a..j, TG/TV = top outer/inner rail, BM/BG = bottom inner/outer rail.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(sys.argv[1]))
ROW = {0: 'TG', 1: 'TV', 16: 'BM', 17: 'BG', **{3 + i: r for i, r in enumerate('abcde')}, **{10 + i: r for i, r in enumerate('fghij')}}
GAPS = {63, 57, 51, 45, 39, 33, 27, 21, 15, 9, 3, 2, 1}      # columns with no rail hole on a BB830
used = set()


def hole(h):
    r, c = ROW[h['y']], d['phys'][str(h['b'])] - h['x']
    if len(r) == 2:                                   # rail: nearest real hole that is still free
        for k in sorted(range(4, 63), key=lambda k: (abs(k - c), k)):
            if k not in GAPS and (h['b'], r, k) not in used:
                c = k
                break
        used.add((h['b'], r, c))
    return f'{r}{c}'


boards = {b: {'chips': [], 'parts': [], 'wires': []} for b in (1, 2, 3)}
for c in d['chips']:
    pins = {p: ROW[h['y']] + str(d['phys'][str(h['b'])] - h['x']) for p, h in c['pins'].items()}
    boards[c['b']]['chips'].append({'ref': c['ref'], 'val': c['val'], 'pins': pins})
for p in d['parts']:
    b = p['p1']['b']
    boards[b]['parts'].append({'ref': p['ref'], 'val': p['val'], 'kind': p['kind'], 'mount': p['mount'],
                               'h1': hole(p['p1']), 'h2': hole(p['p2'])})
for w in d['wires']:
    if w['a']['b'] == w['b']['b']:
        boards[w['a']['b']]['wires'].append({'a': hole(w['a']), 'b': hole(w['b']), 'cls': w['cls'], 'style': w['style']})
DROP = {'B1': {'TG52'}, 'B2': {'TG48'}, 'B3': {'TG48'}}          # spare rail-to-rail ground straps, not fitted on the real boards
for b in boards:
    boards[b]['wires'] = [w for w in boards[b]['wires'] if not (w['b'].startswith('BG') and any(w['a'][:2] == x[:2] and abs(int(w['a'][2:]) - int(x[2:])) <= 1 for x in DROP[f'B{b}']))]
out = {'boards': {f'B{b}': v for b, v in boards.items()}}
out['links'] = [{'a': f"B{w['a']['b']}:{hole(w['a'])}", 'b': f"B{w['b']['b']}:{hole(w['b'])}", 'cls': w['cls']} for w in d['wires'] if w['a']['b'] != w['b']['b']]
taken = {f"{b}:{h}" for b, v in out['boards'].items() for h in [p[k] for p in v['parts'] for k in ('h1', 'h2')] + [w[k] for w in v['wires'] for k in ('a', 'b')]} | {l[k] for l in out['links'] for k in ('a', 'b')}
for l in out['links']:                                        # rail links: move along the rail so both ends share a column
    (ba, ha), (bb, hb) = l['a'].split(':'), l['b'].split(':')
    if len(ha.rstrip('0123456789')) == 2:
        taken -= {l['a'], l['b']}; c0 = int(ha[2:])
        c = next(c for c in sorted(set(range(4, 63)) - GAPS, key=lambda c: abs(c - c0)) if not {f'{ba}:{ha[:2]}{c}', f'{bb}:{hb[:2]}{c}'} & taken)
        l['a'], l['b'] = f'{ba}:{ha[:2]}{c}', f'{bb}:{hb[:2]}{c}'
    taken |= {l['a'], l['b']}
use = [('A0', 'click', 'biceps', 'Biceps', 'B1', ['h34', 'h35'], 'e23', 'red'), ('A1', 'right', 'inner forearm', 'Wrist flexors', 'B2', ['h55', 'h56'], 'f12', 'yellow'),
       ('A2', 'left', 'outer forearm', 'Wrist extensors', 'B2', ['h47', 'h48'], 'e12', 'green'), ('A3', 'up', 'side of shoulder', 'Middle deltoid', 'B3', ['h55', 'h56'], 'f12', 'blue'),
       ('A4', 'down', 'triceps', 'Triceps', 'B3', ['h47', 'h48'], 'e12', 'white')]
out['channels'] = [dict(zip(('pin', 'act', 'muscle', 'pads', 'board', 'in', 'out', 'colour'), u)) for u in use]
out['ref'] = {'board': 'B1', 'hole': 'j48'}
out['supply'] = {'board': 'B1', '+12V': 'e59', '0V': 'TG59', '-12V': 'f59'}
out['arduino_gnd'] = {'board': 'B1', 'hole': 'TG19'}
json.dump(out, open(os.path.join(HERE, 'bench_layout.json'), 'w'), indent=1)
print({b: {k: len(x) for k, x in v.items()} for b, v in out['boards'].items()}, 'links', len(out['links']))
