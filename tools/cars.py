"""Three cars: signed-distance bodies (smooth blends), windows/doors/openings cut cleanly out of the surface.
Local frame: nose at x=0, tail at +x, z up from the ground, symmetric in y."""
from geo import *
from scipy.interpolate import PchipInterpolator as PC
from skimage.measure import marching_cubes

def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def loft(x, w, z0, z1, n=2.6, yc=0., tum=0., zt=None):
    """superelliptic sections along x; tum narrows the section towards its top"""
    x = np.asarray(x, float); L = lambda q: PC(x, np.broadcast_to(np.asarray(q, float), x.shape)); W, A, B, Y, N = map(L, (w, z0, z1, yc, n))
    def f(p):
        X = np.clip(p[..., 0], x[0], x[-1]); ww, a, b = np.maximum(W(X), 1e-3), A(X), B(X); h = np.maximum((b - a) / 2, 1e-3); c = (a + b) / 2; e = N(X); zz = (p[..., 2] - c) / h
        if tum: ww = ww * (1 - tum * np.clip((p[..., 2] - zt[0]) / (zt[1] - zt[0]), 0, 1.2))
        v = (np.abs((p[..., 1] - Y(X)) / ww) ** e + np.abs(zz) ** e + 1e-12) ** (1 / e); d = (v - 1) * np.minimum(ww, h); ex = np.maximum(np.maximum(x[0] - p[..., 0], p[..., 0] - x[-1]), 0); return np.where(ex > 0, np.hypot(np.maximum(d, 0), ex), d)
    return f
def ell(c, r):
    c, r = np.array(c, float), np.array(r, float); return lambda p: (np.linalg.norm((p - c) / r, axis=-1) - 1) * r.min()
def poly2(pts, r=.03):
    """rounded polygon distance in 2D"""
    P = np.asarray(pts, float); n = len(P); area = sum(P[i, 0] * P[(i + 1) % n, 1] - P[(i + 1) % n, 0] * P[i, 1] for i in range(n))
    if area < 0: P = P[::-1]
    cen = P.mean(0)
    def raw(q):
        d = np.full(q.shape[:-1], 1e9); ins = np.ones(q.shape[:-1], bool); w = np.zeros(q.shape[:-1])
        for i in range(n): a, b = P[i], P[(i + 1) % n]; e = b - a; t = np.clip(((q - a) @ e) / (e @ e), 0, 1); d = np.minimum(d, np.linalg.norm(q - a - t[..., None] * e, axis=-1)); c = (a[1] > q[..., 1]) != (b[1] > q[..., 1]); w += c & (q[..., 0] < (b[0] - a[0]) * (q[..., 1] - a[1]) / (b[1] - a[1] + 1e-12) + a[0])
        return np.where(w % 2 == 1, -d, d)
    # soft-max of half planes rounds convex corners, falls back to the exact distance for concave ones
    D_ = np.roll(P, -1, 0) - P; Dn = np.roll(D_, -1, 0); cross = D_[:, 0] * Dn[:, 1] - D_[:, 1] * Dn[:, 0]
    if min(cross) < 0: return raw
    def f(q):
        H = np.stack([((q - P[i]) @ np.array([(P[(i + 1) % n] - P[i])[1], -(P[(i + 1) % n] - P[i])[0]])) / np.linalg.norm(P[(i + 1) % n] - P[i]) + r for i in range(n)], -1); return np.linalg.norm(np.maximum(H, 0), axis=-1) + np.minimum(H.max(-1), 0) - r
    return f
def split(V, F, L, s):
    """cut triangles along s=0 (linear interpolation)"""
    sg = s[F] > 0; k = sg.sum(1); keep = (k == 0) | (k == 3); if_ = ~keep
    if not if_.any(): return V, F, L
    T_ = F[if_]; one = np.where(k[if_] == 1, np.argmax(sg[if_], 1), np.argmin(sg[if_], 1)); a = T_[np.arange(len(T_)), one]; b = T_[np.arange(len(T_)), (one + 1) % 3]; c = T_[np.arange(len(T_)), (one + 2) % 3]
    E = np.sort(np.r_[np.c_[a, b], np.c_[a, c]], 1); u, inv = np.unique(E, axis=0, return_inverse=True); inv = inv.ravel(); t = s[u[:, 0]] / (s[u[:, 0]] - s[u[:, 1]]); nv = V[u[:, 0]] + (V[u[:, 1]] - V[u[:, 0]]) * t[:, None]; ab, ac = inv[:len(a)] + len(V), inv[len(a):] + len(V)
    return np.r_[V, nv], np.r_[F[keep], np.c_[a, ab, ac], np.c_[ab, b, c], np.c_[ab, c, ac]], np.r_[L[keep], L[if_], L[if_], L[if_]]

