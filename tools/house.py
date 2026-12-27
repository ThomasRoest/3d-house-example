"""Architecture of the house. X right along the street front, Y towards the garden, Z up. Ground floor = 0."""
from geo import *
HC, F1, H1 = 2.6, 2.9, 5.5            # ground ceiling, first floor, upper ceiling / soffit
YF, YB = 1.5, 11.6                    # front glazing plane, garden glazing plane
COLS = (3.6, 7.1, 10.6, 14.1)
STONE = [(.86, .50, .42), (.92, .58, .46), (.80, .45, .40), (.94, .66, .50), (.72, .43, .41), (.98, .72, .58), (.66, .42, .42), (.88, .54, .42), (.90, .62, .52), (.78, .52, .46)]
STONE = [tuple((v ** .58) * .58 + .42 * (.36 * c[0] ** .58 + .5 * c[1] ** .58 + .14 * c[2] ** .58) * (1.06, .98, .96)[i] for i, v in enumerate(c)) for c in STONE]

def wallrects(w0, w1, z0, z1, ops):
    """rect minus openings (u0,u1,za,zb) -> rect list"""
    xs = sorted({w0, w1, *[min(max(o[0], w0), w1) for o in ops], *[min(max(o[1], w0), w1) for o in ops]}); out = []
    for a, b in zip(xs, xs[1:]):
        m = (a + b) / 2; cuts = sorted((o[2], o[3]) for o in ops if o[0] < m < o[1]); z = z0
        for za, zb in cuts:
            if za > z + 1e-4: out.append((a, b, z, za))
            z = max(z, zb)
        if z < z1 - 1e-4: out.append((a, b, z, z1))
    i = 0
    while i < len(out) - 1:                   # merge equal-height neighbours
        p, q = out[i], out[i + 1]
        if abs(p[1] - q[0]) < 1e-5 and p[2:] == q[2:]: out[i:i + 2] = [(p[0], q[1], *p[2:])]
        else: i += 1
    return out

def face(s, side, c, u0, u1, z0, z1, mat, ops=(), grain='z', ld=None, tint=None):
    """wall face at coordinate c; side = direction the face looks: 'x','X','y','Y'"""
    for a, b, p, q in wallrects(u0, u1, z0, z1, ops):
        if side == 'X': P = [(c, a, p), (c, b, p), (c, b, q), (c, a, q)]
        if side == 'x': P = [(c, b, p), (c, a, p), (c, a, q), (c, b, q)]
        if side == 'y': P = [(a, c, p), (b, c, p), (b, c, q), (a, c, q)]
        if side == 'Y': P = [(b, c, p), (a, c, p), (a, c, q), (b, c, q)]
        s.quad(mat, P, (0, 0, 1) if grain == 'z' else ((0, 1, 0) if side in 'xX' else (1, 0, 0)), ld=ld, tint=tint)

def room(s, zone, x0, y0, x1, y1, z0, z1, floor, ceil, walls, ops=None, fdir=(1, 0, 0), cdir=(0, 1, 0), ld=30, void=None, nofloor=False):
    """walls: {'x0':mat,...}; ops: {'x0':[(u0,u1,za,zb)]} with z relative to z0"""
    s.zone = zone; ops = ops or {}
    if floor: s.quad(floor, [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], fdir, ld=ld * 1.15)
    if not nofloor: s.floor(x0, y0, x1, y1, z0)
    if ceil: s.quad(ceil, [(x0, y1, z1), (x1, y1, z1), (x1, y0, z1), (x0, y0, z1)], cdir, ld=ld * .7)
    for k, side, c, a, b in (('x0', 'X', x0, y0, y1), ('x1', 'x', x1, y0, y1), ('y0', 'Y', y0, x0, x1), ('y1', 'y', y1, x0, x1)):
        o = [(p[0], p[1], z0 + p[2], z0 + p[3]) for p in ops.get(k, [])]; m = walls.get(k)
        if m: face(s, side, c, a, b, z0, z1, m, o, ld=ld)
        for u0, u1, za, zb in wallrects(a, b, z0, z1, o):
            if za > z0 + .5: continue
            t = .07
            if k[0] == 'x': s.collide(c - t, u0, c + t, u1, za, zb)
            else: s.collide(u0, c - t, u1, c + t, za, zb)

def doorway(s, zone, ax, c0, c1, u0, u1, z0, h, mat='teak', leaf=None, hinge=0, ang=1.45, frame=.045, floor='wood_floor', leafmat='teak'):
    """opening through a wall between planes c0..c1 (thickness), lined with a timber frame"""
    s.zone = zone; P = lambda u, c, z: (c, u, z) if ax == 'x' else (u, c, z); e = .012; a, b = c0 - e, c1 + e
    for q0, q1, za, zb in ((u0, u0 + .03, z0, z0 + h), (u1 - .03, u1, z0, z0 + h), (u0, u1, z0 + h - .03, z0 + h)): s.bbox(mat, P(q0, a, za), P(q1, b, zb), .003, tess=.4, grain='z' if zb - za > 1 else ('y' if ax == 'x' else 'x'))
    for c, d in ((a - .012, a), (b, b + .012)):
        for q0, q1, za, zb in ((u0 - frame, u0 + .01, z0, z0 + h + frame), (u1 - .01, u1 + frame, z0, z0 + h + frame), (u0, u1, z0 + h - .01, z0 + h + frame)): s.bbox(mat, P(q0, c, za), P(q1, d, zb), .003, tess=.4, grain='z' if zb - za > 1 else ('y' if ax == 'x' else 'x'))
    p, q = P(u0, c0, z0), P(u1, c1, z0); x0, x1 = sorted((p[0], q[0])); y0, y1 = sorted((p[1], q[1])); s.quad(floor, [(x0, y0, z0 + .001), (x1, y0, z0 + .001), (x1, y1, z0 + .001), (x0, y1, z0 + .001)], ld=30); s.floor(x0 - .02, y0 - .1, x1 + .02, y1 + .1, z0)
    if leaf is not None:                   # leaf: which side it swings to (-1 / +1); hinge 0 -> at u0
        w = u1 - u0 - .07; hu = u0 + .035 if hinge == 0 else u1 - .035; hc = a - .0 if leaf < 0 else b; p = P(hu, hc, z0); base = (0 if hinge == 0 else math.pi) + (math.pi / 2 if ax == 'x' else 0); sg = leaf * (1 if hinge == 0 else -1) * (-1 if ax == 'x' else 1)
        with s.at(*p, rz=base + sg * ang):
            s.bbox(leafmat, (0, -.02, .008), (w, .02, h - .035), .003, grain='z', tess=.35)
            for q in (-1, 1): s.cyl('chrome', .011, .05, seg=10) if False else None; s.tube('chrome', [(w - .07, q * .02, 1.02), (w - .07, q * .065, 1.02), (w - .10, q * .072, 1.02), (w - .19, q * .07, 1.02)], .0085, 8)

