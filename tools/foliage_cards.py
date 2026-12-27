"""Models leaves as meshes, renders them orthographically to albedo+alpha / normal cards."""
import bpy, sys, os, numpy as np, math
from mathutils import Vector
from PIL import Image
from scipy import ndimage as ndi
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'tex')
TMP = os.environ.get('SCRATCH', '/tmp')
V, F, C = [], [], []      # accumulated verts / tris / vertex colours

def add(v, f, c):
    b = sum(len(a) for a in V); V.append(np.asarray(v, float)); F.append(np.asarray(f, int) + b); C.append(np.clip(np.asarray(c, float), 0, 1))
def rotz(a): c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.]])
def rotx(a): c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def roty(a): c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def srgb(c): c = np.asarray(c, float) / 255; return c ** 2.2

def leaf(wfun, pos, ang, L, col, rng, W=1.0, nt=34, ns=8, fold=.25, curl=.25, tilt=None, vein=.35, nv=9, stem=.12, wave=.02):
    """leaf along +y. wfun(t)->half width (fraction of L)."""
    t = np.linspace(0, 1, nt); s = np.linspace(-1, 1, ns * 2 + 1); T, S = np.meshgrid(t, s, indexing='ij')
    w = wfun(t)[:, None] * W
    x = S * w; y = T + .10 * np.abs(S) * w * 1.0
    z = fold * np.abs(x) - curl * (T - .3) ** 2 + wave * np.sin(T * 14 + S * 3 + rng.uniform(0, 6))
    P = np.stack([x, y, z], -1).reshape(-1, 3) * L
    a = (np.exp(-(S * w / .012) ** 2)); b = np.exp(-((((T - .55 * np.abs(S) * w * 1.3) * nv) % 1 - .5) / .13) ** 2) * (1 - np.abs(S) * .6)
    g = 1 + vein * (a + .5 * b)[..., None] + .10 * (np.abs(S)[..., None] - .5) * -1
    c = (srgb(col) * rng.uniform(.8, 1.22) * g * (1 + .06 * rng.normal(0, 1, 3))).reshape(-1, 3)
    n = ns * 2 + 1; q = []
    for i in range(nt - 1):
        for j in range(n - 1): k = i * n + j; q += [(k, k + 1, k + n + 1), (k, k + n + 1, k + n)]
    tilt = tilt if tilt is not None else (rng.normal(0, .3), rng.normal(0, .35))
    M = rotz(ang) @ rotx(tilt[0]) @ roty(tilt[1]); base = np.array([0, stem * L, 0])
    add((P + base) @ M.T + pos, q, c)
    if stem: strip(np.array([[0, 0, 0], [0, stem * L, 0]]) @ M.T + pos, .012 * L, .010 * L, np.array(col) * .9)

def palm(pos, ang, L, col, rng, lobes=7, sharp=1.0, tilt=None):
    n = 220; th = np.linspace(-2.55, 2.55, n); r = np.zeros(n)
    for k in range(lobes):
        a = (k - (lobes - 1) / 2) * (2.35 / ((lobes - 1) / 2)); ll = 1 - .52 * (abs(a) / 2.35) ** 1.3; d = np.abs(th - a) / (.30 * sharp)
        r = np.maximum(r, ll * np.maximum(1 - d, 0) ** .75 * (1 + .05 * np.sin(d * 40)))
    r = np.maximum(r, .20); x, y = np.sin(th) * r, np.cos(th) * r; rr = np.linspace(0, 1, 7)[:, None]
    X, Y = rr * x, rr * y; Z = .10 * np.cos(th * lobes / 2.35 * 1.0)[None] * rr * 0 - .22 * (rr * r) ** 2 + .03 * rng.normal(0, 1)
    P = np.stack([X, Y, Z], -1).reshape(-1, 3) * L; q = []
    for i in range(6):
        for j in range(n - 1): k = i * n + j; q += [(k, k + 1, k + n + 1), (k, k + n + 1, k + n)]
    vv = np.exp(-(((th - 0) / (2.35 / ((lobes - 1) / 2)) + .5) % 1 - .5) ** 2 / .006)[None] * np.ones((7, 1)); c = (srgb(col) * rng.uniform(.78, 1.22) * (1 + .3 * vv[..., None]) * (1 + .06 * rng.normal(0, 1, 3))).reshape(-1, 3)
    tilt = tilt if tilt is not None else (rng.normal(0, .3), rng.normal(0, .3)); M = rotz(ang) @ rotx(tilt[0]) @ roty(tilt[1]); add((P + [0, .5 * L, 0]) @ M.T + pos, q, c); strip(np.array([[0, 0, 0], [0, .5 * L, 0]]) @ M.T + pos, .012 * L, .01 * L, (120, 70, 50))

