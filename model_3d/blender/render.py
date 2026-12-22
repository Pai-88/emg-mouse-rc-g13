"""Render the cameras in models/emg_mouse.blend.

  blender -b models/emg_mouse.blend -P blender/render.py -- [--only 01,03] [--scale 40] [--samples 64] [--out dir]
"""
import bpy, os, sys
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
arg = lambda n, d=None: a[a.index(n) + 1] if n in a else d
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sc = bpy.context.scene; out = arg('--out', os.path.join(root, 'renders')); only = arg('--only')
p = bpy.context.preferences.addons['cycles'].preferences
for t in ('METAL', 'OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
    try: p.compute_device_type = t; p.get_devices(); break
    except TypeError: pass
for d in p.devices: d.use = True
sc.cycles.device = 'GPU'
for k in dir(sc.render):
    if k.startswith('use_stamp'): setattr(sc.render, k, False)            # no file paths in the image metadata
if arg('--samples'): sc.cycles.samples = int(arg('--samples'))
if arg('--exposure'): sc.view_settings.exposure = float(arg('--exposure'))
for c in sorted((o for o in sc.objects if o.type == 'CAMERA'), key=lambda o: o.name):
    if only and c.name[:2] not in only.split(','): continue
    sc.camera = c; sc.render.resolution_x, sc.render.resolution_y = c['res'][0], c['res'][1]; sc.render.resolution_percentage = int(arg('--scale', 100))
    sc.render.image_settings.file_format = 'PNG'; sc.render.filepath = os.path.join(out, c.name + '.png')
    bpy.ops.render.render(write_still=True)