class Car:
    def __init__(c, s, f, box, paint, res=.021):
        c.s, c.f, c.paint = s, f, paint; (x0, x1), y1, (z0, z1) = box; X, Y, Z = np.arange(x0, x1, res), np.arange(-1.63 * res, y1, res), np.arange(z0, z1, res); G = np.stack(np.meshgrid(X, Y, Z, indexing='ij'), -1); V, F, _, _ = marching_cubes(f(G), 0, spacing=(res,) * 3); V = V + [x0, -1.63 * res, z0]
        for _ in range(3): e = .003; gg = np.stack([f(V + np.eye(3)[i] * e) - f(V - np.eye(3)[i] * e) for i in range(3)], -1) / (2 * e); st = f(V)[:, None] * gg / ((gg ** 2).sum(1, keepdims=True) + 1e-3); V = V - np.clip(st, -.01, .01)
        n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); g = c.grad(V[F].mean(1)); F = F if (n * g).sum(1).mean() > 0 else F[:, ::-1]
        c.V, c.F, c.L = split(V, F, np.array(['body'] * len(F), dtype=object), V[:, 1]); k = c.V[c.F].mean(1)[:, 1] > 0; c.F, c.L = c.F[k], c.L[k]
    def grad(c, p, e=.004): d = np.eye(3) * e; g = np.stack([c.f(p + d[i]) - c.f(p - d[i]) for i in range(3)], -1); return g / (np.linalg.norm(g, axis=-1, keepdims=True) + 1e-12)
    def cut(c, axes, fn, mat, where=None, off=0., band=None):
        """axes: 'xz','yz','xy' projection; region fn<off gets mat (None = delete); band=(a,b) labels a<fn<b"""
        ix = ['xyz'.index(a) for a in axes]; S = lambda V: fn(V[:, ix])
        for o in (band if band else (off,)): c.V, c.F, c.L = split(c.V, c.F, c.L, S(c.V) - o)
        m = c.V[c.F].mean(1); d = S(m); k = (d > band[0]) & (d < band[1]) if band else d < off
        if where: k &= where(m, c.grad(m))
        k &= (c.L == 'body') | (mat is None)
        if mat is None: c.F, c.L = c.F[~k], c.L[~k]
        else: c.L[k] = mat
    def ray(c, o, d, tmax=1.6):
        o, d = np.atleast_2d(np.asarray(o, float)), np.asarray(d, float); t = np.linspace(0, tmax, 220); v = c.f(o[:, None] + t[None, :, None] * d); hit = v < 0; i = np.where(hit.any(1), hit.argmax(1), len(t) - 1); a = t[np.maximum(i - 1, 0)]; b = t[i]
        for _ in range(16): m = (a + b) / 2; k = c.f(o + m[:, None] * d) < 0; b = np.where(k, m, b); a = np.where(k, a, m)
        return o + b[:, None] * d
    def finish(c, inner=None, tub=.42):
        """emit both halves; opaque cabin panels also get a dark inner lining"""
        N = c.grad(c.V)
        for m in set(c.L):
            f = c.F[c.L == m]; u, inv = np.unique(f, return_inverse=True); f = inv.reshape(-1, 3); v, n = c.V[u], N[u].copy(); n[np.abs(v[:, 1]) < 1e-4, 1] = 0; mt = c.paint if m == 'body' else m; md = 'no' if mt == 'carglass' else 'vc'
            if m not in ('body', 'carglass'): v = v + n * (.0006 if m == 'car_trim' else .0012)
            for sg in (1, -1):
                q = np.array([1, sg, 1]); c.s.add(mt, v * q, f if sg > 0 else f[:, ::-1], n * q, v[:, [0, 2]], mode=md)
                if inner and m != 'carglass':
                    k = v[f].mean(1)[:, 2] > tub
                    if k.any(): c.s.add(inner, (v - n * .028) * q, (f[k][:, ::-1] if sg > 0 else f[k]), -n * q, v[:, [0, 2]], mode='vc')
    def both(c, fn):
        for sg in (1, -1): fn(sg)
    def line(c, pts, d, mat, r, seg=6, lift=0., close=False, mirror=True):
        """tube that follows the surface: pts (n,3) start points outside, marched along d"""
        P = c.ray(pts, d); P = P + c.grad(P) * lift; P = np.r_[P, P[:1]] if close else P
        for sg in (1, -1) if mirror else (1,): c.s.tube(mat, P * [1, sg, 1], r, seg)
        return P