def stonewall(s, o, u, w, h, ops=(), prot=.03, ext=(0, 0), seed=0, mode='vc', hs=(.13, .16, .19, .23, .27), lens=(.22, .58), dirty=0, back=True):
    """coursed rock-faced sandstone: o origin, u horizontal dir, outward normal = u x z. ops in local (u,z)."""
    r = np.random.default_rng(seed); o, u = np.array(o, float), np.array(u, float); z = np.array([0, 0, 1.]); n = np.cross(u, z)
    for a, b, p, q in wallrects(0, w, 0, h, ops): c = [o + u * a + z * p, o + u * b + z * p, o + u * b + z * q, o + u * a + z * q]; s.quad('mortar', c, u, mode='lm', ld=10)
    lv = sorted({0, h, *[v for k in ops for v in k[2:4] if 0 < v < h]}); zs = [0]
    for a, b in zip(lv, lv[1:]):
        rem = b - a; k = []
        while sum(k) < rem - .06: k.append(r.choice(hs))
        k = np.array(k) * rem / sum(k); zs += list(a + np.cumsum(k))
    V, F, N, U, C = [], [], [], [], []; nb = 0; g = .006
    for z0, z1 in zip(zs, zs[1:]):
        zm = (z0 + z1) / 2; cut = sorted((k[0], k[1]) for k in ops if k[2] < zm < k[3]); iv = []; x = -ext[0]
        for a, b in cut:
            if a > x + .02: iv.append((x, a))
            x = max(x, b)
        if x < w + ext[1] - .02: iv.append((x, w + ext[1]))
        for a, b in iv:
            L = []
            while sum(L) < b - a - .08: L.append(r.uniform(*lens) * (.7 + .5 * (z1 - z0) / .2))
            L = np.array(L or [1.]) * (b - a) / sum(L or [1.]); x = a
            for l in L:
                cells = [(x, x + l, z0, z1)]
                if z1 - z0 > .2 and r.random() < .22: m = z0 + (z1 - z0) * r.uniform(.4, .6); cells = [(x, x + l, z0, m), (x, x + l, m, z1)]
                x += l
                for xa, xb, za, zb in cells:
                    nu, nv = max(3, min(6, int((xb - xa) / .085))), max(3, min(4, int((zb - za) / .055))); a1 = np.linspace(0, 1, nu + 1); b1 = np.linspace(0, 1, nv + 1); A, B = np.meshgrid(a1, b1, indexing='ij'); e = np.minimum(np.minimum(A, 1 - A) * (xb - xa), np.minimum(B, 1 - B) * (zb - za)); dome = 1 - np.exp(-e / .018)
                    ph = r.uniform(0, 9, 6); rough = .4 * np.sin(A * (xb - xa) * 14 + ph[0] + B * 3) + .35 * np.sin(A * (xb - xa) * 27 + ph[1] - B * 4) + .5 * np.sin(B * 5 + ph[2] + A * 2) + r.normal(0, .35, A.shape); hh = prot * (.30 + dome * (.62 + r.uniform(-.12, .22) + .26 * rough)); hh = np.where(e <= 1e-6, prot * .30, hh)
                    jx, jz = r.uniform(0, .003, 2); X = xa + g + jx + A * (xb - xa - 2 * g - jx); Z = za + g + B * (zb - za - 2 * g - jz); P = o + X[..., None] * u + Z[..., None] * z + hh[..., None] * n
                    # skirt ring back to the mortar bed
                    ring = [(i, 0) for i in range(nu + 1)] + [(nu, j) for j in range(1, nv + 1)] + [(i, nv) for i in range(nu - 1, -1, -1)] + [(0, j) for j in range(nv - 1, 0, -1)]; fp = P.reshape(-1, 3); du = np.gradient(P, axis=0); dv = np.gradient(P, axis=1); nn = np.cross(du, dv); nn /= np.linalg.norm(nn, axis=-1, keepdims=True); id_ = np.arange((nu + 1) * (nv + 1)).reshape(nu + 1, nv + 1); q0, q1, q2, q3 = id_[:-1, :-1], id_[1:, :-1], id_[1:, 1:], id_[:-1, 1:]; ff = np.stack([q0, q1, q2, q0, q2, q3], -1).reshape(-1, 3)
                    ri = np.array([id_[i, j] for i, j in ring]); bk = fp[ri] - n * (prot * .30 + .004); cen = P.mean((0, 1)); m = len(ri); off = fp.shape[0]; sk = []; sn = fp[ri] - cen; sn -= n * (sn @ n)[:, None]; sn /= np.linalg.norm(sn, axis=1, keepdims=True)
                    k0 = np.arange(m); k1 = (k0 + 1) % m; sk = np.concatenate([np.stack([off + k0, off + m + k0, off + m + k1], -1), np.stack([off + k0, off + m + k1, off + k1], -1)])
                    ro = r.uniform(0, 1.6, 2); uvv = np.concatenate([np.stack([X.ravel() + ro[0], Z.ravel() + ro[1]], -1), np.stack([X.ravel()[ri] + ro[0], Z.ravel()[ri] + ro[1]], -1), np.stack([X.ravel()[ri] + ro[0], Z.ravel()[ri] + ro[1]], -1)])
                    t = np.array(STONE[r.integers(0, len(STONE))]) * r.uniform(.82, 1.12) * (1 - .35 * dirty * r.random()); 
                    if dirty and r.random() < .15 * dirty: t = t * np.array([.75, .95, .72])
                    V += [fp, fp[ri], bk]; N += [nn.reshape(-1, 3), sn, sn]; U.append(uvv); F += [ff + nb, sk + nb]; tot = off + 2 * m; C.append(np.repeat(t[None], tot, 0)); nb += tot
    s.add('sandrock', np.concatenate(V), np.concatenate(F), np.concatenate(N), np.concatenate(U), np.concatenate(C), mode)

def capstones(s, x0, y0, x1, y1, z, h=.10, along='x', seed=1, over=.04, mat='sandslab'):
    r = np.random.default_rng(seed); a, b = (x0, x1) if along == 'x' else (y0, y1); p = a
    while p < b - .05:
        q = min(b, p + r.uniform(.7, 1.2)); q = b if b - q < .35 else q; t = np.array(STONE[r.integers(0, 10)]) * r.uniform(.9, 1.15); g = .004
        if along == 'x': s.bbox(mat, (p + g, y0 - over, z), (q - g, y1 + over, z + h + r.uniform(-.006, .006)), .012, tint=t, tess=.25)
        else: s.bbox(mat, (x0 - over, p + g, z), (x1 + over, q - g, z + h + r.uniform(-.006, .006)), .012, tint=t, tess=.25)
        p = q

def glazing(s, zone, y, x0, x1, z0, z1, mull=(), skip=(), fr=.055, dep=.09, mat='frame', trans=(), ext='ext', glass='glass'):
    """timber/steel framed glass wall in the plane y; skip = panel indexes left open"""
    s.zone = ext; xs = [x0, *mull, x1]; b = lambda p, q, **k: s.bbox(mat, p, q, .004, tess=.5, **k)
    b((x0, y - dep / 2, z0), (x1, y + dep / 2, z0 + .05)); b((x0, y - dep / 2, z1 - fr), (x1, y + dep / 2, z1))
    for i, x in enumerate(xs): w = fr if 0 < i < len(xs) - 1 else fr * .8; c = x + (w / 2 if i == 0 else -w / 2 if i == len(xs) - 1 else 0); b((c - w / 2, y - dep / 2, z0 + .05), (c + w / 2, y + dep / 2, z1 - fr))
    for t in trans: b((x0, y - dep / 2, t - fr / 2), (x1, y + dep / 2, t + fr / 2))
    for i, (a, c) in enumerate(zip(xs, xs[1:])):
        if i in skip: continue
        zz = [z0 + .05, *trans, z1 - fr]
        for p, q in zip(zz, zz[1:]):
            s.quad(glass, [(a + fr * .5, y, p), (c - fr * .5, y, p), (c - fr * .5, y, q), (a + fr * .5, y, q)], mode='no')
            f = .035                           # inner sash
            for u0, u1, v0, v1 in ((a + fr * .5, a + fr * .5 + f, p, q), (c - fr * .5 - f, c - fr * .5, p, q), (a + fr * .5, c - fr * .5, p, p + f), (a + fr * .5, c - fr * .5, q - f, q)): s.bbox(mat, (u0, y - .028, v0), (u1, y + .028, v1), .004, tess=.6)
        s.collide(a, y - .06, c, y + .06, z0, z1)

