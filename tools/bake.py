"""Light bake. python bake.py prep | bake <sky|sunA|sunB|lamps> [spp] | denoise
Charts for planar quads go to one 2048 atlas; everything else is baked per vertex."""
import bpy, sys, os, time, pickle, math, json, subprocess, tempfile, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); CA = f'{H}/cache'; ATL = 2048
SUNS = dict(sunA=((.42, -.86, .50), 5.0, (1, .80, .58)), sunB=((.75, .66, .40), 4.6, (1, .66, .38)))
def simplify(groups):
    d = tempfile.mkdtemp(); L = []
    for i, (k, p) in enumerate(groups): fn = f'{d}/{i}.bin'; L.append(fn); open(fn, 'wb').write(np.array([len(p['v']), p['f'].size], np.uint32).tobytes() + np.array([.0009, .22], np.float32).tobytes() + p['v'].astype(np.float32).tobytes() + p['n'].astype(np.float32).tobytes() + p['f'].astype(np.uint32).tobytes())
    open(d + '/list', 'w').write('\n'.join(L)); subprocess.run(['node', f'{H}/simplify.mjs', d + '/list'], check=True)
    for fn, (k, p) in zip(L, groups): f = np.fromfile(fn + '.out', np.uint32).astype(int); u, inv = np.unique(f, return_inverse=True); p['f'] = inv.reshape(-1, 3); [p.__setitem__(q, p[q][u]) for q in 'v n uv t'.split()]
def outward(p):
    """turn closed shells that were modelled inside out"""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    v, f = p['v'], p['f']; w = np.unique(np.round(v * 5000).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); g = w[f]; n = w.max() + 1; C = connected_components(coo_matrix((np.ones(len(g) * 2), (np.r_[g[:, 0], g[:, 1]], np.r_[g[:, 1], g[:, 2]])), (n, n)), False)[1]; c = C[g[:, 0]]; m = C.max() + 1; T = v[f]; k = np.maximum(np.bincount(c, minlength=m), 1)
    q = T - np.stack([np.bincount(c, T.mean(1)[:, a], m) / k for a in range(3)], 1)[c][:, None]; bad = np.bincount(c, np.einsum('ij,ij->i', q[:, 0], np.cross(q[:, 1], q[:, 2])), m) < -1e-7
    if bad.any(): h = bad[c]; p['f'] = f.copy(); p['f'][h] = f[h][:, [0, 2, 1]]; p['n'] = p['n'].copy(); u = np.unique(f[h]); p['n'][u] *= -1; print('turned outward:', bad.sum())
    return p
def cat(ps):
    b = np.cumsum([0] + [len(p['v']) for p in ps]); return {**{k: np.concatenate([p[k] for p in ps]) for k in ('v', 'n', 'uv', 't')}, 'f': np.concatenate([p['f'] + o for p, o in zip(ps, b)])}
def weld(p):
    """merge identical vertices (position, normal, uv, tint)"""
    K = np.c_[np.round(p['v'] * 2e4), np.round(p['n'] * 200), np.round(p['uv'] * 2e4), np.round(p['t'] * 255)].astype(np.int64); _, i, inv = np.unique(K, axis=0, return_index=True, return_inverse=True); f = inv.ravel()[p['f']]; f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]; return dict(v=p['v'][i], n=p['n'][i], uv=p['uv'][i], t=p['t'][i], f=f)
def pack(rects, W):
    """shelf packing; rects (n,2) ints -> positions, height"""
    o = np.lexsort((-rects[:, 0], -rects[:, 1])); P = np.zeros_like(rects); shelves = []; y = 0
    for i in o:
        w, h = rects[i]
        for s in shelves:
            if s[2] + w <= W and h <= s[1]: P[i] = s[2], s[0]; s[2] += w; break
        else: shelves.append([y, h, w]); P[i] = 0, y; y += h
    return P, y