def wheel(s, x, y, r, w, side, kind):
    """tyre + rim, axle along y; side=+1: outer face towards +y"""
    s.push(x, y, r, rx=-math.pi / 2 * side); R0 = r - .092 if kind != 'suv' else r - .125; h = w / 2
    s.lathe('rubber', [(R0 - .004, h * .55), (R0 + .012, h * .80), (R0 + .045, h * .98), (r - .030, h * .94), (r - .008, h * .74), (r, h * .66), (r, h * .36), (r - .007, h * .33), (r - .007, h * .29), (r, h * .26), (r, -h * .26), (r - .007, -h * .29), (r - .007, -h * .33), (r, -h * .36), (r, -h * .66), (r - .03, -h * .94), (R0, -h * .8)], 56)
    if kind == 'wire':
        s.lathe('chrome', [(R0 - .030, h * .10), (R0 - .022, h * .40), (R0 - .010, h * .62), (R0 + .006, h * .82), (R0 + .012, h * .80), (R0 + .004, h * .55), (R0 - .004, -h * .7), (R0 - .02, -h * .7)][::-1], 48); s.lathe('chrome', [(R0 - .022, -h * .7), (R0 - .030, h * .10)][::-1], 48); s.lathe('alu', [(.044, -.04), (.044, .030), (.036, .048), (.020, .060), (.0001, .064)], 24)
        for i in range(48): a = i * 2 * math.pi / 48; b = a + (.42 if i % 2 else -.42); z0 = .036 if i % 4 < 2 else -.03; s.tube('chrome', [(.043 * math.cos(b), .043 * math.sin(b), z0), ((R0 - .024) * math.cos(a), (R0 - .024) * math.sin(a), h * (.22 if i % 4 < 2 else -.05))], .0022, 4, cap=False)
        for i in range(2): s.push(rz=i * math.pi); s.bbox('chrome', (0, -.012, .050), (.062, .012, .064), .004); s.pop()
    elif kind == 'disc':       # BMW 507 painted steel with chrome cap
        s.lathe('car_silver', [(.10, h * .30), (R0 - .055, h * .16), (R0 - .03, h * .22), (R0 - .012, h * .52), (R0 + .006, h * .80)][::-1], 48); s.lathe('chrome', [(R0 - .012, h * .70), (R0 + .010, h * .84), (R0 + .014, h * .78)][::-1], 48); s.lathe('chrome', [(.112, h * .30), (.108, h * .44), (.080, h * .60), (.040, h * .68), (.0001, h * .70)], 36)
        for i in range(12): a = (i + .5) * math.pi / 6; s.push((R0 - .072) * math.cos(a), (R0 - .072) * math.sin(a), h * .165, rz=a); s.bbox('blackout', (-.017, -.026, -.004), (.017, .026, .003), .003); s.pop()
    else:
        s.lathe('alu', [(R0 - .06, -h * .2), (R0 - .020, h * .45), (R0 + .006, h * .80), (R0 + .012, h * .76)][::-1], 48); s.lathe('blackout', [(R0 - .02, -h * .3), (.0001, -h * .3)][::-1], 32); s.lathe('alu', [(.075, h * .2), (.07, h * .62), (.05, h * .70), (.0001, h * .72)], 28)
        for i in range(5):
            s.push(rz=i * 2 * math.pi / 5); u = np.linspace(.05, R0 - .012, 8); V_ = np.linspace(-1, 1, 5); U, W_ = np.meshgrid(u, V_, indexing='ij'); ww = .040 + .030 * ((U - .12) / .12) ** 2; s.surf('alu', np.stack([U, W_ * ww, h * (.62 + .08 * (U / R0)) - .018 * np.abs(W_) ** 3], -1)); s.pop()
    s.pop()
def headlight(s, p, r, tilt=.0, ring='chrome'):
    """round lamp facing -x"""
    s.push(*p, ry=-math.pi / 2 + tilt); s.lathe(ring, [(r * 1.02, -.05), (r * 1.10, -.012), (r * 1.10, .006), (r * 1.02, .018), (r * .95, .010)], 40); g = np.linspace(0, 1, 7); s.lathe('lens', [(r * .97 * math.cos(a * math.pi / 2), .010 + .026 * math.sin(a * math.pi / 2)) for a in g[:-1]] + [(.0001, .036)], 36); s.pop()
def lampbox(s, p, r, mat): s.push(*p, ry=-math.pi / 2); s.lathe('chrome', [(r * 1.1, -.03), (r * 1.15, .004), (r, .010)], 24); s.lathe(mat, [(r, .008), (r * .7, .024), (.0001, .030)], 24); s.pop()
def seat(s, x, y, z, mat, w=.50, back=.52, rake=.26): s.push(x, y, z + .10); s.cushion(mat, .50, w, .17, n=7, e=.5, nu=18, nv=7); s.pop(); s.push(x + .30, y, z + .16 + back / 2, ry=math.pi / 2 - .0 + rake * -1 + .0); s.push(0, 0, 0); s.cushion(mat, back, w * .98, .15, n=6, e=.5, nu=18, nv=7); s.pop(); s.pop()
def steering(s, x, y, z, r, mat, tilt=.95):
    s.push(x, y, z, ry=-tilt); a = np.linspace(0, 2 * math.pi, 41); s.tube(mat, np.c_[r * np.cos(a), r * np.sin(a), 0 * a], .011, 8, cap=False); s.cyl('chrome', .035, .02, seg=20, z0=-.01)
    for k in (0, 2.1, -2.1): s.tube('chrome', [(0, 0, 0), (r * math.cos(k + math.pi), r * math.sin(k + math.pi), 0)], .006, 6)
    s.tube('blacksteel', [(0, 0, 0), (0, 0, -.42)], .016, 8); s.pop()
def wells(s, axles, r, y0, y1):
    for x, z in axles:
        for sg in (1, -1):
            a = np.linspace(-.35, math.pi + .35, 26); P = np.stack([np.stack([x + (r + .012) * np.cos(a), np.full_like(a, sg * yy), z + (r + .012) * np.sin(a)], -1) for yy in (y0, y1)], 1); s.surf('blackout', P, flip=sg < 0, both=True); s.quad('blackout', [(x - r - .02, sg * y0, z - .16), (x + r + .02, sg * y0, z - .16), (x + r + .02, sg * y0, z + r + .02), (x - r - .02, sg * y0, z + r + .02)][::sg if sg < 0 else -1], mode='vc'); s.quad('blackout', [(x - r - .02, sg * y0, z - .16), (x + r + .02, sg * y0, z - .16), (x + r + .02, sg * y0, z + r + .02), (x - r - .02, sg * y0, z + r + .02)][::-1 if sg < 0 else 1], mode='vc')
