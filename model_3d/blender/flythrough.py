"""Camera flight from the whole set-up, over the three boards and the Leonardo, up the arm to the shoulder.

  blender -b models/emg_mouse.blend -P blender/flythrough.py -- [--frames 240] [--samples 48] [--step 1] [--width 1280] --out frames_dir
"""
import bpy, os, sys
from mathutils import Vector as V
a = sys.argv[sys.argv.index('--') + 1:]; arg = lambda n, d=None: a[a.index(n) + 1] if n in a else d
N, step, w, out = int(arg('--frames', 240)), int(arg('--step', 1)), int(arg('--width', 1280)), arg('--out')
KEY = [((-.275, -1.010, .650), (.005, .160, .190), 36), ((-.300, -.520, .400), (-.030, .060, .050), 38), ((-.190, -.250, .170), (.000, .010, .005), 42), ((-.020, -.200, .130), (.080, .025, .005), 44),
       ((.060, -.190, .190), (.170, .080, .030), 44), ((.120, -.200, .300), (.250, .190, .060), 44), ((.430, -.130, .400), (.275, .230, .085), 44), ((.780, .120, .470), (.295, .310, .150), 50), ((.950, .420, .500), (.310, .330, .170), 62)]
P = [list(l) + list(t) + [f] for l, t, f in KEY]; n = len(P) - 1
def at(u):                                                                  # Catmull-Rom through the key views, slow at both ends
    u = u * u * (3 - 2 * u) * .5 + u * .5; x = u * n; i = min(int(x), n - 1); t = x - i; p = [P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, n)]]
    return [.5 * (2 * b + (c - a_) * t + (2 * a_ - 5 * b + 4 * c - d) * t * t + (3 * b - a_ - 3 * c + d) * t ** 3) for a_, b, c, d in zip(*p)]
sc = bpy.context.scene; pr = bpy.context.preferences.addons['cycles'].preferences
for k in ('METAL', 'OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
    try: pr.compute_device_type = k; pr.get_devices(); break
    except TypeError: pass
for d in pr.devices: d.use = True
sc.cycles.device = 'GPU'; sc.cycles.samples = int(arg('--samples', 48)); sc.render.use_persistent_data = True
cd = bpy.data.cameras.new('Flight'); cd.clip_start = .005; cam = bpy.data.objects.new('Flight', cd); sc.collection.objects.link(cam); sc.camera = cam
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, w * 9 // 16, 100; sc.render.image_settings.file_format = 'PNG'
for k in range(0, N, step):
    q = at(k / (N - 1)); loc, tgt = V(q[:3]), V(q[3:6]); cam.location, cd.lens = loc, q[6]; cam.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler()
    f = os.path.join(out, 'f%04d.png' % k)
    if os.path.exists(f): continue
    sc.render.filepath = f; bpy.ops.render.render(write_still=True)
