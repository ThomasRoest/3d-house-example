"""python export.py denoise | geometry  -- cache/*.npy -> assets/"""
import bpy, sys, os, json, math, pickle, subprocess, time, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); CA = f'{H}/cache'; OUT = f'{H}/../assets'; COMPS = ['sky', 'sunA', 'sunB', 'lamps']; ATL = 2048
def oidn(img):
    """denoise a float RGB image with Blender's compositor (OpenImageDenoise)"""
    h, w = img.shape[:2]; bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; im = bpy.data.images.new('s', w, h, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; im.pixels.foreach_set(np.dstack([img, np.ones((h, w))]).astype(np.float32).ravel()); im.update()
    fp = f'/tmp/oidn_{os.getpid()}'; im.filepath_raw = fp + '.exr'; im.file_format = 'OPEN_EXR'; im.save(); im = bpy.data.images.load(fp + '.exr'); im.colorspace_settings.name = 'Non-Color'
    ng = bpy.data.node_groups.new('c', 'CompositorNodeTree'); sc.compositing_node_group = ng; ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); a = ng.nodes.new('CompositorNodeImage'); a.image = im; d = ng.nodes.new('CompositorNodeDenoise'); o = ng.nodes.new('NodeGroupOutput'); ng.links.new(a.outputs[0], d.inputs[0]); ng.links.new(d.outputs[0], o.inputs[0])
    try: d.inputs['HDR'].default_value = True
    except Exception: pass
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; sc.render.engine = 'CYCLES'; sc.cycles.samples = 1; sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.use_compositing = True; sc.render.compositor_device = 'CPU'; sc.view_settings.view_transform = 'Raw'; sc.display_settings.display_device = 'sRGB'; sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '32'; sc.render.filepath = fp + '_o.exr'; bpy.ops.render.render(write_still=True)
    r = bpy.data.images.load(fp + '_o.exr'); r.colorspace_settings.name = 'Non-Color'; q = np.empty(w * h * 4, np.float32); r.pixels.foreach_get(q); [os.remove(fp + e) for e in ('.exr', '_o.exr')]; return q.reshape(h, w, 4)[..., :3]
def dilate(a, m, n=6):
    a = a.copy(); m = m.copy()
    for _ in range(n):
        s = np.zeros_like(a); c = np.zeros(m.shape)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)): mm = np.roll(m, (dy, dx), (0, 1)); s += np.roll(a, (dy, dx), (0, 1)) * mm[..., None]; c += mm
        f = (~m) & (c > 0); a[f] = s[f] / c[f][:, None]; m |= f
    return a
def saveexr(a, fn):
    h, w = a.shape[:2]; bpy.ops.wm.read_factory_settings(use_empty=True); im = bpy.data.images.new('o', w, h, float_buffer=True, alpha=False); im.colorspace_settings.name = 'Non-Color'; im.pixels.foreach_set(np.dstack([a, np.ones((h, w))]).astype(np.float32).ravel()); im.update(); sc = bpy.context.scene; s = sc.render.image_settings; s.file_format = 'OPEN_EXR'; s.color_mode = 'RGB'; s.color_depth = '16'; s.exr_codec = 'DWAA'; sc.view_settings.view_transform = 'Raw'; im.save_render(fn, scene=sc)