def arch(c, x, z, r, y=1.3):
    """delete the wheel opening and roll a lip around it"""
    fn = lambda q: np.hypot(q[:, 0] - x, q[:, 1] - z) - r; c.cut('xz', fn, None, lambda m, n: (m[:, 1] > .40) & (n[:, 1] > -.2)); a = np.linspace(-.42, math.pi + .42, 40); a = a[(z + r * np.sin(a)) > c.zcut]; c.line(np.c_[x + r * np.cos(a), np.full(len(a), y), z + r * np.sin(a)], (0, -1, 0), c.paint, .0075, 6, -.004)
def panel(c, pts, r=.05, w=.0026, mat='car_trim', axes='xz', where=None): fn = poly2(pts, r); c.cut(axes, fn, mat, where, band=(-w, w))
def window(c, axes, pts, r, where, trim=.011):
    fn = poly2(pts, r); c.cut(axes, fn, 'carglass', where); c.cut(axes, fn, 'rubber', where, band=(-.0001, .004)); trim and c.cut(axes, fn, 'chrome', where, band=(.004, .004 + trim))

def jaguar(s):
    core = loft([.13, .20, .34, .60, 1.0, 1.5, 2.2, 3.0, 3.6, 4.1, 4.38, 4.46], [.12, .20, .26, .34, .45, .58, .66, .66, .60, .48, .34, .16], [.36, .27, .23, .2, .2, .2, .2, .2, .22, .28, .34, .42], [.72, .80, .855, .905, .955, .985, .985, .97, .92, .80, .66, .54], [2.2, 2.3, 2.4, 2.5, 2.6, 2.8, 3, 3, 2.8, 2.5, 2.3, 2.2])
    fend = loft([.13, .22, .42, .75, 1.15, 1.7, 2.3, 2.8, 3.3, 3.8, 4.2, 4.42], [.09, .15, .185, .20, .20, .195, .19, .19, .195, .19, .15, .08], [.44, .33, .25, .2, .2, .2, .2, .2, .2, .22, .28, .38], [.76, .815, .855, .872, .862, .838, .822, .845, .872, .83, .70, .56], [2.1, 2.2, 2.3, 2.4, 2.6, 2.8, 2.8, 2.7, 2.5, 2.4, 2.2, 2.1], [.58, .59, .605, .615, .62, .625, .63, .635, .635, .60, .54, .48])
    cab = loft([1.42, 1.52, 1.72, 2.0, 2.3, 2.7, 3.1, 3.5, 3.9, 4.12], [.40, .55, .63, .665, .675, .665, .625, .54, .40, .22], .55, [.97, 1.03, 1.19, 1.335, 1.392, 1.388, 1.31, 1.16, .955, .80], [2.6, 2.8, 3.0, 3.1, 3.1, 3.0, 2.8, 2.6, 2.4, 2.2], 0, .27, (.95, 1.40))
    lamp = ell((.30, .585, .715), (.20, .105, .105)); val = loft([.17, .24, .40, .8, 1.4], [.40, .54, .60, .60, .5], [.32, .26, .22, .2, .2], [.60, .69, .77, .83, .84], 3.2); f = lambda p: smin(smin(smin(smin(core(p), val(p), .05), fend(p), .08), cab(p), .055), lamp(p), .05); c = Car(s, f, ((-.05, 4.6), .95, (.1, 1.5)), 'car_cream', .026); c.zcut = .235; c.cut('xz', lambda q: q[:, 1] - .235, None); ax = ((.80, .345), (3.38, .345)); [arch(c, x, z, r) for (x, z), r in zip(ax, (.378, .372))]
    side = lambda m, n: (m[:, 1] > .35); fr = lambda m, n: m[:, 0] < 2.15; rr = lambda m, n: m[:, 0] > 2.7
    window(c, 'yz', [(-.56, 1.045), (.56, 1.045), (.475, 1.300), (-.475, 1.300)], .05, fr); window(c, 'yz', [(-.36, 1.05), (.36, 1.05), (.30, 1.275), (-.30, 1.275)], .07, rr); window(c, 'xz', [(1.83, 1.015), (2.575, 1.015), (2.575, 1.312), (2.18, 1.305)], .03, side); window(c, 'xz', [(2.625, 1.015), (3.24, 1.015), (3.10, 1.165), (2.86, 1.275), (2.625, 1.312)], .03, side)
    panel(c, [(1.60, .30), (2.60, .30), (2.60, 1.345), (2.12, 1.36), (1.72, 1.0), (1.60, .96)], .04, where=lambda m, n: (m[:, 1] > .35) & (m[:, 2] < 1.004)); panel(c, [(.10, -.215), (1.30, -.44), (1.30, .44), (.10, .215)], .03, axes='xy', where=lambda m, n: n[:, 2] > .2); c.cut('yz', poly2([(-.27, .5), (.27, .5), (.22, .88), (-.22, .88)], .05), 'car_trim', rr, band=(-.0026, .0026))
    gr = lambda q: np.hypot(q[:, 0] / .125, (q[:, 1] - .575) / .215) - 1; c.cut('yz', gr, 'blackout', lambda m, n: m[:, 0] < .5); c.finish('leather_red', .92)
    # grille: curved surround + vertical bars
    a = np.linspace(0, 2 * math.pi, 49)[:-1]; c.line(np.c_[np.full(48, -.2), .128 * np.cos(a), .575 + .218 * np.sin(a)], (1, 0, 0), 'chrome', .010, 8, .004, close=True, mirror=False)
    for y in np.linspace(-.105, .105, 13): h = .212 * math.sqrt(1 - (y / .128) ** 2); z = np.linspace(-h, h, 9); c.line(np.c_[np.full(9, -.2), np.full(9, y), .575 + z], (1, 0, 0), 'chrome', .0036, 5, .008, mirror=False)
    s.push(.158, 0, .812, ry=-.9); s.cyl('chrome', .021, .006, seg=20); s.cyl('lens_red', .016, .008, seg=20); s.pop(); P = c.line(np.c_[np.linspace(.26, 1.36, 14), np.zeros(14), np.full(14, 1.4)], (0, 0, -1), 'chrome', .005, 6, .002, mirror=False)
    for sg in (1, -1):
        headlight(s, (.108, sg * .585, .715), .083); lampbox(s, (.125, sg * .56, .505), .040, 'lens'); lampbox(s, (.165, sg * .735, .555), .026, 'lens_orange')
        s.tube('chrome', [(.055, sg * .22, .60), (.035, sg * .22, .52), (.03, sg * .22, .42), (.05, sg * .22, .32)], [.012, .022, .024, .016], 10)      # overriders
        P = c.ray([(2.42, sg * 1.2, .895)], (0, -sg, 0))[0]; s.tube('chrome', [P, P + [.0, sg * .026, 0], P + [.115, sg * .024, 0], P + [.12, sg * .004, 0]], [.006, .008, .007, .005], 8)
        P = c.ray([(1.72, sg * .60, 1.6)], (0, 0, -1))[0]; s.tube('chrome', [P, P + [.01, sg * .03, .07]], .006, 8); s.push(*(P + [.01, sg * .045, .115])); s.sphere('chrome', .055, (.42, 1, .85), 16); s.pop(); P = c.ray([(5.0, sg * .50, .60)], (-1, 0, 0))[0]; s.push(*P); s.sphere('lens_red', .038, (.8, .8, 1.6), 14); s.pop()
        s.tube('blackout', [(1.50, sg * .02, 1.035), (1.63, sg * .30, 1.095)], .004, 5)
    t = np.linspace(-1, 1, 25); bx = .030 + .16 * np.abs(t) ** 2.6
    for z, r in ((.425, .021), (.405, .021), (.385, .021)): s.tube('chrome', np.c_[bx, t * .80, np.full(25, z)], r, 8)
    s.tube('chrome', np.c_[4.55 - .17 * np.abs(t) ** 2.6, t * .74, np.full(25, .45)], .030, 10); s.bbox('car_trim', (-.004, -.24, .35), (.006, .24, .455), .003); s.bbox('car_trim', (4.565, -.24, .50), (4.58, .24, .61), .003)
    cabin(s, 1.75, 3.0, .30, .56, 'leather_red', 'ivory', sy=.30, sx=2.28, dash=(1.72, .93)); wells(s, ax, .378, .42, .70); [wheel(s, x, sg * .66, .340, .165, sg, 'wire') for x, _ in ax for sg in (1, -1)]; s.box('blackout', (.55, -.60, .20), (3.9, .60, .24), 'x', mode='vc')
