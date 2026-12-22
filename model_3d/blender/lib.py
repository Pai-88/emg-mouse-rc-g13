"""Shared helpers: units, materials, primitive builders. True scale, 1 Blender unit = 1 m."""
import bpy, bmesh, math, random, os
from mathutils import Vector, Matrix, noise

MM = 0.001
U = 2.54 * MM                       # breadboard pitch
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V = Vector
FONT_PATHS = {'sans': '/System/Library/Fonts/Supplemental/Arial Bold.ttf', 'reg': '/System/Library/Fonts/Supplemental/Arial.ttf',
              'narrow': '/System/Library/Fonts/Supplemental/Arial Narrow.ttf'}
_fonts = {}


def srgb(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c)


MATS = {}


def mat(name, col, rough=0.45, metal=0.0, coat=0.0, sss=0.0, sssr=(1, 1, 1), trans=0.0, ior=1.5, bump=0.0, bscale=1500.0,
        var=0.0, vscale=300.0, emit=None, rvar=0.0):
    """Principled material; bump/var add fine procedural texture so nothing looks like flat CG plastic."""
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    col = srgb(col) if isinstance(col, str) else col
    I = b.inputs
    I['Base Color'].default_value = (*col, 1)
    m.diffuse_color = (*col, 1)
    I['Roughness'].default_value = rough
    I['Metallic'].default_value = metal
    I['IOR'].default_value = ior
    I['Coat Weight'].default_value = coat
    I['Coat Roughness'].default_value = 0.08
    I['Transmission Weight'].default_value = trans
    if sss:
        I['Subsurface Weight'].default_value = sss
        I['Subsurface Radius'].default_value = sssr
        I['Subsurface Scale'].default_value = 0.001
    if emit:
        I['Emission Color'].default_value = (*srgb(emit[0]), 1)
        I['Emission Strength'].default_value = emit[1]
    if bump or var or rvar:
        tc = nt.nodes.new('ShaderNodeTexCoord')
    if bump:
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = bscale; n.inputs['Detail'].default_value = 4
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.0001
        nt.links.new(tc.outputs['Object'], n.inputs['Vector']); nt.links.new(n.outputs[0], bp.inputs['Height'])
        nt.links.new(bp.outputs[0], I['Normal'])
    if var or rvar:
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = vscale; n.inputs['Detail'].default_value = 5
        nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
        if var:
            hsv = nt.nodes.new('ShaderNodeHueSaturation'); hsv.inputs['Color'].default_value = (*col, 1)
            mr = nt.nodes.new('ShaderNodeMapRange')
            mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = 0.3, 0.7
            mr.inputs['To Min'].default_value, mr.inputs['To Max'].default_value = 1 - var, 1 + var
            nt.links.new(n.outputs[0], mr.inputs['Value']); nt.links.new(mr.outputs[0], hsv.inputs['Value'])
            nt.links.new(hsv.outputs[0], I['Base Color'])
        if rvar:
            mr = nt.nodes.new('ShaderNodeMapRange')
            mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = 0.3, 0.7
            mr.inputs['To Min'].default_value, mr.inputs['To Max'].default_value = max(0.02, rough - rvar), rough + rvar
            nt.links.new(n.outputs[0], mr.inputs['Value']); nt.links.new(mr.outputs[0], I['Roughness'])
    MATS[name] = m
    return m


def coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(c)
    return c


def add(name, data, c, M=None, parent=None):
    ob = bpy.data.objects.new(name, data)
    c.objects.link(ob)
    if M is not None:
        ob.matrix_world = M
    if parent:
        ob.parent = parent
    return ob


