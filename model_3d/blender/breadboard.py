"""BusBoard BB830 breadboard and every part on it, placed at the printed holes."""
from lib import *

ROWY = {'TG': -0.5, 'TV': 0.5, **{r: 3 + i for i, r in enumerate('abcde')}, **{r: 10 + i for i, r in enumerate('fghij')}, 'BM': 16.5, 'BG': 17.5}
HX, HY, TH = 32.5 * U, 10.75 * U, 9.3 * MM
RAIL = [c for c in range(4, 63) if c not in (57, 51, 45, 39, 33, 27, 21, 15, 9)]


def split(h):
    r = h.rstrip('0123456789')
    return r, int(h[len(r):])


def xy(h):
    r, c = split(h)
    return V(((32 - c) * U, (8.5 - ROWY[r]) * U, 0))


def mats():
    G = {}
    G['abs'] = mat('ABS white', '#ECE9E1', 0.42, sss=0.12, sssr=(2.0, 1.7, 1.3), bump=0.05, bscale=2500, var=0.012, vscale=60, rvar=0.06)
    G['seam'] = mat('ABS seam', '#A9A69D', 0.6)
    G['deep'] = mat('hole depth', '#2E2A24', 0.8)
    G['clip'] = mat('contact clip', '#5B574F', 0.4, 1.0)
    G['red'] = mat('print red', '#D21F2B', 0.5); G['blk'] = mat('print black', '#17171B', 0.5)
    G['epoxy'] = mat('IC epoxy', '#1B1B1D', 0.62, bump=0.35, bscale=9000, rvar=0.08)
    G['dimple'] = mat('IC dimple', '#121213', 0.3)
    G['laser'] = mat('IC laser mark', '#6E6D6A', 0.75)
    G['tin'] = mat('tinned leg', '#C9C8C4', 0.28, 1.0, rvar=0.1, vscale=2000)
    G['lead'] = mat('component lead', '#BEBCB8', 0.24, 1.0, rvar=0.08, vscale=2500)
    G['r_blue'] = mat('resistor blue', '#2F8FD6', 0.28, coat=0.5, bump=0.08, bscale=3000, var=0.05, vscale=900)
    G['r_teal'] = mat('resistor teal', '#4DBDB6', 0.28, coat=0.5, bump=0.08, bscale=3000, var=0.05, vscale=900)
    G['r_tan'] = mat('resistor tan', '#DDB48A', 0.32, coat=0.45, bump=0.08, bscale=3000, var=0.05, vscale=900)
    G['c_yel'] = mat('cap yellow', '#D9942B', 0.3, coat=0.5, bump=0.12, bscale=1800, var=0.06, vscale=700, sss=0.08, sssr=(1, .5, .2))
    G['c_blue'] = mat('cap blue', '#1E86DB', 0.26, coat=0.6, bump=0.1, bscale=1800, var=0.05, vscale=700)
    G['c_txt'] = mat('cap print', '#6B3B12', 0.6)
    G['sleeve'] = mat('electrolytic sleeve', '#15161C', 0.2, coat=0.7, bump=0.05, bscale=900)
    G['stripe'] = mat('electrolytic stripe', '#B9BAC0', 0.3)
    G['alu'] = mat('aluminium', '#D5D6D8', 0.35, 1.0, rvar=0.08, vscale=1500)
    G['glass'] = mat('diode glass', (0.62, 0.13, 0.05), 0.04, trans=0.75, coat=0.5)
    G['slug'] = mat('diode slug', '#7A2D1C', 0.35, 0.8)
    for k, c in {'black': '#141210', 'brown': '#5A2A12', 'red': '#B5201C', 'orange': '#E8641B', 'yellow': '#E6C32A', 'green': '#1E7D3A',
                 'blue': '#1F3FA8', 'violet': '#6A3A8E', 'grey': '#777777', 'white': '#F2F2EE', 'gold': '#B9893A'}.items():
        G['b_' + k] = mat('band ' + k, c, 0.35, 0.7 if k == 'gold' else 0.0, coat=0.4)
    for k, c in {'+12V': '#C9151B', '-12V': '#0F55C0', 'GND': '#121214', 'signal': '#0A7A41', 'CM': '#5E2272', 'DRL': '#EA5A1C',
                 'pink': '#EE9AA6', 'yellow': '#F2C40F', 'red': '#CE161C', 'green': '#0A7A41', 'blue': '#0F55C0', 'white': '#E9E7E0'}.items():
        G['w_' + k] = mat('PVC ' + k, c, 0.36, coat=0.25, bump=0.06, bscale=1200, var=0.03, vscale=250, rvar=0.05)
    return G