def cabin(s, x0, x1, zf, hw, mat, wheelmat, sy, sx, dash, right=False, sz=None):
    s.bbox('car_trim', (x0 - .15, -hw, zf - .03), (x1 + .4, hw, zf), .005, tess=.5); [seat(s, sx, sg * sy, zf + .02, mat) for sg in (1, -1)]; s.bbox(mat, (sx - .1, -.055, zf), (sx + .45, .055, zf + .22), .02); dx, dz = dash; s.bbox('car_trim' if mat == 'leather_black' else mat, (dx - .10, -hw, dz - .20), (dx + .10, hw, dz), .04)
    [(s.push(dx + .104, y, dz - .10, ry=math.pi / 2), s.cyl('chrome', .042, .006, seg=20), s.cyl('blackglass', .037, .008, seg=20), s.pop()) for y in (-.09, .0, .09, -.42, -.30)]; steering(s, dx + .30, -.34 if not right else .34, dz + .02, .20, wheelmat)

def bmw(s):
    core = loft([.05, .12, .30, .60, 1.0, 1.6, 2.2, 3.0, 3.6, 4.1, 4.32, 4.40], [.50, .57, .62, .66, .68, .70, .70, .68, .64, .55, .45, .3], [.34, .27, .24, .2, .2, .2, .2, .2, .22, .28, .36, .42], [.62, .70, .765, .815, .862, .895, .89, .87, .835, .76, .68, .58], [2.6, 2.7, 2.8, 3.0, 3.2, 3.2, 3.2, 3.2, 3.0, 2.8, 2.6, 2.4])
    fend = loft([.05, .16, .38, .80, 1.3, 1.9, 2.35, 2.8, 3.25, 3.7, 4.12, 4.36], [.10, .15, .18, .195, .19, .18, .17, .185, .20, .19, .155, .09], [.38, .29, .24, .2, .2, .2, .2, .2, .2, .22, .3, .4], [.68, .755, .815, .855, .845, .805, .79, .845, .895, .865, .775, .66], [2.2, 2.3, 2.4, 2.4, 2.6, 2.8, 2.8, 2.6, 2.4, 2.3, 2.2, 2.1], [.60, .61, .615, .62, .625, .63, .635, .64, .635, .61, .57, .53])
    lamp = ell((.24, .615, .640), (.20, .100, .100)); scoop = loft([.55, .8, 1.2, 1.5], [.10, .26, .30, .10], .5, [.80, .862, .905, .895], 2.4); f = lambda p: smin(smin(core(p), fend(p), .085), lamp(p), .05); c = Car(s, f, ((-.08, 4.55), .95, (.1, 1.1)), 'car_silver'); c.zcut = .225; c.cut('xz', lambda q: q[:, 1] - .225, None); ax = ((.80, .335), (3.27, .335)); [arch(c, x, z, .366) for x, z in ax]; up = lambda m, n: n[:, 2] > .15
    pit = poly2([(1.97, -.56), (2.98, -.575), (2.98, .575), (1.97, .56)], .13); c.cut('xy', pit, None, lambda m, n: (m[:, 2] > .62)); c.cut('xy', pit, 'leather_red', up, off=.030); side = lambda m, n: m[:, 1] > .4
    panel(c, [(2.02, .34), (2.80, .34), (2.92, 1.2), (1.98, 1.2)], .05, where=side); panel(c, [(.36, -.50), (1.62, -.56), (1.72, 0), (1.62, .56), (.36, .50)], .06, axes='xy', where=up); panel(c, [(3.32, -.42), (4.18, -.36), (4.18, .36), (3.32, .42)], .07, axes='xy', where=up)
    kid = poly2([(.035, .455), (.405, .475), (.415, .575), (.32, .605), (.035, .600)], .035); fr = lambda m, n: m[:, 0] < .5; c.cut('yz', kid, 'blackout', fr); c.cut('yz', kid, 'chrome', fr, band=(-.0001, .011)); vent = poly2([(1.60, .555), (1.84, .555), (1.84, .625), (1.60, .640)], .015); c.cut('xz', vent, 'blackout', side); c.cut('xz', vent, 'chrome', side, band=(-.0001, .006))
    for y in (.02, .085): c.cut('xy', poly2([(.98, y + .015), (1.30, y), (1.30, y + .022), (.98, y + .030)], .008), 'blackout', up)
    c.finish(None)
    for z in np.linspace(.476, .582, 6): y = np.linspace(.05, .395, 9); c.line(np.c_[np.full(9, -.3), y, np.full(9, z)], (1, 0, 0), 'chrome', .0030, 5, .003)
    a = np.linspace(0, 2 * math.pi, 61); from scipy.optimize import brentq; q = [(2.475 + brentq(lambda t: float(pit(np.array([[2.475 + t * math.cos(k), t * math.sin(k)]]))[0]) - .004, .2, 1.2) * math.cos(k), brentq(lambda t: float(pit(np.array([[2.475 + t * math.cos(k), t * math.sin(k)]]))[0]) - .004, .2, 1.2) * math.sin(k)) for k in a]; q = np.array(q); P = c.ray(np.c_[q, np.full(len(q), 1.3)], (0, 0, -1)); s.tube('leather_red', P + [0, 0, .003], .017, 8, cap=False)
    lo = P - [0, 0, 0]; bt = lo.copy(); bt[:, 2] = .30; bt[:, :2] = (bt[:, :2] - [2.475, 0]) * .97 + [2.475, 0]; s.surf('leather_red', np.stack([lo, (lo + bt) / 2, bt], 1), both=True); P = c.ray([(.115, 0, 1.2)], (0, 0, -1))[0]; s.push(*P, ry=-.45); s.cyl('car_trim', .040, .006, seg=24); s.cyl('white', .030, .008, seg=24); [(s.push(rz=k), s.lathe('badge_blue', [(.0299, .0001), (.0299, .0092), (.0001, .0092)][::1], 8, arc=math.pi / 2), s.pop()) for k in (0, math.pi)]; s.pop()
    # windscreen
    t = np.linspace(-1, 1, 25); v = np.linspace(0, 1, 7); T_, Vv = np.meshgrid(t, v, indexing='ij'); X = 1.80 + .20 * np.abs(T_) ** 2.4 + Vv * .22; Y = T_ * (.645 - .045 * Vv); Z = .885 - .03 * T_ ** 4 + Vv * (.345 - .04 * T_ ** 4); G = np.stack([X, Y, Z], -1); s.surf('carglass', G, mode='no', both=False); [s.tube('chrome', G[:, k], .010, 8) for k in (0, -1)]; [s.tube('chrome', G[k], .012, 8) for k in (0, -1)]; s.push(1.99, 0, 1.15); s.bbox('chrome', (0, -.09, -.02), (.012, .09, .03), .005); s.pop()
    for sg in (1, -1):
        headlight(s, (.052, sg * .615, .640), .083); lampbox(s, (.075, sg * .655, .490), .032, 'lens'); P = c.ray([(1.86, sg * .60, 1.4)], (0, 0, -1))[0]; s.tube('chrome', [P, P + [.0, sg * .03, .075]], .006, 8); s.push(*(P + [0, sg * .045, .115])); s.sphere('chrome', .055, (.42, 1, .85), 16); s.pop(); P = c.ray([(2.70, sg * 1.2, .735)], (0, -sg, 0))[0]; s.tube('chrome', [P, P + [0, sg * .024, 0], P + [.10, sg * .022, 0], P + [.105, sg * .004, 0]], [.006, .008, .007, .005], 8)
        P = c.ray([(5.0, sg * .55, .62)], (-1, 0, 0))[0]; s.push(*P); s.sphere('lens_red', .034, (.7, .8, 1.7), 14); s.pop(); s.tube('blackout', [(1.74, sg * .04 - .1, .93), (1.90, sg * .22 - .1, .985)], .004, 5); s.tube('chrome', [(-.055, sg * .30, .42), (-.06, sg * .30, .36), (-.045, sg * .30, .29)], [.012, .020, .012], 10)
    t = np.linspace(-1, 1, 25); s.tube('chrome', np.c_[-.050 + .19 * np.abs(t) ** 2.8, t * .80, np.full(25, .355)], .026, 10); s.tube('chrome', np.c_[4.46 - .20 * np.abs(t) ** 2.8, t * .76, np.full(25, .40)], .026, 10); s.bbox('car_trim', (-.084, -.24, .265), (-.074, .24, .375), .003); s.bbox('car_trim', (4.48, -.24, .45), (4.492, .24, .56), .003)
    s.push(3.05, 0, .905); s.cushion('leather_red', .26, 1.10, .13, n=4, e=.6); s.pop(); cabin(s, 1.95, 2.75, .30, .53, 'leather_red', 'ivory', sy=.29, sx=2.42, dash=(1.93, .83)); wells(s, ax, .366, .42, .70); [wheel(s, x, sg * .655, .330, .165, sg, 'disc') for x, _ in ax for sg in (1, -1)]; s.box('blackout', (.55, -.60, .19), (3.8, .60, .23), 'x', mode='vc')