def strip(pts, w0, w1, col, z=0):
    p = np.asarray(pts, float); d = np.gradient(p, axis=0); nrm = np.stack([-d[:, 1], d[:, 0], 0 * d[:, 0]], -1); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-9
    w = np.linspace(w0, w1, len(p))[:, None]; up = np.array([0, 0, 1.]); v = np.concatenate([p - nrm * w, p + up * w * .8, p + nrm * w]); n = len(p); q = []
    for i in range(n - 1):
        for o in (0, n): q += [(o + i, o + n + i, o + n + i + 1), (o + i, o + n + i + 1, o + i + 1)]
    add(v + [0, 0, z], q, np.repeat(srgb(col)[None], len(v), 0))

def needle(p, a, L, w, col, z0=0, z1=0):
    d = np.array([math.cos(a), math.sin(a), 0]); n = np.array([-d[1], d[0], 0]); p = np.array([p[0], p[1], z0]); e = p + d * L + [0, 0, z1]; m = p + d * L * .6 + [0, 0, z1 * .7 + .01]
    c = srgb(col); add([p - n * w, p + n * w, m + n * w * .8, m - n * w * .8, e], [(0, 1, 2), (0, 2, 3), (3, 2, 4)], [c * .8, c * .8, c, c, c * 1.15])

def curve(p0, a0, L, bend, n=20):
    s = np.linspace(0, 1, n); a = a0 + bend * s; d = np.stack([np.cos(a), np.sin(a), 0 * a], -1) * L / n; return np.array([p0[0], p0[1], 0]) + np.concatenate([[[0, 0, 0]], np.cumsum(d, 0)[:-1]])

