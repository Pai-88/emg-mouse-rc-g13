"""A person seated at the bench: upper-body skin, posed left arm, vest, eyes and surface electrodes."""
from lib import *
from props import skin_mat
from mathutils import Quaternion
from mathutils.bvhtree import BVHTree
import numpy as np
import random

sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(max(0.0, min(1.0, (x - a) / (b - a))))


class Person:
    """Rest pose is standing, facing -y. Only the left arm is posed: shoulder flexed, elbow bent, forearm along the bench."""
    def __init__(self, c, G, emap, at, upper=(.02, -.72, -.70), fore=(-.10, -1.0, 0.0), twist=-85, span=(-.05, .17)):
        self.c, self.G = c, G
        gl = lambda v: V((-v[0], -v[2], v[1])); self.gl = gl
        lm = {k: gl(v['pos'] if isinstance(v, dict) else v) for k, v in emap['landmarks'].items()}
        self.lm = lm
        self.Ps = V((.172, .030, 1.378)); self.Pe = (lm['lat_epi'] + lm['med_epi']) / 2
        self.Pw = lm['wrist_mid']; wc = V((self.Pw.x, self.Pw.y + .02, self.Pw.z))
        u0, f0 = (self.Pe - self.Ps).normalized(), (wc - self.Pe).normalized()
        self.u0, self.f0 = u0, f0
        self.qs = u0.rotation_difference(V(upper).normalized())
        self.twist = math.radians(twist); self.span = span; self.at = V(at)
        with bpy.data.libraries.load(os.path.join(ROOT, 'models', 'body_raw.blend')) as (s, d): d.meshes = s.meshes
        sk = next(m for m in d.meshes if 'skin' in m.name); nl = next(m for m in d.meshes if 'nail' in m.name)
        co = [v.co.copy() for v in sk.vertices]
        for p in co:                                                         # relax the upper eyelids (the anatomy model stares wide open)
            if p.y < -.06: p.z -= .0036 * math.exp(-((abs(p.x) - .0318) / .0125) ** 2 - ((p.z - 1.5985) / .0055) ** 2)
        part = [a.value for a in sk.attributes['part'].data]
        w = np.zeros(len(co))
        for i, (p, k) in enumerate(zip(co, part)):
            if k == 2: w[i] = 1
            elif k == 1: w[i] = sm(-.01, .105, (p - self.Ps).dot(u0))
        nb = [[] for _ in co]
        for e in sk.edges: a, b = e.vertices; nb[a].append(b); nb[b].append(a)
        for _ in range(9): w = np.array([.5 * w[i] + .5 * np.mean(w[n]) if (n := nb[i]) else w[i] for i in range(len(co))])
        w = np.array([0 if p.x < .05 else x for p, x in zip(co, w)])
        self.rest = BVHTree.FromPolygons(co, [tuple(p.vertices) for p in sk.polygons]); self.w, self.sk = w, sk
        # pitch the forearm until elbow and hand both rest on the bench
        lim = np.array([1.0 if abs(k) == 2 else sm(-.02, .06, (V((abs(p.x), p.y, p.z)) - self.Ps).dot(u0)) if abs(k) == 1 else 0 for p, k in zip(co, part)])
        for _ in range(4): lim = np.array([.5 * lim[i] + .5 * np.mean(lim[nb[i]]) if nb[i] else lim[i] for i in range(len(co))])
        at_ = sk.attributes.new('limb', 'FLOAT', 'POINT'); at_.data.foreach_set('value', lim.astype('f'))
        sc_ = sk.attributes.new('scalp', 'FLOAT', 'POINT'); hh = [a.value for a in sk.attributes['hair'].data]      # skin under dense hair reads dark
        sc_.data.foreach_set('value', np.array([(h > .5) * max(sm(1.664, 1.676, p.z), sm(1.60, 1.63, p.z) * sm(-.02, .01, p.y)) for h, p in zip(hh, co)], 'f'))
        li = sk.attributes.new('lips', 'FLOAT', 'POINT')
        li.data.foreach_set('value', np.array([(p.y < -.07) * math.exp(-((p.x / .021) ** 2 + ((p.z - 1.5300) / .0072) ** 2) ** 2) for p in co], 'f'))
        arm = [i for i in range(len(co)) if w[i] > .98 and part[i] == 2]
        lo, hi = -.35, .35
        for _ in range(24):
            mid = (lo + hi) / 2; self.set_fore((fore[0], fore[1], mid)); q = [self.pose(co[i], w[i]) for i in arm]
            ye = self.pose(self.Pe, 1).y; ze = min(p.z for p in q if p.y > ye - .09); zh = min(p.z for p in q if p.y < ye - .24)
            if zh > ze: hi = mid
            else: lo = mid
        self.at = self.at + V((0, 0, .0006 - min(p.z for p in q)))
        for v, p, ww in zip(sk.vertices, co, w): v.co = self.pose(p, ww)
        for v in nl.vertices: v.co = self.pose(v.co, 1.0 if v.co.x > 0 else 0.0)
        self.body = add('Skin', sk, c); sk.materials.append(skin_mat())
        s = self.body.modifiers.new('subdiv', 'SUBSURF'); s.levels, s.render_levels = 2, 3
        n = add('Nails', nl, c); nl.materials.append(mat('nail', '#D9A48C', .42, coat=.1, sss=.2, sssr=(1, .4, .3)))
        s = n.modifiers.new('subdiv', 'SUBSURF'); s.levels = s.render_levels = 2
        ev = self.body.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = ev.to_mesh()
        self.vs = [v.co.copy() for v in me.vertices]; self.fs = [tuple(p.vertices) for p in me.polygons]; self.limb = [a.value for a in me.attributes['limb'].data]; self.hr = [a.value for a in me.attributes['hair'].data]; ev.to_mesh_clear()
        self.bvh = BVHTree.FromPolygons(self.vs, self.fs)

    def set_fore(self, d):
        self.fd = V(d).normalized(); self.qe = (self.qs @ self.f0).rotation_difference(self.fd)

    def pose(self, p, w):
        """Rest position to world: twist along the forearm, bend the elbow, then swing the shoulder."""
        p = p.copy(); rel = p - self.Pe; t = rel.dot(self.f0)
        if w > .5:
            a = self.twist * sm(*self.span, t)
            p = self.Pe + self.f0 * t + Quaternion(self.f0, -a) @ (rel - self.f0 * t)
        q = Quaternion().slerp(self.qs, w); e = self.Ps + self.qs @ (self.Pe - self.Ps); p = self.Ps + q @ (p - self.Ps)
        if w > .5:
            we = sm(-.050, .050, t); p = e + Quaternion().slerp(self.qe, we) @ (p - e)
        return p + self.at

    def map(self, p):
        """World position of a rest-pose skin point."""
        loc, n, i, _ = self.rest.find_nearest(p); vs = self.sk.polygons[i].vertices
        return self.pose(p, float(np.mean([self.w[k] for k in vs])))

    def near(self, p):
        loc, n, _, _ = self.bvh.find_nearest(p); return loc, n

    # ------------------------------------------------------------ clothes, eyes
    def vest(self):
        """Fitted sleeveless top cut from the skin surface, so shoulders and arms stay bare for the electrodes."""
        o = self.at; nv = len(self.vs)
        F = np.empty(nv)                                                 # > 0 inside the garment; edges are cut exactly where F = 0
        for i, p in enumerate(self.vs):
            q = p - o; x = abs(q.x)
            neck = 1.385 + .040 * sm(-.015, .050, q.y) + 9.5 * max(0, x) ** 2 if x < .088 else 9
            strap = .134 + .035 * sm(1.36, 1.27, q.z) + .2 * sm(1.29, 1.24, q.z)
            F[i] = min(neck - q.z, (strap - x) * 1.0, (.16 - self.limb[i]) * .12, q.z - .95, .03 + 1.455 - q.z)
        nb = [set() for _ in range(nv)]
        for f in self.fs:
            for a, b in zip(f, f[1:] + f[:1]): nb[a].add(b); nb[b].add(a)
        nrm = [V() for _ in range(nv)]
        for f in self.fs:
            n = (self.vs[f[1]] - self.vs[f[0]]).cross(self.vs[f[2]] - self.vs[f[0]])
            for i in f: nrm[i] += n
        keep = [i for i in range(nv) if F[i] > -.03]; ks = set(keep)
        pos = {i: self.vs[i].copy() for i in keep}
        for _ in range(14):
            new = {}
            for i in keep:
                n = [k for k in nb[i] if k in ks]; new[i] = pos[i] * .4 + sum((pos[k] for k in n), V()) / len(n) * .6 if len(n) > 2 else pos[i]
            pos = new
        # below the collar the cloth hangs: at each height it follows the convex outline of the trunk, plus ease and folds
        NA, NZ, z0, z1, cy = 180, 46, .92, 1.46, .025
        prof = np.zeros((NZ, NA)); th = np.linspace(-np.pi, np.pi, NA, endpoint=False)
        tr = [(q.x, q.y - cy, q.z) for i in keep if self.limb[i] < .12 for q in [self.vs[i] - o]]; T_ = np.array(tr)
        for k in range(NZ):
            zc = z0 + (z1 - z0) * k / (NZ - 1); sl = T_[np.abs(T_[:, 2] - zc) < .010]
            if len(sl) < 12: continue
            h = np.array([(sl[:, 0] * math.cos(t) + sl[:, 1] * math.sin(t)).max() for t in th])           # support function of the slice
            prof[k] = [min(h[j] / c for j in range(NA) if (c := math.cos(th[j] - t)) > .15) for t in th]    # back to a radius
        for k in range(NZ):
            if not prof[k].any(): prof[k] = prof[min((j for j in range(NZ) if prof[j].any()), key=lambda j: abs(j - k))]
        for _ in range(3): prof[1:-1] = (prof[:-2] + 2 * prof[1:-1] + prof[2:]) / 4
        def hull(t, z):
            u = (t + np.pi) / (2 * np.pi) * NA; v = max(0, min(NZ - 1.001, (z - z0) / (z1 - z0) * (NZ - 1))); i0, k0 = int(u) % NA, int(v); fu, fv = u - int(u), v - k0
            g = lambda k: prof[k][i0] * (1 - fu) + prof[k][(i0 + 1) % NA] * fu
            return g(k0) * (1 - fv) + g(k0 + 1) * fv
        for i in keep:
            n = nrm[i].normalized(); q = self.vs[i] - o; d = (pos[i] - self.vs[i]).dot(n); close = pos[i] + n * (max(0, .0020 - d) + .0008)
            t = math.atan2(q.y - cy, q.x); lo = sm(1.41, 1.30, q.z); front = abs(math.cos(t))
            fold = noise.noise(V((math.cos(t) * 2.6 + q.z * 5, math.sin(t) * 2.6, q.z * 9))) * .0065 + noise.noise(V((t * 5, q.z * 16 + t * 3, 3))) * .0028
            r = hull(t, q.z) + .0045 + max(-.003, fold) * sm(1.40, 1.22, q.z) + .004 * sm(1.20, 1.0, q.z) * (1 - front)
            pos[i] = close.lerp(o + V((r * math.cos(t), cy + r * math.sin(t), (close - o).z)), lo * sm(.12, .02, self.limb[i]))
        for _ in range(3):
            pos = {i: pos[i] * .5 + sum((pos[k] for k in nb[i] if k in ks), V()) / max(1, sum(k in ks for k in nb[i])) * .5 if sum(k in ks for k in nb[i]) > 2 else pos[i] for i in keep}
        use, vs, fs = {}, [], []
        def vid(key, p):
            if key not in use: use[key] = len(vs); vs.append(p)
            return use[key]
        for f in self.fs:
            if not any(F[i] > 0 for i in f) or not all(i in ks for i in f): continue
            out = []
            for a, b in zip(f, f[1:] + f[:1]):
                if F[a] > 0: out.append(vid(a, pos[a]))
                if (F[a] > 0) != (F[b] > 0): t = F[a] / (F[a] - F[b]); out.append(vid((min(a, b), max(a, b)), pos[a].lerp(pos[b], t)))
            if len(out) > 2: fs.append(tuple(out))
        ec = {}
        for f in fs:
            for a, b in zip(f, f[1:] + f[:1]): e = (min(a, b), max(a, b)); ec[e] = ec.get(e, 0) + 1
        hem = {}
        for (a, b), k in ec.items():
            if k == 1: hem.setdefault(a, []).append(b); hem.setdefault(b, []).append(a)
        for _ in range(25):                                              # clean, even hems
            new = {i: vs[i] * .5 + (vs[n[0]] + vs[n[1]]) * .25 for i, n in hem.items() if len(n) == 2}
            for i, v in new.items(): vs[i] = v
        me = bpy.data.meshes.new('Vest'); me.from_pydata([tuple(v) for v in vs], [], fs)
        for p in me.polygons: p.use_smooth = True
        m = mat('vest fabric', '#23272E', .85, var=.05, vscale=50); nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Sheen Weight'].default_value = .35; b.inputs['Sheen Roughness'].default_value = .5
        tc = nt.nodes.new('ShaderNodeTexCoord'); wv = nt.nodes.new('ShaderNodeTexNoise'); wv.inputs['Scale'].default_value = 900; wv.inputs['Detail'].default_value = 3
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .35; bp.inputs['Distance'].default_value = .0003
        nt.links.new(tc.outputs['Object'], wv.inputs[0]); nt.links.new(wv.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
        me.materials.append(m); ob = add('Vest', me, self.c)
        s = ob.modifiers.new('cloth', 'SOLIDIFY'); s.thickness, s.offset = .0016, 1

    def eyes(self):
        m = Mesh(); w = mat('eye white', '#D8D0C8', .14, coat=.8, sss=.1); ir = mat('iris', '#4B2E1A', .25, coat=1.0, var=.12, vscale=1500); lm = mat('iris rim', '#1E120B', .2, coat=1.0); pu = mat('pupil', '#050505', .1, coat=1.0)
        for s in (-1, 1):
            c = self.at + V((s * .0318, -.0636, 1.5935)); d = V((-s * .02 - .05, -1, -.30)).normalized(); r = .0142
            pr = [(-r * math.cos(t), max(r * math.sin(t), 1e-5)) for t in (math.pi * k / 48 for k in range(49))]
            m.lathe(pr, c, d, w, 48, lambda t: pu if t > r * .987 else ir if t > r * .926 else lm if t > r * .913 else w)
            X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))                                          # tissue filling the inner corner of the eye
            m.blob(self.at + V((s * .0235, -.0660, 1.5885)), .0085, .0098, .0075, w, X, Y, Z, 2)
            m.blob(self.at + V((s * .0180, -.0752, 1.5878)), .0026, .0022, .0022, mat('caruncle', '#C48A7E', .35, coat=.5, sss=.3, sssr=(1, .3, .2)), X, Y, Z, 2)
        add('Eyes', m.build('Eyes'), self.c)

    def hair(self, seed=4):
        """Head hair, eyebrows and eyelashes as individual strands. Scalp and brow regions, and the lid edges, come from the anatomy model."""
        rnd = random.Random(seed); o = self.at; co, ra, size = [], [], []; count = dict(head=0, brow=0, lash=0)
        def strand(kind, pts, r0):
            for k, v in enumerate(pts): co.extend(v); ra.append(r0 * (1 - .75 * k / (len(pts) - 1)))
            size.append(len(pts)); count[kind] += 1
        def scalp(q):
            line = 1.657 + .006 * noise.noise(q * 70)                                                 # natural hairline, receding slightly at the temples
            if q.y < -.030: return sm(-.005, .009, q.z - line + .42 * max(0, abs(q.x) - .046))
            return sm(1.592, 1.622, q.z + .9 * max(0, q.y + .03)) if q.y < .02 else sm(1.574, 1.596, q.z + .004 * noise.noise(q * 90))
        for f in self.fs:
            if sum(self.hr[i] for i in f) / len(f) < .5: continue
            P = [self.vs[i] for i in f]; n = (P[1] - P[0]).cross(P[2] - P[0]) + ((P[2] - P[0]).cross(P[3] - P[0]) if len(P) > 3 else V()); ar = n.length / 2; n.normalize()
            q = sum(P, V()) / len(P) - o; u = (abs(q.x) - .0105) / .040
            brow = q.y < -.055 and 0 < u < 1 and abs(q.z - 1.6128 - .0068 * math.sin(math.pi * min(1, .12 + .72 * u))) < .0040 * (1 - .60 * u)
            x = ar * (4.0e6 if brow else 4.0e6 * scalp(q)); m = int(x) + (rnd.random() < x - int(x))
            for _ in range(m):
                a, b = rnd.random(), rnd.random(); p = P[0].lerp(P[1], a).lerp((P[3] if len(P) > 3 else P[2]).lerp(P[2], a), b); q = p - o; g = lambda s: rnd.gauss(0, s)
                if brow:
                    d = V((math.copysign(1, q.x), .30, .95 - 1.5 * max(0, min(1, u)))); L = rnd.uniform(.0060, .0095)
                    d = (d - n * d.dot(n)).normalized() + V((g(.16), g(.16), g(.16)))
                    strand('brow', [p + (d * t * .95 + n * (.26 * t - .20 * t * t)) * L for t in (k / 5 for k in range(6))], 4.6e-5); continue
                top = sm(1.655, 1.690, q.z); c1 = noise.noise_vector(q * 75); c2 = noise.noise_vector(q * 190 + V((7, 3, 1)))      # locks that move together
                side = V((.10 * math.copysign(1, q.x), .15, -1.0)); up_ = V((.34, -1.0, -.10))                                     # sides back and down, top swept forward and across
                d = side.lerp(up_, top) + c1 * .55 + c2 * .35; d = (d - n * d.dot(n)).normalized() + V((g(.07), g(.07), g(.07)))
                L = (rnd.uniform(.010, .015) * (1 - top) + rnd.uniform(.026, .042) * top) * (.55 + .45 * sm(1.60, 1.66, q.z)); lift = .40 + .42 * top + .20 * c1.x
                pts = []
                for t in (k / 8 for k in range(9)):
                    v = p + (d * t * (.92 - .12 * t) + n * (lift * t - (.42 + .30 * top) * t * t)) * L - V((0, 0, .20 * top * L * t * t)); pts.append(v)
                strand('head', pts, 4.4e-5)
        # eyelashes: rooted along the open edge of each eyelid
        cnt = {}
        for f in self.fs:
            for a, b in zip(f, f[1:] + f[:1]): e = (min(a, b), max(a, b)); cnt[e] = cnt.get(e, 0) + 1
        for (a, b), k in cnt.items():
            if k != 1: continue
            p0, p1 = self.vs[a] - o, self.vs[b] - o; c = (p0 + p1) / 2; X = (abs(c.x) - .0318) / .0150
            if abs(X) > 1 or c.y > -.055 or not 1.578 < c.z < 1.604: continue
            upper = c.z > 1.5895 - .0012 * X; s = math.copysign(1, c.x); x = (p1 - p0).length * (11500 if upper else 5200); m = int(x) + (rnd.random() < x - int(x))
            for _ in range(m):
                p = p0.lerp(p1, rnd.random()) + V((0, -.0004 - .0006 * rnd.random(), 0)); fan = s * (.55 * X + .12) + rnd.gauss(0, .10)
                L = (rnd.uniform(.0065, .0092) if upper else rnd.uniform(.0035, .0050)) * (1 - .35 * X * X); z = 1 if upper else -1
                strand('lash', [o + p + V((fan * t, -.80 * t + .18 * t * t, z * (-.12 * t + (.72 if upper else .45) * t * t))) * L for t in (k / 6 for k in range(7))], 5.2e-5)
        cu = bpy.data.hair_curves.new('Hair'); cu.add_curves(size); cu.attributes['position'].data.foreach_set('vector', co)
        (cu.attributes.get('radius') or cu.attributes.new('radius', 'FLOAT', 'POINT')).data.foreach_set('value', ra)
        h = bpy.data.materials.new('hair'); h.use_nodes = True; nt = h.node_tree; nt.nodes.clear(); b = nt.nodes.new('ShaderNodeBsdfHairPrincipled'); b.parametrization = 'MELANIN'
        b.inputs['Melanin'].default_value = .96; b.inputs['Melanin Redness'].default_value = .35; b.inputs['Roughness'].default_value = .30; b.inputs['Random Color'].default_value = .3
        nt.links.new(b.outputs[0], nt.nodes.new('ShaderNodeOutputMaterial').inputs[0]); cu.materials.append(h); add('Hair', cu, self.c); print('PERSON hair', count)

    # ------------------------------------------------------------ electrodes
    def clear_of_bench(self, pads):
        """Slide a pair of pads together round the forearm towards the front until both clear the bench. Returns pads and the angle."""
        for deg in range(0, 95, 5):
            out = []
            for p, n in pads:
                for s in (1, -1):
                    q = self.Pe + Quaternion(self.f0, math.radians(s * deg)) @ (p - self.Pe); l, m, _, _ = self.rest.find_nearest(q)
                    if deg == 0 or l.y < p.y: break
                m = m if m.dot(l - self.Pe - self.f0 * (l - self.Pe).dot(self.f0)) > 0 else -m; w, wn = self.near(self.map(l)); wn = wn if wn.dot(self.map(l + m * .01) - w) > 0 else -wn; out.append((l, m, w, wn))
            if all(o[2].z > .026 and o[3].z > -.12 for o in out): break
        print('PERSON flexor pads turned', deg, 'deg', [(tuple(round(x, 3) for x in o[2]), round(o[3].z, 2)) for o in out]); return [o[:2] for o in out], deg

    def pad(self, m, rest, nrest):
        """Foam electrode that follows the skin, with its steel snap; returns the snap base and its normal."""
        foam = mat('electrode foam', '#EFEDE8', .75, bump=.25, bscale=2500, sss=.1, sssr=(1, 1, 1)); st = mat('snap steel', '#CFCFCD', .2, 1.0); mm = MM
        tip = self.map(rest); out = (self.map(rest + nrest * .01) - tip)
        p, n = self.near(tip)
        if n.dot(out) < 0: n = -n
        x = n.orthogonal().normalized(); y = n.cross(x); rad = 9.7 * mm; seg = 48; vs, fs = [], []
        rings = [(0, 1.1), (.35, 1.1), (.7, 1.1), (.92, 1.05), (1.0, .7), (1.02, -.6)]
        for f, h in rings:
            for k in range(seg):
                a = 2 * math.pi * k / seg; l, nn = self.near(p + (x * math.cos(a) + y * math.sin(a)) * rad * f); nn = nn if nn.dot(n) > 0 else -nn
                vs.append(l + nn * h * mm)
        for i in range(len(rings) - 1):
            for k in range(seg): fs.append((i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k))
        m.raw(vs, fs, foam, True)
        m.lathe([(0, 3.4 * mm), (.5 * mm, 3.4 * mm), (.8 * mm, 2 * mm), (2 * mm, 2 * mm), (2.6 * mm, 1.3 * mm)], p + n * mm, n, st, 28)
        return p + n * 1.7 * mm, n

    def snap(self, m, p, n, d, col):
        mm = MM; k = mat('snap ' + col, {'red': '#B3161B', 'black': '#141416', 'blue': '#1450A8'}[col], .45, coat=.1); d = V(d); d = (d - n * d.dot(n)).normalized()
        m.lathe([(0, 4.4 * mm), (.3 * mm, 4.8 * mm), (2.6 * mm, 4.8 * mm), (3.4 * mm, 4.1 * mm), (3.6 * mm, 2.9 * mm)], p, n, k, 32)
        q = p + n * 1.9 * mm; m.lathe([(0, 1.9 * mm), (5 * mm, 1.7 * mm), (11 * mm, 1.0 * mm)], q + d * 2.5 * mm, d, k, 18)
        return q + d * 12.5 * mm, d

    def along_skin(self, pts, lift=2.4 * MM, step=6 * MM):
        """Pull a guide line on to the skin so a cable lies on the arm instead of floating or cutting through it."""
        out = []
        for a, b in zip(pts, pts[1:]):
            k = max(1, int((b - a).length / step))
            for i in range(k):
                q = a.lerp(b, i / k); l, n = self.near(q); n = n if n.dot(q - l) > 0 or (q - l).length < 1e-5 else n
                out.append(l + n * lift)
        l, n = self.near(pts[-1]); out.append(l + n * lift)
        for _ in range(6): out = [out[0]] + [(a + b * 2 + c) / 4 for a, b, c in zip(out, out[1:], out[2:])] + [out[-1]]
        return out
