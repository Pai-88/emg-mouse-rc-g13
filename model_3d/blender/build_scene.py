"""Build the whole bench scene and save models/emg_mouse.blend.

  blender -b --factory-startup -P blender/build_scene.py
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
from lib import *
import breadboard as BB
import props as PR
from person import Person

sc = bpy.context.scene
sc.unit_settings.system = 'METRIC'; sc.unit_settings.length_unit = 'MILLIMETERS'
J = json.load(open(os.path.join(ROOT, 'data', 'bench_layout.json')))
E = json.load(open(os.path.join(ROOT, 'data', 'electrode_map.json')))
G = BB.mats(); mm = MM; rng = random.Random(11)
top = coll('EMG mouse'); C = {k: coll(k, top) for k in ('Boards', 'Links between boards', 'Arduino Leonardo', 'Power', 'Person and electrodes', 'Leads', 'Bench')}

# ---------------------------------------------------------------- three boards, one above the other: 1, 2 and 2 channels
hx, hy = BB.HX, BB.HY + .15 * mm
BM = {'B1': T(0, 2 * hy, BB.TH), 'B2': T(0, 0, BB.TH), 'B3': T(0, -2 * hy, BB.TH)}
look = {'B1': (5, 'teal'), 'B2': (3, 'mix'), 'B3': (9, 'blue')}
me = BB.blank(G)
for b, M in BM.items():
    cb = coll(b, C['Boards']); add(f'{b} BB830', me, cb, M); seed, mf = look[b]
    for k, md in BB.Populate(G, 'tidy', seed, mf).run(J['boards'][b]).items(): add(f'{b} {k}', md, cb, M)


def W(ref, z=0.0):
    b, h = ref.split(':'); p = BB.xy(h); return BM[b] @ V((p.x, p.y, z))


def plug(m, p, r=.32 * mm): m.tube([p - V((0, 0, 3 * mm)), p, p + V((0, 0, .8 * mm))], r, G['tin'], 8)


up = lambda h: V((0, 0, h))
bt = BB.TH                                                        # height of the board surface above the bench
m = Mesh()
for l in J['links']:
    a, b = W(l['a']), W(l['b']); h = 1.6 * mm if (b - a).length < 25 * mm else 2.8 * mm
    P = [a + up(.3 * mm), a + up(h), b + up(h), b + up(.3 * mm)]
    if l['cls'] == 'CM':                                          # common-mode bus: along the seam between two boards, clear of the parts
        h = 9 * mm; ys = (a.y + b.y) / 2 + 6 * mm; P[1:3] = [a + up(h), V((a.x, ys, a.z + h)), V((b.x, ys, a.z + h)), b + up(h)]
    m.tube(fillet(P, (1.4 if l['cls'] != 'CM' else 3) * mm), .78 * mm, G['w_' + l['cls']], 14); plug(m, a); plug(m, b)
add('Rail links', m.build('Rail links'), C['Links between boards'])

# ---------------------------------------------------------------- Arduino to the right, analogue header facing the boards
LX, LY = .118, .0745                                               # world position of the board's USB / analogue corner
LM = T(LX, LY, 0) @ R(-90)
PR.leonardo(C['Arduino Leonardo'], LM, G)
ch = {c['pin']: c for c in J['channels']}
pin = lambda n: PR.leo_pin(LM, n)
m = Mesh(); xe = hx + 1 * mm                                         # right-hand edge of the boards
lx = {'GND': .0985, 'A0': .1015, 'A1': .0990, 'A2': .0960, 'A3': .1020, 'A4': .0985}
for n in ('GND', 'A0', 'A1', 'A2', 'A3', 'A4'):
    c = ch.get(n); a = pin('GND3' if n == 'GND' else n); col = c['colour'] if c else 'GND'
    h = W(f"{c['board']}:{c['out']}") if c else W('B1:' + J['arduino_gnd']['hole'])
    ho = h + up((4.2 if c else 3.0) * mm); x = lx[n]; z = {'A1': 2.6, 'A4': 2.6}.get(n, .9) * mm
    ye = h.y + (0 if c else 1.6 * U)
    P = [a + up(.3 * mm), a + up(4.5 * mm), a + V((-6 * mm, 0, 4.5 * mm)), V((x + 5 * mm, a.y, z + 3 * mm)), V((x, a.y, z)), V((x, ye, z)), V((xe + 5 * mm, ye, z + 3 * mm)), V((xe, ye, ho.z))]
    if not c: P.append(V((h.x, ye, ho.z)))
    P += [ho, h + up(.3 * mm)]; P = [q for i, q in enumerate(P) if i == 0 or (q - P[i - 1]).length > .8 * mm]
    m.tube(fillet(P, 4 * mm), .78 * mm, G['w_' + col], 14)
    for q in (a, h): m.tube([q - up(3.5 * mm), q, q + up(.5 * mm)], .32 * mm, G['tin'], 8)
a, b = pin('D2'), pin('GND1'); bk = V((4.5 * mm, 0, 0))
m.tube(fillet([a + up(.3 * mm), a + up(4.5 * mm), a + bk + up(5 * mm), b + bk + up(5 * mm), b + up(4.5 * mm), b + up(.3 * mm)], 2.5 * mm), .78 * mm, G['w_green'], 14)
for q in (a, b): m.tube([q - up(3 * mm), q, q + up(.5 * mm)], .32 * mm, G['tin'], 8)
add('Arduino wires', m.build('Arduino wires'), C['Arduino Leonardo'])
m = Mesh(); jack = mat('cable black', '#121214', .42, bump=.08, bscale=1500)
m.box((-5.2 * mm, 33 * mm, 5.3 * mm), (-.6 * mm, 39.6 * mm, 7.1 * mm), G['tin'], LM, .3 * mm); m.box((-23 * mm, 31 * mm, 2.9 * mm), (-5 * mm, 41.6 * mm, 9.5 * mm), jack, LM, 1.6 * mm)
s0 = LM @ V((-22.5 * mm, 36.3 * mm, 6.2 * mm)); m.lathe([(0, 2.9 * mm), (9 * mm, 2.1 * mm)], s0, (0, 1, 0), jack, 20)
LP = T(-.365, .205, 0) @ R(36)
port = LP @ V((.155, .075, .009)); pd = (LP.to_3x3() @ V((1, 0, 0))).normalized()
yc = .222
m.tube(fillet([s0 + V((0, 6 * mm, 0)), V((s0.x, s0.y + .022, .0062)), V((s0.x, yc, .0062)), V((port.x + .09, yc, .0024)), port + pd * .045 - V((0, 0, .005)), port + pd * .02], .022, 14), 1.9 * mm, jack, 16)
PM = LP.copy(); PM.translation = port; m.box((-.002, -.0055, -.0035), (.024, .0055, .0035), jack, PM, .001)
add('USB cable', m.build('USB cable'), C['Arduino Leonardo'])
PR.laptop(C['Bench'], LP)

# ---------------------------------------------------------------- DC-DC module to the left of board 1, output facing it
S = J['supply']; DM = T(-.232, W('B1:' + S['-12V']).y + 1 * mm, 0) @ R(-90)
PR.dcdc(C['Power'], DM, G)
m = Mesh()
for key, col, x, xm in (('+12V', '+12V', 5.08, -.166), ('0V', 'GND', 0, -.171), ('-12V', '-12V', -5.08, -.176)):
    a, b = DM @ V((x * mm, 37 * mm, 13.2 * mm)), W('B1:' + S[key]); h = bt + {'+12V': 5.0, '0V': 7.0, '-12V': 3.2}[key] * mm
    m.tube(fillet([a, V((xm, a.y, h)), V((xm, b.y, h)), V((b.x, b.y, h)), b + up(.3 * mm)], 5 * mm), .85 * mm, G['w_' + col], 14); plug(m, b)
for x, col, k in ((0, 'GND', -1), (5.08, '+12V', 1)):
    a = DM @ V((x * mm, -37 * mm, 13.2 * mm)); ym = (DM @ V((2.54 * mm, 0, 0))).y - k * 1.0 * mm
    m.tube(fillet([a, a - V((.012, 0, 0)), V((a.x - .030, ym, .0035)), V((a.x - .050, ym, .0028))], 5 * mm), .85 * mm, G['w_' + col], 14)
yk = (DM @ V((2.54 * mm, 0, 0))).y
m.tube(fillet([V((-.312, yk, .0026)), V((-.345, yk, .0024)), V((-.345, -.115, .0024)), V((-.99, -.115, .0024))], .035, 16), 2.2 * mm, jack, 16)
add('Supply wires', m.build('Supply wires'), C['Power'])

# ---------------------------------------------------------------- the person, left arm on the bench, five electrode pairs and a reference
PS = Person(C['Person and electrodes'], G, E, at=(.105, .425, 0))
PS.vest(); PS.eyes(); PS.hair()
print('PERSON shoulder height', round((PS.Ps + PS.at).z, 3), 'elbow', [round(x, 3) for x in PS.pose(PS.Pe, 1)], 'hand y', round(min(p.y for p in PS.vs), 3))
m, ld = Mesh(), Mesh(); el = PS.pose(PS.Pe, 1)
order = ['Triceps', 'Middle deltoid', 'Biceps', 'REF', 'Wrist extensors', 'Wrist flexors']                 # outermost lane first
off = {k: V((el.x - .050, .252 - i * .0085, .034)) for i, k in enumerate(order)}                          # where each lead leaves the forearm
guide = {'Biceps': [el + V((-.012, -.005, .10)), el + V((-.022, -.022, .055))], 'Triceps': [el + V((-.07, .06, .10)), el + V((-.055, .02, .05))],
         'Middle deltoid': [el + V((.030, .03, .17)), el + V((.010, -.01, .11)), el + V((-.014, -.018, .065))],
         'Wrist flexors': [], 'Wrist extensors': [el + V((.034, -.070, .060)), el + V((.018, -.070, .085)), el + V((-.004, -.068, .085)), el + V((-.034, -.064, .055))], 'REF': [el + V((.012, -.045, .07)), el + V((-.025, -.045, .055))]}
aim = {'Biceps': (-.2, -.3, -1), 'Triceps': (-1, 0, -.6), 'Middle deltoid': (-.15, -.5, -1), 'Wrist flexors': (-.35, 1, .25), 'Wrist extensors': (0, .25, 1), 'REF': (-.3, -.5, 1)}
snaps = {}
for c in E['channels']:
    pads = [(PS.gl(p['pos']), PS.gl(p['normal'])) for p in c['pads']]
    if c['muscle'] == 'Wrist flexors': pads, _ = PS.clear_of_bench(pads)
    for k, (p, pn) in enumerate(pads):
        q, n = PS.pad(m, p, pn); snaps[c['muscle'], k] = PS.snap(m, q, n, aim[c['muscle']], 'red' if k == 0 else 'black')
q, n = PS.pad(m, PS.lm['lat_epi'], V((1, .2, 0))); snaps['REF', 0] = PS.snap(m, q, n, aim['REF'], 'blue')
add('Electrodes', m.build('Electrodes'), C['Person and electrodes'])

# Tidy loom: off the inner elbow, along the back of the boards, down the left side, and into each board from the left.
chan = {c['pads']: (c['board'], c['in']) for c in J['channels']}; chan['REF'] = (J['ref']['board'], [J['ref']['hole']])
for i, k in enumerate(order):
    S2 = [snaps[k, j] for j in range(2 if k != 'REF' else 1)]
    p0 = sum((q[0] for q in S2), V()) / len(S2); d0 = sum((q[1] for q in S2), V()).normalized()
    xv, yb, xl = .1780 + i * 6.2 * mm, .1420 - i * 6.2 * mm, -.1240 + i * 6.2 * mm
    e = off[k]; sk = PS.along_skin([p0 + d0 * (12 if k == 'Wrist extensors' else 7) * mm] + guide[k] + [e])
    P = [p0] + sk + [V((sk[-1].x - .010, e.y, .0014)), V((xv, e.y, .0014)), V((xv, yb, .0014)), V((xl, yb, .0014))]
    b, hs = chan[k]; H = [W(f'{b}:{h}') for h in hs]; h = sum(H, V()) / len(H); zb = bt + 10.0 * mm
    ye = h.y if hs[0] not in ('h47', 'j48') else BM[b].to_translation().y + (8.5 - 15.1) * U
    P += [V((xl, ye, .0014)), V((-hx - 7 * mm, ye, .0045)), V((-hx - 1.5 * mm, ye, zb)), V((h.x, ye, zb))]
    if abs(ye - h.y) > 1 * mm: P.append(V((h.x, h.y, zb)))
    P.append(h + up(.6 * mm)); P = [q for j, q in enumerate(P) if j == 0 or (q - P[j - 1]).length > 1 * mm]
    if k == 'REF': ld.tube(fillet(P, 5 * mm), .8 * mm, G['w_GND'], 12)
    else: PR.twisted(ld, P, .72 * mm, (G['w_red'], G['w_blue']), ends=((S2[0][0], S2[1][0]), (H[0] + up(.4 * mm), H[1] + up(.4 * mm))), rad=5 * mm)
    for q in H: plug(ld, q)
add('Electrode leads', ld.build('Electrode leads'), C['Leads'])
PR.bench(C['Bench']); PR.room(C['Bench'])

# ---------------------------------------------------------------- light: ceiling panels, a window to the left, a room to reflect
w = bpy.data.worlds.new('lab'); sc.world = w; w.use_nodes = True; nt = w.node_tree
hd = os.path.join(bpy.utils.resource_path('LOCAL'), 'datafiles', 'studiolights', 'world', 'interior.exr')
env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(hd); env.image.pack()
mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value[2] = math.radians(110); tc = nt.nodes.new('ShaderNodeTexCoord')
nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], env.inputs[0]); nt.links.new(env.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = .27
LC = coll('Lights', top)
def area(name, loc, tgt, sx, sy, watt, col):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y, l.energy, l.color = sx, sy, watt, col
    ob = add(name, l, LC); ob.location = loc; ob.rotation_euler = (V(tgt) - V(loc)).to_track_quat('-Z', 'Y').to_euler(); return ob
area('Ceiling panel 1', (-.35, .55, 1.7), (0, 0, 0), 1.2, .3, 15, (1, .97, .92)); area('Ceiling panel 2', (.75, -.15, 1.7), (0, 0, 0), .3, 1.2, 9, (1, .97, .92))
area('Window', (-1.5, .35, .8), (0, 0, 0), .8, 1.1, 21, (.86, .93, 1))

# ---------------------------------------------------------------- cameras
CC = coll('Cameras', top)
def cam(name, loc, tgt, f, fstop=None, focus=None, res=(2400, 1600), up=0):
    cd = bpy.data.cameras.new(name); cd.lens, cd.clip_start, cd.clip_end = f, .005, 10
    ob = add(name, cd, CC); ob.location = loc; ob.rotation_euler = (V(tgt) - V(loc)).to_track_quat('-Z', 'Y').to_euler()
    if up: ob.rotation_euler = (0, 0, 0)
    if fstop: cd.dof.use_dof, cd.dof.aperture_fstop, cd.dof.focus_distance = True, fstop, (V(focus or tgt) - V(loc)).length
    ob['res'] = res; return ob
b1, b2 = W('B1:f34'), W('B2:f52')
h = cam('01_setup', (-.275, -1.010, .650), (.005, .160, .190), 36, 16, (.05, .10, .05), res=(2700, 1950))
cam('09_wiring', (-.150, -.760, .600), (.035, .075, .035), 42, 14, (.03, .06, .02), res=(2400, 1800))
cam('02_bench_top', (.055, .050, 1.02), (.055, .050, 0), 62, res=(2600, 1800), up=1)
cam('03_board1_channel', b1 + V((-.050, -.092, .072)), b1 + V((.000, .004, 0)), 62, 8, b1)
cam('04_board2_macro', b2 + V((-.042, -.070, .052)), b2 + V((.002, .002, .002)), 62, 7, b2)
cam('05_leonardo', (.052, -.110, .150), (.133, .036, .004), 56, 8, (.125, .02, .010))
cam('06_electrodes', (-.02, -.330, .360), (.262, .245, .110), 50, 9, (.27, .2, .10), res=(2100, 2100))
cam('07_power_module', (-.300, -.075, .165), (-.205, .052, .008), 58, 8, (-.225, .050, .02), res=(2100, 1500))
cam('10_forearm', (.035, -.045, .150), (.262, .205, .052), 50, 9, (.24, .18, .06), res=(2400, 1600))
cam('14_outer_arm', (.665, .015, .400), (.270, .245, .095), 52, 9, (.30, .22, .08), res=(2100, 2100))
cam('15_shoulder', (.95, .50, .50), (.315, .33, .175), 74, 11, (.335, .44, .22), res=(2100, 2100))
cam('16_triceps', (.66, .74, .02), (.30, .42, .125), 62, 11, (.29, .43, .115), res=(2100, 2100))
cam('08_boards_low', (-.165, -.265, .135), (.010, .000, .004), 46, 9, (-.02, -.03, .01))
for b in BM: q = BM[b].to_translation(); cam('1%s_%s_top' % (b[1], b), (q.x, q.y, .6), (q.x, q.y, 0), 116, res=(2600, 960), up=1)
sc.camera = h
sc.render.engine = 'CYCLES'; cy = sc.cycles
cy.samples, cy.use_adaptive_sampling, cy.adaptive_threshold, cy.use_denoising = 256, True, .015, True
cy.max_bounces, cy.transmission_bounces, cy.caustics_refractive = 10, 10, False
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .30
sc.render.resolution_x, sc.render.resolution_y = 2400, 1600
bpy.ops.outliner.orphans_purge(do_recursive=True)
print('SCENE objects', len(sc.objects), 'polygons', sum(len(o.data.polygons) for o in sc.objects if o.type == 'MESH'))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, 'models', 'emg_mouse.blend'), compress=True)
