"""python preview.py out.jpg view[,view..] [samples] -- quick Cycles check renders"""
import sys, time, bpy, numpy as np, math
from geo import Scene; import blend, house, os
import importlib
VIEWS = dict(front=((17.5, -17.5, .6), (9.6, 0, 2.6), 52), front2=((7, -13, 1.6), (7.3, 0, 2.9), 40), steps=((13.6, -9.5, .5), (9.2, 1, 2.0), 55), back=((19.5, 23.5, 1.7), (6.5, 11.5, 2.2), 50), living=((8.2, 2.9, 1.45), (.5, 4.6, 1.15), 62), dining=((10.6, 8.6, 1.35), (5.2, 10.4, 1.15), 62), kitchen=((12.7, 7.9, 1.5), (17.6, 10.3, 1.0), 62), master=((6.6, 2.6, 4.5), (.6, 4.6, 3.75), 62), hall=((10.9, 2.0, 1.6), (13.2, 6.0, 2.6), 75), studio=((1.0, 7.6, 1.6), (4.5, 11.5, 2.2), 78), corridor=((13.5, 7.6, 4.5), (5, 7.6, 4.2), 62), guest=((21.8, 6.3, 4.5), (15, 2.5, 3.7), 65), bath=((13.8, 8.7, 4.5), (10.3, 11.2, 3.8), 70), street=((27, -14.5, .6), (8, -4, 3.2), 50), garage=((18, -7, .5), (18, 4, .3), 55), top=((11, 4, 60), (11, 4.01, 0), 40), dress=((10, 6.4, 4.5), (7.5, 2, 3.6), 70), bed2=((9.5, 8.8, 4.5), (6, 11, 3.6), 70), atelier=((22, 8.8, 4.5), (15.5, 11, 3.8), 65), util=((22, 7.4, 1.6), (18.8, 11.3, 1), 70))
def scene(mods=('house', 'furniture', 'garden', 'cars'), only=None):
    s = Scene()
    for m in mods:
        if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), m + '.py')): importlib.import_module(m).build(s)
    return s
if __name__ == '__main__':
    out, views = sys.argv[1], sys.argv[2].split(','); spp = int(sys.argv[3]) if len(sys.argv) > 3 else 24; W = int(sys.argv[4]) if len(sys.argv) > 4 else 520
    t = time.time(); s = scene(); blend.reset(); by = {}
    for (z, m, md, n), ps in s.parts.items(): by.setdefault(z, []).extend((m, p) for p in ps)
    for z, ps in by.items(): blend.mesh(z, ps)
    if hasattr(s, 'protos'): pr = {k: blend.mesh('proto_' + k, v) for k, v in s.protos.items()}; [bpy.context.scene.collection.objects.unlink(o) for o in pr.values()]; blend.instances(s, pr)
    blend.world(1.0); blend.sun((.42, -.86, .50), 5.0); blend.lamps(s, 1.0); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = spp; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6; sc.cycles.transparent_max_bounces = 12; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.render.image_settings.file_format = 'PNG'; sc.render.use_persistent_data = True
    from PIL import Image; ims = []; print('built %.1fs' % (time.time() - t), flush=True)
    for v in views:
        p, q, f = VIEWS[v]; inside = v not in ('front', 'front2', 'steps', 'back', 'street', 'garage', 'top'); sc.view_settings.exposure = 1.3 if inside else 0; blend.camera(p, q, f, (W, int(W * 1.25))); sc.render.filepath = f'/tmp/pv_{os.getpid()}.png'; bpy.ops.render.render(write_still=True); ims.append(Image.open(sc.render.filepath).convert('RGB').copy()); print(v, '%.0fs' % (time.time() - t), flush=True)
    c = min(4, len(ims)); r = -(-len(ims) // c); im = Image.new('RGB', (c * W, r * int(W * 1.25))); [im.paste(a, (i % c * W, i // c * int(W * 1.25))) for i, a in enumerate(ims)]; im.save(out, quality=88); print('done %.1fs' % (time.time() - t))
