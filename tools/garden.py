"""Site: street, driveway, planters, terrace, pool, lawn, and all vegetation prototypes + placements."""
from geo import *
from house import stonewall, capstones, STONE, YF, YB, F1
from furniture import globe
SW = -1.25                          # street / driveway level

class Tree:
    """recursive branching skeleton -> bark tubes + leaf cards"""
    def __init__(t, seed, bark, leaf, card, crown_c, crown_r, tint=(1, 1, 1), topbark=None, hang=0., bend=.18):
        t.s = Scene(); t.r = np.random.default_rng(seed); t.bark, t.leaf, t.card, t.cc, t.cr, t.tint, t.topbark, t.hang, t.bend = bark, leaf, card, np.array(crown_c, float), np.array(crown_r, float), np.array(tint, float), topbark, hang, bend; t.n = 0
    def limb(t, pts, r0, r1, seg=8, bark=None): t.s.tube(bark or t.bark, pts, np.linspace(r0, r1, len(pts)) if np.ndim(r0) == 0 else r0, seg, tint=(1, 1, 1), mode='no', cap=False)
    def path(t, p, d, L, n=6, wander=.18, up=.05):
        P = [np.array(p, float)]; d = np.array(d, float)
        for i in range(n): d = d + t.r.normal(0, wander, 3) + [0, 0, up]; d /= np.linalg.norm(d); P.append(P[-1] + d * L / n)
        return np.array(P), d
    def leafcard(t, p, d, k=1.0):
        r = t.r; w = t.card * k * r.uniform(.8, 1.2); d = np.array(d, float) + r.normal(0, .35, 3) - [0, 0, t.hang]; d /= np.linalg.norm(d); sd = np.cross(d, [r.normal(0, .5), r.normal(0, .5), 1.]); sd /= np.linalg.norm(sd) + 1e-9; nm = np.cross(sd, d); nm = nm if nm[2] > 0 else -nm
        q = (p - t.cc) / t.cr; rad = np.linalg.norm(q); out = q / (rad + 1e-6); ao = np.clip(.42 + .62 * np.clip(rad, 0, 1.15) ** 1.6 + .10 * out[2], .3, 1.1); n = out * .75 + nm * .45 + np.array([0, 0, .15]); n /= np.linalg.norm(n); c = t.tint * ao * r.uniform(.84, 1.14) * np.array([r.uniform(.92, 1.10), 1, r.uniform(.9, 1.05)])
        fl = r.random() < .5; u0, u1 = (1, 0) if fl else (0, 1); m = p + d * w * .5 + nm * t.bend * w * .5; e = p + d * w; P = [p - sd * w / 2 - nm * .04 * w, p + sd * w / 2 - nm * .04 * w, m + sd * w / 2, e + sd * w / 2 - nm * .06 * w, e - sd * w / 2 - nm * .06 * w, m - sd * w / 2]
        t.s.add(t.leaf, P, [(0, 1, 2), (0, 2, 5), (5, 2, 3), (5, 3, 4)], [n] * 6, [(u0, 0), (u1, 0), (u1, .5), (u1, 1), (u0, 1), (u0, .5)], [c] * 6, 'no'); t.n += 1
    def grow(t, p, d, L, r, lvl, maxl, nb, spread=.75, dens=1.0, up=.05, k=.66, seg=8, wander=.18):
        P, dd = t.path(p, d, L, 6 if lvl < 2 else 4, wander, up); t.limb(P, r, r * .55, max(3, seg - lvl * 2), t.topbark if (t.topbark and lvl > 0) else None)
        if lvl >= maxl:
            for i in range(max(1, int(4 * dens))): j = t.r.uniform(.25, 1) * (len(P) - 1); a = int(j); q = P[a] + (P[min(a + 1, len(P) - 1)] - P[a]) * (j - a); t.leafcard(q, dd + t.r.normal(0, .55, 3))
            t.leafcard(P[-1], dd); return
        n = nb[min(lvl, len(nb) - 1)]
        for i in range(n):
            j = (.30 + .70 * (i + t.r.uniform(.2, .8)) / n) * (len(P) - 1); a = min(int(j), len(P) - 2); q = P[a] + (P[a + 1] - P[a]) * (j - a); az = i * 2.4 + t.r.uniform(-.5, .5); u = np.cross(dd, [0, 0, 1.]); u = u / (np.linalg.norm(u) + 1e-6) if np.linalg.norm(u) > .1 else np.array([1., 0, 0]); v = np.cross(dd, u); sp = spread * t.r.uniform(.75, 1.25); d2 = dd * math.cos(sp) + (u * math.cos(az) + v * math.sin(az)) * math.sin(sp); t.grow(q, d2, L * k * t.r.uniform(.8, 1.2), r * .55 * (1 - .35 * j / len(P)), lvl + 1, maxl, nb, spread, dens, up, k, seg, wander)
        t.grow(P[-1], dd, L * k, r * .55, lvl + 1, maxl, nb, spread, dens, up, k, seg, wander)
    def out(t): return [(k[1], p) for k, v in t.s.parts.items() for p in v]
def merge(L):
    by = defaultdict(list); [by[m].append(p) for m, p in L]; out = []
    for m, ps in by.items():
        b = 0; F = []
        for p in ps: F.append(p['f'] + b); b += len(p['v'])
        out.append((m, dict(v=np.concatenate([p['v'] for p in ps]), f=np.concatenate(F), n=np.concatenate([p['n'] for p in ps]), uv=np.concatenate([p['uv'] for p in ps]), t=np.concatenate([p['t'] for p in ps]), ld=1)))
    return out