def cruiser(s):
    e = 5.; core = loft([.06, .12, .30, .8, 1.4, 3.0, 4.4, 4.76, 4.84], [.74, .84, .90, .93, .945, .945, .935, .88, .76], [.50, .44, .40, .38, .38, .38, .42, .48, .55], [1.00, 1.06, 1.10, 1.135, 1.165, 1.17, 1.17, 1.14, 1.08], [4.5, 5, 5.5, 6, 6, 6, 6, 5, 4]); cab = loft([1.30, 1.42, 1.75, 2.15, 2.7, 4.0, 4.60, 4.74, 4.80], [.70, .82, .88, .90, .90, .90, .87, .80, .7], .8, [1.17, 1.24, 1.50, 1.765, 1.835, 1.835, 1.79, 1.72, 1.6], [4, 4.5, 5, 5.5, 6, 6, 5.5, 5, 4], 0, .17, (1.15, 1.84))
    fl = lambda x: loft([x - .56, x - .46, x - .2, x + .2, x + .46, x + .56], [.05, .10, .13, .13, .10, .05], .40, [.86, .98, 1.05, 1.05, .98, .86], 3., .87); a1, a2 = fl(.92), fl(3.72); f = lambda p: smin(smin(smin(core(p), a1(p), .04), a2(p), .04), cab(p), .03); c = Car(s, f, ((-.05, 5.0), 1.12, (.3, 1.95)), 'car_green', .026); c.zcut = .44; c.cut('xz', lambda q: q[:, 1] - .44, None); ax = ((.92, .40), (3.72, .40)); [arch(c, x, z, .455, 1.4) for x, z in ax]
    side = lambda m, n: m[:, 1] > .5; fr = lambda m, n: m[:, 0] < 2.3; rr = lambda m, n: m[:, 0] > 4.0
    window(c, 'yz', [(-.74, 1.25), (.74, 1.25), (.665, 1.72), (-.665, 1.72)], .05, fr, 0); window(c, 'yz', [(-.66, 1.24), (.66, 1.24), (.60, 1.70), (-.60, 1.70)], .06, rr, 0)
    for q in ([(1.72, 1.20), (2.62, 1.20), (2.62, 1.72), (2.26, 1.72)], [(2.70, 1.20), (3.52, 1.20), (3.52, 1.72), (2.70, 1.72)], [(3.62, 1.20), (4.46, 1.20), (4.34, 1.72), (3.62, 1.72)]): window(c, 'xz', q, .04, side, 0)
    for q in ([(1.56, .50), (2.66, .50), (2.66, 1.9), (1.56, 1.9)], [(2.66, .50), (3.40, .50), (3.56, .95), (3.56, 1.9), (2.66, 1.9)]): panel(c, q, .04, where=lambda m, n: (m[:, 1] > .5) & (m[:, 2] < 1.18))
    panel(c, [(.10, -.74), (1.33, -.76), (1.33, .76), (.10, .74)], .05, axes='xy', where=lambda m, n: n[:, 2] > .5); c.cut('yz', poly2([(-.44, .80), (.44, .80), (.46, 1.02), (-.46, 1.02)], .03), 'blackout', fr); c.cut('xz', lambda q: np.abs(q[:, 1] - .80) - .035, 'car_trim', lambda m, n: (m[:, 1] > .5) & (m[:, 0] > 1.4) & (m[:, 0] < 3.2)); c.finish('car_trim', .9)
    y = np.linspace(-.44, .44, 11)
    for z in (.835, .875, .915, .955, .995): c.line(np.c_[np.full(11, -.4), y, np.full(11, z)], (1, 0, 0), 'chrome', .011, 6, .004, mirror=False)
    a = np.linspace(0, 2 * math.pi, 33)[:-1]; q = np.c_[np.full(32, -.4), .462 * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .25, .910 + .118 * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .25]; c.line(q, (1, 0, 0), 'chrome', .016, 8, .004, close=True, mirror=False); s.push(.045, 0, .915, ry=-math.pi / 2); [s.tube('chrome', np.c_[u * np.sin(a), v * np.cos(a), .01 + 0 * a][list(range(32)) + [0]], .006, 6, cap=False) for u, v in ((.045, .070), (.045, .024), (.020, .048))]; s.pop()
    for sg in (1, -1):
        V_, T_ = np.meshgrid(np.linspace(0, 1, 9), np.linspace(0, 1, 7), indexing='ij'); yy = .49 + .36 * V_; zz = .815 + .20 * T_; P = c.ray(np.c_[np.full(63, -.4), yy.ravel(), zz.ravel()], (1, 0, 0)).reshape(9, 7, 3); P = P + np.array([-.012, 0, 0]) * (1 - (2 * np.abs(T_ - .5)) ** 6)[..., None]; P = P * [1, sg, 1]; s.surf('lens', P, flip=sg > 0, both=True); e_ = np.r_[P[:, 0], P[-1], P[::-1, -1], P[0, ::-1]]; s.tube('car_trim', e_, .006, 6); s.surf('lens_orange', P[6:9] + [-.004, 0, 0], flip=sg > 0, both=True)
        s.push(1.72, sg * .95, 1.22); s.cushion('car_trim', .12, .20, .20, n=5, e=.5); s.pop(); s.push(4.80, sg * .72, .98); s.bbox('lens_red', (-.05, -.09, -.13), (.012, .09, .13), .02); s.pop(); s.bbox('car_trim', (2.05, sg * .64, 1.885), (4.3, sg * .67, 1.915), .010); [s.bbox('car_trim', (x, sg * .64, 1.80), (x + .06, sg * .67, 1.90), .006) for x in (2.05, 3.1, 4.24)]; s.bbox('car_trim', (1.45, sg * .88, .36), (3.15, sg * 1.02, .40), .015)
        s.push(.03, sg * .62, .60, ry=-math.pi / 2); s.cyl('lens', .06, .02, seg=20); s.pop()
    s.push(.10, 0, .60); s.cushion('car_green', .30, 1.90, .30, n=7, e=.35, seam=False); s.pop(); s.push(4.84, 0, .60); s.cushion('car_green', .26, 1.88, .28, n=7, e=.35, seam=False); s.pop(); s.bbox('blackout', (-.056, -.42, .50), (-.045, .42, .60), .003); s.bbox('car_trim', (-.066, -.25, .61), (-.054, .25, .72), .003)
    s.bbox('car_trim', (1.3, -.82, .55), (4.6, .82, .60), .01, tess=.6); [seat(s, x, sg * .42, .72, 'leather_black', .54, .66, .2) for x in (2.45, 3.4) for sg in (1, -1)]; s.bbox('car_trim', (1.52, -.80, .92), (1.85, .80, 1.18), .05); steering(s, 2.08, -.42, 1.16, .19, 'car_trim', 1.0); wells(s, ax, .455, .52, .92); [wheel(s, x, sg * .82, .395, .26, sg, 'suv') for x, _ in ax for sg in (1, -1)]; s.box('blackout', (.3, -.75, .36), (4.6, .75, .44), 'x', mode='vc')