def denoise():
    """every chart is denoised with mirrored padding, so its neighbours in the atlas cannot disturb its edges"""
    from scipy.ndimage import gaussian_filter, median_filter
    D = pickle.load(open(f'{CA}/scene.pkl', 'rb')); R = np.concatenate([p['rect'] for _, p in D['G']['lm']]).astype(int); Zn = [k[0] for k, p in D['G']['lm'] for _ in p['rect']]; PAD = 14; W = 3072; pos = []; x = y = row = 0
    for i in np.argsort(-R[:, 3]):
        w, h = R[i, 2] - 2 + 2 * PAD, R[i, 3] - 2 + 2 * PAD
        if x + w > W: x, y, row = 0, y + row, 0
        pos.append((i, x, y)); x += w; row = max(row, h)
    H_ = y + row
    for c in COMPS:
        fn = f'{CA}/lm_{c}.npy'
        if not os.path.exists(fn): print('missing', c); continue
        q = np.load(fn); big = np.zeros((H_, W, 3), np.float32); sm = {}
        for i, X, Y in pos:
            x, y, w, h = R[i]; a = q[y + 1:y + h - 1, x + 1:x + w - 1]; m = a[..., 3] > .5; a = np.where(m[..., None], a[..., :3], 0)
            if not m.any(): continue
            a = dilate(a, m, max(a.shape[:2]) if m.mean() < .5 else 6); lim = np.percentile(a.mean(2), 99.5) * 3 + 1e-6; a = a * np.minimum(1, lim / np.maximum(a.mean(2), 1e-9))[..., None]
            big[Y:Y + h - 2 + 2 * PAD, X:X + w - 2 + 2 * PAD] = np.pad(a, ((PAD, PAD), (PAD, PAD), (0, 0)), 'symmetric')
        r = np.maximum(np.nan_to_num(oidn(big)), 0); out = np.zeros((ATL, ATL, 3), np.float32); cov = np.zeros((ATL, ATL), bool)
        for i, X, Y in pos:
            x, y, w, h = R[i]; a = r[Y + PAD:Y + PAD + h - 2, X + PAD:X + PAD + w - 2]; n = min(a.shape[:2])
            if n <= 12: a = gaussian_filter(a, (4, 4, 0), mode='nearest')       # slivers: too narrow for the denoiser
            elif n <= 32:                                                       # narrow bands: average the leftover noise along their length
                ax = int(np.argmax(a.shape[:2])); L_ = a.shape[ax]; q_ = min(31, L_ // 2 * 2 - 1); a = median_filter(a, (q_, 5, 1) if ax == 0 else (5, q_, 1), mode='nearest'); a = gaussian_filter(a, (9, 2, 0) if ax == 0 else (2, 9, 0), mode='nearest')
            else:
                f = median_filter(a, (9, 9, 1), mode='nearest'); e = np.minimum.reduce(np.meshgrid(*[np.minimum(np.arange(k), np.arange(k)[::-1]) for k in a.shape[1::-1]])); k = np.clip(1 - (e - 1) / 3, 0, 1)[..., None]; a = a * (1 - k) + f * k
            if Zn[i] not in ('ext', 'site', 'garden'): a = tame(a)
            out[y + 1:y + h - 1, x + 1:x + w - 1] = a; cov[y + 1:y + h - 1, x + 1:x + w - 1] = True
        out = dilate(out, cov, 3); print(c, 'mean', q[cov][:, :3].mean(0), '->', out[cov].mean(0), flush=True); np.save(f'{CA}/lmd_{c}.npy', out); saveexr(out, f'{OUT}/lm_{c}.exr')
def smooth(p, L, it=3):
    from scipy.sparse import coo_matrix
    v, n, f = p['v'], p['n'], p['f']; key = np.unique(np.round(v * 2000).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); o = np.argsort(key, kind='stable'); a, b = o[:-1], o[1:]; k = key[a] == key[b]; E = np.r_[f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]], np.c_[a[k], b[k]]]; E = np.r_[E, E[:, ::-1]]; i, j = E.T; d = np.linalg.norm(v[i] - v[j], axis=1); w = np.clip((n[i] * n[j]).sum(1), 0, 1) ** 12 * np.exp(-d / .08); N = len(v)
    for _ in range(it):
        g = np.log(L.mean(1) + .002); ww = w * np.exp(-np.abs(g[i] - g[j]) * .8); W = coo_matrix((ww, (i, j)), (N, N)).tocsr(); s = np.asarray(W.sum(1)).ravel() + 1.; L = (L + W @ L) / s[:, None]
    return L
