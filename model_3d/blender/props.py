"""Arduino Leonardo, DC-DC module, laptop, bench, electrode pads, cables and the arm."""
from lib import *
from mathutils.bvhtree import BVHTree


def clear_mat():
    """Thin clear plastic: see-through with edge reflections (true refraction goes black in small nested walls)."""
    m = bpy.data.materials.new('clear plastic'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new
    o, mix, tr, gl, lw = N('ShaderNodeOutputMaterial'), N('ShaderNodeMixShader'), N('ShaderNodeBsdfTransparent'), N('ShaderNodeBsdfGlossy'), N('ShaderNodeLayerWeight')
    tr.inputs[0].default_value = (.90, .93, .94, 1); gl.inputs['Roughness'].default_value = .06; gl.inputs[0].default_value = (.95, .97, 1, 1); lw.inputs[0].default_value = .22
    nt.links.new(lw.outputs['Facing'], mix.inputs[0]); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(gl.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], o.inputs[0])
    m.diffuse_color = (.9, .93, .95, .3); return m


def image_mat(name, path, rough=0.35, coat=0.3, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(ROOT, 'textures', path)); t.image.pack()
    nt.links.new(t.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough; b.inputs['Coat Weight'].default_value = coat
    if emit:
        nt.links.new(t.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emit
        b.inputs['Base Color'].default_value = (0, 0, 0, 1)
    return m


def quad_uv(name, w, h, m):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(0, 0, 0), (w, 0, 0), (w, h, 0), (0, h, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): uv.data[i].uv = c
    me.materials.append(m)
    return me


LEO = {**{n: (18.8 + 2.54 * i, 50.8) for i, n in enumerate(['SCL', 'SDA', 'AREF', 'GND1', 'D13', 'D12', 'D11', 'D10', 'D9', 'D8'])},
       **{n: (45.72 + 2.54 * i, 50.8) for i, n in enumerate(['D7', 'D6', 'D5', 'D4', 'D3', 'D2', 'TX', 'RX'])},
       **{n: (27.94 + 2.54 * i, 2.54) for i, n in enumerate(['NC', 'IOREF', 'RST', '3V3', '5V', 'GND2', 'GND3', 'VIN'])},
       **{f'A{i}': (50.8 + 2.54 * i, 2.54) for i in range(6)}}
LEO_Z = 3.2 + 1.6                       # clear base + board, mm; header mouth is 8.5 mm above that


def leonardo(c, M, G):
    """68.6 x 53.4 mm board in its clear base. Local origin = lower-left corner of the board, USB on the left."""
    m = Mesh(); mm = MM
    edge = mat('FR4 edge', '#B7A66A', 0.6); hdr = mat('header black', '#131315', 0.5, bump=.05, bscale=2500); hole = mat('header hole', '#050505', 0.9)
    tin = G['tin']; blk = G['epoxy']; brass = mat('brass contact', '#B99A55', .3, 1.0)
    z = 3.2 * mm; t = z + 1.6 * mm
    m.box((0, 0, z), (68.6 * mm, 53.4 * mm, t - .02 * mm), edge)
    # headers
    for x0, n, y in ((18.8, 10, 50.8), (45.72, 8, 50.8), (27.94, 8, 2.54), (50.8, 6, 2.54)):
        xa, xb = (x0 - 1.27) * mm, (x0 + 2.54 * n - 1.27) * mm
        m.box((xa, (y - 1.25) * mm, t), (xb, (y + 1.25) * mm, t + 8.5 * mm), hdr, None, .12 * mm)
        for i in range(n):
            x = (x0 + 2.54 * i) * mm; q = .5 * mm; zt = t + 8.505 * mm
            m.box((x - q, y * mm - q, zt - .002 * mm), (x + q, y * mm + q, zt + .008 * mm), hole)
            for s in (-1, 1): m.box((x - .3 * mm, y * mm + s * .36 * mm - .06 * mm, zt), (x + .3 * mm, y * mm + s * .36 * mm + .06 * mm, zt + .012 * mm), brass)
    # MCU, regulator, small ICs
    mx, my = 43.5, 17.5
    m.box(((mx - 5) * mm, (my - 5) * mm, t + .1 * mm), ((mx + 5) * mm, (my + 5) * mm, t + 1.1 * mm), blk, None, .12 * mm)
    m.text('MEGA32U4-AU', 1.0 * mm, G['laser'], T(mx * mm, (my + 1) * mm, t + 1.12 * mm), 'narrow')
    for k in range(11):
        o = (k - 5) * .8
        for a in ((o - .16, 4.9, o + .16, 6.1), (o - .16, -6.1, o + .16, -4.9), (-6.1, o - .16, -4.9, o + .16), (4.9, o - .16, 6.1, o + .16)):
            m.box(((mx + a[0]) * mm, (my + a[1]) * mm, t + .02 * mm), ((mx + a[2]) * mm, (my + a[3]) * mm, t + .22 * mm), tin)
    m.box((16.2 * mm, 14 * mm, t + .1 * mm), (22.7 * mm, 17.5 * mm, t + 1.7 * mm), blk, None, .1 * mm)
    for x in (17.15, 19.45, 21.75): m.box(((x - .35) * mm, 12.2 * mm, t + .03 * mm), ((x + .35) * mm, 14.2 * mm, t + .3 * mm), tin)
    m.box((17.9 * mm, 17.3 * mm, t + .03 * mm), (21 * mm, 19.3 * mm, t + .3 * mm), tin)
    m.box((18 * mm, 24 * mm, t + .1 * mm), (21 * mm, 25.8 * mm, t + 1.1 * mm), blk, None, .08 * mm)
    tan = mat('MLCC tan', '#A98A63', .45); rng = random.Random(4)
    spots = [(25, 13), (27.5, 12), (24, 21), (33, 13.5), (52.6, 14), (53.8, 18), (52.6, 21), (55.5, 16), (48, 25.6), (39, 26), (30, 25), (26, 30), (14, 36), (17, 38), (56, 20), (57.4, 23), (35, 24.5), (23, 34), (60, 17)]
    for i, (x, y) in enumerate(spots):
        w, h, hh = ((1.6, .8, .75) if i % 3 else (3.2, 1.6, 1.4)); r = i % 2
        if r: w, h = h, w
        body = tan if i % 4 else blk
        m.box(((x - w / 2) * mm, (y - h / 2) * mm, t + .05 * mm), ((x + w / 2) * mm, (y + h / 2) * mm, t + hh * mm), body, None, .05 * mm)
        for s in (-1, 1):
            a = (x + s * w * .39, y) if not r else (x, y + s * h * .39); q = (w * .13, h * .52) if not r else (w * .52, h * .13)
            m.box(((a[0] - q[0]) * mm, (a[1] - q[1]) * mm, t + .03 * mm), ((a[0] + q[0]) * mm, (a[1] + q[1]) * mm, t + (hh + .02) * mm), tin, None, .03 * mm)
    m.box((47 * mm, 28 * mm, t + .1 * mm), (50.2 * mm, 30.5 * mm, t + .9 * mm), tin, None, .15 * mm)                     # crystal
    for y, col in ((27.4, None), (24.6, None), (21.8, None), (19, 'on')):                                       # LEDs
        g = mat('LED on', '#7CFF6A', .3, emit=('#5CFF45', 6)) if col else mat('LED off', '#E8E4C8', .25, coat=.5)
        m.box((14.2 * mm, (y - .5) * mm, t + .03 * mm), (16 * mm, (y + .5) * mm, t + .75 * mm), g, None, .08 * mm)
    # DC jack
    m.box((-1.8 * mm, 3.4 * mm, t), (3.2 * mm, 12.4 * mm, t + 10.9 * mm), hdr, None, .3 * mm)
    m.box((3.2 * mm, 3.4 * mm, t), (12.4 * mm, 12.4 * mm, t + 5.5 * mm), hdr, None, .3 * mm)
    m.lathe([(0, 4.5 * mm), (9.2 * mm, 4.5 * mm)], (3.2 * mm, 7.9 * mm, t + 6.2 * mm), (1, 0, 0), hdr, 40)
    m.lathe([(0, 3.1 * mm), (.02 * mm, 3.1 * mm)], (-1.82 * mm, 7.9 * mm, t + 6.2 * mm), (-1, 0, 0), hole, 32)
    # micro USB, reset button, ICSP pins
    m.box((-1.0 * mm, 32.5 * mm, t), (4.8 * mm, 40.2 * mm, t + 2.7 * mm), tin, None, .35 * mm)
    m.box((3 * mm, 46 * mm, t), (9.2 * mm, 52 * mm, t + 1.9 * mm), tin, None, .15 * mm)
    m.lathe([(0, 1.75 * mm), (1.1 * mm, 1.75 * mm), (1.3 * mm, 1.5 * mm)], (6.1 * mm, 49 * mm, t + 1.9 * mm), (0, 0, 1), mat('button', '#D9C9A2', .45), 32)
    m.box((62.4 * mm, 21 * mm, t), (67.4 * mm, 28.6 * mm, t + 2.5 * mm), hdr, None, .2 * mm)
    for i in range(2):
        for j in range(3): m.box(((63.3 + 2.54 * i) * mm, (21.95 + 2.54 * j) * mm, t + 2.4 * mm), ((63.95 + 2.54 * i) * mm, (22.6 + 2.54 * j) * mm, t + 8.4 * mm), brass, None, .08 * mm)
    add('Leonardo parts', m.build('Leonardo parts'), c, M)
    q = quad_uv('Leonardo art', 68.6 * mm, 53.4 * mm, image_mat('Leonardo art', 'leonardo_top.png', .32, .4)); add('Leonardo art', q, c, M @ T(0, 0, t))
    b = Mesh(); clear = clear_mat()
    b.box((-2.2 * mm, -2.2 * mm, .15 * mm), (70.8 * mm, 55.6 * mm, 2.4 * mm), clear, None, .6 * mm)
    for a in (((-2.2, -2.2), (70.8, -.3)), ((-2.2, 53.7), (70.8, 55.6)), ((68.9, -.2), (70.8, 53.6))): b.box((a[0][0] * mm, a[0][1] * mm, 2.45 * mm), (a[1][0] * mm, a[1][1] * mm, 6.6 * mm), clear, None, .4 * mm)
    add('Leonardo base', b.build('Leonardo base'), c, M)


def leo_pin(M, name):
    x, y = LEO[name]; return M @ V((x * MM, y * MM, (LEO_Z + 8.5) * MM))


def terminal(m, G, M, n=3, pitch=5.08):
    g = mat('terminal green', '#2F9E55', .4, coat=.15, bump=.04, bscale=1500); s = mat('screw steel', '#D8D8D6', .22, 1.0); h = mat('header hole', '#050505', .9); mm = MM
    w = n * pitch
    m.box((-w / 2 * mm, 0, 0), (w / 2 * mm, 8 * mm, 10 * mm), g, M, .25 * mm); m.box((-w / 2 * mm, 7.8 * mm, 0), (w / 2 * mm, 14 * mm, 7 * mm), g, M, .25 * mm)
    for i in range(n):
        x = (i - (n - 1) / 2) * pitch * mm
        m.lathe([(0, 1.95 * mm), (.05 * mm, 1.95 * mm)], M @ V((x, 4 * mm, 10 * mm)), M.to_3x3() @ V((0, 0, 1)), h, 28)
        m.lathe([(0, 1.7 * mm), (.12 * mm, 1.7 * mm), (.2 * mm, 1.55 * mm)], M @ V((x, 4 * mm, 10.03 * mm)), M.to_3x3() @ V((0, 0, 1)), s, 28)
        m.box((-1.6 * mm, -.22 * mm, 0), (1.6 * mm, .22 * mm, .03 * mm), h, M @ T(x, 4 * mm, 10.24 * mm) @ R(20 + 37 * i))
        m.box((x - 1.3 * mm, -.02 * mm, 1.6 * mm), (x + 1.3 * mm, .05 * mm, 4.6 * mm), h, M)


def dcdc(c, M, G):
    """CUI PQDE6W-Q24-D12-DIN, modelled from a photo of the real module (sizes estimated from that photo)."""
    m = Mesh(); mm = MM; blk = mat('DC-DC black', '#17171A', .55, bump=.12, bscale=1200); w = mat('white print', '#DADAD6', .5)
    m.box((-16 * mm, -38 * mm, 0), (16 * mm, 38 * mm, 12 * mm), blk, M, 1.6 * mm)
    m.box((-14.3 * mm, -14.5 * mm, 11.8 * mm), (14.3 * mm, 14.5 * mm, 22 * mm), blk, M, 1.2 * mm)
    top = M @ T(0, 0, 22.03 * mm)
    for s, y, z in (('-Vo | 0V | +Vo', 11, 1.5), ('PQDE6W-Q24-D12-DIN', 6.9, 1.75), ('CUI INC', 2.9, 2.6), ('IN   9-36VDC', -.6, 1.5), ('OUT  \u00b112VDC / \u00b1250mA', -3.4, 1.5), ('NC | GND | Vin', -10.6, 1.5)):
        m.text(s, z * mm, w, top @ T(0, y * mm, 0), 'reg')
    for y0, y1, col, s, ink in ((16, 24.5, '#35C9A5', 'output \u00b112V', '#10231F'), (-25, -15.5, '#E02B3F', 'INPUT', '#1A0A0C')):
        x = 11 if y0 > 0 else 7.5
        m.box((-x * mm, y0 * mm, 12 * mm), (x * mm, y1 * mm, 12.08 * mm), mat('label ' + s[:3], col, .25, coat=.6), M @ R(1.5 if y0 > 0 else 0))
        m.text(s, (2.9 if y0 > 0 else 3.2) * mm, mat('ink', '#151515', .5), M @ T(0, (y0 + y1) / 2 * mm, 12.12 * mm))
    terminal(m, G, M @ T(0, 41 * mm, 10 * mm) @ R(180)); terminal(m, G, M @ T(0, -41 * mm, 10 * mm))
    st = mat('screw steel', '#D8D8D6', .22, 1.0)
    for x, y in ((12.4, 31), (-12.4, -31)): m.lathe([(0, 2.2 * mm), (.8 * mm, 2.0 * mm), (1.2 * mm, 1.2 * mm)], M @ V((x * mm, y * mm, 12 * mm)), (0, 0, 1), st, 28)
    m.lathe([(0, 1.5 * mm), (2.4 * mm, 1.5 * mm), (3.3 * mm, 1.1 * mm), (3.7 * mm, .3 * mm)], M @ V((-12.6 * mm, 32 * mm, 12 * mm)), (0, 0, 1), mat('LED green', '#45E06A', .15, trans=.4, emit=('#3DFF66', 1.5)), 24)
    add('DC-DC module', m.build('DC-DC module'), c, None)


def laptop(c, M):
    m = Mesh(); mm = MM; body = mat('laptop body', '#26272B', .42, .5, bump=.05, bscale=3000); key = mat('laptop key', '#121214', .55); bez = mat('bezel', '#0A0A0C', .15, coat=.5)
    m.box((-155 * mm, -108 * mm, 1 * mm), (155 * mm, 108 * mm, 15 * mm), body, None, 2.5 * mm)
    for r in range(6):
        for k in range(14):
            x = -131 + k * 19.0 + (0, 3, 5, 8, 0, 0)[r]; y = 74 - r * 18.5
            if r == 5 and 3 <= k <= 8:
                if k == 3: m.box((x * mm, (y - 15) * mm, 14.9 * mm), ((x + 111) * mm, y * mm, 16 * mm), key, None, .8 * mm)
                continue
            if x + 16 > 146: continue
            m.box((x * mm, (y - 15) * mm, 14.9 * mm), ((x + 16) * mm, y * mm, 16 * mm), key, None, .8 * mm)
    m.box((-52 * mm, -100 * mm, 15 * mm), (52 * mm, -40 * mm, 15.08 * mm), mat('trackpad', '#2E2F34', .3, .3), None, .02 * mm)
    L = T(0, 108 * mm, 14 * mm) @ R(18, 'X')
    m.box((-155 * mm, 0, 0), (155 * mm, 6 * mm, 205 * mm), body, L, 2 * mm); m.box((-153 * mm, -.4 * mm, 4 * mm), (153 * mm, .5 * mm, 203 * mm), bez, L)
    add('Laptop', m.build('Laptop'), c, M)
    add('Laptop screen', quad_uv('Laptop screen', 292 * mm, 182.5 * mm, image_mat('screen', 'screen.png', .2, .3, 1.1)), c, M @ L @ T(-146 * mm, -.5 * mm, 13 * mm) @ R(90, 'X'))


def bench(c):
    """Pale laminate worktop with fine speckle, faint wear and soft reflections."""
    m = bpy.data.materials.new('lab bench'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; N = nt.nodes.new
    tc = N('ShaderNodeTexCoord'); n1, n2, n3 = N('ShaderNodeTexNoise'), N('ShaderNodeTexNoise'), N('ShaderNodeTexNoise')
    for n, s, d in ((n1, 900, 3), (n2, 5, 6), (n3, 2600, 2)):
        n.inputs['Scale'].default_value = s; n.inputs['Detail'].default_value = d; nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    r = N('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .30; r.color_ramp.elements[1].position = .62
    r.color_ramp.elements[0].color = (*srgb('#B4B4B2'), 1); r.color_ramp.elements[1].color = (*srgb('#C6C6C3'), 1)
    nt.links.new(n1.outputs[0], r.inputs[0])
    mr = N('ShaderNodeMapRange'); mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = .3, .7; mr.inputs['To Min'].default_value, mr.inputs['To Max'].default_value = .30, .46
    nt.links.new(n2.outputs[0], mr.inputs['Value']); nt.links.new(mr.outputs[0], b.inputs['Roughness'])
    bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = .12; bp.inputs['Distance'].default_value = .0001
    nt.links.new(n3.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal']); nt.links.new(r.outputs[0], b.inputs['Base Color'])
    me = Mesh(); me.box((-1.0, -.62, -.025), (1.0, .285, 0), m, None, .003); add('Bench', me.build('Bench'), c)


def room(c):
    """Plain painted wall and vinyl floor, far enough back to fall out of focus."""
    m = Mesh(); m.box((-3, 1.75, -.74), (3, 1.80, 2.2), mat('wall paint', '#C9CCCC', .8, bump=.15, bscale=300, var=.015, vscale=3))
    m.box((-3, -2.5, -.76), (3, 1.8, -.74), mat('vinyl floor', '#8B8F92', .45, var=.05, vscale=12)); m.box((-3, 1.735, -.74), (3, 1.75, -.63), mat('skirting', '#E6E6E3', .5))
    add('Room', m.build('Room'), c)


# ------------------------------------------------------------------ cables
def cable(m, pts, r, mt, n=14, seg=12): m.tube(spline(pts, n), r, mt, seg)


def resample(P, step):
    out = [P[0]]
    for a, b in zip(P, P[1:]):
        k = max(1, int((b - a).length / step)); out += [a.lerp(b, i / k) for i in range(1, k + 1)]
    return out


def twisted(m, pts, r, mats, pitch=16 * MM, ends=None, rad=9 * MM):
    """Two leads twisted round a common path, untwisting at both ends to reach `ends` = ((a0, a1), (b0, b1))."""
    P = resample(fillet(pts, rad, 10), 1.1 * MM); n = len(P); s = [0.0]
    for a, b in zip(P, P[1:]): s.append(s[-1] + (b - a).length)
    L = s[-1]
    for k in (0, 1):
        out = []
        for i, p in enumerate(P):
            t = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized(); u = t.cross(V((0, 0, 1))); u = u.normalized() if u.length > .1 else V((1, 0, 0)); v = u.cross(t)
            a = 2 * math.pi * s[i] / pitch + math.pi * k
            q = p + (u * math.cos(a) + v * (math.sin(a) + 1.0)) * r * 1.05
            f = min(1, s[i] / (16 * MM)) * min(1, (L - s[i]) / (16 * MM)); f = f * f * (3 - 2 * f)
            tgt = ends[0][k] if s[i] < L / 2 else ends[1][k]; ref = P[0] if s[i] < L / 2 else P[-1]
            out.append(q * f + (p + (tgt - ref)) * (1 - f))
        out[0], out[-1] = V(ends[0][k]), V(ends[1][k])
        m.tube(out, r, mats[k], 10)


# ------------------------------------------------------------------ arm
def skin_mat():
    m = bpy.data.materials.new('skin'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; N = nt.nodes.new; I = b.inputs
    tc = N('ShaderNodeTexCoord')
    def noise_(s, d=5):
        n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = s; n.inputs['Detail'].default_value = d; nt.links.new(tc.outputs['Object'], n.inputs['Vector']); return n
    a, f, g = noise_(14), noise_(160, 3), noise_(700, 2)
    r = N('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position, e[1].position = .34, .68; e[0].color = (*srgb('#C08C6E'), 1); e[1].color = (*srgb('#CB9A7B'), 1)
    nt.links.new(a.outputs[0], r.inputs[0])
    r2 = N('ShaderNodeValToRGB'); e = r2.color_ramp.elements; e[0].position, e[1].position = .35, .6; e[0].color = (.93, .88, .86, 1); e[1].color = (1, 1, 1, 1)
    nt.links.new(f.outputs[0], r2.inputs[0])
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = .7
    nt.links.new(r.outputs[0], mx.inputs[6]); nt.links.new(r2.outputs[0], mx.inputs[7]); last = mx.outputs[2]
    for name, col, amt in (('lips', '#A9604F', .5), ('scalp', '#1C1410', .92)):
        at = N('ShaderNodeAttribute'); at.attribute_name = name; ml = N('ShaderNodeMath'); ml.operation = 'MULTIPLY'; ml.inputs[1].default_value = amt; nt.links.new(at.outputs['Fac'], ml.inputs[0])
        mm = N('ShaderNodeMix'); mm.data_type = 'RGBA'; nt.links.new(ml.outputs[0], mm.inputs[0]); nt.links.new(last, mm.inputs[6]); mm.inputs[7].default_value = (*srgb(col), 1); last = mm.outputs[2]
    nt.links.new(last, I['Base Color'])
    vo = N('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 1100; vo.feature = 'DISTANCE_TO_EDGE'; nt.links.new(tc.outputs['Object'], vo.inputs['Vector'])
    ad = N('ShaderNodeMath'); ad.operation = 'ADD'; nt.links.new(vo.outputs[0], ad.inputs[0]); nt.links.new(g.outputs[0], ad.inputs[1])
    bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = .30; bp.inputs['Distance'].default_value = .00018; nt.links.new(ad.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs[0], I['Normal'])
    I['Roughness'].default_value = .47; I['Subsurface Weight'].default_value = .22; I['Subsurface Radius'].default_value = (1.0, .35, .18); I['Subsurface Scale'].default_value = .004
    I['Coat Weight'].default_value = .06; I['Coat Roughness'].default_value = .35
    return m