def build(s):
    q = math.pi / 2
    for zone, fn, x, y, z, a, box in (('ext', jaguar, 16.15, -6.15, -1.25, q + .10, (-.95, -.05, .95, 4.55)), ('ext', bmw, 19.75, -6.05, -1.25, q - .07, (-.95, -.05, .95, 4.45)), ('garage', cruiser, 18.05, 1.72, -1.2, q, (-1.0, 0, 1.0, 4.9))):
        s.zone = zone; s.simp = True; s.push(x, y, z, rz=a); fn(s); s.simp = False; L = 4.5; [s.collide(L * i / 4, -.86, L * (i + 1) / 4, .86, 0, 1.9, 'car') for i in range(4)]; s.pop()
if __name__ == '__main__':
    import sys, time; t = time.time(); s = Scene(); {'j': jaguar, 'b': bmw, 'l': cruiser}[sys.argv[1]](s); print(sum(len(p['f']) for v in s.parts.values() for p in v), 'tris %.1fs' % (time.time() - t))
    import blend; from PIL import Image; blend.reset(); blend.mesh('car', [(k[1], p) for k, v in s.parts.items() for p in v]); g = Scene(); g.quad('setts', [(-12, -12, 0), (16, -12, 0), (16, 12, 0), (-12, 12, 0)]); blend.mesh('g', [(k[1], p) for k, v in g.parts.items() for p in v]); blend.world(1.); blend.sun((-.5, .6, .6), 3.); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 12; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; ims = []
    for p, q, f in (((-3.4, 2.6, 1.35), (1.7, 0, .55), 38), ((2.2, 7.0, 1.0), (2.25, 0, .62), 30), ((7.0, -3.2, 1.7), (2.9, 0, .6), 36), ((-3.4, 0.0, .9), (1, 0, .6), 30)): blend.camera(p, q, f, (640, 420)); sc.render.filepath = f'/tmp/car_{sys.argv[1]}.png'; bpy.ops.render.render(write_still=True); ims.append(Image.open(sc.render.filepath).convert('RGB').copy())
    im = Image.new('RGB', (1280, 840)); [im.paste(a, (i % 2 * 640, i // 2 * 420)) for i, a in enumerate(ims)]; im.save(sys.argv[2]); print('done %.1f' % (time.time() - t))