def oak(seed=1, far=False):
    t = Tree(seed, 'bark_oak', 'f_oak', .82 if not far else 1.7, (0, 0, 9.2), (6.8, 6.8, 5.2), (.95, .98, .90)); r = t.r; z = np.array([0, .25, .6, 1.2, 2.5, 4.2, 5.6]); rad = np.array([.78, .56, .47, .43, .40, .38, .36]); wob = np.c_[.05 * np.sin(z), .04 * np.cos(z * 1.3), z]; a = np.linspace(0, 2 * np.pi, 25); A, Z = np.meshgrid(a, z, indexing='ij'); R_ = np.interp(Z, z, rad); R_ = R_ * (1 + .10 * np.sin(A * 5 + 1) * np.exp(-Z * 1.3) + .03 * np.sin(A * 9 + Z * 2)); t.s.surf('bark_oak', np.stack([R_ * np.cos(A) + np.interp(Z, z, wob[:, 0]), R_ * np.sin(A) + np.interp(Z, z, wob[:, 1]), Z], -1), mode='no', closeu=True)
    top = wob[-1]
    for i in range(6 if not far else 5): az = i * 1.15 + r.uniform(-.2, .2); el = r.uniform(.25, .85); h = r.uniform(-1.6, 0); t.grow(top + [0, 0, h], (math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)), 3.5 * r.uniform(.85, 1.15), .21, 0, 3 if not far else 1, (4, 3, 3) if not far else (6,), .72, 1.35 if not far else 1.9, .06, .64, 9)
    t.grow(top, (0, 0, 1), 3.2, .28, 0, 3 if not far else 1, (4, 3, 3) if not far else (7,), .8, 1.3 if not far else 2, .05, .64, 9); return merge(t.out())
def beech(seed=2, far=False, tint=(1.0, 1.0, .9)):
    t = Tree(seed, 'bark_oak', 'f_beech', .95 if not far else 2.0, (0, 0, 8.2), (4.6, 4.6, 6.2), tint); r = t.r; P, d = t.path((0, 0, -.2), (0, 0, 1), 11.5, 9, .06, .05); t.limb(P, .24, .05, 10)
    for i in range(20 if not far else 13): j = (.22 + .76 * i / 20 * (1 if not far else 1.5)) * (len(P) - 1); a = min(int(j), len(P) - 2); q = P[a] + (P[a + 1] - P[a]) * (j - a); az = i * 2.4; el = .35 + .5 * i / 20; t.grow(q, (math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)), (3.0 - 1.9 * abs(i / 20 - .28)) * r.uniform(.85, 1.1), .07, 1, 2 if not far else 1, (4, 4) if not far else (1,), .7, 1.5 if not far else 2.4, .03, .55, 7)
    return merge(t.out())
def maple(seed=3):
    t = Tree(seed, 'bark_oak', 'f_maple', .62, (0, 0, 1.75), (2.4, 2.4, 1.35), (1.05, 1.0, .9), hang=.25, bend=.3); r = t.r
    for i in range(5): az = i * 1.26 + .3; t.grow((0, 0, 0), (math.cos(az) * .55, math.sin(az) * .55, .85), 1.35 * r.uniform(.85, 1.15), .055, 0, 2, (4, 4), .85, 2.0, -.03, .66, 8, .22)
    return merge(t.out())
def pine(seed=4, far=False, twin=True):
    t = Tree(seed, 'bark_pine', 'f_pine', .72 if not far else 1.5, (0, 0, 9.5), (4.4, 4.4, 5.0), (1, 1, 1), 'bark_pinetop', hang=-.35, bend=.1); r = t.r; stems = []; H = 13.5; z = np.linspace(-.3, 5.2, 9); a = np.c_[.05 * np.sin(z * .7), .04 * z * .3, z]; t.limb(a, np.interp(z, [-.3, .1, 1, 5.2], [.40, .33, .27, .225]), None, 14) ; b = a[-1]
    for k, (dx, rr, h) in enumerate(((-.10, .17, H - 5), (.16, .15, H - 6.2)) if twin else ((.02, .2, H - 5),)): P, d = t.path(b, (dx, .03, 1), h, 8, .05, .08); t.limb(P, rr, .035, 10, 'bark_pinetop'); stems.append(P)
    for P in stems:
        n = 17 if not far else 10
        for i in range(n): j = (.0 + .98 * i / n) * (len(P) - 1); q_ = min(int(j), len(P) - 2); q = P[q_] + (P[q_ + 1] - P[q_]) * (j - q_); az = i * 2.4 + r.uniform(-.4, .4); L = (3.1 - 1.9 * i / n) * r.uniform(.75, 1.2); t.grow(q, (math.cos(az), math.sin(az), r.uniform(-.05, .30)), L, .055 * (1 - .4 * i / n), 1, 2 if not far else 1, (4, 5) if not far else (1,), .62, 1.7 if not far else 2.4, .09, .42, 7, .14)
    return merge(t.out())
def spruce(seed=5, far=False, H=15.):
    t = Tree(seed, 'bark_oak', 'f_spruce', 1.0, (0, 0, H * .35), (4.2, 4.2, H * .72), (.92, 1, .92)); r = t.r; t.limb(np.array([[0, 0, -.2], [0, 0, H * .5], [0, 0, H]]), .26, .02, 8); n = 26 if not far else 15
    for i in range(n):
        k = i / n; z = H * (.07 + .91 * k ** .92); L = 3.7 * (1 - k) ** .85 + .30; m = max(4, int((9 if not far else 6) * (1 - .4 * k)))
        for j in range(m):
            az = j * 2 * math.pi / m + i * .7 + r.uniform(-.2, .2); LL = L * r.uniform(.75, 1.1); d = np.array([math.cos(az), math.sin(az), 0]); sd = np.array([-d[1], d[0], 0.]); K = np.linspace(0, 1, 4); C = np.array([[*(d[:2] * LL * q), z - .32 * LL * q + .22 * LL * q ** 3] for q in K]); w = .55 * LL * .62 + .12
            for dy, tl in ((0, 0), (0, .9)) if not far else ((0, .0),):
                P, U, N, Cc = [], [], [], []
                for q, c in zip(K, C):
                    for sg in (-1, 1): off = sd * math.cos(tl) + np.array([0, 0, -math.sin(tl)]); P.append(c + sg * off * w / 2 + (0 if sg < 0 or not tl else -np.array([0, 0, .06]))); U.append((.5 + .48 * sg, .02 + .96 * q)); nn = d * .55 + np.array([0, 0, .8]) + sd * sg * .25; N.append(nn / np.linalg.norm(nn)); ao = .40 + .62 * q; Cc.append(t.tint * ao * (.9 + .15 * k))
                F = [f for q in range(3) for f in ((2 * q, 2 * q + 1, 2 * q + 3), (2 * q, 2 * q + 3, 2 * q + 2))]; t.s.add('f_spruce', P, F, N, U, Cc, 'no')
    return merge(t.out())

