"""Scene accumulator. Z-up metres. Every part keeps split vertices with explicit normals, metre UVs and an albedo tint.
mode 'lm' = quads only, baked to lightmap charts;  'vc' = light baked per vertex;  'no' = unlit by bake (glass, foliage)."""
import bpy, numpy as np, math, json
from collections import defaultdict
rng = np.random.default_rng(1959)

class Scene:
    def __init__(s):
        s.parts = defaultdict(list)      # (zone, mat, mode, node) -> [dict]
        s.zone, s.node, s.M, s.tint, s.ld = 'ext', '', np.eye(4), (1, 1, 1), 28
        s.colliders, s.floors, s.lamps, s.nodes, s.inst = [], [], [], {}, defaultdict(list)
        s.stack = []
    # -- transforms ------------------------------------------------------
    def push(s, x=0, y=0, z=0, rz=0, rx=0, ry=0, sc=1):
        s.stack.append(s.M.copy()); s.M = s.M @ T(x, y, z) @ R(rz, 'z') @ R(rx, 'x') @ R(ry, 'y') @ np.diag([*(np.ones(3) * sc), 1.]); return s
    def pop(s): s.M = s.stack.pop()
    def __enter__(s): return s
    def __exit__(s, *a): s.pop()
    def at(s, x=0, y=0, z=0, rz=0, rx=0, ry=0, sc=1): return s.push(x, y, z, rz, rx, ry, sc)
    def pt(s, p): return (s.M @ np.array([*p, 1.]))[:3]
    def add(s, mat, v, f, n=None, uv=None, tint=None, mode='vc', chart=None, ld=None, smooth=None):
        v = np.asarray(v, float); f = np.asarray(f, int).reshape(-1, 3)
        if n is None: v, f, n, uv = autosmooth(v, f, uv, 35 if smooth is None else smooth)
        n = np.asarray(n, float)
        if uv is None: uv = boxuv(v, n)
        w = v @ s.M[:3, :3].T + s.M[:3, 3]; A = np.linalg.inv(s.M[:3, :3]).T; n = n @ A.T; n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
        if np.linalg.det(s.M[:3, :3]) < 0: f = f[:, ::-1]
        t = np.clip(np.broadcast_to(np.asarray(s.tint if tint is None else tint, float), (len(w), 3)), 0, 4) ** 2.2   # tints are authored in sRGB-ish space
        s.parts[(s.zone, mat, mode, s.node)].append(dict(v=w, f=f, n=n, uv=np.asarray(uv, float), t=t, ld=ld or s.ld, simp=getattr(s, 'simp', False)))
    # -- registries --------------------------------------------------------
    def collide(s, x0, y0, x1, y1, z0=0, z1=2.5, tag=''):
        c = np.array([s.pt((x, y, 0)) for x in (x0, x1) for y in (y0, y1)]); z = s.M[2, 3]; r = lambda q: round(float(q), 3)
        s.colliders.append([r(c[:, 0].min()), r(c[:, 1].min()), r(z + z0), r(c[:, 0].max()), r(c[:, 1].max()), r(z + z1), tag])
    def floor(s, x0, y0, x1, y1, z, z1=None, axis=None): s.floors.append([x0, y0, x1, y1, z, z if z1 is None else z1, axis or ''])
    def lamp(s, p, col=(1, .62, .30), power=12, r=.05, kind='point', size=None, rot=None): s.lamps.append(dict(p=[float(q) for q in s.pt(p)], c=list(col), w=power, r=r, kind=kind, zone=s.zone, size=size))
    # -- primitives ----------------------------------------------------------
    def quad(s, mat, p, uvdir=None, tint=None, mode='lm', ld=None, uv=None):
        """p: 4 corners ccw. uvdir: world dir for U (grain)."""
        p = np.asarray(p, float); n = np.cross(p[1] - p[0], p[3] - p[0]); n /= np.linalg.norm(n)
        if uv is None:
            u = np.asarray(uvdir if uvdir is not None else p[1] - p[0], float); u = u - n * (u @ n); u /= np.linalg.norm(u); w = np.cross(n, u); uv = np.stack([p @ u, p @ w], -1)
        s.add(mat, p, [(0, 1, 2), (0, 2, 3)], np.repeat(n[None], 4, 0), uv, tint, mode, ld=ld)
    def box(s, mat, a, b, grain=None, faces='xXyYzZ', tint=None, mode='lm', ld=None, jitter=0):
        x0, y0, z0 = a; x1, y1, z1 = b; G = {'x': (1, 0, 0), 'y': (0, 1, 0), 'z': (0, 0, 1)}; d = np.abs(np.subtract(b, a)); g = grain or 'xyz'[int(np.argmax(d))]
        o = rng.uniform(0, 3, 2) if jitter else np.zeros(2)
        Q = {'x': [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)], 'X': [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], 'y': [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)],
             'Y': [(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)], 'z': [(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)], 'Z': [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]}
        for f in faces:
            u = G[g] if g != f.lower() else G[{'x': 'y', 'y': 'z', 'z': 'x'}[g]]; p = np.array(Q[f], float); n = np.cross(p[1] - p[0], p[3] - p[0]); n /= np.linalg.norm(n); u = np.array(u, float); w = np.cross(n, u); s.quad(mat, p, tint=tint, mode=mode, ld=ld, uv=np.stack([p @ u + o[0], p @ w + o[1]], -1))
    def bbox(s, mat, a, b, r=.004, grain=None, tint=None, tess=.16, mode='vc', skip='', seg=1):
        """bevelled box with rounded-looking edges; main faces tessellated so per-vertex light can vary"""
        a, b = np.minimum(a, b).astype(float), np.maximum(a, b).astype(float); d = b - a; r = min(r, d.min() * .45); g = 'xyz'.index(grain) if grain else int(np.argmax(d)); o = rng.uniform(0, 3, 2)
        c, h = (a + b) / 2, d / 2; V, F, N, UV = [], [], [], []; nb = 0
        for ax in range(3):
            for sg in (-1, 1):
                if 'xyz'[ax] == skip and sg == -1 or 'XYZ'[ax] == skip and sg == 1: continue
                i, j = (ax + 1) % 3, (ax + 2) % 3
                if sg < 0: i, j = j, i
                def axis(k): m = max(1, int(math.ceil(d[k] / tess))); q = np.linspace(-h[k] + r, h[k] - r, m + 1); return np.concatenate([[-h[k] + r * .293], q, [h[k] - r * .293]])
                P, Q = axis(i), axis(j); nu, nv = len(P), len(Q); PP, QQ = np.meshgrid(P, Q, indexing='ij'); p = np.zeros((nu, nv, 3)); p[..., i] = PP; p[..., j] = QQ; p[..., ax] = sg * h[ax]; n = np.zeros_like(p); n[..., ax] = sg
                ei = np.zeros((nu, nv)); ej = np.zeros((nu, nv)); ei[0], ei[-1] = -1, 1; ej[:, 0], ej[:, -1] = -1, 1; m = (ei != 0) | (ej != 0); p[..., ax] = np.where(m, sg * (h[ax] - r * .293), p[..., ax]); n[..., i] += ei; n[..., j] += ej
                n /= np.linalg.norm(n, axis=-1, keepdims=True); id_ = np.arange(nu * nv).reshape(nu, nv) + nb; A, B, C, D = id_[:-1, :-1], id_[1:, :-1], id_[1:, 1:], id_[:-1, 1:]; F.append(np.stack([A, B, C, A, C, D], -1).reshape(-1, 3))
                w = p + c; ui = g if g != ax else (ax + 1) % 3; vi = 3 - ui - ax; UV.append(np.stack([w[..., ui] + o[0], w[..., vi] + o[1]], -1).reshape(-1, 2)); V.append(w.reshape(-1, 3)); N.append(n.reshape(-1, 3)); nb += nu * nv
        s.add(mat, np.concatenate(V), np.concatenate(F), np.concatenate(N), np.concatenate(UV), tint, mode)
    def lathe(s, mat, prof, seg=28, tint=None, mode='vc', smooth=40, uvs=1.0, arc=2 * math.pi, a0=0):
        """prof: [(r,z)...] bottom->top outside; revolve about z"""
        prof = np.asarray(prof, float); a = np.linspace(a0, a0 + arc, seg + 1); m = len(prof); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))]); rm = max(prof[:, 0].max(), 1e-3)
        d = np.diff(prof, axis=0); nn = np.stack([d[:, 1], -d[:, 0]], -1); nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-12
        rings = []                                  # split profile at sharp corners
        for i in range(m):
            p, q = nn[max(i - 1, 0)], nn[min(i, m - 2)]
            if 0 < i < m - 1 and p @ q < math.cos(math.radians(smooth)): rings += [(i, p, 0), (i, q, 1)]
            else: rings.append((i, (p + q) / (np.linalg.norm(p + q) + 1e-9), 2))
        V, N, U, F = [], [], [], []; ca, sa = np.cos(a), np.sin(a)
        for i, n, k in rings: r, z = prof[i]; V.append(np.stack([r * ca, r * sa, np.full(seg + 1, z)], -1)); N.append(np.stack([n[0] * ca, n[0] * sa, np.full(seg + 1, n[1])], -1)); U.append(np.stack([a * rm * uvs, np.full(seg + 1, L[i]) * uvs], -1))
        for j in range(len(rings) - 1):
            if rings[j][0] == rings[j + 1][0]: continue
            k = np.arange(seg) + j * (seg + 1); F.append(np.stack([k, k + 1, k + seg + 2, k, k + seg + 2, k + seg + 1], -1).reshape(-1, 3))
        s.add(mat, np.concatenate(V), np.concatenate(F), np.concatenate(N), np.concatenate(U), tint, mode)
    def cyl(s, mat, r, h, r1=None, seg=16, cap=True, tint=None, mode='vc', bev=.0, z0=0):
        r1 = r if r1 is None else r1; b = min(bev, h * .4); p = ([(1e-4, z0)] if cap else []) + ([(r - b, z0), (r, z0 + b)] if b else [(r, z0)]) + ([(r1, z0 + h - b), (r1 - b, z0 + h)] if b else [(r1, z0 + h)]) + ([(1e-4, z0 + h)] if cap else []); s.lathe(mat, p, seg, tint, mode, smooth=50)
    def tube(s, mat, pts, r, seg=8, tint=None, mode='vc', cap=True, uvs=1.0):
        P = np.asarray(pts, float); n = len(P); r = np.broadcast_to(np.asarray(r, float), (n,)); d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-12
        u = np.cross(d[0], [0, 0, 1.] if abs(d[0][2]) < .9 else [1., 0, 0]); u /= np.linalg.norm(u); fr = []
        for i in range(n): u = u - d[i] * (u @ d[i]); u /= np.linalg.norm(u) + 1e-12; fr.append((u, np.cross(d[i], u)))
        a = np.linspace(0, 2 * math.pi, seg + 1); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); V, N, U, F = [], [], [], []
        for i in range(n): k = np.cos(a)[:, None] * fr[i][0] + np.sin(a)[:, None] * fr[i][1]; V.append(P[i] + k * r[i]); N.append(k); U.append(np.stack([np.full(seg + 1, L[i]) * uvs, a * r.max() * uvs], -1))
        for i in range(n - 1): k = np.arange(seg) + i * (seg + 1); F.append(np.stack([k, k + 1, k + seg + 2, k, k + seg + 2, k + seg + 1], -1).reshape(-1, 3))
        V, N, U, F = map(np.concatenate, (V, N, U, F)); V, N, U, F = list(V), list(N), list(U), list(F)
        if cap:
            for i, sg in ((0, -1), (n - 1, 1)):
                b = len(V); V += [P[i]] + [P[i] + (np.cos(q) * fr[i][0] + np.sin(q) * fr[i][1]) * r[i] for q in a]; N += [d[i] * sg] * (seg + 2); U += [(0, 0)] * (seg + 2); F += [((b, b + 1 + k, b + 2 + k) if sg > 0 else (b, b + 2 + k, b + 1 + k)) for k in range(seg)]
        s.add(mat, V, F, N, U, tint, mode)
    def surf(s, mat, P, tint=None, mode='vc', uv=None, flip=False, closeu=False, uvs=1.0, both=False):
        """parametric grid P[nu,nv,3] -> smooth surface"""
        P = np.asarray(P, float); nu, nv = P.shape[:2]; du = np.gradient(P, axis=0); dv = np.gradient(P, axis=1)
        if closeu: du[0] = du[-1] = (P[1] - P[-2]) / 2
        n = np.cross(du, dv); l = np.linalg.norm(n, axis=-1, keepdims=True); bad = l[..., 0] < 1e-10; n = n / (l + 1e-12)
        if bad.any():                         # degenerate rows (poles): borrow the inward neighbour
            for lo, hi, ax in ((0, 1, 1), (-1, -2, 1), (0, 1, 0), (-1, -2, 0)):
                k = np.take(n, hi, ax); d = np.take(n, lo, ax); m = np.linalg.norm(d, axis=-1) < .5
                if m.any():
                    av = k[np.linalg.norm(k, axis=-1) > .5]; av = av.mean(0) if len(av) else np.array([0, 0, 1.]); av = av / (np.linalg.norm(av) + 1e-9); k = np.where((np.linalg.norm(k, axis=-1) > .5)[..., None], av if m.all() else k, av); d = np.where(m[..., None], k, d); sl = [slice(None)] * 3; sl[ax] = lo; n[tuple(sl)] = d
        id_ = np.arange(nu * nv).reshape(nu, nv); A, B, C, D = id_[:-1, :-1], id_[1:, :-1], id_[1:, 1:], id_[:-1, 1:]; F = np.stack([A, B, C, A, C, D], -1).reshape(-1, 3)
        if flip: F = F[:, ::-1]; n = -n
        if uv is None:
            su = np.concatenate([np.zeros((1, nv)), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=-1), 0)]); sv = np.concatenate([np.zeros((nu, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=-1), 1)], 1); uv = np.stack([su, sv], -1) * uvs
        V, N, U = P.reshape(-1, 3), n.reshape(-1, 3), np.asarray(uv).reshape(-1, 2)
        if tint is not None and np.ndim(tint) == 3: tint = np.asarray(tint).reshape(-1, 3)
        s.add(mat, V, F, N, U, tint, mode)
        if both: s.add(mat, V - N * .004, F[:, ::-1], -N, U, tint, mode)
    def cushion(s, mat, w, d, h, n=5., e=.55, tint=None, nu=26, nv=12, dent=0, seam=True, tuft=None, wob=.006, uvs=1.0):
        """soft box centred at origin: superellipsoid, optional tufts [(x,y)] pressed into the top"""
        a = np.linspace(-math.pi, math.pi, nu * 2 + 1); b = np.linspace(-math.pi / 2, math.pi / 2, nv * 2 + 1); A, B = np.meshgrid(a, b, indexing='ij'); pw = lambda q, k: np.sign(q) * np.abs(q) ** k; k = 2 / n
        x = w / 2 * pw(np.cos(B), k * .75) * pw(np.cos(A), k); y = d / 2 * pw(np.cos(B), k * .75) * pw(np.sin(A), k); z = h / 2 * pw(np.sin(B), e); r = np.hypot(x / (w / 2), y / (d / 2)); z = z * (1 + .10 * (1 - np.clip(r, 0, 1) ** 2))
        ph = rng.uniform(0, 6, 4); z += wob * (np.sin(x * 9 + ph[0]) * np.sin(y * 8 + ph[1]) + .5 * np.sin(x * 21 + ph[2] + y * 13)) * (np.abs(z) / (h / 2))
        if dent: z -= dent * np.exp(-((x / (w * .3)) ** 2 + (y / (d * .3)) ** 2)) * (z > 0)
        for tx, ty in tuft or []: q = np.hypot(x - tx, y - ty); z -= (.030 * np.exp(-(q / .028) ** 2) + .014 * np.exp(-(q / .09) ** 2)) * (z > 0) * min(1, h / .1)
        s.surf(mat, np.stack([x, y, z], -1), tint=tint, uvs=uvs)
        if seam: c = nv; ring = np.stack([w / 2 * pw(np.cos(a), k) * 1.004, d / 2 * pw(np.sin(a), k) * 1.004, 0 * a], -1); s.tube(mat, ring, .0035, 5, tint=np.asarray(s.tint if tint is None else tint) * .8, cap=False)
    def poly(s, mat, pts, z0, z1, tint=None, mode='vc', smooth=35, axis='z'):
        """extrude a 2D outline (ccw)"""
        from mathutils.geometry import tessellate_polygon; from mathutils import Vector
        P = np.asarray(pts, float); n = len(P); tr = np.array(tessellate_polygon([[Vector((*p, 0)) for p in P]])); a = P[tr[:, 1]] - P[tr[:, 0]]; b = P[tr[:, 2]] - P[tr[:, 0]]; neg = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0] < 0; tr[neg] = tr[neg][:, ::-1]
        V = np.concatenate([np.c_[P, np.full(n, z0)], np.c_[P, np.full(n, z1)]]); i = np.arange(n); j = (i + 1) % n; F = np.concatenate([tr[:, ::-1], tr + n, np.stack([i, j, j + n], -1), np.stack([i, j + n, i + n], -1)])
        if axis == 'y': V = V[:, [0, 2, 1]] * [1, -1, 1]
        if axis == 'x': V = V[:, [2, 0, 1]]
        s.add(mat, V, F, tint=tint, mode=mode, smooth=smooth)
    def sphere(s, mat, r, sc=(1, 1, 1), seg=18, tint=None, mode='vc'):
        a = np.linspace(0, 2 * math.pi, seg + 1); b = np.linspace(-math.pi / 2, math.pi / 2, seg // 2 + 1); A, B = np.meshgrid(a, b, indexing='ij'); n = np.stack([np.cos(B) * np.cos(A), np.cos(B) * np.sin(A), np.sin(B)], -1); P = n * r * np.array(sc); id_ = np.arange(A.size).reshape(A.shape); q = np.stack([id_[:-1, :-1], id_[1:, :-1], id_[1:, 1:], id_[:-1, :-1], id_[1:, 1:], id_[:-1, 1:]], -1).reshape(-1, 3); N = n / np.array(sc); s.add(mat, P.reshape(-1, 3), q, N.reshape(-1, 3), np.stack([A * r, B * r], -1).reshape(-1, 2), tint, mode)
    def place(s, proto, p, rz=0, sc=1, tilt=(0, 0), tint=(1, 1, 1)): s.inst[proto].append([*[float(q) for q in s.pt(p)], float(rz), float(sc), float(tilt[0]), float(tilt[1]), *map(float, tint)])

def T(x, y, z): m = np.eye(4); m[:3, 3] = x, y, z; return m
def R(a, ax):
    c, k = math.cos(a), math.sin(a); m = np.eye(4); i, j = {'z': (0, 1), 'x': (1, 2), 'y': (2, 0)}[ax]; m[i, i] = m[j, j] = c; m[i, j] = -k; m[j, i] = k; return m
def boxuv(v, n):
    a = np.abs(n).argmax(1); uv = np.where((a == 2)[:, None], v[:, [0, 1]], np.where((a == 1)[:, None], v[:, [0, 2]], v[:, [1, 2]])); return uv
def autosmooth(v, f, uv, deg):
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); ar = np.linalg.norm(fn, axis=1); f = f[ar > 1e-14]; fn = fn[ar > 1e-14]; ar = ar[ar > 1e-14]; u = fn / ar[:, None]; c = math.cos(math.radians(deg))
    key = np.unique(np.round(v, 6), axis=0, return_inverse=True)[1].ravel(); inc = defaultdict(list)
    for i, t in enumerate(f):
        for k in t: inc[key[k]].append(i)
    out = {}; nv, nn, src, nf = [], [], [], np.zeros_like(f)
    for i, t in enumerate(f):
        for q, k in enumerate(t):
            js = np.array(inc[key[k]]); js = js[u[js] @ u[i] > c]; n = fn[js].sum(0); n = n / (np.linalg.norm(n) + 1e-15); kk = (int(k), *np.round(n, 3))
            if kk not in out: out[kk] = len(nv); nv.append(v[k]); nn.append(n); src.append(k)
            nf[i, q] = out[kk]
    return np.array(nv), nf, np.array(nn), (None if uv is None else np.asarray(uv)[src])