def blank(G):
    """The bare board: moulded body with real chamfered hole pockets, printed stripes, numbers and letters."""
    m = Mesh()
    holes = [((32 - c) * U, (8.5 - ROWY[r]) * U) for r in 'abcdefghij' for c in range(1, 64)]
    holes += [((32 - c) * U, (8.5 - ROWY[r]) * U) for r in ('TG', 'TV', 'BM', 'BG') for c in RAIL]
    a, s, dp = 0.66 * MM, 0.48 * MM, 3.2 * MM            # chamfer mouth, square hole, visible depth
    hs = {(round(x, 6), round(y, 6)) for x, y in holes}
    xs = sorted({-HX + 0.6 * MM, HX - 0.6 * MM} | {round(x, 6) + e for x, _ in hs for e in (-a, a)})
    ys = sorted({-HY + 0.6 * MM, HY - 0.6 * MM} | {round(y, 6) + e for _, y in hs for e in (-a, a)} | {-0.62 * U, 0.62 * U})
    cx = {(i): round((xs[i] + xs[i + 1]) / 2, 6) for i in range(len(xs) - 1)}
    vs, fs, vid = [], [], {}

    def vert(x, y, z):
        k = (round(x, 7), round(y, 7), round(z, 7))
        if k not in vid: vid[k] = len(vs); vs.append((x, y, z))
        return vid[k]
    dv, df, cv, cf = [], [], [], []
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            x0, x1, y0, y1 = xs[i], xs[i + 1], ys[j], ys[j + 1]
            c = (round((x0 + x1) / 2, 6), round((y0 + y1) / 2, 6))
            if abs(x1 - x0 - 2 * a) < 1e-6 and abs(y1 - y0 - 2 * a) < 1e-6 and c in hs:
                q = lambda e, z: [vert(c[0] + sx * e, c[1] + sy * e, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                r0, r1, r2 = q(a, 0), q(s, -0.38 * MM), q(s, -1.1 * MM)
                for A, B in ((r0, r1), (r1, r2)):
                    for k in range(4): fs.append((A[k], A[(k + 1) % 4], B[(k + 1) % 4], B[k]))
                n = len(dv)
                for z in (-1.1 * MM, -dp):
                    dv += [(c[0] + sx * s, c[1] + sy * s, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                df += [(n + k, n + (k + 1) % 4, n + 4 + (k + 1) % 4, n + 4 + k) for k in range(4)]
                nc = len(cv)
                cv += [(c[0] + sx * s, c[1] + sy * s, -dp) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                cf.append((nc, nc + 1, nc + 2, nc + 3))
                continue
            if abs(c[1]) < 0.6 * U:
                continue                                     # centre channel, built below
            fs.append((vert(x0, y0, 0), vert(x1, y0, 0), vert(x1, y1, 0), vert(x0, y1, 0)))
    g, gd = 0.62 * U, -3.0 * MM
    X0, X1, Y0, Y1 = xs[0], xs[-1], ys[0], ys[-1]
    n = len(vs)
    vs += [(-HX, -g, 0), (HX, -g, 0), (-HX, -g, gd), (HX, -g, gd), (-HX, g, gd), (HX, g, gd), (-HX, g, 0), (HX, g, 0)]
    fs += [(n, n + 1, n + 3, n + 2)[::-1], (n + 2, n + 3, n + 5, n + 4), (n + 4, n + 5, n + 7, n + 6)]
    for sx in (-1, 1):                                        # channel is open at both ends of the board
        k = len(vs); vs += [(sx * HX, -g, gd), (sx * HX, g, gd), (sx * HX, g, -TH), (sx * HX, -g, -TH)]; fs.append((k, k + 1, k + 2, k + 3))
    e = 0.6 * MM
    rings = [(0, 0)] + [(e * math.sin(t), -e * (1 - math.cos(t))) for t in (math.pi / 8 * k for k in range(1, 5))] + [(e, -TH)]
    for (ax, ay), (bx, by), ca, cb in (((X0, Y0), (X1, Y0), 1, 1), ((X1, Y0), (X1, -g), 1, 0), ((X1, g), (X1, Y1), 0, 1),
                                       ((X1, Y1), (X0, Y1), 1, 1), ((X0, Y1), (X0, g), 1, 0), ((X0, -g), (X0, Y0), 0, 1)):
        nx, ny = (by - ay), -(bx - ax); L = math.hypot(nx, ny); nx /= L; ny /= L
        n = len(vs)
        for o, z in rings:
            tx, ty = (bx - ax) / L * o, (by - ay) / L * o
            vs += [(ax + nx * o - tx * ca, ay + ny * o - ty * ca, z), (bx + nx * o + tx * cb, by + ny * o + ty * cb, z)]
        for k in range(len(rings) - 1):
            fs.append((n + 2 * k, n + 2 * k + 2, n + 2 * k + 3, n + 2 * k + 1))
    m.raw(vs, fs, G['abs'])
    m.raw(dv, df, G['deep']); m.raw(cv, cf, G['clip'])
    z = 0.03 * MM
    for y in (1.75, 15.25):                                   # seams where the snap-on rail strips meet the body
        yy = (8.5 - y) * U
        m.box((-HX + .1 * MM, yy - .09 * MM, -.2 * MM), (HX - .1 * MM, yy + .09 * MM, z * .5), G['seam'])
    for y, k in ((-1.35, 'red'), (1.35, 'blk'), (15.65, 'red'), (18.35, 'blk')):
        yy = (8.5 - y) * U
        m.box((-HX + 5.2 * MM, yy - .24 * MM, 0), (HX - 5.2 * MM, yy + .24 * MM, z), G[k])
    zz = T(0, 0, 0.04 * MM)
    for x in (-HX + 2.8 * MM, HX - 2.8 * MM):
        for y, t, k in ((-0.9, '+', 'red'), (1.0, '\u2013', 'blk'), (16.0, '+', 'red'), (18.0, '\u2013', 'blk')):
            m.text(t, 4.2 * MM, G[k], zz @ T(x, (8.5 - y) * U, 0), 'reg')
    for r in 'abcdefghij':                                    # row letters are printed at the column-1 end only
        m.text(r.upper(), 2.15 * MM, G['blk'], zz @ T(HX - 1.75 * MM, (8.5 - ROWY[r]) * U, 0), 'reg')
    for c in list(range(60, 0, -5)) + [1]:
        for y in (2.2, 14.85):
            m.text(str(c), 2.1 * MM, G['blk'], zz @ T((32 - c) * U, (8.5 - y) * U, 0))
    m.text('BusBoard.com', 2.0 * MM, G['blk'], zz @ T(-HX + 1.2 * MM, 3.5 * U, 0) @ R(-90))
    m.text('BB830', 2.0 * MM, G['blk'], zz @ T(-HX + 1.2 * MM, -3.5 * U, 0) @ R(-90))
    return m.build('BB830')


BAND5 = {'220k': 'red red black orange brown', '120k': 'brown red black orange brown', '9.1k': 'white brown black brown brown',
         '4.7M': 'yellow violet black yellow brown', '15k': 'brown green black red brown', '33k': 'orange orange black red brown',
         '10R': 'brown black black gold brown', '10M': 'brown black black green brown'}
BAND4 = {'10k': 'brown black orange gold', '100k': 'brown black yellow gold'}


class Tidy(random.Random):
    """Same generator with the spread pulled in to 30 %, so parts stand straight but not machine perfect."""
    def uniform(self, a, b):
        m = (a + b) / 2
        return m + (super().uniform(a, b) - m) * 0.3


class Populate:
    """Puts parts on one board. `style` sets how high the jumpers arch: his boards differ (B2 loopy, B3 and B4 neat)."""
    def __init__(self, G, style, seed, metalfilm):
        self.G, self.style, self.mf = G, style, metalfilm
        self.rng = Tidy(seed) if style == 'tidy' else random.Random(seed)
        self.m = {k: Mesh() for k in ('chips', 'resistors', 'capacitors', 'diodes', 'jumpers')}

    def leadpath(self, m, a, b, z=-3 * MM, r=0.27 * MM):
        """Bare lead from hole a up to point b with a soft bend."""
        a = V((a.x, a.y, 0)); b = V(b)
        mid = V((a.x, a.y, max(b.z * 0.75, 0.6 * MM)))
        m.tube(spline([a + V((0, 0, z)), a, mid.lerp(b, 0.12), b], 7), r, self.G['lead'], 8)

    def resistor(self, p):
        G, rng, m = self.G, self.rng, self.m['resistors']
        a, b = xy(p['h1']), xy(p['h2'])
        val = p['val'].split()[0]
        four = val in BAND4
        body = G['r_tan'] if four else G['r_blue' if (self.mf == 'blue' or val in ('10R', '33k')) else 'r_teal']
        big = val == '9.1k' and self.mf in ('blue', 'mix')
        if big: body = G['r_blue']
        L, r = ((9.0, 1.55) if big else (6.3, 1.15) if four else (6.0, 1.05))
        L, r = L * MM, r * MM
        bands = (BAND4 if four else BAND5)[val].split()
        pos = (0.16, 0.36, 0.54, 0.84) if four else (0.13, 0.32, 0.47, 0.62, 0.87)
        bw = 0.045 if big else 0.055
        prof = [(0, 0.35), (0.015, 0.7), (0.05, 0.95), (0.12, 1.0), (0.2, 0.98), (0.27, 0.84), (0.33, 0.82)]
        prof = prof + [(1 - t, q) for t, q in reversed(prof)]
        ts = sorted({t for t, _ in prof} | {f + e for f in pos for e in (-bw, bw)})
        def rad(t):
            for (t0, r0), (t1, r1) in zip(prof, prof[1:]):
                if t0 <= t <= t1: return r0 + (r1 - r0) * (t - t0) / (t1 - t0)
        pr = [(t * L, rad(t) * r) for t in ts]
        def pick(t):
            for f, c in zip(pos, bands):
                if abs(t / L - f) < bw: return G['b_' + c]
            return body
        if p['mount'] == 'up' :
            d = V((b.x - a.x, b.y - a.y, 0)); span = d.length; d.normalize()
            side = V((-d.y, d.x, 0)) * rng.uniform(-0.2, 0.2)
            tilt = V((0, 0, 1)) + d * rng.uniform(-0.2, 0.12) + side
            tilt.normalize()
            c0 = V((a.x, a.y, 0.9 * MM)); c1 = c0 + tilt * L
            m.lathe(pr, c0, tilt, body, 26, pick)
            m.tube([V((a.x, a.y, -3 * MM)), V((a.x, a.y, 0.2 * MM)), c0 + tilt * 0.1 * MM], 0.27 * MM, G['lead'], 8)
            top = c1 + tilt * rng.uniform(1.0, 2.0) * MM
            apex = top + (V((b.x, b.y, top.z)) - top) * 0.45 + V((0, 0, rng.uniform(0.6, 1.6) * MM))
            m.tube(spline([c1 - tilt * .1 * MM, top, apex, V((b.x, b.y, 0)) + V((top.x - b.x, top.y - b.y, 0)) * -0.05 + V((0, 0, 4.5 * MM)),
                           V((b.x, b.y, 0.2 * MM)), V((b.x, b.y, -3 * MM))], 9), 0.27 * MM, G['lead'], 8)
        else:
            d = (b - a).normalized(); n = V((-d.y, d.x, 0))
            mid = (a + b) / 2 + n * rng.uniform(-0.3, 0.3) * MM + d * rng.uniform(-0.8, 0.8) * MM
            zc = r + rng.uniform(0.3, 1.2) * MM
            if p['h1'][0] in 'de' and p['h2'][0] in 'fg' or p['h1'][0] in 'g' and p['h2'][0] in 'd': zc += 0.4 * MM
            dz = V((0, 0, rng.uniform(-.06, .06)))
            ax = (d + dz + n * rng.uniform(-.05, .05)).normalized()
            c0 = V((mid.x, mid.y, zc)) - ax * L / 2; c1 = c0 + ax * L
            m.lathe(pr, c0, ax, body, 26, pick)
            for h, c, s in ((a, c0, -1), (b, c1, 1)):
                out = c + ax * s * 1.0 * MM
                arch = V((h.x, h.y, 0)) + (out - V((h.x, h.y, 0))) * 0.35; arch.z = max(zc * 1.05, 1.0 * MM)
                m.tube(spline([c - ax * s * .2 * MM, out, arch, V((h.x, h.y, 0.1 * MM)), V((h.x, h.y, -3 * MM))], 8), 0.27 * MM, G['lead'], 8)

    def cap(self, p):
        G, rng, m = self.G, self.rng, self.m['capacitors']
        a, b = xy(p['h1']), xy(p['h2'])
        val = p['val']
        pairs = [(a, b)]
        blue = val.startswith(('1u', '10p'))
        n2 = 2 if val.startswith('2 x') else 1
        d = V((b.x - a.x, b.y - a.y, 0)); span = d.length; d.normalize(); n = V((-d.y, d.x, 0))
        for k in range(n2):
            off = n * ((k - .5) * 2.7 * MM if n2 == 2 else 0)
            lean = rng.uniform(-0.45, 0.45) if n2 == 1 else (k - .5) * 1.1
            up = (V((0, 0, 1)) + n * lean + d * rng.uniform(-.18, .18)).normalized()
            Y = up.cross(d).normalized(); X = Y.cross(up).normalized()
            if val.startswith('1u'): ex, ey, ez, pw = 2.35, 1.25, 1.75, 3.0
            elif blue: ex, ey, ez, pw = 1.35, 0.95, 1.9, 2.2
            else: ex, ey, ez, pw = 2.0, 1.25, 1.65, 2.7
            ex, ey, ez = ex * MM, ey * MM, ez * MM
            lift = rng.uniform(0.9, 2.2) * MM + (1.2 * MM if blue and not val.startswith('1u') else 0)
            base = V(((a.x + b.x) / 2, (a.y + b.y) / 2, 0)) + off * 0.55
            c = base + up * (lift + ez)
            m.blob(c, ex, ey, ez, G['c_blue' if blue else 'c_yel'], X, Y, up, pw)
            w = min(ex * 0.62, 1.27 * MM)
            for h, s in ((a, -1), (b, 1)):
                foot = V((h.x, h.y, 0)) + off * (0.10 if n2 == 2 else 0)
                att = c - up * ez * 0.72 + X * s * w
                m.lathe([(0, .52 * MM), (.9 * MM, .3 * MM)], att - up * ez * .1, -up, G['c_blue' if blue else 'c_yel'], 12)
                knee = att - up * (ez * .28 + lift * .45)
                m.tube(spline([att, knee, V((foot.x, foot.y, 0.4 * MM)), V((foot.x, foot.y, -3 * MM))], 7), 0.25 * MM, G['lead'], 8)
            code = {'100n': '104', '2.2n': '222', '1n': '102', '47n': '473', '10n': '103', '2': '101'}.get(val.split()[0])
            if code and not blue:
                yy = Y if Y.y < 0 or (abs(Y.y) < .2 and Y.z > 0) else -Y
                xx = up.cross(yy).normalized() * 1.0
                M = Matrix((( *xx, 0), (*up, 0), (*yy, 0), (0, 0, 0, 1))).transposed()
                M.translation = c + yy * (ey * 1.005)
                m.text(code, 1.25 * MM, G['c_txt'], M, 'reg')

    def electrolytic(self, p):
        G, rng, m = self.G, self.rng, self.m['capacitors']
        a, b = xy(p['h1']), xy(p['h2'])
        mid = (a + b) / 2
        d = (b - a).normalized()
        ax = (V((0, 0, 1)) + d.orthogonal().normalized() * (0.02 if self.style == 'tidy' else rng.uniform(.15, .4)) + d * rng.uniform(-.2, .2)).normalized()
        c = V((mid.x, mid.y, 2.4 * MM)); Lc, r = 11 * MM, 2.5 * MM
        q = V((0, 0, 1)).rotation_difference(ax)
        prof = [(0, r * .86), (.25 * MM, r), (1.6 * MM, r), (2.0 * MM, r * .9), (2.4 * MM, r), (Lc - .5 * MM, r), (Lc - .1 * MM, r * .93), (Lc, r * .82)]
        n = len(m.f); m.lathe(prof, c, ax, G['sleeve'], 40)
        m.lathe([(0, r * .80), (.02 * MM, r * .80)], c + ax * (Lc + .01 * MM), ax, G['alu'], 40)
        M = q.to_matrix().to_4x4(); M.translation = c + ax * (Lc + .05 * MM)
        for t in (0, 60, 120): m.box((-r * .7, -.05 * MM, 0), (r * .7, .05 * MM, .02 * MM), G['b_grey'], M @ R(t))
        M2 = q.to_matrix().to_4x4(); M2.translation = c
        ang = math.atan2(d.y, d.x)
        vs, fs = [], []
        for i in range(9):
            t = ang + (i - 4) * .1
            for z in (2.6 * MM, Lc - .6 * MM): vs.append((r * 1.006 * math.cos(t), r * 1.006 * math.sin(t), z))
        for i in range(8): fs.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
        m.raw(vs, fs, G['stripe'], True, M2)
        for h, s in ((a, -1), (b, 1)):
            self.leadpath(m, h, c + q @ (d * s * 1.0 * MM), r=.28 * MM)

    def diode(self, p):
        G, rng, m = self.G, self.rng, self.m['diodes']
        a, b = xy(p['h1']), xy(p['h2'])
        d = (V((b.x, b.y, 0)) - V((a.x, a.y, 0))).normalized()
        n = V((-d.y, d.x, 0)) * rng.choice((-1, 1))
        ax = (V((0, 0, 1)) + n * (rng.uniform(-.1, .1) if self.style == 'tidy' else rng.uniform(.3, .7))).normalized()
        c0 = V((a.x, a.y, 1.6 * MM)); L, r = 3.8 * MM, .88 * MM
        prof = [(0, .4 * r), (.12 * MM, .8 * r), (.35 * MM, r), (L - .35 * MM, r), (L - .12 * MM, .8 * r), (L, .4 * r)]
        m.lathe(prof, c0, ax, G['glass'], 24)
        m.lathe([(0, r * .55), (L * .42, r * .55)], c0 + ax * .25 * MM, ax, G['slug'], 14)
        m.lathe([(0, r * .55), (L * .42, r * .55)], c0 + ax * (L * .58 - .25 * MM), ax, G['slug'], 14)
        m.lathe([(0, r * 1.02), (.55 * MM, r * 1.02)], c0 + ax * .45 * MM, ax, G['b_black'], 24)
        m.tube([V((a.x, a.y, -3 * MM)), V((a.x, a.y, .3 * MM)), c0 + ax * .2 * MM], .25 * MM, G['lead'], 8)
        top = c0 + ax * (L + 1.0 * MM)
        m.tube(spline([c0 + ax * (L - .1 * MM), top, (top + V((b.x, b.y, top.z))) / 2 + V((0, 0, .7 * MM)), V((b.x, b.y, 3 * MM)), V((b.x, b.y, -3 * MM))], 8), .25 * MM, G['lead'], 8)

    def chip(self, c):
        G, m = self.G, self.m['chips']
        P = {int(k): xy(h) for k, h in c['pins'].items()}
        n = len(P)
        cen = sum((P[k] for k in P), V()) / n
        X = (P[2] - P[1]).normalized(); Y = (P[n] - P[1]).normalized()      # pin 1 bottom-left in chip frame
        M = Matrix(((X.x, Y.x, 0, cen.x), (X.y, Y.y, 0, cen.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        if M.determinant() < 0: raise ValueError(c['ref'] + ' is mirrored')
        L = (19.3 if n == 14 else 9.6) * MM; W = 6.35 * MM
        z0, zm, z1 = 1.0 * MM, 2.55 * MM, 4.35 * MM
        bm = bmesh.new()
        ins = .28 * MM
        lv = [[bm.verts.new((sx * (L / 2 - i), sy * (W / 2 - i), z)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z, i in ((z0, ins), (zm, 0), (z1, ins))]
        bm.faces.new(lv[0][::-1]); bm.faces.new(lv[2])
        for A, B in zip(lv, lv[1:]):
            for k in range(4): bm.faces.new((A[k], A[(k + 1) % 4], B[(k + 1) % 4], B[k]))
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=.14 * MM, segments=2, profile=.5, affect='EDGES')
        bm.verts.index_update()
        m.raw([v.co[:] for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces], G['epoxy'], False, M)
        bm.free()
        e = .012 * MM
        r = .95 * MM                                                     # end notch, drawn as a recessed half disc
        hv = [(-L / 2 + ins + .02 * MM, 0, z1 + e)] + [(-L / 2 + ins + .02 * MM + r * math.cos(t), r * math.sin(t), z1 + e) for t in (math.pi * (k / 14 - .5) for k in range(15))]
        m.raw(hv, [(0, k, k + 1) for k in range(1, 15)], G['dimple'], False, M)
        px, py = -L / 2 + 1.55 * MM, -W / 2 + 1.35 * MM
        m.raw([(px + .6 * MM * math.cos(2 * math.pi * k / 24), py + .6 * MM * math.sin(2 * math.pi * k / 24), z1 + e) for k in range(24)], [tuple(range(24))], G['dimple'], False, M)
        top = M @ T(0, 0, z1 + .015 * MM)
        if n == 8:
            m.text('INA129P', 1.35 * MM, G['laser'], top @ T(.5 * MM, .15 * MM, 0), 'narrow')
            m.text('57AR7VM', 1.2 * MM, G['laser'], top @ T(.5 * MM, -1.45 * MM, 0), 'narrow')
        else:
            m.text('TL084CN', 1.65 * MM, G['laser'], top @ T(0, .85 * MM, 0), 'narrow')
            m.text('54A121K', 1.5 * MM, G['laser'], top @ T(0, -1.0 * MM, 0), 'narrow')
        Mi = M.inverted()
        for k, h in P.items():
            q = Mi @ V((h.x, h.y, 0)); s = 1 if q.y > 0 else -1
            w, t = .72 * MM, .25 * MM
            yb = s * (W / 2 - .3 * MM); yo = q.y
            for x0, x1, ya, yb2, za, zb in ((q.x - w, q.x + w, yb, yo + s * t / 2, zm - t / 2, zm + t / 2),
                                            (q.x - w, q.x + w, yo - t / 2, yo + t / 2, 1.0 * MM, zm + t / 2 - .02 * MM),
                                            (q.x - .23 * MM, q.x + .23 * MM, yo - t / 2, yo + t / 2, -3 * MM, 1.05 * MM)):
                m.box((x0, min(ya, yb2), za), (x1, max(ya, yb2), zb), G['tin'], M, 0 if zb < 1.2 * MM else .06 * MM)

    def jumper(self, a, b, cls, style='flat', arch=None):
        G, rng, m = self.G, self.rng, self.m['jumpers']
        A, B = xy(a), xy(b)
        d = V((B.x - A.x, B.y - A.y, 0)); L = d.length; d.normalize(); n = V((-d.y, d.x, 0))
        r = .78 * MM
        lo = r + .15 * MM
        if arch is None:
            f = {'tidy': 0, 'neat': rng.uniform(0, .12), 'mixed': rng.choice((0, .05, .1, .3, .45)), 'loopy': rng.uniform(.22, .55)}[self.style]
            if style == 'flex': f = max(f, .2)
            arch = lo + min(L * f, 13 * MM)
        bow = n * rng.uniform(-1, 1) * min(L * .05, 1.0 * MM) * (1 if arch < 3 * MM else 2.2)
        if self.style == 'tidy' and style == 'flex' and a[0] == b[0]:          # runs beside its row, clear of the parts in it
            out = V((0, (1 if a[0] in 'abcde' else -1) * 1.55 * U, 0)); h = V((0, 0, 3.4 * MM))
            m.tube(fillet([A, A + h, A + h + out + d * 2 * MM, B + h + out - d * 2 * MM, B + h, B], 2.2 * MM), r, G['w_' + cls], 14)
            for h_ in (A, B): m.tube([h_ - V((0, 0, 3 * MM)), h_ + V((0, 0, .1 * MM))], .32 * MM, G['tin'], 8)
            return
        if self.style == 'tidy' and style == 'flex': arch = 7 * MM
        ea, eb = rng.uniform(.0, .9) * MM, rng.uniform(.0, .9) * MM          # bare tip showing above the hole
        z = lambda p, h: V((p.x, p.y, h))
        if arch < 2.4 * MM:                                                   # pressed flat on the board
            pts = [z(A, ea), z(A, lo * .8) + d * .25 * MM, z(A, arch) + d * 1.3 * MM]
            k = max(1, int(L / (9 * MM)))
            for i in range(1, k + 1):
                t = i / (k + 1); pts.append(A.lerp(B, t) + V((0, 0, arch + rng.uniform(0, .5) * MM)) + bow * math.sin(math.pi * t))
            pts += [z(B, arch) - d * 1.3 * MM, z(B, lo * .8) - d * .25 * MM, z(B, eb)]
            path = spline(pts, 7)
        else:
            w = min(L * .18, 2.5 * MM)
            path = spline([z(A, ea), z(A, arch * .45) - d * w * .35 + bow * .4, z(A, arch * .85) + d * L * .16 + bow, A.lerp(B, .5) + V((0, 0, arch)) + bow * 1.3,
                           z(B, arch * .85) - d * L * .16 + bow, z(B, arch * .45) + d * w * .35 + bow * .4, z(B, eb)], 9)
        m.tube(path, r, G['w_' + cls], 14)
        for h, e, q in ((A, ea, path[1]), (B, eb, path[-2])):
            m.tube([z(h, -3 * MM), z(h, 0), z(h, e + .05 * MM)], .32 * MM, G['tin'], 8)

    def run(self, spec):
        for c in spec['chips']: self.chip(c)
        for p in spec['parts']:
            if p['kind'] == 'axial': self.resistor(p)
            elif p['kind'] == 'diode': self.diode(p)
            elif p['kind'] == 'elec': self.electrolytic(p)
            elif p['kind'] == 'ptc': self.jumper(p['h1'], p['h2'], 'pink', arch=(4 if self.style == 'tidy' else 7) * MM)   # pink links on the bench at the PTC positions
            else: self.cap(p)
        for w in spec['wires']: self.jumper(w['a'], w['b'], w['cls'], w['style'])
        return {k: v.build(k) for k, v in self.m.items() if v.v}