def render(name, res=1024, ortho=1.0, nres=512, aspect=1.0, ao=.55):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    v, f, c = np.concatenate(V), np.concatenate(F), np.concatenate(C); V.clear(); F.clear(); C.clear()
    me = bpy.data.meshes.new('m'); me.from_pydata(v.tolist(), [], f.tolist()); at = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.concatenate([c, np.ones((len(c), 1))], 1).astype(np.float32).ravel()); me.shade_smooth()
    ob = bpy.data.objects.new('m', me); sc.collection.objects.link(ob)
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); cam.data.type = 'ORTHO'; cam.data.ortho_scale = ortho; cam.location = (0, 0, 5); sc.collection.objects.link(cam); sc.camera = cam
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.use_denoising = False; sc.render.film_transparent = True; sc.view_settings.view_transform = 'Raw'
    sc.render.resolution_x = int(res * aspect); sc.render.resolution_y = res; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.image_settings.color_depth = '16'; sc.cycles.filter_width = 1.2
    m = bpy.data.materials.new('m'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o = nt.nodes.new('ShaderNodeOutputMaterial'); e = nt.nodes.new('ShaderNodeEmission'); nt.links.new(e.outputs[0], o.inputs[0]); me.materials.append(m)
    A = nt.nodes.new('ShaderNodeVertexColor'); A.layer_name = 'Col'; AO = nt.nodes.new('ShaderNodeAmbientOcclusion'); AO.inputs['Distance'].default_value = .12; AO.samples = 12
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = ao; nt.links.new(A.outputs[0], mx.inputs[6]); nt.links.new(AO.outputs[0], mx.inputs[7]); g = nt.nodes.new('ShaderNodeGamma'); g.inputs[1].default_value = 1 / 2.2; nt.links.new(mx.outputs[2], g.inputs[0]); nt.links.new(g.outputs[0], e.inputs[0])
    def shot(p): sc.render.filepath = p; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(p); im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'; a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(im.size[1], im.size[0], 4)[::-1]; bpy.data.images.remove(im); return a
    col = shot(f'{TMP}/card_c.png')
    geo = nt.nodes.new('ShaderNodeNewGeometry'); va = nt.nodes.new('ShaderNodeVectorMath'); va.operation = 'MULTIPLY_ADD'; va.inputs[1].default_value = (.5,) * 3; va.inputs[2].default_value = (.5,) * 3; nt.links.new(geo.outputs['Normal'], va.inputs[0]); nt.links.new(va.outputs[0], e.inputs[0]); nor = shot(f'{TMP}/card_n.png')
    al = col[..., 3]; sel = al > .5; idx = ndi.distance_transform_edt(~sel, return_distances=False, return_indices=True); rgb = col[idx[0], idx[1], :3]; rgb = np.where(sel[..., None], col[..., :3], ndi.uniform_filter(rgb, (5, 5, 1))); nn = nor[idx[0], idx[1], :3]
    im = Image.fromarray((np.concatenate([rgb, al[..., None]], -1).clip(0, 1) * 255).astype(np.uint8)); im.save(f'{OUT}/{name}_c.webp', quality=88, method=5, exact=True, alpha_quality=95)
    Image.fromarray((nn.clip(0, 1) * 255).astype(np.uint8)).resize((int(nres * aspect), nres), Image.LANCZOS).save(f'{OUT}/{name}_n.webp', quality=86); print('card', name, len(f), 'cover %.2f' % al.mean(), flush=True)

# ---- species ---------------------------------------------------------------
def w_oak(t): return (np.sin(np.pi * np.clip(t, 0, 1) ** 1.25) ** .8 * .30 + .02) * (.72 + .34 * np.cos(t * 2 * np.pi * 4.2 + 2.6))
def w_ovate(k=.32, p=.8): return lambda t: np.sin(np.pi * np.clip(t, 0, 1) ** p) ** .9 * k + .003
def w_beech(t): return (np.sin(np.pi * t ** .85) ** .9 * .30 + .004) * (1 + .035 * np.sin(t * 60))

def oak(seed=1):
    r = np.random.default_rng(seed)
    for a0, L, p0 in ((1.5, .72, (0, -.48)), (2.2, .42, (-.02, -.2)), (.85, .45, (.02, -.12))):
        c = curve(p0, a0, L, r.normal(0, .4)); strip(c, .007, .003, (72, 58, 44), .03)
        for i, k in enumerate(np.linspace(.25, 1, 8)):
            p = c[int(k * (len(c) - 1))]; ang = a0 - math.pi / 2 + (1 if i % 2 else -1) * r.uniform(.5, 1.25) * (1.15 - .5 * k); leaf(w_oak, p + [0, 0, r.uniform(0, .10)], ang, r.uniform(.19, .27), (84, 116, 40), r, nt=52)
        leaf(w_oak, c[-1] + [0, 0, .08], a0 - math.pi / 2, .25, (92, 124, 44), r, nt=52)
    render('oak')
def beech():
    r = np.random.default_rng(2)
    for a0, L, p0 in ((1.55, .86, (0, -.49)), (2.35, .5, (0, -.3)), (.75, .5, (0, -.22)), (2.2, .42, (-.01, .02)), (.95, .42, (.01, .06))):
        c = curve(p0, a0, L, r.normal(0, .3)); strip(c, .005, .002, (78, 62, 46), .02)
        for i, k in enumerate(np.linspace(.15, 1, 14)): leaf(w_beech, c[int(k * (len(c) - 1))] + [0, 0, r.uniform(0, .08)], a0 - math.pi / 2 + (1 if i % 2 else -1) * r.uniform(.5, 1.1), r.uniform(.10, .155), (106, 134, 50), r, nt=22, ns=4)
    render('beech')
def maple():
    r = np.random.default_rng(3)
    for a0, L, p0 in ((1.5, .82, (0, -.49)), (2.3, .5, (0, -.25)), (.8, .5, (0, -.2)), (2.1, .4, (-.05, .1)), (1., .4, (.05, .1))):
        c = curve(p0, a0, L, r.normal(0, .3)); strip(c, .004, .002, (108, 62, 44), .02)
        for i, k in enumerate(np.linspace(.2, 1, 9)): palm(c[int(k * (len(c) - 1))] + [0, 0, r.uniform(0, .1)], a0 - math.pi / 2 + (1 if i % 2 else -1) * r.uniform(.3, 1.3), r.uniform(.12, .17), (166, 142, 44) if r.random() < .6 else (180, 118, 40), r, lobes=7, sharp=.75)
    render('maple')
def pine():
    r = np.random.default_rng(4)
    for (p0, a0, L) in (((0, -.49), 1.55, .62), ((-.01, -.3), 2.25, .42), ((.01, -.25), .85, .42)):
        c = curve(p0, a0, L, r.normal(0, .3)); strip(c, .010, .006, (128, 88, 62), .02)
        for i in range(520):
            k = r.uniform(.30, 1) ** .7; p = c[int(k * (len(c) - 1))]; spread = (1.15 - .55 * k) * r.normal(0, .8); z = r.uniform(-.06, .1); g = r.uniform(.75, 1.25)
            needle(p, a0 + spread, r.uniform(.15, .24), .0021, np.array([82, 104, 62]) * g, z * .3, z)
    render('pine')
def spruce():
    r = np.random.default_rng(5); main = curve((0, -.49), 1.57, .94, .05, 40); strip(main, .008, .003, (104, 74, 50), .02); br = [(main, 1.57)]
    for i, k in enumerate(np.linspace(.06, .9, 20)):
        s = 1 if i % 2 else -1; p = main[int(k * 39)]; a = 1.57 + s * r.uniform(.75, .95); L = (1 - k) * .42 + .10; c = curve(p, a, L, -s * .25, 20); strip(c, .004, .002, (112, 80, 52), .015); br.append((c, a))
    for c, a in br:
        LL = np.linalg.norm(c[-1] - c[0]); 
        for i in range(int(LL * 460)):
            j = r.uniform(0, len(c) - 1); p = c[int(j)]; z = r.uniform(-.02, .05); needle(p, a + r.choice([-1, 1]) * r.uniform(.25, .95), r.uniform(.028, .042), .0022, np.array([58, 84, 46]) * r.uniform(.75, 1.3), .01, z)
    render('spruce')
def fern():
    r = np.random.default_rng(6); n = 25; col = np.array([92, 124, 56]); strip(np.array([[0, y, .012] for y in np.linspace(-.5, .5, 30)]), .0045, .001, (120, 122, 62))
    for i in range(n):
        t = i / (n - 1); y = -.44 + .925 * t ** .96; L = .245 * (math.sin(math.pi * min(1, (t * .80 + .20)) ** .9)) ** .9 * (1 if t < .93 else .75) + .006
        for s in (-1, 1):
            a = s * (1.32 - .50 * t) + r.normal(0, .03); m = max(6, int(L * 100)); R = rotz(-a) @ roty(s * r.uniform(.05, .3)); p0 = np.array([0, y + s * .003, .006 + r.uniform(0, .012)]); g = r.uniform(.85, 1.15)
            strip(np.array([[0, u * L, -.12 * u * u * L] for u in np.linspace(0, 1, 8)]) @ R.T + p0, .0016, .0005, col * 1.1)
            for j in range(m):
                u = (j + .5) / m; ll = .0195 * (L / .24) ** .6 * (1 - u ** 1.6) ** .8 + .003; w = L / m * .56
                for q in (-1, 1):
                    A = q * 1.15; e = np.array([[0, 0], [w, ll * .25], [w * .95, ll * .7], [0, ll], [-w * .95, ll * .7], [-w, ll * .25]]); ca, sa = math.cos(-A), math.sin(-A); ex = e[:, 0] * ca - e[:, 1] * sa; ey = e[:, 0] * sa + e[:, 1] * ca
                    P = np.stack([ex, ey + u * L, -.12 * u * u * L - .22 * np.abs(ex)], -1) @ R.T + p0; cc = srgb(col * g * r.uniform(.9, 1.1)); add(P, [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5)], np.array([cc * 1.25, cc, cc, cc * .95, cc, cc]))
    render('fern', ortho=1.0, aspect=.5, ao=.4, nres=512)