def curtain(s, zone, x0, x1, y, z0, z1, folds=None, amp=.045, mat='linen_curtain', axis='x', seed=0):
    r = np.random.default_rng(seed + 77); s.zone = zone; w = x1 - x0; folds = folds or max(4, int(w / .10)); u = np.linspace(0, 1, folds * 8 + 1); v = np.concatenate([[0, .02, .045], np.linspace(.08, 1, 13)]); U, V_ = np.meshgrid(u, v, indexing='ij'); ph = r.uniform(0, 6, 5); wob = np.interp(u, np.linspace(0, 1, folds + 1), r.normal(0, .35, folds + 1))
    a = amp * (.30 + .70 * np.minimum(1, V_ * 5)) * (1 + .22 * np.sin(U * 9 + ph[0])); f = U * folds * 2 * np.pi + wob[:, None] * V_ * 2.2 + .5 * np.sin(V_ * 3 + ph[1]) * V_
    X = x0 + w * (U + .010 * np.sin(2 * f) * V_ + .012 * V_ * np.sin(U * 5 + ph[2])); Y = y + a * np.sin(f) + .012 * V_ * np.sin(U * 7 + ph[3]); Z = z1 - (z1 - z0) * V_ + .004 * np.sin(f)
    s.surf(mat, np.stack([X, Y, Z], -1) if axis == 'x' else np.stack([Y, X, Z], -1), flip=False, uvs=1)

def planks_wall(s, x0, x1, z0, z1, y, out, ops=(), bw=.118, seed=0, mat='wood_clad'):
    """vertical cladding boards as real geometry. out = -1 street, +1 garden"""
    r = np.random.default_rng(seed); n = round((x1 - x0) / bw); bw = (x1 - x0) / n; g = .0045
    s.zone = 'ext'; face(s, 'y' if out < 0 else 'Y', y, x0, x1, z0, z1, 'blackout', ops, ld=4)
    for i in range(n):
        a, b = x0 + i * bw + g, x0 + (i + 1) * bw - g; t = .92 + .16 * r.random(); o = r.uniform(0, 2.4, 2); d = .020 + r.uniform(0, .002)
        cuts = [(k[2], k[3]) for k in ops if k[0] < b - .01 and k[1] > a + .01]; z = z0; seg = []
        for za, zb in sorted(cuts): (za > z + .01) and seg.append((z, za)); z = max(z, zb)
        if z < z1 - .01: seg.append((z, z1))
        for za, zb in seg:
            zz = np.linspace(za, zb, max(2, int((zb - za) / .35) + 1)); prof = [(a, 0), (a, d - .003), (a + .003, d), (b - .003, d), (b, d - .003), (b, 0)]; nr = [(-1, 0), (-.9, .4), (-.3, .95), (.3, .95), (.9, .4), (1, 0)]
            if out > 0: prof = prof[::-1]; nr = nr[::-1]
            P = np.array([[(px, y + out * pd, q) for q in zz] for px, pd in prof]); N = np.array([[(nx, out * nd, 0) for q in zz] for nx, nd in nr]); UV = np.array([[(q + o[0], (px - a) * .98 + o[1]) for q in zz] for px, pd in prof]); m = len(zz); id_ = np.arange(6 * m).reshape(6, m); A, B, C, D = id_[:-1, :-1], id_[1:, :-1], id_[1:, 1:], id_[:-1, 1:]; F = np.stack([A, B, C, A, C, D], -1).reshape(-1, 3)
            s.add(mat, P.reshape(-1, 3), F, N.reshape(-1, 3), UV.reshape(-1, 2), (t, t, t))

def beam(s, a, b, mat='steel', r=.006): s.bbox(mat, a, b, r, tess=.6)

def window(s, zone, y, x0, x1, z0, z1, mull, out, wallt=.3, inner='teak'):
    s.zone = 'ext'; glazing(s, zone, y, x0, x1, z0, z1, mull, fr=.075, mat='frame'); yi = y - out * wallt
    e = .05; s.bbox('frame', (x0 - e, y + out * .02, z0 - .05), (x1 + e, y + out * .11, z0 - .005), .006, tess=.6)         # sill
    for a, b, p, q in ((x0 - e, x0, z0 - .01, z1 + e), (x1, x1 + e, z0 - .01, z1 + e), (x0, x1, z1, z1 + e)): s.bbox('frame', (a, y - .02, p), (b, y + out * .07, q), .004, tess=.6)
    s.zone = zone; lo, hi = sorted((y - out * .045, yi)); s.box(inner, (x0 - .001, lo, z0 - .04), (x1 + .001, hi - (0 if out > 0 else 0), z0), 'x', 'Z'); s.quad('plaster', [(x0, lo, z0), (x0, hi, z0), (x0, hi, z1), (x0, lo, z1)]); s.quad('plaster', [(x1, hi, z0), (x1, lo, z0), (x1, lo, z1), (x1, hi, z1)]); s.quad('plaster', [(x0, hi, z1), (x1, hi, z1), (x1, lo, z1), (x0, lo, z1)])
    d = -out * .02; s.bbox(inner, (x0 - .03, min(yi, yi + d), z0 - .045), (x1 + .03, max(yi, yi + d), z0), .004, tess=.6)

def skirting(s, zone, segs, z, mat='teak', h=.07):
    s.zone = zone
    for x0, y0, x1, y1 in segs: s.bbox(mat, (min(x0, x1), min(y0, y1), z), (max(x0, x1), max(y0, y1), z + h), .003, tess=.7)