def prep():
    import preview, matlib; t = time.time(); s = preview.scene(); matlib.dump(); G = {'lm': [], 'vc': [], 'no': []}; sg = []
    for (z, m, md, n), ps in s.parts.items():
        a = [p for p in ps if p['simp'] and md != 'lm']; b = [p for p in ps if not (p['simp'] and md != 'lm')]
        for q, si in ((a, 1), (b, 0)):
            if not q: continue
            p = cat(q)
            if md == 'lm': p['ld'] = np.array([x['ld'] for x in q])
            else: p = weld(p)
            if m == 'rubber' or (m == 'oldoak' and md == 'vc'): p = outward(p)
            G[md].append(((z, m, n), p)); si and sg.append(G[md][-1])
    simplify(sg); print('tris', {k: sum(len(p['f']) for _, p in v) for k, v in G.items()}, 'verts', {k: sum(len(p['v']) for _, p in v) for k, v in G.items()}, '%.0fs' % (time.time() - t))
    # charts
    Q = np.concatenate([p['v'].reshape(-1, 4, 3) for _, p in G['lm']]); ld = np.concatenate([p['ld'] for _, p in G['lm']]); a, b = np.linalg.norm(Q[:, 1] - Q[:, 0], axis=1), np.linalg.norm(Q[:, 3] - Q[:, 0], axis=1); rot = b > a; lo, hi = .5, 4
    for _ in range(18):
        k = (lo + hi) / 2; w = np.clip(np.round(np.maximum(a, b) * ld * k), 3, 1400).astype(int); h = np.clip(np.round(np.minimum(a, b) * ld * k), 3, 900).astype(int); P, y = pack(np.c_[w, h] + 2, ATL); lo, hi = (k, hi) if y <= ATL else (lo, k)
    k = lo; w = np.clip(np.round(np.maximum(a, b) * ld * k), 3, 1400).astype(int); h = np.clip(np.round(np.minimum(a, b) * ld * k), 3, 900).astype(int); P, y = pack(np.c_[w, h] + 2, ATL); x0, y0 = P[:, 0] + 1.5, P[:, 1] + 1.5; x1, y1 = x0 + w - 1, y0 + h - 1
    c = np.stack([np.c_[x0, y0], np.c_[x1, y0], np.c_[x1, y1], np.c_[x0, y1]], 1); c[rot] = c[rot][:, [0, 3, 2, 1]]; c = c / ATL; i = 0; print('ld scale', round(k, 2), 'rows used', y)
    for _, p in G['lm']: m = len(p['v']) // 4; p['lm'] = c[i:i + m].reshape(-1, 2); p['rect'] = np.c_[P[i:i + m], w[i:i + m] + 2, h[i:i + m] + 2]; i += m
    # instances get a light sample above their crown
    top = {'oak': 9, 'oak2': 9, 'beech': 8, 'beech2': 8, 'maple': 2.5, 'pine': 10, 'pine1': 10, 'spruce': 9, 'fern_big': .7, 'fern_small': .4, 'hosta': .42, 'shrub': 1.2, 'rhodo': 2.4, 'yew': 2.6, 'ivy': .16, 'ivyhang': .05, 'hydrangea': 1.2, 'hedge': 1.75, 'dryleaf': .04}
    pts = np.array([[q[0], q[1] - (.25 if k == 'ivyhang' else 0), q[2] + top.get(k, 11) * q[4]] for k, L in s.inst.items() for q in L]); protos = {k: [(m, weld(p)) for m, p in v] for k, v in s.protos.items()}
    pickle.dump(dict(G=G, inst=dict(s.inst), protos=protos, pts=pts, colliders=s.colliders, floors=s.floors, lamps=s.lamps, nodes=s.nodes, tufts=s.tufts), open(f'{CA}/scene.pkl', 'wb')); print('prep %.0fs' % (time.time() - t), 'inst', len(pts))
def load(): return pickle.load(open(f'{CA}/scene.pkl', 'rb'))
def setup(D):
    import blend; from types import SimpleNamespace as NS; blend.reset(); sc = bpy.context.scene; ob = {}
    for md in ('lm', 'vc', 'no'): ob[md] = blend.mesh(md, [(k[1], p) for k, p in D['G'][md]], True)
    n = len(D['pts']); e = .004; tri = np.array([[-e, -e, 0], [e, -e, 0], [0, e, 0]]); v = (D['pts'][:, None] + tri).reshape(-1, 3); ob['pt'] = blend.mesh('pt', [('white', dict(v=v, f=np.arange(n * 3).reshape(-1, 3), n=np.tile([0, 0, 1.], (n * 3, 1)), uv=np.zeros((n * 3, 2)), t=np.ones((n * 3, 3))))], True)
    me = ob['lm'].data; uv = me.uv_layers.new(name='LM'); li = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', li); L = np.concatenate([p['lm'] for _, p in D['G']['lm']]); uv.data.foreach_set('uv', L[li].astype(np.float32).ravel()); me.uv_layers.active = uv; uv.active_render = True
    pr = {k: blend.mesh('p_' + k, v, True) for k, v in D['protos'].items()}; [sc.collection.objects.unlink(o) for o in pr.values()]; blend.instances(NS(inst=D['inst']), pr); return sc, ob, blend