def hosta():
    r = np.random.default_rng(7); leaf(lambda t: np.sin(np.pi * t ** .62) ** .75 * .37 + .002, np.array([0, -.47, 0]), 0, .95, (88, 122, 62), r, nt=90, ns=40, fold=.18, curl=.15, tilt=(0, 0), vein=0.0, stem=0, wave=.0)
    v = V[0]; x, y = v[:, 0], v[:, 1]; t = (y + .47) / .95; k = np.abs(x) / (np.sin(np.pi * np.clip(t, 1e-3, 1) ** .62) ** .75 * .35 + .01); rib = np.cos(k * math.pi * 7) * np.sin(np.pi * np.clip(t, 0, 1)) ** .5; v[:, 2] += .006 * rib + .0015 * np.sin(x * 300) * np.sin(y * 260); C[0] = np.clip(C[0] * (1 + .13 * rib + .5 * np.exp(-(x / .008) ** 2))[:, None], 0, 1); render('hosta', ao=.2)
def shrub():
    r = np.random.default_rng(8)
    for a0, L, p0 in ((1.55, .7, (0, -.49)), (2.3, .45, (0, -.3)), (.8, .45, (0, -.25)), (1.9, .4, (0, 0)), (1.2, .4, (0, .05))):
        c = curve(p0, a0, L, r.normal(0, .3)); strip(c, .006, .003, (84, 78, 46), .02)
        for i, k in enumerate(np.linspace(.2, 1, 9)): leaf(w_ovate(.24, .9), c[int(k * (len(c) - 1))] + [0, 0, .02 + .10 * k + r.uniform(0, .03)], a0 - math.pi / 2 + (1 if i % 2 else -1) * r.uniform(.35, 1.2) * (1.2 - .6 * k), r.uniform(.17, .25), (74, 104, 46), r, nt=20, ns=4, vein=.2, nv=6)
        for q in range(6): leaf(w_ovate(.24, .9), c[-1] + [0, 0, .12], a0 - math.pi / 2 + q * 1.05, r.uniform(.12, .2), (100, 132, 56), r, nt=20, ns=4, vein=.2, nv=6)
    render('shrub')