def build(s):
    P, W = 'plaster', 'wood_panel'; D = 2.1
    # ---------------------------------------------------------------- rooms
    room(s, 'living', .5, YF, 10.4, 6.8, 0, HC, 'wood_floor', P, dict(x1=P, y1=P), dict(x0=[], x1=[(4.5, 5.8, 0, 2.2)], y0=[(.5, 10.4, 0, 9)], y1=[(4.0, 4.9, 0, D), (8.2, 9.8, 0, 2.2)]))
    room(s, 'hall', 10.55, YF, 14.0, 6.8, 0, H1, 'slate', None, dict(x0=P, x1=P), dict(x0=[(4.5, 5.8, 0, 2.2)], y0=[(10.5, 14, 0, 9)], y1=[(10.5, 14.1, 0, 9)]))
    face(s, 'y', 6.8, 10.55, 14.0, 0, HC, P, [(10.75, 11.75, 0, D)]); s.collide(10.55, 6.76, 10.75, 6.9, 0, 2.6); s.collide(11.75, 6.76, 14.0, 6.9, 0, 2.6)
    s.quad('wood_ceiling', [(10.55, 6.8, H1), (14, 6.8, H1), (14, YF, H1), (10.55, YF, H1)], (0, 1, 0), ld=20)
    room(s, 'studio', .5, 6.95, 5.4, YB, 0, H1, 'wood_floor', 'wood_ceiling', dict(x0=P, x1=P, y0=P), dict(y0=[(4.0, 4.9, 0, D)], y1=[(.5, 5.4, 0, 9)], x1=[(6.95, 8.2, F1, H1)]))
    room(s, 'dining', 5.55, 6.95, 11.9, YB, 0, HC, 'parquet', P, dict(x0=W, x1=P, y0=P), dict(y0=[(8.2, 9.8, 0, 2.2), (10.75, 11.75, 0, D)], y1=[(5.5, 12, 0, 9)], x1=[(7.4, 8.9, 0, 2.2)]))
    room(s, 'kitchen', 12.05, 6.95, 18.4, YB, 0, HC, 'slate', P, dict(x0=P, x1=P, y0=P), dict(x0=[(7.4, 8.9, 0, 2.2)], x1=[(7.1, 7.95, 0, D)], y1=[(12, 17.4, 0, 9)]), fdir=(.94, .34, 0))
    face(s, 'y', YB - .06, 17.4, 18.4, 0, HC, P)
    room(s, 'util', 18.55, 6.95, 22.3, YB - .1, 0, HC, 'slate', P, dict(x0=P, x1=P, y0=P, y1=P), dict(x0=[(7.1, 7.95, 0, D)], y1=[(20.0, 20.95, 0, D)]))
    room(s, 'garage', 14.3, 1.8, 22.3, 6.8, -1.2, HC, 'concrete', P, dict(x0=P, x1=P), dict(y0=[(14.9, 21.1, 0, 2.25)], y1=[])); stonewall(s, (14.3, 6.8, -1.2), (1, 0, 0), 8.0, 3.8, seed=5, prot=.02); face(s, 'Y', 1.8, 14.3, 22.3, -1.2, HC, P, [(14.9, 21.1, -1.2, 1.05)])
    WC = 'wood_ceiling'; fd = 'wood_floor'
    room(s, 'master', .5, YF, 7.1, 6.8, F1, H1, fd, WC, dict(x0=W, x1=P, y1=W), dict(y0=[(.5, 7.1, 0, 9)], y1=[(5.9, 6.75, 0, D)]))
    room(s, 'dress', 7.25, YF, 10.4, 6.8, F1, H1, fd, WC, dict(x0=P, x1=P, y1=P), dict(y0=[(7.2, 10.4, 0, 9)], y1=[(9.3, 10.15, 0, D)]))
    room(s, 'corridor', 5.55, 6.95, 22.3, 8.2, F1, H1, fd, WC, dict(x1=P), dict(x0=[(6.95, 8.2, 0, 9)], y0=[(5.9, 6.75, 0, D), (9.3, 10.15, 0, D), (10.55, 14.0, 0, 9), (14.6, 15.45, 0, D)], y1=[(8.9, 9.75, 0, D), (10.5, 11.35, 0, D), (14.7, 15.55, 0, D)]), cdir=(1, 0, 0))
    face(s, 'Y', 6.95, 5.55, 22.3, F1, H1, P, [(5.9, 6.75, F1, F1 + D), (9.3, 10.15, F1, F1 + D), (10.55, 14.0, F1, H1), (14.6, 15.45, F1, F1 + D)]); face(s, 'y', 8.2, 5.55, 22.3, F1, H1, P, [(8.9, 9.75, F1, F1 + D), (10.5, 11.35, F1, F1 + D), (14.7, 15.55, F1, F1 + D)])
    yb = 11.45
    room(s, 'guest', 14.15, 1.8, 22.3, 6.8, F1, H1, fd, WC, dict(x0=P, x1=P, y1=P), dict(y0=[(16.5, 20.7, .85, 2.25)], y1=[(14.6, 15.45, 0, D)])); face(s, 'Y', 1.8, 14.15, 22.3, F1, H1, P, [(16.5, 20.7, 3.75, 5.15)])
    room(s, 'bed2', 5.55, 8.35, 9.95, yb, F1, H1, fd, WC, dict(x0=P, x1=P, y0=P), dict(y0=[(8.9, 9.75, 0, D)], y1=[(6.3, 9.2, .95, 2.1)])); face(s, 'y', yb, 5.55, 9.95, F1, H1, W, [(6.3, 9.2, 3.85, 5.0)])
    room(s, 'bath', 10.1, 8.35, 14.1, yb, F1, H1, 'terrazzo', WC, dict(x0='tile', x1='tile', y0=P), dict(y0=[(10.5, 11.35, 0, D)], y1=[(10.9, 13.3, 1.1, 2.1)])); face(s, 'y', yb, 10.1, 14.1, F1, H1, 'tile', [(10.9, 13.3, 4.0, 5.0)])
    room(s, 'atelier', 14.25, 8.35, 22.3, yb, F1, H1, fd, WC, dict(x0=P, x1=P, y0=P), dict(y0=[(14.7, 15.55, 0, D)], y1=[(16.2, 20.4, .85, 2.1)])); face(s, 'y', yb, 14.25, 22.3, F1, H1, P, [(16.2, 20.4, 3.75, 5.0)])
    # landing edge towards the void + slab edges
    s.zone = 'hall'; s.quad(P, [(10.55, 6.9, HC), (14.0, 6.9, HC), (14.0, 6.9, F1), (10.55, 6.9, F1)]); s.quad(P, [(10.55, 6.9, HC), (10.55, 6.8, HC), (14, 6.8, HC), (14, 6.9, HC)]); s.quad(fd, [(10.55, 6.9, F1), (14, 6.9, F1), (14, 6.95, F1), (10.55, 6.95, F1)]); s.floor(10.5, 6.88, 14.0, 7, F1); s.quad(WC, [(10.55, 6.95, H1), (14, 6.95, H1), (14, 6.8, H1), (10.55, 6.8, H1)], (0, 1, 0))
    for x, sd in ((10.55, 'X'), (14.0, 'x')): face(s, sd, x, 6.8, 6.95, HC, H1, P)
    # doorways
    doorway(s, 'living', 'y', 6.8, 6.95, 4.0, 4.9, 0, D, 'cherry', leaf=1, hinge=0, leafmat='cherry'); doorway(s, 'living', 'y', 6.8, 6.95, 8.2, 9.8, 0, 2.2, 'cherry'); doorway(s, 'living', 'x', 10.4, 10.55, 4.5, 5.8, 0, 2.2, 'cherry'); doorway(s, 'hall', 'y', 6.8, 6.95, 10.75, 11.75, 0, D, 'cherry', floor='slate')
    doorway(s, 'dining', 'x', 11.9, 12.05, 7.4, 8.9, 0, 2.2, 'cherry', floor='slate'); doorway(s, 'kitchen', 'x', 18.4, 18.55, 7.1, 7.95, 0, D, 'cherry', leaf=1, hinge=0, floor='slate', leafmat='doorpaint')
    for z, u0, u1, y0, y1, lf, hg in (('master', 5.9, 6.75, 6.8, 6.95, -1, 1), ('dress', 9.3, 10.15, 6.8, 6.95, -1, 1), ('guest', 14.6, 15.45, 6.8, 6.95, -1, 0), ('bed2', 8.9, 9.75, 8.2, 8.35, 1, 1), ('bath', 10.5, 11.35, 8.2, 8.35, 1, 0), ('atelier', 14.7, 15.55, 8.2, 8.35, 1, 0)): doorway(s, z, 'y', y0, y1, u0, u1, F1, D, 'teak', leaf=lf, hinge=hg, floor=fd)
    # gallery opening to the studio
    s.zone = 'corridor'; s.quad(P, [(5.4, 8.2, F1), (5.55, 8.2, F1), (5.55, 8.2, H1), (5.4, 8.2, H1)]); s.quad(P, [(5.55, 6.95, F1), (5.4, 6.95, F1), (5.4, 6.95, H1), (5.55, 6.95, H1)]); s.quad(fd, [(5.4, 6.95, F1), (5.55, 6.95, F1), (5.55, 8.2, F1), (5.4, 8.2, F1)], (1, 0, 0)); s.quad(WC, [(5.4, 8.2, H1), (5.55, 8.2, H1), (5.55, 6.95, H1), (5.4, 6.95, H1)], (1, 0, 0))
    def balustrade(p, q, z):
        p, q = np.array(p, float), np.array(q, float); L = np.linalg.norm(q - p); d = (q - p) / L; s.tube('steel', [(*p, z + .06), (*q, z + .06)], .009); a = np.array([-d[1], d[0]]) * .028; x0, y0 = np.minimum(p, q) - np.abs(a); x1, y1 = np.maximum(p, q) + np.abs(a); s.bbox('teak', (x0, y0, z + .93), (x1, y1, z + .97), .01, tess=.4)
        for t in np.arange(.05, L, .115): b = p + d * t; s.tube('steel', [(*b, z + .06), (*b, z + .94)], .0055, 6, cap=False)
        for t in np.linspace(.02, L - .02, max(2, int(L / 1.2) + 1)): b = p + d * t; s.bbox('steel', (b[0] - .015, b[1] - .015, z), (b[0] + .015, b[1] + .015, z + .94), .002, tess=.5)
        s.collide(x0 - .03, y0 - .03, x1 + .03, y1 + .03, z, z + 1.1)
    s.zone = 'corridor'; balustrade((5.47, 6.95), (5.47, 8.2), F1); balustrade((10.55, 6.93), (12.32, 6.93), F1); balustrade((13.38, 6.93), (14.0, 6.93), F1)
    # ---------------------------------------------------------------- stair
    s.zone = 'hall'; n = 16; rise = F1 / n; go = .28; y0 = 2.7; xa, xb = 12.35, 13.35
    for i in range(n - 1): s.bbox('doorwood', (xa + .02, y0 + i * go - .02, (i + 1) * rise - .048), (xb - .02, y0 + (i + 1) * go + .015, (i + 1) * rise), .006, 'x', tess=.17)
    ang = math.atan2(rise, go); L = math.hypot(F1, n * go) - .15
    for x in (xa, xb - .045):
        with s.at(x, y0 - .10, -.02, rx=ang): s.bbox('teak', (0, 0, -.02), (.045, L + .1, .235), .005, 'y', tess=.35)
    with s.at(xb - .022, y0 - .02, 0, rx=ang): s.tube('teak', [(0, .1, 1.0), (0, L, 1.0)], .021, 10); [s.tube('chrome', [(0, .1, h), (0, L, h)], .0035, 6, cap=False) for h in np.arange(.33, .95, .105)]
    for i in (0, 5, 10, 14): y, z = y0 + (i + .5) * go, (i + 1) * rise; s.tube('steel', [(xb - .022, y, z), (xb - .022, y, z + .92)], .011, 8)
    s.floor(xa, y0 - .25, xb, y0 + 15 * go + .05, 0, F1, 'y'); s.collide(xb - .03, y0, xb + .03, 6.9, 0, 4.0, 'stair')
    s.collide(xa - .04, y0 + 1.2, xa + .02, 6.85, .3, 2.6, 'stairlow')
    # chimney breast in the studio
    s.zone = 'studio'; stonewall(s, (4.7, YB, 0), (0, -1, 0), 2.0, H1, [(.55, 1.45, .35, 1.05)], ext=(0, .02), seed=11); stonewall(s, (4.7, YB - 2.0, 0), (1, 0, 0), .7, H1, ext=(.02, 0), seed=12); s.collide(4.62, YB - 2.05, 5.4, YB, 0, 5.5)
    def firebox(x, y, z, w, h, d, sx):              # opening plane at x, going to x + sx*d
        X = x + sx * d; k = 'soot'; q = lambda *p: s.quad(k, p if sx > 0 else p[::-1], mode='lm', ld=40)
        q((X, y + w / 2, z), (X, y - w / 2, z), (X, y - w / 2, z + h), (X, y + w / 2, z + h)); q((x, y + w / 2, z), (X, y + w / 2, z), (X, y + w / 2, z + h), (x, y + w / 2, z + h)); q((X, y - w / 2, z), (x, y - w / 2, z), (x, y - w / 2, z + h), (X, y - w / 2, z + h)); q((x, y - w / 2, z), (X, y - w / 2, z), (X, y + w / 2, z), (x, y + w / 2, z)); q((x, y + w / 2, z + h), (X, y + w / 2, z + h), (X, y - w / 2, z + h), (x, y - w / 2, z + h))
        cx = x + sx * d * .5
        for i, (dy, dz, a) in enumerate(((-.13, .05, .25), (.12, .05, -.2), (0, .14, .9), (.04, .07, 1.4))):
            with s.at(cx, y + dy * .4, z + dz, rz=a + math.pi / 2): s.tube('logs', [(-.24, 0, 0), (0, .012, .006), (.24, 0, 0)], [.045, .05, .04], 9)
        s.lamp((cx - sx * .10, y, z + .22), (1, .42, .12), 26, .09, 'fire')
    s.bbox('concrete', (4.62, YB - 1.62, 1.05), (4.9, YB - .38, 1.17), .008); s.bbox('concrete', (4.45, YB - 1.75, .27), (4.95, YB - .25, .35), .008); firebox(4.7, YB - 1.0, .35, .9, .7, .5, 1); s.nodes['fire_studio'] = dict(p=[4.95, YB - 1.0, .40], w=.62, h=.55, ax='x')
    # -------------------------------------------------------- living room west wall: veneer panels
    s.zone = 'living'
    for i in range(20):
        a = YF + i * (6.8 - YF) / 10 if i < 10 else None
        if a is None: break
        b = a + 5.3 / 10 - .004; o = rng.uniform(0, 2, 2)
        for z0, z1 in ((0, 1.92), (1.924, HC)): s.quad('cherry', [(.5, a, z0), (.5, b, z0), (.5, b, z1), (.5, a, z1)], uv=[(z0 + o[0], a + o[1]), (z0 + o[0], b + o[1]), (z1 + o[0], b + o[1]), (z1 + o[0], a + o[1])], ld=30)
    s.quad('blackout', [(.498, YF, 0), (.498, 6.8, 0), (.498, 6.8, HC), (.498, YF, HC)], ld=2)
    # ---------------------------------------------------------------- front glazing
    zt = HC - .02
    for i, (z0, zz, L) in enumerate(((0, zt, 'living'), (F1, H1 - .12, 'master'))):
        glazing(s, L, YF, .5, 3.5, z0, zz, [1.6]); glazing(s, L, YF, 3.7, 7.0, z0, zz, [4.85], skip=() if i == 0 else ()); glazing(s, L if i == 0 else 'dress', YF, 7.2, 10.5, z0, zz, [9.3], skip=() if i == 0 else (1,))
        for x in COLS[:3]: s.zone = 'ext'; beam(s, (x - .1, YF - .07, z0 - (.15 if i == 0 else .3)), (x + .1, YF + .07, zz + .14)); s.collide(x - .1, YF - .08, x + .1, YF + .08, z0, zz)
        s.box('steel', (.5, YF - .07, zz), (10.6, YF + .07, zz + .14 if i else F1), 'x', 'yYz', ld=8)
    # master balcony door: slid open leaf -> replace last pane by an opening
    s.zone = 'ext'; s.box('frame', (7.05, YF, F1), (7.15, 1.65, H1), 'z', 'xXY'); 
    for k, z0, zc in (('living', 0, HC), ('master', F1, H1)): s.zone = k; s.quad(P if k == 'living' else W, [(.5, YF, z0), (.5, YF, z0), (.5, YF, zc), (.5, YF, zc)]) if False else None
    # hall glazing: door + two lights, big triple window over
    x0, x1 = 10.78, 14.0; t = (x1 - x0) / 3; s.zone = 'ext'; beam(s, (10.6, YF - .07, -.15), (10.78, YF + .07, H1)); s.box('steel', (10.6, YF - .09, HC), (14.1, YF + .07, F1 + .05), 'x', 'yYzZ', ld=10); s.box('steel', (10.6, YF - .07, H1 - .16), (14.1, YF + .07, H1), 'x', 'yYz', ld=10)
    glazing(s, 'hall', YF, x0, x1, F1 + .05, H1 - .16, [x0 + t, x0 + 2 * t], mat='frame_red', fr=.06); glazing(s, 'hall', YF, x0 + t, x1, 0, HC, [x0 + 2 * t], mat='frame_red', fr=.06); glazing(s, 'hall', YF, x0, x0 + t, 2.12, HC, mat='frame_red', fr=.06)
    for x in (x0, x0 + t - .05): s.bbox('frame_red', (x, YF - .045, 0), (x + .05, YF + .045, 2.12), .004, tess=.5)
    s.bbox('alu', (10.655, YF - .085, 1.30), (10.725, YF - .068, 1.40), .004); s.bbox('white', (10.675, YF - .092, 1.33), (10.705, YF - .084, 1.37), .003)
    s.floor(x0, YF - .2, x0 + t, YF + .2, 0); s.collide(x0 - .1, YF - .06, x0 + .05, YF + .06, 0, 2.1); s.bbox('brass', (x0 + .05, YF - .06, -.01), (x0 + t - .05, YF + .06, .012), .003)
    # the front door is a live node hinged on its left stile
    s.node = 'frontdoor'; s.nodes['frontdoor'] = dict(p=[x0 + .05, YF, 0], ang=-1.75, r=[x0 + .05, YF - .06, x0 + t - .05, YF + .06]); s.bbox('doorwood', (x0 + .053, YF - .028, .015), (x0 + t - .053, YF + .028, 2.115), .004, 'z', tess=.12)
    for q in (-1, 1): s.bbox('chrome', (x0 + t - .125, YF + q * .028, .93), (x0 + t - .085, YF + q * .034, 1.13), .002); s.tube('chrome', [(x0 + t - .105, YF + q * .03, 1.05), (x0 + t - .105, YF + q * .075, 1.05), (x0 + t - .125, YF + q * .082, 1.05), (x0 + t - .235, YF + q * .08, 1.05)], .0095, 10)
    s.node = ''
    # ---------------------------------------------------------------- garden glazing
    glazing(s, 'studio', YB, .9, 4.0, 0, 2.5, [1.5, 2.45, 3.4], skip=(2,), mat='frame', fr=.07); glazing(s, 'studio', YB, .9, 4.0, F1, H1 - .1, [1.6, 2.35, 3.2], mat='frame', fr=.07); s.zone = 'ext'; s.box('frame', (.9, YB - .06, 2.5), (4.0, YB + .08, F1), 'x', 'yYzZ', ld=10); s.box('frame', (.9, YB - .06, H1 - .1), (4.0, YB + .06, H1), 'x', 'yYz', ld=10)
    s.zone = 'studio'; face(s, 'y', YB - .06, .5, .9, 0, H1, P); face(s, 'y', YB - .06, 4.0, 4.7, 0, H1, P)
    glazing(s, 'dining', YB, 5.6, 7.62, 0, zt, [6.6]); glazing(s, 'dining', YB, 7.62, 11.9, 0, zt, [], skip=(0,)); s.collide(5.5, YB - .06, 5.62, YB + .06)
    glazing(s, 'kitchen', YB, 12.05, 17.4, 0, zt, [13.1, 14.2, 15.3, 16.35], skip=(0,), mat='frame')
    s.zone = 'ext'; s.box('steel', (5.4, YB - .07, zt), (18.4, YB + .07, HC + .06), 'x', 'yYz', ld=8); s.box(W, (5.55, YB - .12, 2.36), (7.62, YB - .05, HC), 'z', 'yz') if False else None; beam(s, (11.88, YB - .08, 0), (12.07, YB + .08, HC)); face(s, 'Y', YB + .08, 17.4, 22.6, 0, HC + .1, 'mortar', [(20.0, 20.95, 0, D)], ld=6); stonewall(s, (22.6, YB + .08, 0), (-1, 0, 0), 5.2, HC + .06, [(1.65, 2.6, 0, D)], seed=31)
    # folded door stack of the dining room (image 3)
    for i, a in enumerate((1.43, 1.50, 1.58, 1.66)):
        with s.at(7.66 + i * .085, YB + .03, 0, rz=a if i % 2 == 0 else a): 
            w = .92; s.zone = 'ext'
            for p, q in (((0, -.028, .03), (.06, .028, zt - .06)), ((w - .06, -.028, .03), (w, .028, zt - .06)), ((.06, -.028, .03), (w - .06, .028, .12)), ((.06, -.028, zt - .14), (w - .06, .028, zt - .06))): s.bbox('frame', p, q, .004, tess=.5)
            s.quad('glass', [(.06, 0, .12), (w - .06, 0, .12), (w - .06, 0, zt - .14), (.06, 0, zt - .14)], mode='no')
            for hz in (.32, 1.15, 2.1): s.bbox('steel', (-.008, -.036, hz), (.010, .036, hz + .09), .002)
    s.collide(7.6, YB, 7.95, YB + .98)
    for x, a, w in ((3.4, 1.9, .9),):                                     # studio leaf standing open, util + kitchen leafs
        with s.at(x, YB + .04, 0, rz=a): s.zone = 'ext'; [s.bbox('frame', p, q, .004, tess=.5) for p, q in (((0, -.025, .03), (.09, .025, 2.4)), ((w - .09, -.025, .03), (w, .025, 2.4)), ((.09, -.025, .03), (w - .09, .025, .2)), ((.09, -.025, 2.3), (w - .09, .025, 2.4)))]; s.quad('glass', [(.09, 0, .2), (w - .09, 0, .2), (w - .09, 0, 2.3), (.09, 0, 2.3)], mode='no')
    with s.at(12.12, YB + .04, 0, rz=1.65): w = 1.0; [s.bbox('frame', p, q, .004, tess=.5) for p, q in (((0, -.025, .03), (.06, .025, 2.5)), ((w - .06, -.025, .03), (w, .025, 2.5)), ((.06, -.025, .03), (w - .06, .025, .1)), ((.06, -.025, 2.43), (w - .06, .025, 2.5)))]; s.quad('glass', [(.06, 0, .1), (w - .06, 0, .1), (w - .06, 0, 2.43), (.06, 0, 2.43)], mode='no')
    s.floor(.9, YB - .2, 21, YB + .3, 0)
    doorway(s, 'util', 'y', YB - .1, YB + .08, 20.0, 20.95, 0, D, 'frame', leaf=-1, hinge=1, floor='slate', leafmat='doorpaint')
    # upper windows
    window(s, 'guest', YF + .02, 16.5, 20.7, 3.75, 5.15, [17.55, 19.65], -1, .28); window(s, 'bed2', 11.73, 6.3, 9.2, 3.85, 5.0, [7.0, 8.5], 1, .28); window(s, 'bath', 11.73, 10.9, 13.3, 4.0, 5.0, [11.7], 1, .28); window(s, 'atelier', 11.73, 16.2, 20.4, 3.75, 5.0, [17.25, 19.35], 1, .28)
    # ---------------------------------------------------------------- exterior skin
    s.zone = 'ext'; zg = -1.35
    stonewall(s, (0, 12.1, zg), (0, -1, 0), 12.35, H1 - zg, seed=1, ext=(.02, .02)); stonewall(s, (0, -.25, zg), (1, 0, 0), .5, H1 - zg, seed=2, ext=(.02, .02)); stonewall(s, (.5, -.25, zg), (0, 1, 0), 1.72, H1 - zg, seed=3, ext=(.02, 0)); stonewall(s, (.9, 12.1, zg), (-1, 0, 0), .9, H1 - zg, seed=4, ext=(.02, .02)); stonewall(s, (.9, YB, zg), (0, 1, 0), .5, H1 - zg, seed=6, ext=(0, .02)); s.collide(-.03, -.3, .53, 1.6, -2, 6); s.collide(-.03, 1.5, .3, 12.1, -2, 6); s.collide(0, 11.5, .93, 12.13, -2, 6)
    # garage volume
    stonewall(s, (14.1, YF, zg), (1, 0, 0), 8.5, F1 - .02 - zg, [(.8, 7.0, 0, 1.05 - zg)], seed=7, ext=(.02, .02)); stonewall(s, (22.6, YF, zg), (0, 1, 0), YB + .1 - YF, F1 - zg, seed=8, ext=(.02, .02)); stonewall(s, (14.1, YF + .3, zg), (0, -1, 0), .3, -zg, seed=9)
    for a, b in ((14.1, 14.9), (21.1, 22.6)): s.collide(a, YF - .03, b, 1.85, -2, 6)
    s.collide(22.3, 1.5, 22.65, 11.8, -2, 6)
    s.bbox('frame_red', (14.8, YF - .03, 1.05), (21.2, YF + .3, 1.17), .01, tess=.5); s.bbox('steel', (14.85, YF - .02, .97), (21.15, YF + .2, 1.05), .012, tess=.5)
    for x in (14.9, 21.02): s.bbox('frame_red', (x, YF + .02, -1.2), (x + .08, YF + .3, 1.05), .006, tess=.4)
    s.box('teak', (14.95, 1.9, 1.12), (21.05, 4.6, 1.17), 'x', 'xXyYzZ', ld=12); [s.bbox('alu', (x, 1.85, 1.02), (x + .05, 6.6, 1.10), .004, tess=.8) for x in (15.0, 20.95)]
    s.box('steel', (14.1, YF - .05, F1 - .06), (22.65, YF + .05, F1 + .06), 'x', 'yzZ', ld=8)
    planks_wall(s, 14.12, 22.6, F1 + .04, H1, YF + .02, -1, [(16.45, 20.75, 3.70, 5.20)], seed=21); planks_wall(s, 5.4, 22.6, F1 - .02, H1, 11.72, 1, [(6.25, 9.25, 3.80, 5.05), (10.85, 13.35, 3.95, 5.05), (16.15, 20.45, 3.70, 5.05)], seed=22)
    # east gable cladding, west end above stone is full height stone
    with s.at(22.6, 0, 0, rz=math.pi / 2): planks_wall(s, YF, 11.75, F1, H1, -.02, -1, seed=23)
    s.zone = 'ext'; face(s, 'X', 4.0, YB, 11.72, 0, H1, 'frame'); face(s, 'Y', 11.70, 4.0, 5.45, 0, H1, 'mortar', ld=4)
    # columns, beams, balcony
    for x in COLS:
        for d in (-.075, .025): beam(s, (x + d, -.07, -.17 if x < 14 else -1.3), (x + d + .05, .07, H1))
        for z0, z1 in ((HC + .02, F1 - .04), (H1 - .2, H1)): beam(s, (x - .025, .05, z0), (x + .025, YF - .05, z1)) if not (x > 14 and z0 < 3) else beam(s, (x - .025, .05, z0), (x + .025, YF, z1))
        for z in (HC - .02, 1.2, 4.1): s.bbox('steel', (x - .026, -.04, z), (x + .026, .04, z + .1), .003); s.tube('chrome', [(x - .085, 0, z + .05), (x + .085, 0, z + .05)], .009, 6)
        s.collide(x - .1, -.1, x + .1, .1, -2, 6)
    beam(s, (.5, -.075, HC + .04), (10.7, -.02, F1 - .03)); beam(s, (.5, -.11, F1 - .05), (10.7, .0, F1 - .03)); s.box('wood_ceiling', (.5, -.02, HC + .04), (10.6, YF, HC + .05), 'x', 'z', ld=16); s.box('wood_deck', (.5, -.05, F1 - .03), (10.65, YF - .05, F1), 'x', 'yZX', ld=24); s.floor(.5, -.05, 10.65, YF + .1, F1); beam(s, (10.6, -.02, HC + .04), (10.66, YF, F1 - .03))
    def rail(p, q, z):
        p, q = np.array(p, float), np.array(q, float); L = np.linalg.norm(q - p); d = (q - p) / L; m = 'railing'; s.tube(m, [(*p, z + 1.0), (*q, z + 1.0)], .016, 10); s.tube(m, [(*p, z + .07), (*q, z + .07)], .010, 8)
        for t in np.arange(.07, L - .02, .148): b = p + d * t; s.tube(m, [(*b, z + .07), (*b, z + 1.0)], .0075, 7, cap=False)
    for a, b in ((.55, 3.5), (3.7, 7.0), (7.2, 10.5)): rail((a, .0), (b, .0), F1)
    rail((10.62, .08), (10.62, YF - .1), F1); s.collide(.5, -.08, 10.7, .03, F1, F1 + 1.2); s.collide(10.58, -.05, 10.68, YF, F1, F1 + 1.2)
    # awnings
    for x0, x1, sd in ((3.86, 6.96, 1), (7.32, 10.42, 2)):
        r = np.random.default_rng(sd); u, v = np.meshgrid(np.linspace(0, 1, 31), np.linspace(0, 1, 13), indexing='ij'); seam = sum(.010 * np.exp(-((u - k) / .012) ** 2) for k in (.335, .665)); sag = -.035 * np.sin(np.pi * v) * (1 + .3 * np.sin(u * 5 + sd)) + .006 * np.sin(u * 40 + v * 6) * v; X = x0 + (x1 - x0) * (u + (u - .5) * .06 * v); Y = 1.30 - 1.50 * v; Z = 5.22 - .88 * v + sag + seam; s.surf('canvas', np.stack([X, Y, Z], -1), flip=True); s.tube('railing', [(x0 - .03, 1.33, 5.23), (x1 + .03, 1.33, 5.23)], .035, 12)
        a, b = x0 - .10, x1 + .10; s.tube('railing', [(a, -.20, 4.335), (b, -.20, 4.335)], .017, 10)
        for x in (a + .03, b - .03): s.tube('railing', [(x, -.2, 4.335), (x, 1.32, 3.95)], .011, 8); s.tube('railing', [(x, 1.36, 3.9), (x, 1.36, 4.5)], .011, 8)
    # roof
    rx0, rx1, ry0, ry1 = -.9, 23.5, -.72, 12.75; s.quad('wood_ceiling', [(rx0, YF, H1), (rx1, YF, H1), (rx1, ry0, H1), (rx0, ry0, H1)], (1, 0, 0), ld=16); s.quad('wood_ceiling', [(rx0, ry1, H1), (rx1, ry1, H1), (rx1, YB, H1), (rx0, YB, H1)], (1, 0, 0), ld=16); s.quad('wood_ceiling', [(rx0, YB, H1), (0.2, YB, H1), (.2, YF, H1), (rx0, YF, H1)], (0, 1, 0)); s.quad('wood_ceiling', [(22.4, YB, H1), (rx1, YB, H1), (rx1, YF, H1), (22.4, YF, H1)], (0, 1, 0))
    for a, b in (((rx0, ry0, H1 - .015), (rx1, ry0 + .04, H1 + .27)), ((rx0, ry1 - .04, H1 - .015), (rx1, ry1, H1 + .27)), ((rx0, ry0, H1 - .015), (rx0 + .04, ry1, H1 + .27)), ((rx1 - .04, ry0, H1 - .015), (rx1, ry1, H1 + .27))): s.bbox('steel', a, b, .006, tess=.7)
    for a, b in (((rx0 - .03, ry0 - .03, H1 + .27), (rx1 + .03, ry0 + .07, H1 + .335)), ((rx0 - .03, ry1 - .07, H1 + .27), (rx1 + .03, ry1 + .03, H1 + .335)), ((rx0 - .03, ry0, H1 + .27), (rx0 + .07, ry1, H1 + .335)), ((rx1 - .07, ry0, H1 + .27), (rx1 + .03, ry1, H1 + .335))): s.bbox('zinc', a, b, .008, tess=.8)
    s.quad('gravel', [(rx0, ry0, H1 + .25), (rx1, ry0, H1 + .25), (rx1, ry1, H1 + .25), (rx0, ry1, H1 + .25)], ld=5)
    # chimney
    cx0, cx1, cy0, cy1, ct = 4.3, 5.4, 11.72, 12.55, 7.35
    for o, u, w, sd in (((cx0, cy1, 2.62), (0, -1, 0), cy1 - cy0, 41), ((cx1, cy1, 2.62), (-1, 0, 0), cx1 - cx0, 42), ((cx1, cy0, 2.62), (0, 1, 0), cy1 - cy0, 43), ((cx0, cy0, 2.62), (1, 0, 0), cx1 - cx0, 44)): stonewall(s, o, u, w, ct - 2.62, seed=sd, ext=(.02, .02))
    s.bbox('concrete', (cx0 - .06, cy0 - .06, ct), (cx1 + .06, cy1 + .06, ct + .09), .012); [s.bbox('steel', (x - .02, y - .02, ct + .09), (x + .02, y + .02, ct + .36), .003) for x in (cx0 + .1, cx1 - .1) for y in (cy0 + .1, cy1 - .1)]; s.bbox('steel', (cx0 - .08, cy0 - .08, ct + .36), (cx1 + .08, cy1 + .08, ct + .40), .006); s.box('soot', (cx0 + .2, cy0 + .15, ct + .05), (cx1 - .2, cy1 - .15, ct + .095), faces='Z')
    # garden canopy + outdoor fireplace blade
    kx0, kx1, ky1 = 4.15, 22.95, 14.95; s.quad('wood_ceiling', [(kx0, ky1, HC + .06), (kx1, ky1, HC + .06), (kx1, YB, HC + .06), (kx0, YB, HC + .06)], (1, 0, 0), ld=20)
    for a, b in (((kx0, ky1 - .05, HC + .02), (kx1, ky1, HC + .28)), ((kx0, YB + .15, HC + .02), (kx0 + .05, ky1, HC + .28)), ((kx1 - .05, YB, HC + .02), (kx1, ky1, HC + .28))): s.bbox('steel', a, b, .006, tess=.7)
    for a, b in (((kx0 - .03, ky1 - .06, HC + .28), (kx1 + .03, ky1 + .03, HC + .335)), ((kx0 - .03, YB + .15, HC + .28), (kx0 + .06, ky1, HC + .335))): s.bbox('zinc', a, b, .008, tess=.8)
    s.quad('gravel', [(kx0, YB, HC + .27), (kx1, YB, HC + .27), (kx1, ky1, HC + .27), (kx0, ky1, HC + .27)], ld=4)
    for x in (7.6, 11.4, 15.2, 19.0, 22.4):
        for d in (-.075, .025): beam(s, (x + d, 14.35, -.1), (x + d + .05, 14.49, HC + .06))
        beam(s, (x - .025, YB, HC - .14), (x + .025, 14.45, HC + .06)); s.collide(x - .1, 14.3, x + .1, 14.55, -1, 3)
    bx0, bx1, by1 = 4.3, 5.4, 14.9; op = (12.75, 13.75, .42, 1.12)
    stonewall(s, (bx1, YB + .1, -.1), (0, 1, 0), by1 - YB - .1, HC + .15, [(op[0] - YB - .1, op[1] - YB - .1, op[2] + .1, op[3] + .1)], seed=51, ext=(0, .02)); stonewall(s, (bx1, by1, -.1), (-1, 0, 0), bx1 - bx0, HC + .15, seed=52, ext=(.02, .02)); stonewall(s, (bx0, by1, -.1), (0, -1, 0), by1 - YB, HC + .15, seed=53, ext=(.02, 0)); s.collide(bx0 - .03, YB, bx1 + .03, by1 + .03, -1, 3)
    s.bbox('concrete', (bx1 - .25, op[0] - .22, op[3]), (bx1 + .075, op[1] + .22, op[3] + .16), .01); s.bbox('concrete', (bx1 - .2, op[0] - .2, op[2] - .13), (bx1 + .30, op[1] + .2, op[2]), .012); firebox(bx1, 13.25, op[2], 1.0, .70, .6, -1); s.nodes['fire_out'] = dict(p=[bx1 - .27, 13.25, op[2] + .05], w=.70, h=.60, ax='x')
    # curtains
    for k, z0, z1 in (('living', .02, HC - .02), ('master', F1 + .02, H1 - .06)):
        sd = 1 if k == 'living' else 9; o = 'living' if k == 'living' else 'dress'
        for a, b, zn in ((.62, 1.15, k), (3.0, 3.42, k), (4.0, 4.55, k), (6.55, 6.98, k), (7.3, 7.82, o), (9.85, 10.32, o)): curtain(s, zn, a, b, YF + .19, z0, z1, seed=sd); sd += 1
        s.zone = k; s.bbox('alu', (.55, YF + .17, z1), (10.35 if k == 'living' else 7.05, YF + .21, z1 + .02), .003, tess=.9)
    curtain(s, 'studio', .98, 1.45, YB - .2, .02, H1 - .08, seed=31, folds=6); curtain(s, 'dining', 5.72, 6.12, YB - .2, .02, HC - .02, seed=32); curtain(s, 'dining', 11.3, 11.8, YB - .2, .02, HC - .02, seed=33); curtain(s, 'kitchen', 16.75, 17.42, YB - .2, .02, HC - .02, seed=34)
    for z, a, b, y in (('guest', 16.35, 16.95, 1.95), ('guest', 20.25, 20.85, 1.95), ('bed2', 6.15, 6.65, 11.3), ('bed2', 8.85, 9.35, 11.3), ('atelier', 16.05, 16.6, 11.3), ('atelier', 20.0, 20.55, 11.3)): curtain(s, z, a, b, y, F1 + .03, H1 - .08, seed=int(a * 10))
    # skirtings
    skirting(s, 'living', [(10.385, YF, 10.4, 4.45), (10.385, 5.85, 10.4, 6.8), (4.95, 6.785, 8.15, 6.8), (9.85, 6.785, 10.4, 6.8)], 0, 'cherry'); skirting(s, 'hall', [(10.55, YF, 10.565, 4.45), (13.985, YF, 14.0, 6.8), (11.8, 6.785, 14, 6.8)], 0, 'cherry'); skirting(s, 'studio', [(.5, 6.95, .515, YB), (.5, 6.95, 3.95, 6.965), (5.385, 6.95, 5.4, 9.6)], 0); skirting(s, 'kitchen', [(12.05, 6.95, 12.065, 7.35), (12.05, 8.95, 12.065, YB), (12.05, 6.95, 18.4, 6.965)], 0, 'cherry')
    skirting(s, 'corridor', [(5.55, 8.185, 8.85, 8.2), (11.4, 8.185, 14.65, 8.2), (15.6, 8.185, 22.3, 8.2), (15.5, 6.95, 22.3, 6.965), (6.8, 6.95, 9.25, 6.965)], F1); skirting(s, 'guest', [(14.15, 1.8, 14.165, 6.8), (22.285, 1.8, 22.3, 6.8), (15.5, 6.785, 22.3, 6.8), (14.15, 1.8, 22.3, 1.815)], F1); skirting(s, 'master', [(7.085, YF, 7.1, 6.8)], F1); skirting(s, 'dress', [(7.25, YF, 7.265, 6.8), (10.385, YF, 10.4, 6.8), (7.25, 6.785, 9.25, 6.8)], F1); skirting(s, 'bed2', [(5.55, 8.35, 5.565, yb), (9.935, 8.35, 9.95, yb), (5.55, 8.35, 8.85, 8.365)], F1); skirting(s, 'atelier', [(14.25, 8.35, 14.265, yb), (22.285, 8.35, 22.3, yb), (15.6, 8.35, 22.3, 8.365)], F1)

if __name__ == '__main__':
    import time; t = time.time(); s = Scene(); build(s); tri = sum(len(p['f']) for v in s.parts.values() for p in v); print('tris', tri, 'verts', sum(len(p['v']) for v in s.parts.values() for p in v), 'time', time.time() - t)
    from collections import Counter; c = Counter()
    for (z, m, md, n), v in s.parts.items(): c[(m, md)] += sum(len(p['f']) for p in v)
    print(c.most_common(12)); A = sum(np.linalg.norm(p['v'][1] - p['v'][0]) * p['ld'] * np.linalg.norm(p['v'][3] - p['v'][0]) * p['ld'] for (z, m, md, n), v in s.parts.items() if md == 'lm' for p in v); print('lm texels %.1fM' % (A / 1e6))