def ao(spp=48, dist=.45):
    """short-range occlusion per vertex: clean and cheap, so the noisy light can be smoothed without losing the contact shadows"""
    t = time.time(); D = load(); sc, ob, blend = setup(D); sc.render.engine = 'CYCLES'; c = sc.cycles; c.samples = spp; c.use_denoising = False; w = bpy.data.worlds.new('b'); sc.world = w; w.light_settings.distance = dist; b = sc.render.bake; b.margin = 0
    me = ob['vc'].data; a = me.color_attributes.new('bk', 'FLOAT_COLOR', 'POINT'); me.color_attributes.active_color = a; bpy.ops.object.select_all(action='DESELECT'); ob['vc'].select_set(True); bpy.context.view_layer.objects.active = ob['vc']; b.target = 'VERTEX_COLORS'
    bpy.ops.object.bake(type='AO', target='VERTEX_COLORS', use_clear=True, margin=0); q = np.empty(len(me.vertices) * 4, np.float32); me.color_attributes['bk'].data.foreach_get('color', q); q = q[::4]; np.save(f'{CA}/vc_ao.npy', q); print('ao %.0fs' % (time.time() - t), q.min(), q.mean(), q.max(), flush=True)
def bake(comp, spp=64, only=None):
    t = time.time(); D = load(); sc, ob, blend = setup(D); sc.render.engine = 'CYCLES'; c = sc.cycles; c.samples = spp; c.use_denoising = False; c.max_bounces = 8; c.diffuse_bounces = 7; c.glossy_bounces = 1; c.transmission_bounces = 4; c.transparent_max_bounces = 24; c.sample_clamp_indirect = 6 if comp != 'lamps' else 4; c.use_auto_tile = False; c.caustics_reflective = False; c.caustics_refractive = False; sc.render.use_persistent_data = True; direct = True
    if comp == 'sky': blend.world(1.0)
    elif comp == 'lamps': blend.lamps(NS_(D), 1.0)
    else: d, p, col = SUNS[comp]; blend.sun(d, p, .6, col); direct = False
    if comp != 'sky': w = bpy.data.worlds.new('b'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 0
    im = bpy.data.images.new('LMT', ATL, ATL, float_buffer=True, alpha=True); im.colorspace_settings.name = 'Non-Color'
    for m in ob['lm'].data.materials: n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = im; m.node_tree.nodes.active = n
    b = sc.render.bake; b.use_pass_direct = direct; b.use_pass_indirect = True; b.use_pass_color = False; b.margin = 0; out = {}; print('setup %.0fs' % (time.time() - t), flush=True)
    def go(o, tgt):
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; b.target = tgt; b.use_clear = True; bpy.ops.object.bake(type='DIFFUSE', target=tgt, use_clear=True, margin=0, pass_filter=({'DIRECT', 'INDIRECT'} if direct else {'INDIRECT'}))
    for k in ('pt', 'vc'):
        if only and k not in only: continue
        me = ob[k].data; a = me.color_attributes.new('bk', 'FLOAT_COLOR', 'POINT'); me.color_attributes.active_color = a; go(ob[k], 'VERTEX_COLORS'); q = np.empty(len(me.vertices) * 4, np.float32); a = me.color_attributes['bk']; a.data.foreach_get('color', q); np.save(f'{CA}/{k}_{comp}.npy', q.reshape(-1, 4)[:, :3]); print(k, '%.0fs' % (time.time() - t), q.reshape(-1, 4)[:, :3].mean(0), flush=True)
    if not only or 'lm' in only: go(ob['lm'], 'IMAGE_TEXTURES'); q = np.empty(ATL * ATL * 4, np.float32); im.pixels.foreach_get(q); np.save(f'{CA}/lm_{comp}.npy', q.reshape(ATL, ATL, 4)); print('lm %.0fs' % (time.time() - t), flush=True)
def patch(old, comps, spp=48):
    """after a small geometry change: keep the light of untouched groups and bake only the ones that differ from the previous scene.pkl (arrays next to it)"""
    A = pickle.load(open(old, 'rb'))['G']['vc']; D = load(); G = D['G']['vc']; src = os.path.dirname(old); oa, ob_ = [np.cumsum([0] + [len(p['v']) for _, p in g]) for g in (A, G)]; seen = {}; idx = {}
    def key(k, d): d[k] = d.get(k, -1) + 1; return k + (d[k],)
    for i, (k, _) in enumerate(A): idx[key(k, seen)] = i
    seen = {}; M = []
    for i, (k, p) in enumerate(G):
        j = idx.get(key(k, seen)); same = j is not None and len(A[j][1]['v']) == len(p['v']) and np.allclose(A[j][1]['v'], p['v']) and np.allclose(A[j][1]['n'], p['n']); M.append(j if same else None)
    sel = [i for i, j in enumerate(M) if j is None]; print('re-baking', [G[i][0] for i in sel], flush=True); parts = [(G[i][0][1], G[i][1]) for i in sel]; D['G']['vc'] = [g for i, g in enumerate(G) if i not in sel]
    for comp in comps:
        sc, ob, blend = setup(D); o = blend.mesh('sel', parts, True); sc.render.engine = 'CYCLES'; c = sc.cycles; c.samples = spp; c.use_denoising = False; c.max_bounces = 8; c.diffuse_bounces = 7; c.glossy_bounces = 1; c.transmission_bounces = 4; c.transparent_max_bounces = 24; c.sample_clamp_indirect = 6 if comp != 'lamps' else 4; c.caustics_reflective = c.caustics_refractive = False; w = bpy.data.worlds.new('b'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 0; pf = {'DIRECT', 'INDIRECT'}
        if comp == 'sky': blend.world(1.0)
        elif comp == 'lamps': blend.lamps(NS_(D), 1.0)
        elif comp == 'ao': w.light_settings.distance = .45
        else: d, p, col = SUNS[comp]; blend.sun(d, p, .6, col); pf = {'INDIRECT'}
        b = sc.render.bake; b.use_pass_color = False; b.margin = 0; a = o.data.color_attributes.new('bk', 'FLOAT_COLOR', 'POINT'); o.data.color_attributes.active_color = a; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; b.target = 'VERTEX_COLORS'
        bpy.ops.object.bake(type='AO', target='VERTEX_COLORS', margin=0) if comp == 'ao' else bpy.ops.object.bake(type='DIFFUSE', target='VERTEX_COLORS', margin=0, pass_filter=pf); q = np.empty(len(o.data.vertices) * 4, np.float32); o.data.color_attributes['bk'].data.foreach_get('color', q); q = q.reshape(-1, 4)[:, :3]; q = q[:, 0] if comp == 'ao' else q
        L = np.load(f'{src}/vc_{comp}.npy'); out = np.zeros((ob_[-1],) + L.shape[1:], np.float32); at = 0
        for i, j in enumerate(M):
            n = ob_[i + 1] - ob_[i]
            if j is None: out[ob_[i]:ob_[i + 1]] = q[at:at + n]; at += n
            else: out[ob_[i]:ob_[i + 1]] = L[oa[j]:oa[j + 1]]
        np.save(f'{CA}/vc_{comp}.npy', out); print('patched', comp, q.mean(), flush=True)
def NS_(D): from types import SimpleNamespace as NS; return NS(lamps=D['lamps'])
if __name__ == '__main__':
    a = sys.argv
    if a[1] == 'prep': prep()
    if a[1] == 'patch': patch(a[2], a[3].split(','), int(a[4]) if len(a) > 4 else 48)
    if a[1] == 'ao': ao(int(a[2]) if len(a) > 2 else 48)
    if a[1] == 'bake': [bake(k, int(a[3]) if len(a) > 3 else 64, a[4].split(',') if len(a) > 4 else None) for k in a[2].split(',')]