def ivy():
    r = np.random.default_rng(9)
    for i in range(110): p = r.uniform(-.44, .44, 2); (p @ p < .2) and leaf(w_ovate(.44, .6), np.array([p[0], p[1], r.uniform(0, .12)]), r.uniform(0, 6.28), r.uniform(.07, .13), (82, 116, 56) if r.random() < .75 else (120, 146, 74), r, nt=16, ns=4, vein=.35, nv=5, tilt=(r.normal(0, .3), r.normal(0, .3)))
    render('ivy')
def hydrangea():
    r = np.random.default_rng(10); n = 130
    for i in range(n):   # florets over a dome
        a = i * 2.39996; k = math.sqrt((i + .5) / n); th = k * 1.45; p = np.array([math.sin(th) * math.cos(a), math.sin(th) * math.sin(a), math.cos(th)]) * .42; sz = r.uniform(.062, .078); a1 = r.uniform(0, 6.28); up = p / np.linalg.norm(p); t1 = np.cross(up, [0.3, 1, .2]); t1 /= np.linalg.norm(t1); t2 = np.cross(up, t1); B = np.stack([t1, t2, up], 1); cc = srgb(np.array([238, 236, 214]) * (1 - .12 * r.random()) * np.array([1 - .05 * k, 1, 1 - .16 * k]))
        for q in range(4):
            aa = a1 + q * math.pi / 2; g = np.array([[0, 0, 0], [-.55, .5, .1], [-.42, .95, .02], [.42, .95, .02], [.55, .5, .1]]) * sz; R = rotz(aa); add((g @ R.T) @ B.T + p + up * r.uniform(0, .02), [(0, 1, 2), (0, 2, 3), (0, 3, 4)], np.array([cc * .72, cc * .95, cc, cc, cc * .95]))
    render('hydrangea', ao=.7)