def relight(D, L, ao):
    """noise removal for the vertex light: divide out short-range occlusion, average over ~100 neighbours that face the same way in the same room, put the occlusion back"""
    from scipy.spatial import cKDTree
    G = D['G']['vc']; off = np.cumsum([0] + [len(p['v']) for _, p in G]); Z = {}; O = {c: np.array(L[c], np.float32) for c in L}
    for i, (k, _) in enumerate(G): Z.setdefault(k[0], []).append(i)
    A = np.clip(ao, 0, 1) * .92 + .08
    for z, ids in Z.items():
        out = z in ('ext', 'site', 'garden'); K, sp, sn = (28, .10, .35) if out else (110, .24, .55); I = np.concatenate([np.arange(off[i], off[i + 1]) for i in ids]); v = np.concatenate([G[i][1]['v'] for i in ids]); n = np.concatenate([G[i][1]['n'] for i in ids]); a = A[I]; F = np.c_[v / sp, n / sn].astype(np.float32); K = min(K, len(F)); tree = cKDTree(F); R = {c: L[c][I] for c in L}; aw = a.astype(np.float32); P = {c: np.empty_like(R[c]) for c in L}
        for it in range(2):
            for s in range(0, len(F), 60000):
                d, j = tree.query(F[s:s + 60000], k=K, workers=3); h = np.maximum(d[:, min(K - 1, K * 2 // 3)], 1e-3)[:, None]; h = np.minimum(np.maximum(h, .6), 4.); w = np.exp(-(d / h) ** 2 * 1.5).astype(np.float32)
                for c in L:
                    r = R[c][j]; g = r.mean(2) / aw[j]
                    if c == 'lamps': l = np.log(g + .01); w2 = w * np.exp(-np.abs(l - l[:, :1]) * (.35 if it == 0 else .9))
                    else: w2 = w
                    P[c][s:s + 60000] = (r * w2[..., None]).sum(1) / (w2 * aw[j]).sum(1)[:, None]
            if it == 0 and not out: R = {c: P[c].copy() for c in L}; aw = np.ones(len(F), np.float32)
            else: break
        if not out:   # rug edges are tucked inside their rolled hem: they bake black and would bleed a dark rim over the rug
            rug = np.concatenate([np.full(len(G[i][1]['v']), G[i][0][1] in ('rug', 'wool_grey', 'towel')) for i in ids]); h = v[:, 2] - np.where(v[:, 2] > 2.5, 2.9, 0); a = np.where(rug & (np.abs(h) < .05) & (n[:, 2] > 0), np.maximum(a, .85), a)
        for c in L: O[c][I] = P[c] * a[:, None]
        print('relight', z, len(F), flush=True)
    return O
def tame(c):
    """sunlit lawn throws a very green bounce into the garden rooms; a camera's white balance would hold it back"""
    c = np.array(c, np.float32); lim = (c[..., 0] + c[..., 2]) * .53; e = np.maximum(c[..., 1] - lim, 0) * .75; c[..., 0] += e * .3; c[..., 1] -= e * .7; c[..., 2] += e * .3; return c
def u8(a): return np.ascontiguousarray(a).view(np.uint8).reshape(len(a), -1)
def octs(n): return np.clip(np.round(n * 127), -127, 127).astype(np.int8)
def vload(c, n):
    fn = f'{CA}/vc_{c}.npy'; q = np.load(fn) if os.path.exists(fn) else np.zeros((0, 3), np.float32)
    if len(q) != n: print('no matching vertex light for', c); return np.zeros((n, 3), np.float32)
    return q
def geometry():
    t = time.time(); D = pickle.load(open(f'{CA}/scene.pkl', 'rb')); M = json.load(open(f'{OUT}/materials.json')); nv = [len(p['v']) for _, p in D['G']['vc']]; off = np.cumsum([0] + nv); L = {c: vload(c, off[-1]) for c in COMPS}; Lp = {c: (np.load(f'{CA}/pt_{c}.npy').reshape(-1, 3, 3).mean(1) if os.path.exists(f'{CA}/pt_{c}.npy') else np.zeros((len(D['pts']), 3))) for c in COMPS}; mx = {c: float(np.percentile(L[c], 99.9)) + 1e-6 for c in COMPS}; os.makedirs('/tmp/geo', exist_ok=True); raw = open('/tmp/geo/raw.bin', 'wb'); man = []; pos_ = 0
    if os.path.exists(f'{CA}/vc_ao.npy'): L = relight(D, L, np.load(f'{CA}/vc_ao.npy'))
    for (k, _), a, b in zip(D['G']['vc'], off[:-1], off[1:]):
        if k[0] not in ('ext', 'site', 'garden'):
            for c in COMPS: L[c][a:b] = tame(L[c][a:b])
    def emit(tag, k, p, light=None, lm=None):
        nonlocal pos_
        z, m, node = k; v = p['v'][:, [0, 2, 1]] * [1, 1, -1]; n = p['n'][:, [0, 2, 1]] * [1, 1, -1]; sz = M[m]['size']; uv = p['uv'] / np.array(sz); uv = uv - np.floor(uv.min(0)); lo, hi = v.min(0), v.max(0); ex = np.maximum(hi - lo, 1e-4); ul, uh = uv.min(0), uv.max(0); ue = np.maximum(uh - ul, 1e-5); N = len(v); buf = np.zeros((N, 32), np.uint8)
        buf[:, 0:6] = u8(np.round((v - lo) / ex * 65535).astype(np.uint16)); buf[:, 8:11] = u8(octs(n)); buf[:, 12:16] = u8(np.round((uv - ul) / ue * 65535).astype(np.uint16)); buf[:, 16:19] = np.round(np.clip(p['t'] / 4, 0, 1) ** .5 * 255).astype(np.uint8)
        if light is not None: buf[:, 20:32] = light
        if lm is not None: buf[:, 20:24] = u8(np.round(lm * 65535).astype(np.uint16))
        idx = p['f'].astype(np.uint32); raw.write(buf.tobytes()); raw.write(idx.tobytes()); r = lambda q: [round(float(x), 5) for x in q]; man.append(dict(t=tag, z=z, m=m, n=node, nv=N, ni=int(idx.size), at=pos_, lo=r(lo), ex=r(ex), ul=r(ul), ue=r(ue))); pos_ += N * 32 + idx.size * 4
    for k, p in D['G']['lm']: emit('lm', k, p, lm=p['lm'])
    for (k, p), a, b in zip(D['G']['vc'], off[:-1], off[1:]): emit('vc', k, p, light=np.concatenate([np.round(np.clip(smooth(p, L[c][a:b].astype(float), 1) / mx[c], 0, 1) ** (1 / 3) * 255).astype(np.uint8) for c in COMPS], 1))
    for k, p in D['G']['no']: emit('no', k, p)
    for name, v in D['protos'].items():
        for m, p in v: emit('proto', (name, m, ''), p)
    raw.close(); inst = {}; i = 0
    for k, q in D['inst'].items():
        a = np.array(q); l = np.stack([Lp[c][i:i + len(q)] for c in COMPS], 1).reshape(len(q), -1); i += len(q); inst[k] = [[round(float(x), 3) for x in r] for r in np.c_[a, l]]
    # taller backdrop added after the bake; it only fills the skyline, so it borrows light from its nearest neighbour
    r = np.random.default_rng(59); far = [(q[0], q[1], np.array(q[10:22])) for k in ('far_oak', 'far_beech', 'far_beech2', 'far_spruce', 'far_pine') for q in inst.get(k, [])]
    def extra(k, x, y, sc, tint=1.): l = min(far, key=lambda a: (a[0] - x) ** 2 + (a[1] - y) ** 2)[2]; t = r.uniform(.85, 1.08) * tint; inst.setdefault(k, []).append([round(float(v), 3) for v in (x, y, -.2, r.uniform(0, 6.28), sc * r.uniform(.94, 1.08), 0, 0, t, t, t, *l)])
    for x, y, k, sc in ((-13, 31, 'far_beech', 1.7), (-7, 34, 'far_oak', 1.9), (-1, 32, 'far_beech2', 1.8), (5, 35, 'far_pine', 2.0), (10, 33, 'far_oak', 1.85), (16, 34, 'far_beech', 1.9), (21, 33, 'far_spruce', 1.8), (27, 35, 'far_oak', 1.9), (32, 32, 'far_pine', 1.9), (37, 30, 'far_beech2', 1.7), (-9, -31, 'far_beech', 1.9), (6, -36, 'far_oak', 2.0)): extra(k, x, y, sc)
    for x, y, k, sc in ((-10, 41, 'far_oak', 1.75), (-3, 46, 'far_pine', 1.85), (3, 43, 'far_beech', 1.8), (8, 50, 'far_spruce', 1.75), (13, 44, 'far_oak', 1.8), (18, 51, 'far_pine', 1.9), (23, 45, 'far_beech2', 1.75), (28, 48, 'far_spruce', 1.7), (33, 43, 'far_oak', 1.7), (40, 41, 'far_beech', 1.7), (-17, 45, 'far_beech2', 1.8), (44, 28, 'far_oak', 1.6), (46, 14, 'far_pine', 1.7), (43, 5, 'far_beech', 1.6), (-22, 38, 'far_pine', 1.7), (-27, 22, 'far_oak', 1.6), (-27, 6, 'far_pine', 1.6), (-14, -28, 'far_oak', 1.7), (-5, -33, 'far_pine', 1.75), (-24, -30, 'far_beech', 1.7), (-34, -26, 'far_spruce', 1.6), (-20, -36, 'far_beech2', 1.8), (1, -34, 'far_beech', 1.35), (48, -30, 'far_oak', 1.6), (40, -32, 'far_beech', 1.4), (-36, -9, 'far_oak', 1.3), (-31, 14, 'far_beech', 1.6), (12, 58, 'far_beech', 2.1), (0, 60, 'far_oak', 2.1), (26, 60, 'far_oak', 2.1)): extra(k, x, y, sc * 1.3)
    for c in D['colliders']:                        # leave room to walk past the deck chair on the balcony
        if c[6] == 'chair' and c[2] > 2.8 and c[1] < 1 and c[0] > 7: c[:] = [7.72, .54, 2.9, 8.5, 1.4, 3.75, 'chair']
    json.dump(dict(groups=man, lmax=[mx[c] for c in COMPS], inst=inst, colliders=D['colliders'], floors=D['floors'], lamps=[dict(p=d['p'], c=d['c'], w=d['w'], kind=d['kind']) for d in D['lamps']], nodes=D['nodes'], tufts=D['tufts']), open('/tmp/geo/man.json', 'w'), separators=(',', ':')); print('groups', len(man), 'raw MB', pos_ / 1e6, mx, '%.0fs' % (time.time() - t)); subprocess.run(['node', f'{H}/pack.mjs', '/tmp/geo', OUT], check=True)
if __name__ == '__main__': [globals()[a]() for a in sys.argv[1:]]