def plant(fn):
    s = Scene(); fn(s, np.random.default_rng(abs(hash(fn.__name__)) % 1000 if False else len(fn.__name__) * 7)); return merge([(k[1], p) for k, v in s.parts.items() for p in v])
def strap(s, mat, az, L, W, el0, el1, seg=6, fold=.25, tint=(1, 1, 1), z0=0, ao0=.35, r0=.03):
    """arching leaf: elevation goes el0 -> el1 along its length"""
    t = np.linspace(0, 1, seg + 1); el = el0 + (el1 - el0) * t; d = np.array([math.cos(az), math.sin(az)]); st = L / seg; x = np.concatenate([[0], np.cumsum(np.cos(el[:-1]) * st)]) + r0; z = np.concatenate([[0], np.cumsum(np.sin(el[:-1]) * st)]) + z0; sd = np.array([-d[1], d[0], 0.]); P, U, N, C = [], [], [], []
    for i in range(seg + 1):
        c = np.array([*(d * x[i]), z[i]]); up = np.array([*(-d * math.sin(el[i])), math.cos(el[i])])
        for q in (-1, 0, 1): P.append(c + sd * q * W / 2 + up * abs(q) * fold * W / 2); U.append((.5 + .5 * q, t[i])); n = up * .8 + np.array([0, 0, .5]) - sd * q * fold * .8; N.append(n / np.linalg.norm(n)); C.append(np.array(tint) * (ao0 + (1 - ao0) * min(1, t[i] * 1.5)))
    F = [f for i in range(seg) for j in (0, 1) for f in ((3 * i + j, 3 * i + j + 1, 3 * i + j + 4), (3 * i + j, 3 * i + j + 4, 3 * i + j + 3))]; F = [(a, c, b) if False else (a, b, c) for a, b, c in F]; v = np.array(P); f0 = F[0]; nn = np.cross(v[f0[1]] - v[f0[0]], v[f0[2]] - v[f0[0]]); F = F if nn[2] > 0 else [(a, c, b) for a, b, c in F]; s.add(mat, P, F, N, U, C, 'no')
def fern_big(s, r):
    for i in range(24): k = i / 24; strap(s, 'f_fern', i * 2.4 + r.uniform(-.2, .2), r.uniform(.85, 1.12) * (1 - .25 * k), .36, 1.05 + .40 * k + r.uniform(-.12, .1), -.75 + .75 * k + r.uniform(-.2, .2), 7, .22, np.ones(3) * r.uniform(.82, 1.1) * (1, 1, .95))
def fern_small(s, r):
    for i in range(14): k = i / 14; strap(s, 'f_fern', i * 2.4 + r.uniform(-.3, .3), r.uniform(.42, .60), .20, .95 + .35 * k, -.9 + .7 * k, 5, .2, np.ones(3) * r.uniform(.85, 1.15))
def hosta(s, r):
    for i in range(22): k = i / 22; strap(s, 'f_hosta', i * 2.4 + r.uniform(-.25, .25), r.uniform(.30, .42) * (1.1 - .3 * k), .25 * (1.1 - .3 * k), 1.0 + .35 * k, -.55 + .8 * k, 5, .28, np.ones(3) * r.uniform(.85, 1.12), z0=.05 + .10 * k, r0=.05)
def cardball(s, r, mat, n, R_, Hh, w, tint=(1, 1, 1), zc=.45, flat=1):
    for i in range(n):
        a = i * 2.39996; cz = 1 - (i + .5) / n * 1.25; q = math.sqrt(max(0, 1 - cz * cz)); d = np.array([q * math.cos(a), q * math.sin(a), cz]); k = r.uniform(.72, 1.05); p = np.array([d[0] * R_ * k, d[1] * R_ * k, zc * Hh + d[2] * Hh * (1 - zc) * k]); dirn = d + r.normal(0, .5, 3); dirn /= np.linalg.norm(dirn); u = np.cross(dirn, [r.normal(), r.normal(), r.normal()]); u /= np.linalg.norm(u); v = np.cross(dirn, u); W = w * r.uniform(.8, 1.2); n_ = d * .8 + np.array([0, 0, .35]); n_ /= np.linalg.norm(n_); c = np.array(tint) * (.45 + .6 * (k - .7) / .35) * (.75 + .3 * max(0, d[2])) * r.uniform(.88, 1.12)
        P = [p - u * W / 2 - v * W / 2, p + u * W / 2 - v * W / 2, p + u * W / 2 + v * W / 2, p - u * W / 2 + v * W / 2]; s.add(mat, P, [(0, 1, 2), (0, 2, 3)], [n_] * 4, [(0, 0), (1, 0), (1, 1), (0, 1)], [c] * 4, 'no')
def shrub(s, r): cardball(s, r, 'f_shrub', 150, .75, 1.15, .42)
def rhodo(s, r): cardball(s, r, 'f_shrub', 420, 1.6, 2.6, .60, (.8, .86, .8))
def yew(s, r): cardball(s, r, 'f_spruce', 420, 1.5, 2.7, .62, (.72, .82, .68))
def ivy(s, r):
    for i in range(9): a = r.uniform(0, 6.28); p = r.uniform(-.24, .24, 2); W = r.uniform(.34, .48); z = r.uniform(.02, .11); tl = r.normal(0, .22, 2); u = np.array([math.cos(a), math.sin(a), tl[0]]); v = np.array([-math.sin(a), math.cos(a), tl[1]]); c = np.array([*p, z]); n = np.cross(u, v); n /= np.linalg.norm(n); s.add('f_ivy', [c - u * W / 2 - v * W / 2, c + u * W / 2 - v * W / 2, c + u * W / 2 + v * W / 2, c - u * W / 2 + v * W / 2], [(0, 1, 2), (0, 2, 3)], [n] * 4, [(0, 0), (1, 0), (1, 1), (0, 1)], [np.ones(3) * r.uniform(.7, 1.1)] * 4, 'no')