class Mesh:
    """Accumulates many shapes with material slots into one mesh (keeps the object count sane)."""
    def __init__(self):
        self.v, self.f, self.mi, self.sm, self.mats = [], [], [], [], []

    def slot(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def raw(self, vs, fs, m, smooth=False, M=None):
        n, s = len(self.v), self.slot(m)
        self.v += [tuple(M @ V(p)) if M is not None else tuple(p) for p in vs]
        for f in fs:
            self.f.append(tuple(n + i for i in f)); self.mi.append(s); self.sm.append(smooth)

    def box(self, a, b, m, M=None, bev=0.0):
        if bev:
            bm = bmesh.new()
            bmesh.ops.create_cube(bm, size=1.0)
            for v in bm.verts:
                v.co = V([(a[i] + b[i]) / 2 + v.co[i] * (b[i] - a[i]) for i in range(3)])
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bev, segments=3, profile=0.5, affect='EDGES')
            bm.verts.index_update()
            self.raw([v.co[:] for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces], m, True, M)
            bm.free()
            return
        x0, y0, z0 = a; x1, y1, z1 = b
        self.raw([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)],
                 [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, False, M)

    def lathe(self, prof, p, d, m, seg=24, mats=None):
        """prof = [(t, r)] along unit axis d from p; mats(t) may pick a material per ring."""
        d = V(d).normalized()
        q = V((0, 0, 1)).rotation_difference(d)
        n = len(self.v)
        for t, r in prof:
            for k in range(seg):
                a = 2 * math.pi * k / seg
                self.v.append(tuple(V(p) + q @ V((r * math.cos(a), r * math.sin(a), t))))
        for i in range(len(prof) - 1):
            mm = mats((prof[i][0] + prof[i + 1][0]) / 2) if mats else m
            s = self.slot(mm)
            for k in range(seg):
                a, b = n + i * seg + k, n + i * seg + (k + 1) % seg
                self.f.append((a, b, b + seg, a + seg)); self.mi.append(s); self.sm.append(True)
        s = self.slot(m)
        self.f.append(tuple(n + k for k in reversed(range(seg)))); self.mi.append(s); self.sm.append(False)
        e = n + (len(prof) - 1) * seg
        self.f.append(tuple(e + k for k in range(seg))); self.mi.append(s); self.sm.append(False)

    def tube(self, pts, r, m, seg=10, mats=None):
        """Swept round tube through pts with parallel-transport frames; r may be a list; mats = per-segment list."""
        pts = [V(p) for p in pts]
        n0, nseg = len(self.v), len(pts)
        T = [(pts[min(i + 1, nseg - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(nseg)]
        N = T[0].orthogonal().normalized()
        for i in range(nseg):
            if i:
                N = (T[i - 1].rotation_difference(T[i]) @ N)
                N = (N - T[i] * N.dot(T[i])).normalized()
            B = T[i].cross(N)
            rr = r[i] if isinstance(r, (list, tuple)) else r
            for k in range(seg):
                a = 2 * math.pi * k / seg
                self.v.append(tuple(pts[i] + (N * math.cos(a) + B * math.sin(a)) * rr))
        for i in range(nseg - 1):
            s = self.slot(mats[i] if mats else m)
            for k in range(seg):
                a, b = n0 + i * seg + k, n0 + i * seg + (k + 1) % seg
                self.f.append((a, b, b + seg, a + seg)); self.mi.append(s); self.sm.append(True)
        for i, order in ((0, reversed(range(seg))), (nseg - 1, range(seg))):
            self.f.append(tuple(n0 + i * seg + k for k in order))
            self.mi.append(self.slot((mats[min(i, nseg - 2)]) if mats else m)); self.sm.append(False)

    def blob(self, c, ex, ey, ez, m, X, Y, Z, p=2.6, seg=28, rings=16):
        """Superellipsoid: the shape of a dipped capacitor."""
        n = len(self.v); s = self.slot(m)
        f = lambda t: math.copysign(abs(t) ** (2 / p), t)
        for i in range(rings + 1):
            u = math.pi * i / rings - math.pi / 2
            for k in range(seg):
                w = 2 * math.pi * k / seg
                self.v.append(tuple(V(c) + X * ex * f(math.cos(u)) * f(math.cos(w)) + Y * ey * f(math.cos(u)) * f(math.sin(w)) + Z * ez * f(math.sin(u))))
        for i in range(rings):
            for k in range(seg):
                a, b = n + i * seg + k, n + i * seg + (k + 1) % seg
                self.f.append((a, b, b + seg, a + seg)); self.mi.append(s); self.sm.append(True)

    def text(self, s, size, m, M, font='sans', align='CENTER', depth=0.0):
        """Text turned into plain mesh, so the file needs no fonts."""
        if font not in _fonts:
            try: _fonts[font] = bpy.data.fonts.load(FONT_PATHS[font])
            except Exception: _fonts[font] = None
        cu = bpy.data.curves.new('t', 'FONT')
        cu.body, cu.size, cu.align_x, cu.align_y, cu.resolution_u = s, size, align, 'CENTER', 3
        if _fonts[font]: cu.font = _fonts[font]
        ob = bpy.data.objects.new('t', cu)
        bpy.context.scene.collection.objects.link(ob)
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        self.raw([v.co[:] for v in me.vertices], [tuple(p.vertices) for p in me.polygons], m, False, M)
        bpy.data.objects.remove(ob); bpy.data.curves.remove(cu); bpy.data.meshes.remove(me)

    def build(self, name):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for m in self.mats: me.materials.append(m)
        me.polygons.foreach_set('material_index', self.mi)
        me.polygons.foreach_set('use_smooth', self.sm)
        me.update()
        return me


def spline(pts, n=10):
    """Centripetal Catmull-Rom through pts, n samples a span."""
    P = [V(p) for p in pts]
    P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1:i + 3]
        t0 = 0; t1 = t0 + max((p1 - p0).length ** .5, 1e-6); t2 = t1 + max((p2 - p1).length ** .5, 1e-6); t3 = t2 + max((p3 - p2).length ** .5, 1e-6)
        for k in range(n):
            t = t1 + (t2 - t1) * k / n
            a1 = p0 * ((t1 - t) / (t1 - t0)) + p1 * ((t - t0) / (t1 - t0))
            a2 = p1 * ((t2 - t) / (t2 - t1)) + p2 * ((t - t1) / (t2 - t1))
            a3 = p2 * ((t3 - t) / (t3 - t2)) + p3 * ((t - t2) / (t3 - t2))
            b1 = a1 * ((t2 - t) / (t2 - t0)) + a2 * ((t - t0) / (t2 - t0))
            b2 = a2 * ((t3 - t) / (t3 - t1)) + a3 * ((t - t1) / (t3 - t1))
            out.append(b1 * ((t2 - t) / (t2 - t1)) + b2 * ((t - t1) / (t2 - t1)))
    out.append(P[-2].copy())
    return out


def R(deg, ax='Z'):
    return Matrix.Rotation(math.radians(deg), 4, ax)


def T(*p):
    return Matrix.Translation(V(p))


def fillet(pts, rad, n=8):
    """Straight runs with rounded corners: how a tidy bench is wired."""
    P = [V(p) for p in pts]; out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        r = min(rad, (b - a).length / 2.02, (c - b).length / 2.02)
        if r < 1e-6: continue
        p, q = b + (a - b).normalized() * r, b + (c - b).normalized() * r
        out += [p * (1 - t) ** 2 + b * 2 * t * (1 - t) + q * t * t for t in (k / n for k in range(n + 1))]
    out.append(P[-1]); keep = [out[0]]
    for p in out[1:]:
        if (p - keep[-1]).length > 2e-5: keep.append(p)
    return keep