def geranium():
    r = np.random.default_rng(11); n = 46
    for i in range(n):
        a = i * 2.39996; k = math.sqrt((i + .5) / n); th = k * 1.35; p = np.array([math.sin(th) * math.cos(a), math.sin(th) * math.sin(a), math.cos(th)]) * .40; up = p / np.linalg.norm(p); t1 = np.cross(up, [.3, 1, .2]); t1 /= np.linalg.norm(t1); B = np.stack([t1, np.cross(up, t1), up], 1); cc = srgb(np.array([216, 38, 26]) * r.uniform(.8, 1.12)); a1 = r.uniform(0, 6.28)
        for q in range(5): g = np.array([[0, 0, 0], [-.42, .55, .12], [-.3, .98, .05], [.3, .98, .05], [.42, .55, .12]]) * .125; add((g @ rotz(a1 + q * 1.2566).T) @ B.T + p, [(0, 1, 2), (0, 2, 3), (0, 3, 4)], np.array([cc * .5, cc * .95, cc, cc, cc * .95]))
    render('geranium', 512, nres=256, ao=.7)
def geraniumleaf():
    r = np.random.default_rng(12)
    for i in range(26):
        p = r.uniform(-.34, .34, 2); L = r.uniform(.13, .19); n = 60; th = np.linspace(-2.9, 2.9, n); rad = (1 + .09 * np.cos(th * 6.5)) * L; rr = np.linspace(0, 1, 6)[:, None]; X, Y = rr * np.sin(th) * rad, rr * np.cos(th) * rad; Z = .35 * (rr ** 2) * L + .02 * np.cos(th * 6.5) * rr; zone = np.exp(-((rr - .62) / .13) ** 2); c = srgb((86, 122, 50)) * r.uniform(.8, 1.25) * (1 - .38 * zone + .25 * np.exp(-((((th * 6.5 / 6.283) + .5) % 1 - .5) / .1) ** 2) * (1 - rr * .5))[..., None]; q = []
        for a in range(5):
            for b in range(n - 1): k = a * n + b; q += [(k, k + 1, k + n + 1), (k, k + n + 1, k + n)]
        M = rotz(r.uniform(0, 6.28)) @ rotx(r.normal(0, .35)) @ roty(r.normal(0, .35)); add(np.stack([X, Y, Z], -1).reshape(-1, 3) @ M.T + [p[0], p[1], r.uniform(0, .15)], q, c.reshape(-1, 3))
    render('geraniumleaf', 512, nres=256)
def oakleaf(): r = np.random.default_rng(13); leaf(w_oak, np.array([0, -.42, 0]), 0, .85, (150, 96, 46), r, nt=70, ns=10, tilt=(0, 0), fold=.3, curl=.3, stem=.06, vein=.25); render('oakleaf', 256, nres=128)
def grass():
    r = np.random.default_rng(14)
    for i in range(150):
        x = r.uniform(-.42, .42); L = r.uniform(.45, .95); c = curve((x, -.5), 1.57 + r.normal(0, .16), L, r.normal(0, .8), 10); c[:, 2] = r.uniform(0, .1); strip(c, r.uniform(.006, .010), .0008, np.array([104, 128, 50]) * r.uniform(.7, 1.25))
    render('grass', 512, nres=256)
if __name__ == '__main__':
    allf = [oak, beech, maple, pine, spruce, fern, hosta, shrub, ivy, hydrangea, geranium, geraniumleaf, oakleaf, grass]
    for f in allf:
        if len(sys.argv) < 2 or f.__name__ in sys.argv[1:]: f()
