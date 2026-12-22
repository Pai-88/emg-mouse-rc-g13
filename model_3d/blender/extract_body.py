"""Pull the upper-body skin out of Z-Anatomy as one welded mesh (metres, standing, facing -y).

  blender -b --disable-autoexec --factory-startup <Z-Anatomy>/Startup.blend -P blender/extract_body.py

Writes models/body_raw.blend. Geometry: Z-Anatomy (CC BY-SA 4.0), derived from BodyParts3D.
"""
import bpy, bmesh, os
from mathutils import Vector
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
skip = ('femoral', 'hip region', 'sacral', 'eyelash', 'hairs of', 'eponych', 'perionyx', 'hyponych', 'foot', 'leg', 'knee', 'thigh', 'ankle', 'heel', 'malleolar', 'metatarsal', 'tarsal', 'sole', 'anal', 'urogenital', 'pubic', 'gluteal', 'inguinal', 'popliteal')
patch = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith(('.l', '.r')) and any(c.name.startswith('9') for c in o.users_collection)
         and len(o.data.vertices) > 8 and not any(k in o.name.lower() for k in skip)]
patch = [o for o in patch if max((o.matrix_world @ Vector(c)).z for c in o.bound_box) > .75 or 'nail' in o.name.lower()]
for o in patch:
    if o.name.startswith(('Labial comm', 'Philtrum', 'Mentolabial', 'Oral')) and o.name.endswith('.l'): print('BODY body', o.name, [tuple(round(x, 4) for x in o.matrix_world @ Vector(c)) for c in (o.bound_box[0], o.bound_box[6])])
print('BODY', len(patch), sorted({o.name for o in patch if o.name.endswith('.l')}))
out = set()
sc = bpy.data.scenes.new('body'); bpy.context.window.scene = sc
for name, obs in (('body_skin', [o for o in patch if 'nail' not in o.name.lower()]), ('body_nails', [o for o in patch if 'nail' in o.name.lower() and 'foot' not in o.name.lower()])):
    bm = bmesh.new()
    lay = bm.verts.layers.float.new('part')                  # 0 trunk and head, 1 deltoid patch, 2 rest of the limb; + left, - right
    hr = bm.verts.layers.float.new('hair')                   # 1 scalp, 2 eyebrow
    for o in obs:
        me = o.data.copy(); me.transform(o.matrix_world); n = len(bm.verts); bm.from_mesh(me); bm.verts.ensure_lookup_table()
        limb = any('upper limb' in c.name for c in o.users_collection) and 'scapular' not in o.name.lower()
        k = (1 if 'deltoid' in o.name.lower() else 2) if limb else 0
        nm = o.name.lower(); scalp = any(q in nm for q in ('parietal', 'occipital', 'temporal region', 'frontal region'))
        for v in bm.verts[n:]:
            v[lay] = k if o.name.endswith('.l') else -k; v[hr] = 1 if scalp else 2 if nm.startswith('eyebrow') else 0
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0006)
    if name == 'body_skin': bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if len(e.link_faces) == 1], sides=14)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); me.materials.clear()
    op = [e for e in bm.edges if len(e.link_faces) == 1]
    print('BODY', name, len(bm.verts), 'open', len(op), 'nonmanifold', sum(len(e.link_faces) > 2 for e in bm.edges))
    from collections import Counter
    for q in (1, 2):
        P = [v.co for v in bm.verts if v[bm.verts.layers.float['hair']] == q]
        if P: print('BODY body hair', q, len(P), [(round(min(p[i] for p in P), 3), round(max(p[i] for p in P), 3)) for i in range(3)])
    print('BODY open at', Counter((round(e.verts[0].co.x, 1), round(e.verts[0].co.z, 1)) for e in op).most_common(14))
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); out.add(ob)
bpy.data.libraries.write(os.path.join(ROOT, 'models', 'body_raw.blend'), out, fake_user=True)