def ivyhang(s, r):       # trails down a wall face, wall plane y=0 facing -y, top at z=0
    for i in range(10): x = r.uniform(-.30, .30); z = -abs(r.normal(0, .26)); W = r.uniform(.20, .34); a = r.uniform(-.6, .6); u = np.array([math.cos(a), 0, math.sin(a)]); v = np.array([-math.sin(a), -.18, math.cos(a)]); c = np.array([x, -.05 - r.uniform(0, .05), z]); n = np.array([0, -.9, .42]); s.add('f_ivy', [c - u * W / 2 - v * W / 2, c + u * W / 2 - v * W / 2, c + u * W / 2 + v * W / 2, c - u * W / 2 + v * W / 2], [(0, 1, 2), (0, 2, 3)], [n] * 4, [(0, 0), (1, 0), (1, 1), (0, 1)], [np.ones(3) * r.uniform(.6, 1.05)] * 4, 'no')
def hydrangea(s, r):
    cardball(s, r, 'f_shrub', 110, .72, 1.0, .40, (.95, 1.0, .85), .42)
    for i in range(19): a = i * 2.4; q = math.sqrt((i + .5) / 19) * .74; c = np.array([math.cos(a) * q, math.sin(a) * q, .74 + .42 * (1 - (q / .8) ** 2) + r.uniform(-.06, .06)]); s.tube('stem', [(c[0] * .4, c[1] * .4, .2), tuple(c)], .005, 4, mode='no', cap=False); globe(s, 'f_hydrangea', c, np.array([math.cos(a) * .35, math.sin(a) * .35, 1]), r.uniform(.085, .115), r, mode='no')
def hedge(s, r):         # 2.0 long (x) x .9 x 1.7
    s.box('blackout', (-1, -.33, 0), (1, .33, 1.52), faces='yYZxX', mode='no', tint=(1.6, 2.4, 1.2))
    for i in range(330):
        f = r.random(); W = r.uniform(.28, .40)
        if f < .26: p = np.array([r.uniform(-1, 1), r.uniform(-.42, .42), 1.62]); n = np.array([0, 0, 1.])
        elif f < .60: p = np.array([r.uniform(-1, 1), -.43, r.uniform(0, 1.62)]); n = np.array([0, -1., .2])
        elif f < .94: p = np.array([r.uniform(-1, 1), .43, r.uniform(0, 1.62)]); n = np.array([0, 1., .2])
        else: sg = r.choice([-1, 1]); p = np.array([sg * 1.0, r.uniform(-.4, .4), r.uniform(0, 1.6)]); n = np.array([sg * 1., 0, .2])
        n = n / np.linalg.norm(n); d = n + r.normal(0, .35, 3); d /= np.linalg.norm(d); u = np.cross(d, [r.normal(), r.normal(), r.normal()]); u /= np.linalg.norm(u); v = np.cross(d, u); p = p - n * r.uniform(0, .07); s.add('f_beech', [p - u * W / 2 - v * W / 2, p + u * W / 2 - v * W / 2, p + u * W / 2 + v * W / 2, p - u * W / 2 + v * W / 2], [(0, 1, 2), (0, 2, 3)], [n] * 4, [(0, 0), (1, 0), (1, 1), (0, 1)], [np.array([.66, .80, .62]) * r.uniform(.7, 1.1) * (.62 + .38 * min(1, p[2] / .7))] * 4, 'no')
def tuft(s, r):
    for i in range(3): a = i * 1.05 + .2; u = np.array([math.cos(a), math.sin(a), 0]) * .11; s.add('f_grass', [-u, u, u + [0, 0, .085], -u + [0, 0, .085]], [(0, 1, 2), (0, 2, 3)], [(0, 0, 1)] * 4, [(0, 0), (1, 0), (1, 1), (0, 1)], [np.ones(3) * .72] * 2 + [np.ones(3)] * 2, 'no')
def dryleaf(s, r): P = np.array([[x, y, .012 + .03 * abs(x) + .02 * y * y * 8] for y in (-.07, 0, .07) for x in (-.05, 0, .05)]); F = [f for j in range(2) for i in range(2) for f in ((3 * j + i, 3 * j + i + 1, 3 * j + i + 4), (3 * j + i, 3 * j + i + 4, 3 * j + i + 3))]; s.add('f_oakleaf', P, F, [(0, 0, 1)] * 9, [(x, y) for y in (0, .5, 1) for x in (0, .5, 1)], None, 'no')

