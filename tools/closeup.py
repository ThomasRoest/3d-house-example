"""python closeup.py out.jpg name,name [spp] [px]: headlit closeups of selected zones"""
import sys, time, bpy, math, os
import preview, blend; from PIL import Image
C = dict(vase=((7.0, 8.2, 1.5), (8.2, 9.4, 1.0), 40, 'dining'), chair=((9.9, 7.6, 1.1), (8.6, 8.6, .6), 45, 'dining'), sofa=((4.3, 5.0, 1.3), (1.6, 3.6, .5), 45, 'living'), club=((3.7, 1.8, 1.2), (5.1, 2.7, .45), 45, 'living'), piano=((6.6, 1.9, 1.7), (8.8, 3.2, .8), 50, 'living'), velvet=((5.9, 3.7, 1.2), (7.05, 4.6, .5), 45, 'living'), bed=((2.0, 2.6, 4.6), (3.4, 5.4, 3.4), 55, 'master'), shelf=((17.0, 9.0, 1.75), (18.2, 9.8, 1.5), 50, 'kitchen'), table=((15.0, 8.9, 1.4), (15.8, 9.8, .75), 45, 'kitchen'), windsor=((17.4, 8.6, 1.0), (16.4, 9.2, .5), 45, 'kitchen'), bath=((13.6, 8.6, 4.6), (11.6, 10.8, 3.3), 65, 'bath'), garage=((18, 1.9, .6), (15.5, 5, -.2), 65, 'garage'), hall=((11.0, 5.5, 1.6), (12.6, 1.8, 1.4), 70, 'hall'), studio=((1.0, 7.8, 1.7), (4.2, 10.8, .9), 60, 'studio'), atelier=((16.2, 8.9, 4.5), (19.5, 10.4, 3.6), 65, 'atelier'), util=((19.2, 7.8, 1.6), (22, 9.8, 1), 70, 'util'), terrace=((10.6, 16.2, 1.5), (7.2, 12.6, .4), 50, 'ext'), deck=((9.6, 15.2, .9), (8.35, 13.6, .3), 45, 'ext'), balcony=((8.9, -1.4, 4.4), (9.2, .7, 3.3), 60, 'ext'), dress=((9.8, 2.2, 4.5), (8, 6, 3.7), 65, 'dress'))
X = dict()
if __name__ == '__main__':
    out, names = sys.argv[1], sys.argv[2].split(','); spp = int(sys.argv[3]) if len(sys.argv) > 3 else 16; W = int(sys.argv[4]) if len(sys.argv) > 4 else 420
    mods = ('house', 'furniture') + (('garden',) if 'g' in sys.argv[5:] else ()) + (('cars',) if 'c' in sys.argv[5:] else ()); s = preview.scene(mods); 
    try: from views_extra import V as VX; C.update(VX)
    except ImportError: pass
    blend.reset(); z = {C[n][3] for n in names}; by = {}
    for (zz, m, md, n), ps in s.parts.items():
        if zz in z: by.setdefault(zz, []).extend((m, p) for p in ps)
    [blend.mesh(k, v) for k, v in by.items()]
    if hasattr(s, 'protos') and 'ext' in z: pr = {k: blend.mesh('proto_' + k, v) for k, v in s.protos.items()}; [bpy.context.scene.collection.objects.unlink(o) for o in pr.values()]; blend.instances(s, pr)
    blend.world(.55); blend.lamps(s, .25); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = spp; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 3; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .6; L = bpy.data.lights.new('h', 'AREA'); L.energy = 45; L.size = .8; o = bpy.data.objects.new('h', L); sc.collection.objects.link(o); ims = []
    for n in names:
        p, q, f, _ = C[n]; blend.camera(p, q, f, (W, W)); o.location = (p[0] + .5, p[1] + .3, p[2] + .5); o.rotation_euler = bpy.data.objects['cam'].rotation_euler; L.energy = 45 if _ != 'ext' else 120; sc.render.filepath = f'/tmp/cu_{os.getpid()}.png'; bpy.ops.render.render(write_still=True); ims.append(Image.open(sc.render.filepath).convert('RGB').copy()); print(n, flush=True)
    c = min(4, len(ims)); r = -(-len(ims) // c); im = Image.new('RGB', (c * W, r * W)); [im.paste(a, (i % c * W, i // c * W)) for i, a in enumerate(ims)]; im.save(out, quality=88)
