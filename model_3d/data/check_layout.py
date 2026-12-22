"""Electrical check: trace every strip, rail and wire in bench_layout.json and compare with the circuit's net list.

Each 5-hole strip and each full-length rail is one node; jumpers join nodes. Then every net in expected_nets.json
must be one connected group, and no two nets may touch.
"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
L, NET = json.load(open(os.path.join(HERE, 'bench_layout.json'))), json.load(open(os.path.join(HERE, 'expected_nets.json')))
par = {}
def find(a):
    par.setdefault(a, a)
    while par[a] != a: par[a] = par[par[a]]; a = par[a]
    return a
def node(b, h):
    r = h.rstrip('0123456789'); c = int(h[len(r):])
    assert 1 <= c <= 63, h
    return (b, r) if len(r) == 2 else (b, 'top' if r in 'abcde' else 'bot', c)
pins, holes = {}, {}
def use(b, h, who):
    if (b, h) in holes: print('HOLE USED TWICE', b, h, who, holes[b, h]); sys.exit(1)
    holes[b, h] = who; return node(b, h)
for b, v in L['boards'].items():
    for c in v['chips']:
        for p, h in c['pins'].items(): pins[c['ref'], p] = use(b, h, c['ref'])
    for p in v['parts']: pins[p['ref'], '1'], pins[p['ref'], '2'] = use(b, p['h1'], p['ref']), use(b, p['h2'], p['ref'])
    for w in v['wires']: par[find(use(b, w['a'], 'wire'))] = find(use(b, w['b'], 'wire'))
for l in L['links']:
    (a, h1), (b, h2) = l['a'].split(':'), l['b'].split(':'); par[find(use(a, h1, 'link'))] = find(use(b, h2, 'link'))
group, bad, seen, off = {}, 0, 0, set()
for net, ps in NET.items():
    got = set()
    for ref, p in ps:
        if (ref, str(p)) in pins: got.add(find(pins[ref, str(p)])); seen += 1
        else: off.add(ref)
    if len(got) > 1: print('OPEN ', net, got); bad += 1
    for g in got:
        if g in group and group[g] != net: print('SHORT', net, group[g]); bad += 1
        group[g] = net
print(f'{len(NET)} nets, {seen} pins on the boards checked, {bad} faults. Off-board parts (leads and connectors): {sorted(off)}')
for c in L['channels']: print(c['pin'], c['act'].ljust(6), c['board'], c['in'], '->', c['out'], ':', [group.get(find(node(c['board'], h))) for h in c['in'] + [c['out']]])
for k in ('+12V', '0V', '-12V'): print(k, L['supply'][k], group.get(find(node('B1', L['supply'][k]))))
print('REF', group.get(find(node('B1', L['ref']['hole']))), ' Arduino GND', group.get(find(node('B1', L['arduino_gnd']['hole']))))
sys.exit(bool(bad))