def build(s):
    r = np.random.default_rng(404); s.zone = 'site'; Q = lambda m, x0, y0, x1, y1, z, d=(1, 0, 0), ld=10, z1=None: s.quad(m, [(x0, y0, z), (x1, y0, z), (x1, y1, z if z1 is None else z1), (x0, y1, z if z1 is None else z1)], d, ld=ld)
    # ------------------------------------------------ street side
    Q('asphalt', -60, -17.3, 70, -10.75, SW - .12, ld=4); s.floor(-60, -40, 70, -6.55, SW - .12); s.floor(-60, -10.75, 70, -6.55, SW)
    for x0, x1, m in ((-60, 8.4, 'walkway'), (14.3, 14.3001, 'walkway'), (21.9, 70, 'walkway')): x1 - x0 > .1 and Q(m, x0, -9.2, x1, -6.62, SW, ld=6)
    Q('walkway', 8.4, -9.2, 21.9, -8.6, SW, ld=10); Q('sandflags', 8.4, -8.6, 14.25, -6.4, SW, ld=16); Q('setts', 14.25, -8.6, 21.9, 1.52, SW, (0, 1, 0), 14); s.floor(14.25, -8.7, 21.9, 1.9, SW); Q('concrete', 14.9, 1.5, 21.1, 1.82, SW + .03)
    Q('verge', -60, -10.62, 7.6, -9.2, SW + .015, ld=6); Q('walkway', 7.6, -10.62, 21.2, -9.2, SW, ld=8); Q('verge', 21.2, -10.62, 70, -9.2, SW + .015, ld=6)
    for y0, sg in ((-10.75, 1), (-17.43, 1)):
        x = -60.
        while x < 70: s.bbox('granite', (x + .003, y0, SW - .3), (x + .985, y0 + .13, SW + .004 - (.075 if 9 < x < 20.5 and y0 > -12 else 0)), .012, tint=np.ones(3) * r.uniform(.88, 1.06), tess=.9); x += .99
    Q('verge', -60, -20.0, 70, -17.3, SW + .015, ld=4); Q('soil', -60, -60, 70, -20, SW, ld=2)
    # retaining walls and planters
    wt = -.32; stonewall(s, (-11, -6.4, SW - .1), (1, 0, 0), 20.7, wt - SW + .1, seed=61, ext=(0, .02), dirty=1, hs=(.15, .18, .21), lens=(.3, .62)); stonewall(s, (9.7, -6.4, SW - .1), (0, 1, 0), 2.6, wt - SW + .1, seed=62, ext=(.02, 0), dirty=1, hs=(.15, .18, .21), lens=(.3, .6)); capstones(s, -11, -6.4, 9.7, -6.02, wt, .09, 'x', 3, .05); capstones(s, 9.34, -5.96, 9.7, -4.1, wt, .09, 'y', 4, .05)
    s.collide(-60, -6.45, 9.72, -6.0, -3, 1.6); s.collide(9.3, -6.4, 9.75, -4.2, -3, 1.6)
    pt = -.22; stonewall(s, (12.72, -6.62, SW - .1), (1, 0, 0), 1.53, pt - SW + .1, seed=63, ext=(.02, .02), dirty=.7, hs=(.17, .2, .23), lens=(.32, .62)); stonewall(s, (14.25, -6.62, SW - .1), (0, 1, 0), 8.1, pt - SW + .1, seed=64, ext=(.02, 0), dirty=.7, hs=(.17, .2, .23), lens=(.32, .62)); stonewall(s, (12.72, -4.0, SW - .1), (0, -1, 0), 2.62, pt - SW + .1, seed=65, ext=(0, .02), dirty=.7, hs=(.17, .2, .23)); capstones(s, 12.72, -6.62, 14.25, -6.22, pt, .11, 'x', 5, .06); capstones(s, 13.92, -6.15, 14.25, 1.45, pt, .09, 'y', 6, .05); capstones(s, 12.72, -6.15, 13.02, -4.0, pt, .09, 'y', 7, .05); s.collide(12.66, -6.68, 14.3, 1.5, -3, 1.2)
    # steps: 7 risers up to the path
    n = 7; z0, z1 = SW, -.17; go = .345; ys = -6.62
    for i in range(n):
        za, zb = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n; k = r.uniform(.35, .65); xm = 9.72 + 3.0 * k
        for a, b in ((9.72, xm - .004), (xm + .004, 12.72)): t = np.array(STONE[r.integers(0, 10)]) * r.uniform(.95, 1.12); s.bbox('sandslab', (a, ys + i * go, zb - (zb - za) * .99), (b, ys + (i + 1) * go + .06, zb + r.uniform(-.004, .004)), .018, 'x', tint=t, tess=.20)
        s.floor(9.7, ys + i * go, 12.72, ys + (i + 1) * go + .01, zb)
    yt = ys + n * go; Q('sandflags', 9.72, yt, 12.72, -.35, z1, (0, 1, 0), 22); s.floor(9.6, yt, 12.8, -.35, z1)
    for a, b in ((9.72, 11.2), (11.21, 12.72), (12.73, 14.1)): s.bbox('sandslab', (a, -.36, -.17), (b, -.04, 0), .015, 'x', tint=np.array(STONE[r.integers(0, 10)]) * 1.05, tess=.2)
    Q('sandflags', 9.72, -.05, 14.1, YF - .02, 0, (0, 1, 0), 22); s.floor(9.7, -.4, 14.1, YF + .1, 0)
    # planting beds (soil)
    Q('soil', -11, -6.03, 9.36, -.1, wt + .03, ld=6, z1=-.10); Q('soil', -11, -.1, 9.72, YF, -.10, ld=8); Q('soil', 9.34, -4.2, 9.72, -.1, -.2, ld=6); Q('soil', 13.0, -6.22, 13.95, 1.5, pt + .03, ld=8); Q('soil', 12.72, -4.0, 13.02, -.36, pt + .03, ld=8); s.box('mortar', (12.70, -4.0, SW), (12.72, -.36, pt + .05), 'y', 'xZ'); Q('soil', 21.9, -6.62, 36, 1.5, SW + .02, ld=4)
    stonewall(s, (21.9, 1.5, SW - .1), (0, -1, 0), 8.1, .42, seed=66, ext=(0, .02), dirty=1); stonewall(s, (21.9, -6.62, SW - .1), (1, 0, 0), 14, .42, seed=67, ext=(.02, 0), dirty=1); capstones(s, 21.9, -6.62, 22.22, 1.45, SW + .32, .08, 'y', 8); capstones(s, 22.22, -6.62, 35.9, -6.3, SW + .32, .08, 'x', 9); Q('soil', 22.2, -6.3, 36, 1.5, SW + .30, ld=4); s.collide(21.85, -6.7, 60, 1.6, -3, 3); s.collide(22.6, 1, 60, 12, -3, 3)
    # west side + ground around the house
    Q('soil', -11, YF, 0, 12.1, -.10, ld=5); Q('soil', 22.6, YF, 36, 11.8, -.08, ld=4)
    # ------------------------------------------------ garden side
    tz = -.05; px0, px1, py0, py1 = 1.5, 17.0, 16.9, 20.9; cp = .45
    Q('terrace', -.8, YB, 23.6, py0 - cp, tz, ld=16); Q('terrace', -.8, py0 - cp, px0 - cp, py1 + cp, tz, ld=12); Q('terrace', px1 + cp, py0 - cp, 19.6, py1 + cp, tz, ld=12); s.floor(-9, YB - .1, 36, 40, tz)
    def coping(a, b, c, d, al):
        p, e = (a, c) if al == 'x' else (b, d)
        while p < e - .05: q = min(e, p + r.uniform(.8, 1.1)); q = e if e - q < .4 else q; s.bbox('concrete', (p + .002, b, tz - .06) if al == 'x' else (a, p + .002, tz - .06), (q - .002, d, tz + .012) if al == 'x' else (c, q - .002, tz + .012), .010, tint=(1.16, 1.13, 1.08) * np.array(r.uniform(.94, 1.04)), tess=.3); p = q
    coping(px0 - cp, py0 - cp, px1 + cp, py0 + .02, 'x'); coping(px0 - cp, py1 - .02, px1 + cp, py1 + cp, 'x'); coping(px0 - cp, py0 + .02, px0 + .02, py1 - .02, 'y'); coping(px1 - .02, py0 + .02, px1 + cp, py1 - .02, 'y')
    zb = -1.7; pf = 'poolfloor'; s.quad(pf, [(px0, py0, zb), (px1, py0, zb), (px1, py1, zb), (px0, py1, zb)], ld=10); s.quad(pf, [(px0, py0, zb), (px0, py0, tz), (px1, py0, tz), (px1, py0, zb)][::-1], (1, 0, 0), ld=12); s.quad(pf, [(px1, py1, zb), (px1, py1, tz), (px0, py1, tz), (px0, py1, zb)][::-1], (1, 0, 0), ld=12); s.quad(pf, [(px0, py1, zb), (px0, py1, tz), (px0, py0, tz), (px0, py0, zb)][::-1], (0, 1, 0), ld=12); s.quad(pf, [(px1, py0, zb), (px1, py0, tz), (px1, py1, tz), (px1, py1, zb)][::-1], (0, 1, 0), ld=12)
    for i in range(4): s.bbox(pf, (px1 - .42 * (4 - i), py0 + .05, zb), (px1 - .42 * (3 - i), py0 + 1.8, -.42 - .24 * (3 - i)), .01, tess=.3)
    s.nodes['pool'] = dict(p=[px0, py0, -.19], q=[px1, py1, zb]); s.collide(px0 - .02, py0 - .02, px1 + .02, py1 + .02, -3, 1.2, 'pool')
    Q('lawn', -9, py1 + cp, 36, 36, tz - .01, ld=5); Q('lawn', 19.6, YB + 2.0, 36, py1 + cp, tz - .01, ld=5); Q('lawn', -9, 14.2, -.8, py1 + cp, tz - .01, ld=6); Q('soil', -9, 12.4, -.8, 14.2, tz + .01, ld=8); Q('soil', 23.6, YB, 36, 13.6, tz, ld=4)
    stonewall(s, (0, 12.4, -.2), (-1, 0, 0), 9.2, 2.05, seed=71, ext=(0, .02)); stonewall(s, (-9.2, 12.1, -.2), (1, 0, 0), 9.2, 2.05, seed=73, ext=(.02, 0)); capstones(s, -9.2, 12.1, 0, 12.4, 1.85, .09, 'x', 11, .05); stonewall(s, (-9.0, 36, -.2), (0, -1, 0), 23.6, 2.05, seed=72) if False else stonewall(s, (-9.0, 12.4, -.2), (0, 1, 0), 23.6, 2.05, seed=72, ext=(0, 0)); capstones(s, -9.3, 12.4, -9.0, 36, 1.85, .09, 'y', 12, .05); s.collide(-9.4, 12.0, 0, 12.45, -1, 3); s.collide(-9.5, 12, -8.9, 40, -1, 3)
    s.collide(-9, 34.2, 40, 41, -1, 3); s.collide(33, 11, 41, 41, -1, 3); s.collide(22.9, 11.6, 23.1, 11.9, -1, 3); Q('soil', -60, 36, 90, 90, -.10, ld=1.5); Q('soil', 36, -6.6, 90, 36, -.10, ld=1.5); Q('soil', -60, -6.4, -11, 36, -.12, ld=1.5); s.collide(-60, 1.2, .0, 12.4, -3, 3)
    s.collide(-60, -60, -40, 60, -9, 9); s.collide(56, -60, 80, 60, -9, 9); s.collide(-60, -60, 80, -19.5, -9, 9)
    s.bbox('iron', (17.0, 16.0, tz), (17.0001, 16.0001, tz + .001)) if False else None
    # ------------------------------------------------ prototypes
    s.protos = dict(oak=oak(1), oak2=oak(8), beech=beech(2), beech2=beech(12, tint=(1.16, 1.08, .78)), maple=maple(3), pine=pine(4), pine1=pine(9, twin=False), spruce=spruce(5), far_oak=oak(21, True), far_beech=beech(22, True), far_beech2=beech(23, True, (1.12, 1.05, .8)), far_pine=pine(24, True, False), far_spruce=spruce(25, True))
    for f in (fern_big, fern_small, hosta, shrub, rhodo, yew, ivy, ivyhang, hydrangea, hedge, tuft, dryleaf): s.protos[f.__name__] = plant(f)
    P = lambda k, x, y, z, rz=None, sc=1, tilt=(0, 0), tint=(1, 1, 1): s.place(k, (x, y, z), r.uniform(0, 6.28) if rz is None else rz, sc, tilt, tint)
    # hero trees
    P('oak', 21.3, -9.6, SW - .1, 2.3, 1.06); P('oak2', 4.6, -9.9, SW - .1, .8, .92); P('oak2', -13.5, -9.9, SW - .1, 2.9, 1.0); P('oak', -31, -9.9, SW - .1, 4.9, 1.0); P('oak2', 38, -9.9, SW - .1, 1.0, 1.0); P('oak', 53, -9.9, SW - .1, 3.0, 1)
    P('pine', 3.05, -3.35, -.25, 2.5, 1.0); P('maple', -2.6, -2.9, -.2, .4, 1.05); P('maple', -5.6, 13.6, -.1, 2.0, .95); P('maple', -3.4, 24.5, -.1, 1.0, 1.1, tint=(.9, 1.05, .8)); P('pine1', 25.6, -2.6, SW, 1.0, 1.06); P('pine1', 29.5, 3.0, -.6, 3.2, 1.1); P('spruce', 26.6, 7.5, -.3, .4, .95); P('spruce', -7.4, 6.4, -.2, 1.3, 1.08); P('beech2', -5.4, 1.2, -.2, 0, .9); P('beech', -12.6, 14.5, -.2, 2.0, 1.05); P('spruce', -12.5, 21, -.2, 2.0, 1.1); P('beech2', -6.7, 32.5, -.1, 1.5, 1.0); P('oak2', 1.5, 35.5, -.2, 3.9, 1.0); P('pine', 10.5, 37.5, -.2, 1.9, 1.05); P('beech', 17.5, 37, -.2, .7, .95); P('oak', -10.8, 27.5, -.2, 5.2, .95)
    P('oak', 22.6, 25.6, -.1, 3.4, .86)
    for x, y, k, sc in ((-20, 8, 'far_spruce', 1.2), (-19, 0, 'far_beech', 1.2), (-22, 16, 'far_oak', 1.2), (-19, 25, 'far_beech2', 1.3), (-24, 32, 'far_spruce', 1.3), (-14, 38, 'far_beech', 1.3), (-6, 42, 'far_spruce', 1.25), (4, 44, 'far_beech2', 1.3), (9, 48, 'far_spruce', 1.35), (15, 45, 'far_oak', 1.3), (22, 49, 'far_beech', 1.25), (29, 52, 'far_spruce', 1.0), (36, 50, 'far_beech2', 1.0), (45, 47, 'far_beech', .95), (52, 38, 'far_oak', .9), (56, 30, 'far_beech2', .9), (60, 20, 'far_oak', 1), (52, 10, 'far_spruce', 1.1), (44, 14, 'far_beech', .9), (42, 2, 'far_beech', 1.2), (38, -3, 'far_spruce', 1.1), (48, -4, 'far_oak', 1.2), (58, 0, 'far_beech', 1.3), (-30, 5, 'far_oak', 1.3), (-34, -3, 'far_beech', 1.2), (-44, 2, 'far_spruce', 1.3), (-50, -5, 'far_beech2', 1.2), (33, 9, 'far_beech', 1.05), (-28, 22, 'far_beech', 1.4), (-32, 38, 'far_oak', 1.4), (-20, 48, 'far_spruce', 1.4), (0, 56, 'far_oak', 1.5), (18, 58, 'far_spruce', 1.5)): P(k, x + r.normal(0, .6), y + r.normal(0, .6), -.2 if y > 0 else SW, None, sc)
    # far side of the street; the sector towards the sun stays low so light can reach the facade
    for x, y, k, sc in ((-8, -22.5, 'far_beech', 1.1), (-16, -21.5, 'far_oak', 1.1), (-26, -23, 'far_beech2', 1.2), (-38, -22, 'far_oak', 1.2), (-3, -29, 'far_spruce', 1.3), (-12, -32, 'far_beech', 1.4), (2, -24.5, 'far_pine', 1.05), (30, -24, 'far_oak', .95), (37, -22, 'far_beech', 1.2), (45, -23, 'far_oak', 1.2), (55, -22, 'far_beech2', 1.2), (21.5, -44, 'far_beech', 1.0), (12, -46, 'far_beech2', 1.0), (30, -50, 'far_spruce', 1.0), (38, -46, 'far_oak', 1.1), (5, -42, 'far_oak', 1.1), (-6, -44, 'far_spruce', 1.3), (48, -42, 'far_beech', 1.3), (15.3, -26.5, 'far_pine', 1.0)): P(k, x, y, SW, None, sc)
    for x in np.arange(-38, 60, 2.0): P('hedge', x, -20.6 + r.normal(0, .03), SW, 0 if r.random() < .5 else math.pi, r.uniform(.95, 1.03))
    for x in np.arange(-37, -11, 2.0): P('hedge', x, -5.8, SW, 0 if r.random() < .5 else math.pi, 1.0)
    for x in np.arange(-8.0, 33, 2.0): P('hedge', x, 35.0, -.1, 0, r.uniform(1.12, 1.2))
    for y in np.arange(13.8, 35, 2.0): P('hedge', 34.0, y, -.1, math.pi / 2, r.uniform(1.1, 1.2))
    for y in (-5.2, -3.2, -1.2): P('hedge', 22.75, y, SW + .25, math.pi / 2, .92)
    # front planters
    def scatter(k, x0, y0, x1, y1, n, z, sc=(.85, 1.15), avoid=(), md=.0, zf=None):
        pts = []
        for _ in range(n * 6):
            if len(pts) >= n: break
            x, y = r.uniform(x0, x1), r.uniform(y0, y1)
            if any(a[0] < x < a[2] and a[1] < y < a[3] for a in avoid) or any(math.hypot(x - p[0], y - p[1]) < md for p in pts): continue
            pts.append((x, y)); P(k, x, y, z if zf is None else zf(x, y), None, r.uniform(*sc), (r.normal(0, .05), r.normal(0, .05)), np.ones(3) * r.uniform(.88, 1.1))
    zf = lambda x, y: -.29 + (.19 * np.clip((y + 6.03) / 5.9, 0, 1)); st = [(2.7, -3.7, 3.4, -3.0)]
    for x, y, sc in ((4.4, -.25, 1.05), (5.5, -.35, 1.12), (6.6, -.2, 1.0), (7.7, -.4, 1.12), (8.8, -.55, 1.08), (8.7, -1.9, 1.02), (2.3, -.35, 1.0), (1.2, -.3, .9), (7.0, -1.7, 1.0), (5.2, -3.9, .95), (8.75, -3.2, .85), (13.45, -5.5, 1.0), (13.4, -4.2, 1.12), (13.35, -2.9, .95), (13.4, -1.5, .9), (1.7, -4.6, .8)): P('fern_big', x, y, zf(x, y) if x < 10 else pt, None, sc * 1.02)
    for x, y in ((6.2, -4.9), (7.3, -4.7), (8.3, -4.3), (3.6, -5.2), (7.9, -3.0), (6.4, -2.9), (4.2, -2.3), (0.4, -5.3), (-1.6, -5.4)): P('hosta', x, y, zf(x, y), None, r.uniform(1.05, 1.45))
    for x, y in ((2.0, -5.35), (.9, -4.5), (-4.4, -5.0)): P('hydrangea', x, y, zf(x, y) - .05, None, r.uniform(.85, 1.0))
    scatter('ivy', -10.8, -6.15, 9.3, -.4, 330, 0, (.9, 1.5), st, zf=zf); scatter('ivy', 12.9, -6.3, 14.1, 1.2, 40, pt + .04, (.7, 1.1)); scatter('shrub', -10.5, -3.6, 1.0, .6, 12, -.15, (.6, .95), st + [(-4, -4.4, -1.2, -1.4)], 1.0); scatter('fern_small', -10, -5.6, 9, -.4, 34, 0, (.8, 1.3), st, .5, zf); scatter('rhodo', -10.4, 1.5, -1.6, 11.0, 9, -.15, (.8, 1.15), md=2.2); scatter('fern_big', -9, -4, -.4, 1.5, 9, -.15, (.8, 1.1), [(-4, -4.4, -1.2, -1.4)], 1.0)
    for x in np.arange(-10.6, 9.4, .44): r.random() < .62 and P('ivyhang', x, -6.45, wt + .08, 0, r.uniform(.7, 1.35))
    for x, z in ((6.9, -.95), (8.6, -.85), (4.1, -1.05)): P('fern_small', x, -6.47, z, 4.7, .85, (.9, 0))
    for y in (-5.9, -5.3): P('ivyhang', 9.76, y, wt + .05, math.pi / 2, .8)
    for x in np.arange(12.8, 14.2, .42): P('ivyhang', x, -6.70, pt + .10, 0, .7)
    for x in np.arange(9.0, 9.7, .3): P('ivy', x, -6.75, SW, None, .45)
    for x, y in ((9.8, -6.7), (12.6, -6.8), (13.4, -6.82), (14.1, -6.8), (14.4, -6.5)): P('ivy', x, y, SW - .01, None, .42)
    # east bed
    for x, y, k, sc in ((24.6, -.4, 'yew', 1.25), (25.6, -4.6, 'rhodo', 1.0), (28.5, -4.4, 'rhodo', 1.1), (31.8, -4, 'rhodo', 1.15), (27.8, -.5, 'yew', 1.2), (24.4, 4.4, 'yew', 1.2), (24.2, 9.5, 'rhodo', 1.2), (31, 0, 'yew', 1.3), (28, 10.5, 'rhodo', 1.3)): P(k, x, y, SW + .25 if y < 2 else -.1, None, sc)
    for x in (24.0, 25.1, 26.3, 27.6, 28.9, 30.2, 31.6, 33): P('fern_big', x, -5.75 + r.normal(0, .1), SW + .3, None, r.uniform(.8, 1.0))
    scatter('ivy', 22.3, -6.3, 34, 1, 90, SW + .32, (1, 1.6))
    # garden borders
    for x, y, sc in ((-2.4, 13.35, 1.0), (-3.7, 13.2, 1.1), (-7.7, 13.5, .9), (-1.4, 13.6, .85)): P('hydrangea', x, y, tz, None, sc)
    for x, y in ((-1.2, 13.0), (-3.0, 14.0), (-4.4, 14.0), (-6.6, 13.9), (-8.1, 14.5)): P('hosta', x, y, tz, None, 1.2)
    scatter('ivy', -8.8, 12.5, -.9, 14.1, 46, tz + .02, (.8, 1.2)); scatter('fern_big', -8.6, 31, 33, 34.0, 26, tz, (.8, 1.15), md=1.0); scatter('hosta', -8, 31.4, 32, 33.4, 30, tz, (1.1, 1.6), md=.7); scatter('shrub', -8, 32.6, 33, 34.6, 26, tz, (.9, 1.5), md=1.0); scatter('rhodo', -8, 33.8, 33, 36.5, 13, tz, (.9, 1.25), md=2.2); scatter('ivy', -8.6, 30.6, 33, 34, 170, tz, (1, 1.7)); scatter('rhodo', 29.5, 14, 33, 33, 8, tz, (.8, 1.1), md=2); scatter('fern_big', 29, 13, 32, 32, 14, tz, (.8, 1.1), md=1); scatter('hydrangea', 0, 31, 28, 32.5, 6, tz, (.9, 1.1), md=2.5)
    scatter('shrub', -8.7, 15, -7.6, 31, 10, tz, (.8, 1.2), md=1.2); scatter('fern_big', -8.6, 15, -7.2, 31, 12, tz, (.7, 1.0), md=1.0)
    for x, y, sc in ((20.8, 21.4, 1.12), (19.9, 22.4, 1.05), (21.4, 22.9, 1.1), (18.6, 24.6, 1.0)): P('fern_big', x, y, tz, None, sc)
    for x, y in ((19.6, 21.6), (18.9, 23.1), (20.4, 23.9), (17.9, 23.7), (21.9, 21.5)): P('hosta', x, y, tz, None, 1.35)
    scatter('ivy', 17.6, 21.6, 23.2, 26.4, 42, tz, (.9, 1.4)); s.collide(17.7, 21.5, 23.2, 26.4, -1, 1.5, 'bed'); scatter('ivy', 23.7, 11.8, 33, 13.4, 30, tz, (1, 1.5)); scatter('rhodo', 24.4, 11.9, 33, 13.0, 4, tz, (.8, 1), md=2.4); s.collide(23.6, 11.5, 34, 13.6, -1, 2); s.collide(-9, 30.6, 34, 35, -1, 2, 'bed'); s.collide(-9, 12, -.85, 14.3, -1, 2, 'bed')
    # leaf litter
    for _ in range(620):
        k = r.random()
        if k < .42: x, y, z = r.uniform(-14, 40), (r.uniform(-17.2, -10.9) if r.random() < .55 else -10.85 - abs(r.normal(0, .5))), SW - .12
        elif k < .66: x, y, z = r.uniform(-12, 36), r.uniform(-10.5, -6.8), SW
        elif k < .78: x, y, z = r.uniform(14.4, 21.7), r.uniform(-8, 1.2), SW + .01
        elif k < .86: x, y, z = r.uniform(9.9, 12.6), r.uniform(-4.1, -.4), -.17
        else: x, y, z = r.uniform(-.5, 23), r.uniform(15, 16.4), tz
        P('dryleaf', x, y, z, None, r.uniform(.55, 1.0), (r.normal(0, .15), r.normal(0, .15)), np.array([1, r.uniform(.55, 1.0), r.uniform(.4, .8)]) * r.uniform(.7, 1.2))
    s.tufts = [(-9, py1 + cp, 34, 31.5, tz), (19.7, 13.8, 30, 21.3, tz), (-9, 14.3, -.9, 21.3, tz), (-14, -10.6, 7.6, -9.25, SW), (21.3, -10.6, 34, -9.25, SW)]
if __name__ == '__main__':
    import time; t = time.time(); s = Scene(); build(s); print({k: sum(len(p['f']) for _, p in v) for k, v in s.protos.items()}); tot = sum(len(s.inst[k]) * sum(len(p['f']) for _, p in s.protos[k]) for k in s.inst); print('instanced tris %.2fM' % (tot / 1e6), {k: len(v) for k, v in s.inst.items()}, 'time %.1f' % (time.time() - t))
