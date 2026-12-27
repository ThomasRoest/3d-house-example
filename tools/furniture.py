"""Everything you could carry out of the house."""
from geo import *
from house import F1, H1, HC, YF, YB, STONE, curtain
import os
CA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cache')
Rr = np.random.default_rng(77)

def leg(s, mat, p, q, r0, r1, seg=10): s.tube(mat, [p, [(a + b) / 2 for a, b in zip(p, q)], q], [r0, (r0 + r1) / 2, r1], seg)
def book(s, x, z, t, h, d, lean=0, i=None):
    """upright book; spine faces -y at y=0, cover along +y"""
    i = Rr.integers(0, 128) if i is None else i; c, r = i % 64, i // 64; u0, u1 = (c + .06) / 64, (c + .94) / 64; v0, v1 = 1 - (r + .97) / 2, 1 - (r + .03) / 2; b = .0035; M = s.M; s.M = s.M @ T(x, 0, z) @ R(lean, 'y')
    P = [(0, b, 0), (t / 2, -b * .4, 0), (t, b, 0), (t, b, h), (t / 2, -b * .4, h), (0, b, h)]; n0, n1, n2 = np.array([-.35, -.93, 0]), np.array([0, -1., 0]), np.array([.35, -.93, 0]); um = (u0 + u1) / 2
    s.add('books', P, [(0, 1, 4), (0, 4, 5), (1, 2, 3), (1, 3, 4)], [n0, n1, n2, n2, n1, n0], [(u0, v0), (um, v0), (u1, v0), (u1, v1), (um, v1), (u0, v1)])
    k = [(u0 + .001, v1 - .03)] * 4; s.add('books', [(0, d, 0), (0, b, 0), (0, b, h), (0, d, h)], [(0, 1, 2), (0, 2, 3)], [(-1, 0, 0)] * 4, k); s.add('books', [(t, b, 0), (t, d, 0), (t, d, h), (t, b, h)], [(0, 1, 2), (0, 2, 3)], [(1, 0, 0)] * 4, k)
    e = .003; s.add('pages', [(e, b + e, h - e), (t - e, b + e, h - e), (t - e, d, h - e), (e, d, h - e)], [(0, 1, 2), (0, 2, 3)], [(0, 0, 1)] * 4); s.M = M
def books_row(s, w, z, hmax, d, fill=.92):
    """row along +x starting at 0, spines at y=0"""
    x = .012; run = None
    while x < w * fill:
        if run is None or run[1] <= 0:
            k = Rr.random()
            run = ([Rr.integers(0, 128), Rr.uniform(.72, .9) * hmax, Rr.uniform(.018, .030)], Rr.integers(5, 14)) if k < .28 else (None, Rr.integers(3, 9))
            if k > .90 and x > .1: x += Rr.uniform(.05, .22); continue
        rr, n = run; run = (rr, n - 1)
        if rr: i, h, t = rr
        else: i, h, t = None, Rr.uniform(.62, .95) * hmax, Rr.uniform(.012, .042)
        if x + t > w - .01: break
        ln = 0
        if n == 1 and Rr.random() < .5 and x + t + h * .2 < w: ln = Rr.uniform(.10, .2)
        with s.at(0, Rr.uniform(.0, .012), 0): book(s, x if not ln else x + math.sin(ln) * h * 0, z, t, h, d * Rr.uniform(.78, .95), -ln if ln else 0, i)
        x += t + .0012 + (h * math.sin(ln) * .0 + .03 if ln else 0)
def bookstack(s, x, y, z, n=3, w=.24, d=.30, rz=0, seed=0):
    r = np.random.default_rng(seed + 5)
    for i in range(n):
        h = r.uniform(.018, .042); k = r.integers(0, 16); sc = 1 - .07 * i; ww, dd = w * sc * r.uniform(.9, 1.05), d * sc * r.uniform(.9, 1.05); u0, v0 = (k % 4) / 4, 1 - (k // 4 + 1) / 4
        with s.at(x + r.normal(0, .008), y + r.normal(0, .008), z, rz=rz + r.normal(0, .12)):
            s.bbox('pages', (-ww / 2 + .004, -dd / 2 + .005, .003), (ww / 2 - .005, dd / 2 - .005, h - .003), .001, tess=.3)
            for za, zb in ((0, .003), (h - .003, h)): s.add('covers', *plate(-ww / 2, -dd / 2, ww / 2, dd / 2, za, zb, u0, v0, .25))
            s.add('covers', [(-ww / 2, dd / 2, 0), (-ww / 2, -dd / 2, 0), (-ww / 2, -dd / 2, h), (-ww / 2, dd / 2, h)], [(0, 1, 2), (0, 2, 3)], [(-1, 0, 0)] * 4, [(u0 + .02, v0 + .02), (u0 + .03, v0 + .02), (u0 + .03, v0 + .03), (u0 + .02, v0 + .03)])
        z += h
    return z
def plate(x0, y0, x1, y1, z0, z1, u, v, k):
    p = [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)]; uv = [(u, v), (u + k, v), (u + k, v + k), (u, v + k)] * 2; e = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; F = [(0, 1, 2), (0, 2, 3), (4, 5, 6), (4, 6, 7)]; N = [(0, 0, 1)] * 4 + [(0, 0, -1)] * 4
    for i in range(4): a, b = e[i], e[(i + 1) % 4]; n = len(p); d = np.array([b[1] - a[1], a[0] - b[0], 0.]); d /= np.linalg.norm(d); p += [(*a, z0), (*b, z0), (*b, z1), (*a, z1)]; uv += [(u + .02, v + .02)] * 4; N += [tuple(d)] * 4; F += [(n, n + 1, n + 2), (n, n + 2, n + 3)]
    return p, F, N, uv
def shelving(s, w, zs, d, bays, z0, z1, mat='cherry', t=.022, back=True, fill=.93, books=True):
    """bookcase along +x, front at y=0, back at y=d (against wall)"""
    for i in range(bays + 1): x = w * i / bays; s.bbox(mat, (x - t / 2, 0, z0), (x + t / 2, d, z1), .002, 'z', tess=.18)
    for z in [*zs, z1 - t]: s.bbox(mat, (0, .002, z), (w, d, z + t), .002, 'x', tess=.2)
    if back: s.bbox(mat, (0, d - .008, z0), (w, d, z1), .001, 'z', tess=.25)
    if books:
        for j, z in enumerate(zs):
            top = (zs[j + 1] if j + 1 < len(zs) else z1 - t) - z - t
            for i in range(bays):
                with s.at(w * i / bays + t / 2, .025, 0): books_row(s, w / bays - t, z + t + .001, top - .01, d - .05, fill * Rr.uniform(.8, 1.02))
def drawers(s, x0, x1, z0, z1, d, cols, mat, y=0, gap=.004, pull='alu', t=.018):
    """fronts on plane y looking -y; cols: list of (frac, n_rows, kind)"""
    tot = sum(c[0] for c in cols); x = x0
    for f, n, kind in cols:
        w = (x1 - x0) * f / tot
        for k in range(n):
            a, b = z0 + (z1 - z0) * k / n, z0 + (z1 - z0) * (k + 1) / n; s.bbox(mat, (x + gap / 2, y - t, a + gap / 2), (x + w - gap / 2, y, b - gap / 2), .0025, 'x' if n > 1 else 'z', tess=.16)
            c = x + w / 2
            if pull == 'alu': s.bbox('brass', (c - .045, y - t - .018, b - .055), (c + .045, y - t, b - .045), .002)
            if pull == 'wood': s.tube('walnut', [(c - .06, y - t, b - .07), (c - .055, y - t - .022, b - .07), (c + .055, y - t - .022, b - .07), (c + .06, y - t, b - .07)] if kind == 'd' else [(x + .05, y - t, (a + b) / 2 - .05), (x + .05, y - t - .022, (a + b) / 2 - .045), (x + .05, y - t - .022, (a + b) / 2 + .045), (x + .05, y - t, (a + b) / 2 + .05)], .0075, 8)
        x += w
# --- lamps ------------------------------------------------------------------
def shade(s, r0, r1, h, z, mat='shade', pleat=0):
    n = pleat * 2 if pleat else 40; a = np.linspace(0, 2 * np.pi, n + 1); v = np.linspace(0, 1, 5); A, V_ = np.meshgrid(a, v, indexing='ij'); r = r0 + (r1 - r0) * V_
    if pleat: r = r * (1 + .022 * np.where(np.arange(n + 1) % 2 == 0, 1, -1))[:, None]
    P = np.stack([r * np.cos(A), r * np.sin(A), z + h * V_], -1); s.surf(mat, P, closeu=not pleat); s.lathe('white', [(r0 * .985, z), (r0 * .985, z + .004)], 24); s.sphere('bulb', .028, (1, 1, 1.3), 10) if False else None
def lamp_pleated(s, k=1.0, w=9, mat='shade', body='oldoak'):
    s.cyl(body, .045 * k, .20 * k, seg=20, bev=.006); s.lathe('brass', [(.018 * k, .20 * k), (.010 * k, .235 * k), (.010 * k, .27 * k)], 12); shade(s, .165 * k, .062 * k, .17 * k, .22 * k, mat, 34); s.lamp((0, 0, .30 * k), (1, .56, .24), w * k, .06)
def lamp_drum(s, k=1.0, w=9, mat='amberglass', prof=None, sh=(.17, .135, .19)):
    prof = prof or [(.0001, 0), (.065, 0), (.072, .012), (.10, .06), (.108, .10), (.095, .15), (.055, .21), (.028, .26), (.024, .30), (.03, .305)]; s.lathe(mat, [(a * k, b * k) for a, b in prof], 32, tint=(1, 1, 1)); top = prof[-1][1] * k; s.cyl('brass', .008 * k, .06 * k, z0=top, seg=8); shade(s, sh[0] * k, sh[1] * k, sh[2] * k, top + .02 * k); s.lamp((0, 0, top + .10 * k), (1, .60, .28), w, .06)
def lamp_mushroom(s, k=1.0, w=6): s.lathe('amberglass', [(.0001, 0), (.05, 0), (.055, .01), (.055, .10), (.045, .125), (.02, .14)], 24); s.lathe('brass', [(.02, .14), (.016, .16)], 16); s.lathe('shade_glass', [(.115, .155), (.118, .165), (.108, .205), (.08, .24), (.04, .258), (.0001, .262)], 32); s.lathe('shade_glass', [(.0001, .16), (.112, .157)][::-1], 32) if False else None; s.lamp((0, 0, .185), (1, .58, .24), w, .06)
def pendant(s, x, y, z, ztop, r=.18, w=22): s.tube('blacksteel', [(x, y, ztop), (x, y, z + r)], .004, 6); s.cyl('blacksteel', .05, .02, z0=0) if False else None; [s.push(x, y, z), s.sphere('shade', r, (1, 1, .92), 28), s.lamp((0, 0, 0), (1, .70, .42), w, r * .8), s.pop()]; s.push(x, y, ztop - .02); s.cyl('blacksteel', .05, .02, seg=16); s.pop()
def spots(s, z, pts, w=9):
    for x, y in pts: s.push(x, y, z - .006); s.lathe('white', [(.048, .006), (.048, 0), (.036, 0)][::-1], 20); s.lathe('bulb', [(.036, .002), (.0001, .002)][::-1], 14); s.lamp((0, 0, -.06), (1, .72, .46), w, .05, 'spot'); s.pop()
# --- seating ----------------------------------------------------------------
def pillow(s, mat, w, h, t, tint=None, uvs=1):
    a = np.linspace(-1, 1, 27); U, V_ = np.meshgrid(a, a, indexing='ij'); ph = Rr.uniform(0, 6, 4); k = (1 - np.abs(U) ** 3.2) * (1 - np.abs(V_) ** 3.2); z = t / 2 * np.clip(k, 0, 1) ** .62; pinch = 1 - .07 * (1 - U ** 2) * V_ ** 2 - 0; X = w / 2 * U * (1 - .07 * (1 - V_ ** 2) * 0 - .06 * (1 - (V_ ** 2)) * np.abs(U) ** 3); Y = h / 2 * V_ * (1 - .06 * (1 - U ** 2) * np.abs(V_) ** 3)
    wr = .010 * np.sin(6 * U + ph[0] + 3 * V_) * np.sin(4 * V_ + ph[1]) * k + .006 * np.sin(16 * (U * V_) + ph[2]) * (np.abs(U * V_)) ** .5 * np.sqrt(np.clip(k, 0, 1))
    for sg in (1, -1): s.surf(mat, np.stack([X, Y, sg * z + wr], -1), flip=sg < 0, tint=tint, uvs=uvs)
def sofa(s, mat, w=2.55, d=.98, h=.62, seatn=3, tuft=True, feet='teak', pillows=True):
    """front faces -y, centred on x, back at y=d"""
    a = .17
    for x in (-w / 2 + a / 2, w / 2 - a / 2): s.push(x, d / 2 + .0, .08 + (h - .08) / 2, rx=math.pi / 2, rz=0); s.pop(); s.bbox(mat, (x - a / 2, 0, .075), (x + a / 2, d, h), .035, tess=.09, seg=3); [s.tube(mat, [(x + q * (a / 2 - .012), .012, h - .008), (x + q * (a / 2 - .012), d - .02, h - .008)], .004, 6, tint=(.8, .8, .8)) for q in (-1, 1)]
    s.bbox(mat, (-w / 2 + a, .03, .075), (w / 2 - a, d, .25), .02, tess=.12); s.bbox(mat, (-w / 2 + a - .01, d - .2, .1), (w / 2 - a + .01, d, .74), .04, tess=.1)
    iw = w - 2 * a - .01; tf = [((i + .5) / 9 * iw - iw / 2, y) for i in range(9) for y in (-.18, .06, .28)] if tuft else None; s.push(0, d * .40, .345); s.cushion(mat, iw, d * .84, .20, n=9, e=.42, nu=64, nv=16, tuft=tf); s.pop()
    for i in range(seatn):
        bw = iw / seatn; s.push(-iw / 2 + bw * (i + .5), d - .29, .635, rx=1.30); s.cushion(mat, bw - .006, .44, .21, n=6, e=.5, nu=28, nv=12, wob=.010); s.pop()
    if pillows:
        for sg, rz in ((-1, .35), (1, -.35)): s.push(sg * (iw / 2 - .20), d - .50, .60, rx=1.05, ry=sg * .30, rz=-sg * .25); pillow(s, mat, .46, .44, .20, tint=(1.12, 1.1, 1.05)); s.pop()
    for x in (-w / 2 + .09, w / 2 - .09):
        for y in (.08, d - .08): s.bbox(feet, (x - .035, y - .035, 0), (x + .035, y + .035, .08), .004)
    s.collide(-w / 2, 0, w / 2, d, 0, .75, 'soft')
def clubchair(s, mat='leather_tan'):
    """rolled-arm leather club chair, front faces -y"""
    def roll(x, sg):
        y = np.linspace(.0, .86, 16); a = np.linspace(0, 2 * np.pi, 25); A, Y = np.meshgrid(a, y, indexing='ij'); r = .125 * (1 - .10 * (Y / .86)) * np.where(Y < .02, .55, np.where(Y < .08, .93, 1)); X = x + r * np.cos(A) * 1.05; Z = .50 + r * np.sin(A) + .012 * np.sin(Y * 20) * 0; s.surf(mat, np.stack([X, Y, Z], -1), flip=True, closeu=True); s.push(x, .0, .50, rx=math.pi / 2); s.lathe(mat, [(.0001, .012), (.05, .01), (.072, 0)][::-1], 24); s.pop(); s.bbox(mat, (x - .10, .02, .07), (x + .10, .88, .47), .03, tess=.1)
    for sg in (-1, 1): roll(sg * .36, sg)
    s.bbox(mat, (-.28, .04, .07), (.28, .86, .27), .02, tess=.12); s.push(0, .36, .37); s.cushion(mat, .54, .70, .20, n=7, e=.5, dent=.035, nu=36, nv=14, wob=.008); s.pop()
    u, v = np.meshgrid(np.linspace(-1, 1, 25), np.linspace(0, 1, 17), indexing='ij'); th = 2 * np.pi * v
    s.push(0, .78, .55, rx=1.33); s.cushion(mat, .74, .62, .26, n=4.5, e=.55, nu=36, nv=14, wob=.012); s.pop(); s.push(0, .87, .46, rx=1.36); s.cushion(mat, .90, .80, .16, n=6, e=.5, nu=30, nv=10); s.pop()
    for x in (-.36, .36):
        for y in (.09, .8): s.cyl('walnut', .026, .075, r1=.034, seg=12) if False else s.bbox('walnut', (x - .03, y - .03, 0), (x + .03, y + .03, .075), .004)
    s.collide(-.48, 0, .48, .95, 0, .8, 'soft')
def velvetchair(s, mat='velvet_olive'):
    """shell armchair with swept arms (image 10), front -y"""
    a = np.linspace(-math.pi * .5 - .42, math.pi * .5 + .42, 49); v = np.linspace(0, 1, 13); A, V_ = np.meshgrid(a, v, indexing='ij'); t = np.cos(np.clip(np.abs(a) / (math.pi * .5 + .42), 0, 1) * math.pi / 2); top = .52 + .33 * np.clip(t, 0, 1) ** .75; top = np.where(np.abs(a) > 1.75, top - .03 * (np.abs(a) - 1.75) / .24, top)
    def ring(off, sh): return (.335 + off) * np.sin(A) * (1 + .05 * V_), .40 + (.36 + off) * np.cos(A) * np.where(np.cos(A) < 0, 1.02, 1) * (1 + .10 * V_ * np.clip(np.cos(A), 0, 1)) + .0
    Z = .20 + (top[:, None] - .20) * V_; X0, Y0 = ring(.055, 0); X1, Y1 = ring(-.035, 0); s.surf(mat, np.stack([X0, Y0, Z], -1), flip=True); s.surf(mat, np.stack([X1, Y1, Z], -1))
    c = np.linspace(0, math.pi, 9); C, B = np.meshgrid(a, c, indexing='ij'); mx, my = (X0[:, -1] + X1[:, -1]) / 2, (Y0[:, -1] + Y1[:, -1]) / 2; hx, hy = (X0[:, -1] - X1[:, -1]) / 2, (Y0[:, -1] - Y1[:, -1]) / 2; s.surf(mat, np.stack([mx[:, None] + hx[:, None] * np.cos(B), my[:, None] + hy[:, None] * np.cos(B), top[:, None] + .045 * np.sin(B)], -1), flip=True)
    for i, sg in ((0, 1), (-1, -1)):
        k = np.linspace(0, 1, 13); r = np.linspace(-1, 1, 7); K, Q = np.meshgrid(k, r, indexing='ij'); bul = .03 * np.sqrt(np.clip(1 - Q ** 2, 0, 1)); s.surf(mat, np.stack([(X0[i] + X1[i])[:, None] / 2 + (X0[i] - X1[i])[:, None] / 2 * Q, (Y0[i] + Y1[i])[:, None] / 2 + (Y0[i] - Y1[i])[:, None] / 2 * Q - bul, Z[i][:, None] + 0 * Q], -1), flip=sg > 0)
    s.push(0, .36, .245); s.cushion(mat, .66, .70, .12, n=5, nu=28, nv=8); s.pop(); s.push(0, .34, .37); s.cushion(mat, .575, .62, .17, n=5, e=.5, dent=.02, nu=32, nv=12); s.pop()
    s.tube(mat, np.stack([X0[:, -1], Y0[:, -1] , top + .005], -1), .006, 6, tint=(.75, .75, .72))
    for x, y in ((-.26, .10), (.26, .10), (-.22, .66), (.22, .66)): leg(s, 'walnut', (x, y, .20), (x * 1.12, y + (.02 if y > .3 else -.02), 0), .021, .012)
    s.collide(-.40, 0, .40, .82, 0, .8, 'soft')
def diningchair(s, mat='leather_green'):
    w = .235
    for x in (-w, w): leg(s, 'teak', (x, .02, .43), (x * 1.04, -.02, 0), .019, .012); s.tube('teak', [(x * 1.03, .50, 0), (x, .43, .42), (x, .455, .60), (x, .50, .80)], [.012, .019, .018, .012], 10); s.bbox('teak', (x - .012, .02, .385), (x + .012, .43, .425), .005, 'y')
    s.bbox('teak', (-w, .012, .385), (w, .034, .425), .005, 'x'); s.bbox('teak', (-w, .425, .37), (w, .445, .41), .005, 'x'); s.push(0, .21, .455); s.cushion(mat, .50, .49, .075, n=7, e=.5, nu=40, nv=14, tuft=[(-.11, -.10), (.11, -.10), (-.11, .10), (.11, .10), (0, 0)]); s.pop()
    u, v = np.meshgrid(np.linspace(-1, 1, 19), np.linspace(-1, 1, 15), indexing='ij')
    for sg in (1, -1): e = np.clip((1 - np.abs(u) ** 7) * (1 - np.abs(v) ** 7), 0, 1) ** .5; X = .245 * u; Z = .705 + .15 * v; Y = .47 + .10 * (Z - .6) - .035 * (1 - u ** 2) * -1 - .03 - sg * -.017 * e; s.surf(mat, np.stack([X, Y, Z], -1), flip=sg > 0)
    for x in (-w * .99, w * .99):
        for z in (.63, .76): s.sphere('brass', .006, seg=8) if False else None
    s.collide(-.26, 0, .26, .5, 0, .9, 'chair')
def windsor(s, mat='oldoak', tint=(1, 1, 1)):
    s.tint = tint; a = np.linspace(-math.pi, math.pi, 41); r = np.linspace(0, 1, 6); 
    def top(X, Y): return .445 - .016 * np.exp(-((np.abs(X) - .09) / .07) ** 2 - ((Y - .02) / .11) ** 2)
    A, Rr_ = np.meshgrid(a, np.concatenate([r, [1.0]]), indexing='ij'); X = .215 * Rr_ * np.cos(A) * (1 - .10 * np.sin(A)); Y = .205 * Rr_ * np.sin(A); Z = top(X, Y); Z[:, -2:] = .440; Z[:, -1] = .412; s.surf(mat, np.stack([X, Y, Z], -1), uv=np.stack([X, Y], -1)); s.push(0, 0, .405); s.lathe(mat, [(.0001, 0), (.19, 0), (.213, .010)], 40); s.pop(); prof = [.016, .020, .014, .022, .015, .020, .012]
    F = {}
    for x, y in ((-1, -1), (1, -1), (-1, 1), (1, 1)): p, q = np.array([x * .13, y * .12, .41]), np.array([x * .20, y * .205, 0]); k = np.linspace(0, 1, 15); s.tube(mat, p + (q - p) * k[:, None], np.interp(k, [0, .12, .16, .22, .28, .34, .6, .66, .70, .76, 1], [.012, .018, .023, .015, .023, .017, .019, .024, .015, .018, .011]), 10); F[(x, y)] = p + (q - p) * .62
    m = [];
    for x in (-1, 1): a_, b_ = F[(x, -1)], F[(x, 1)]; s.tube(mat, [a_, (a_ + b_) / 2, b_], [.008, .014, .008], 8); m.append((a_ + b_) / 2)
    s.tube(mat, [m[0], (m[0] + m[1]) / 2, m[1]], [.008, .013, .008], 8)
    for i, x in enumerate(np.linspace(-.155, .155, 6)): e = i in (0, 5); s.tube(mat, [(x, .165 + .02 * (1 - (x / .17) ** 2), .43), (x * 1.13, .235 + .02 * (1 - (x / .17) ** 2), .62), (x * 1.22, .285 + .02 * (1 - (x / .17) ** 2), .81)], [.012, .015, .010] if e else [.006, .0075, .006], 8)
    u, v = np.meshgrid(np.linspace(-1, 1, 21), np.linspace(0, 2 * np.pi, 15), indexing='ij'); X = .235 * u; hh = .042 * (1 - .35 * u ** 2) + .003; Y = .30 + .035 * (1 - u ** 2) + .011 * np.cos(v) * 1; Z = .84 + hh * np.sin(v) - .012 * u ** 2; s.surf(mat, np.stack([X, Y, Z], -1), closeu=False, flip=False); s.tint = (1, 1, 1); s.collide(-.22, -.2, .22, .3, 0, .9, 'chair')
def deckchair(s, mat='canvas_plain', wd='doorwood'):
    """folding sling chair, front -y"""
    for x in (-.29, .29): s.bbox(wd, (0, 0, 0), (.001, .001, .001)) if False else None; s.tube(wd, [(x, -.42, .02), (x, .52, .86)], .0155, 6); s.tube(wd, [(x * .90, .46, .02), (x * .90, -.44, .42)], .0155, 6); s.tube(wd, [(x * .95, .18, .56), (x * .95, .62, .02)], .012, 6)
    for y, z in ((.52, .86), (-.44, .42), (-.40, .04), (.46, .03), (.62, .03)): s.tube(wd, [(-.30, y, z), (.30, y, z)], .013, 8)
    t = np.linspace(0, 1, 25); u = np.linspace(-1, 1, 7); T_, U = np.meshgrid(t, u, indexing='ij'); Y = .52 - .96 * T_; Z = .86 - .44 * T_ - .34 * np.sin(np.pi * T_ ** .85) * (1 - .06 * U ** 2) + .004 * np.sin(T_ * 30 + U); s.surf(mat, np.stack([.255 * U, Y, Z], -1), both=False); s.collide(-.3, -.45, .3, .62, 0, .85, 'chair')
def table_round(s, mat, r, h, top=.028, legs=4, ap=.09, lr=.024, tint=None):
    disc(s, mat, r, r, h, 56, 8, tint=tint, thick=top); s.lathe(mat, [(r * .72, h - top - ap), (r * .72, h - top)], 40, tint=tint)
    for i in range(legs): a = math.pi / 4 + i * 2 * math.pi / legs; c, k = math.cos(a), math.sin(a); s.tube(mat, [(r * .70 * c, r * .70 * k, h - top), (r * .74 * c, r * .74 * k, 0)], [lr * 1.25, lr * .8], 4 if ap > .08 else 12, tint=tint)
def disc(s, mat, a, b, z, n=64, r=6, uvrot=0, tint=None, thick=.03, exp=2.0):
    """superelliptic top"""
    A, Q = np.meshgrid(np.linspace(0, 2 * np.pi, n + 1), np.linspace(0, 1, r + 1), indexing='ij'); c, k = np.cos(A), np.sin(A); e = 2 / exp; X = a * Q * np.sign(c) * np.abs(c) ** e; Y = b * Q * np.sign(k) * np.abs(k) ** e; s.surf(mat, np.stack([X, Y, 0 * X + z], -1), uv=np.stack([X, Y], -1), flip=True, tint=tint)
    q = np.array([[1, 0], [1.004, -.25], [1.004, -.75], [.985, -1.]]); X = np.stack([a * f * np.sign(c[:, 0]) * np.abs(c[:, 0]) ** e for f, _ in q], 1); Y = np.stack([b * f * np.sign(k[:, 0]) * np.abs(k[:, 0]) ** e for f, _ in q], 1); Z = np.stack([np.full(n + 1, z + g * thick) for _, g in q], 1); s.surf(mat, np.stack([X, Y, Z], -1), flip=True, tint=tint); s.surf(mat, np.stack([a * .985 * Q * np.sign(c) * np.abs(c) ** e, b * .985 * Q * np.sign(k) * np.abs(k) ** e, 0 * A + z - thick], -1), tint=tint)
# --- tableware ----------------------------------------------------------------
G = dict(ochre=(.72, .52, .28), sand=(.80, .70, .54), brown=(.42, .27, .17), oxblood=(.34, .10, .07), grey=(.52, .50, .45), olive=(.42, .40, .20), cream=(.93, .88, .76), dark=(.16, .14, .12), rust=(.72, .36, .20))
def bowl(s, r, h, c, mat='ceramic', t=.004): s.lathe(mat, [(.0001, 0), (r * .42, 0), (r * .45, h * .06), (r * .78, h * .35), (r * .97, h * .8), (r, h), (r - t, h), (r * .75, h * .40), (r * .4, h * .14), (.0001, h * .12)], 30, tint=G[c])
def plate_(s, r, c, z=0, mat='ceramic'): s.lathe(mat, [(.0001, z), (r * .6, z), (r * .72, z + .006), (r, z + .020), (r, z + .024), (r * .70, z + .011), (.0001, z + .009)], 32, tint=G[c])
def mug(s, r, h, c, mat='ceramic', handle=True): s.lathe(mat, [(.0001, 0), (r * .85, 0), (r, h * .10), (r, h), (r - .004, h), (r - .005, h * .14), (.0001, h * .12)], 24, tint=G[c]); handle and s.tube(mat, [(r * .97, 0, h * .80), (r + h * .33, 0, h * .78), (r + h * .36, 0, h * .42), (r * .97, 0, h * .25)], .0055, 8, tint=G[c])
def jug(s, k, c, mat='ceramic'): s.lathe(mat, [(.0001, 0), (.058 * k, 0), (.068 * k, .02 * k), (.066 * k, .10 * k), (.046 * k, .185 * k), (.044 * k, .205 * k), (.052 * k, .235 * k), (.047 * k, .235 * k), (.038 * k, .2 * k), (.0001, .19 * k)], 28, tint=G[c]); s.tube(mat, [(-.044 * k, 0, .215 * k), (-.095 * k, 0, .21 * k), (-.105 * k, 0, .14 * k), (-.064 * k, 0, .075 * k)], .009 * k, 8, tint=G[c])
def cupsaucer(s): plate_(s, .075, 'cream', 0, 'porcelain'); s.push(0, 0, .012); s.lathe('porcelain', [(.0001, 0), (.024, 0), (.036, .025), (.043, .055), (.040, .055), (.03, .02), (.0001, .012)], 24); s.tube('porcelain', [(.038, 0, .045), (.062, 0, .044), (.058, 0, .022), (.034, 0, .018)], .004, 7); s.lathe('soot', [(.036, .042), (.0001, .042)], 18, tint=(1.4, .9, .6)); s.pop()
def pot(s, k=1.0, mat='terracotta', soil=True): s.lathe(mat, [(.0001, 0), (.105 * k, 0), (.135 * k, .19 * k), (.152 * k, .19 * k), (.158 * k, .25 * k), (.142 * k, .25 * k), (.13 * k, .20 * k)], 36); s.lathe(mat, [(.0001, .001), (.135 * k, .001), (.15 * k, .022 * k), (.142 * k, .022 * k), (.13 * k, .008)], 36); s.lathe('soil', [(.136 * k, .222 * k), (.0001, .235 * k)], 20)
def frame(s, mat, art, w, h, d=.025, fw=.022, mw=.07, glass=False):
    """picture facing -y, centred at origin"""
    for a, b in (((-w / 2, -d, -h / 2), (-w / 2 + fw, 0, h / 2)), ((w / 2 - fw, -d, -h / 2), (w / 2, 0, h / 2)), ((-w / 2 + fw, -d, -h / 2), (w / 2 - fw, 0, -h / 2 + fw)), ((-w / 2 + fw, -d, h / 2 - fw), (w / 2 - fw, 0, h / 2))): s.bbox(mat, a, b, .003, tess=.2)
    def q(m, x, z, y, uv=None): s.add(m, [(-x, y, -z), (x, y, -z), (x, y, z), (-x, y, z)], [(0, 1, 2), (0, 2, 3)], [(0, -1, 0)] * 4, uv or [(-x, -z), (x, -z), (x, z), (-x, z)])
    if mw: q('mat', w / 2 - fw, h / 2 - fw, -.008)
    q(art, w / 2 - fw - mw, h / 2 - fw - mw, -.010, [(0, 0), (1, 0), (1, 1), (0, 1)])
def rugm(s, x0, y0, x1, y1, z=0, mat='rug', h=.022, seed=0):
    r = np.random.default_rng(seed); nx, ny = int((x1 - x0) / .14), int((y1 - y0) / .14); u, v = np.meshgrid(np.linspace(x0, x1, nx + 1), np.linspace(y0, y1, ny + 1), indexing='ij'); e = np.minimum(np.minimum(u - x0, x1 - u), np.minimum(v - y0, y1 - v)); wob = .008 * np.sin(u * 7 + v * 3) * (e < .02); s.surf(mat, np.stack([u + wob, v + wob, z + h * (1 - np.exp(-(e + .004) / .008)) + .0015 * np.sin(u * 9) * np.sin(v * 8)], -1), uv=np.stack([u, v], -1))
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))): n = 40; s.tube(mat, [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t + .003 * math.sin(t * 90), z + h * .45) for t in np.linspace(0, 1, n)], .013, 6, cap=False)
# --- plants inside (light baked per vertex) -------------------------------------
def card(s, mat, p, up, side, w, h, bend=.2, tint=(1, 1, 1), n=3, uv=(0, 0, 1, 1), mode='vc'):
    p, up, side = map(lambda q: np.asarray(q, float), (p, up, side)); nrm = np.cross(side, up); t = np.linspace(0, 1, n + 1); P = np.array([[p + side * (k - .5) * w + up * h * q + nrm * bend * h * (q * q + .5 * (2 * k - 1) ** 2) * -1 for q in t] for k in (0, .5, 1)]); U = np.array([[(uv[0] + (uv[2] - uv[0]) * k, uv[1] + (uv[3] - uv[1]) * q) for q in t] for k in (0, .5, 1)]); s.surf(mat, P, uv=U, tint=tint, mode=mode)
def bouquet(s, flower, leafm, stems, spread, h, fs, z=0, leafn=8, seed=3, lt=(1, 1, 1), ls=.18):
    r = np.random.default_rng(seed)
    for i in range(stems):
        a = i * 2.4 + r.uniform(-.3, .3); k = (i / max(1, stems - 1)) ** .6 * spread; hh = h * r.uniform(.78, 1.1) * (1 - .25 * k / max(spread, .01)); c = np.array([math.cos(a) * k, math.sin(a) * k, z + hh]); s.tube('stem', [(0, 0, z), (c[0] * .35, c[1] * .35, z + hh * .55), tuple(c)], .0035, 6)
        if flower == 'hydrangea':
            up = c - [0, 0, z + hh * .4]; up /= np.linalg.norm(up); globe(s, 'f_hydrangea', c, up, fs * r.uniform(.85, 1.12), r)
        else:
            for q in range(4): b = r.uniform(0, 6.28); d = np.array([math.cos(b), math.sin(b), 0]); s.push(*(c + d * .03)); umbel(s, .04 * r.uniform(.7, 1.3), r); s.pop()
    for i in range(leafn): a = r.uniform(0, 6.28); d = np.array([math.cos(a), math.sin(a), r.uniform(-.1, .5)]); d /= np.linalg.norm(d); sd = np.cross(d, [0, 0, 1]); sd /= np.linalg.norm(sd); card(s, leafm, d * .02 + [0, 0, z + h * r.uniform(.25, .65)], d, sd, ls * .8, ls, .25, lt)
def globe(s, mat, c, up, r_, r, mode='vc', n=5):
    """flower head built from individual florets"""
    hyd = mat == 'f_hydrangea'; N = (120 if hyd else 24); k = 4 if hyd else 5; up = np.asarray(up, float) / np.linalg.norm(up); t1 = np.cross(up, [.3, .9, .1]); t1 /= np.linalg.norm(t1); Bm = np.stack([t1, np.cross(up, t1), up], 1); V, F, Nn, C = [], [], [], []; nb = 0; sz = r_ * (.27 if hyd else .52); fl = .05 if hyd else .16
    for i in range(N):
        ph = i * 2.39996; cz = 1 - (i + .5) / N * (1.72 if hyd else 1.25); q = math.sqrt(max(0, 1 - cz * cz)); d = Bm @ np.array([q * math.cos(ph), q * math.sin(ph), cz]); p = np.asarray(c) + d * r_ * r.uniform(.86, 1.0) * (1 if cz > 0 else .92); dt = d + r.normal(0, .16, 3) * hyd; dt /= np.linalg.norm(dt); a1 = np.cross(d, [.2, .4, .9]); a1 /= np.linalg.norm(a1); a1 = a1 - dt * (a1 @ dt); a1 /= np.linalg.norm(a1); a2 = np.cross(dt, a1); th = r.uniform(0, 6.28); tl = d * r.uniform(-.1, .1); br = r.uniform(.84, 1.06) * (.80 + .20 * max(0, cz * .5 + .5)); col = np.array([.95, .93, .80] if hyd else [.86, .13, .07]) * br
        if hyd: col = col * np.array([1 - .10 * (cz < -.1), 1, 1 - .16 * (cz < .1)])
        for j in range(k):
            a = th + j * 2 * math.pi / k; u = a1 * math.cos(a) + a2 * math.sin(a); w = -a1 * math.sin(a) + a2 * math.cos(a); V += [p, p + (u * .55 - w * .50 + d * fl) * sz, p + (u * 1.02 + d * .04) * sz, p + (u * .55 + w * .50 + d * fl) * sz]; m = d * (1.4 if hyd else .8) + u * .35; m /= np.linalg.norm(m); Nn += [d, (m - w * .3), m, (m + w * .3)]; F += [(nb, nb + 1, nb + 2), (nb, nb + 2, nb + 3)]; C += [col * .62, col, col, col]; nb += 4
    s.add('petal', V, F, Nn, None, C, mode)
def umbel(s, r_, r):
    for i in range(16): a = i * 2.4; k = math.sqrt(i / 16) * r_; s.push(math.cos(a) * k, math.sin(a) * k, r_ * .5 * (1 - (k / r_) ** 2)); s.sphere('paint', .0065, (1, 1, .7), 6, tint=(.78 * r.uniform(.8, 1.15), .62, .14)); s.pop(); s.tube('stem', [(0, 0, -r_ * .7), (math.cos(a) * k, math.sin(a) * k, r_ * .5 * (1 - (k / r_) ** 2))], .0009, 4, cap=False)
def geranium(s, k=1.0, seed=0, mode='vc', heads=5):
    r = np.random.default_rng(seed)
    for i in range(9): a = i * .7 + r.uniform(0, .5); el = r.uniform(.1, .9); d = np.array([math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)]); sd = np.array([-math.sin(a), math.cos(a), 0]); u = np.cross(sd, d); card(s, 'f_geraniumleaf', d * .02 * k, d, sd, .30 * k, .27 * k, .3, (1, 1, 1), mode=mode)
    card(s, 'f_geraniumleaf', (0, -.15 * k, .13 * k), (0, 1, 0), (1, 0, 0), .30 * k, .30 * k, -.15, mode=mode)
    for i in range(heads): a = i * 2.4 + r.uniform(0, .6); q = r.uniform(.05, .15) * k; h = r.uniform(.22, .34) * k; c = np.array([math.cos(a) * q, math.sin(a) * q, h]); s.tube('stem', [(0, 0, .02), tuple(c * [.6, .6, .6]), tuple(c)], .003 * k, 5, mode=mode); globe(s, 'f_geranium', c, np.array([.1, .1, 1.]), .042 * k * r.uniform(.8, 1.15), r, mode=mode)
def bigplant(s, h=1.9, seed=4, mat='f_shrub', n=70, w=.55):
    r = np.random.default_rng(seed)
    for i in range(3): a = i * 2.1; s.tube('bark_oak', [(0, 0, 0), (.03 * math.cos(a), .03 * math.sin(a), h * .4), (.12 * math.cos(a), .12 * math.sin(a), h * .85)], [.014, .011, .006], 7)
    for i in range(n): a = r.uniform(0, 6.28); z = r.uniform(.35, 1.0) * h; k = w * .45 * math.sin(math.pi * min(1, (z / h - .25) / .8)) ** .6 * r.uniform(.2, 1); d = np.array([math.cos(a), math.sin(a), r.uniform(.0, .9)]); d /= np.linalg.norm(d); sd = np.cross(d, [0, 0, 1.]); sd /= np.linalg.norm(sd); card(s, mat, (k * d[0] * .5, k * d[1] * .5, z - .1), d, sd, .28, .30, .25, tuple(np.ones(3) * r.uniform(.8, 1.1)))

def hangtowel(s, mat, w, top, drop, seed=0, tint=None):
    """over an edge at y=0,z=0; hangs towards -y"""
    r = np.random.default_rng(seed); u = np.linspace(-1, 1, 41); L = np.linspace(0, top + drop, 34); U, Q = np.meshgrid(u, L, indexing='ij'); hang = np.clip(Q - top, 0, None); k = np.clip(hang / .12, 0, 1); f = .012 * k * (np.sin(U * 7 + 1) + .5 * np.sin(U * 13 + 2 + hang * 6)) + .004; X = w / 2 * U * (1 - .16 * k - .10 * hang) + .03 * hang * np.sin(U * 2); Y = np.where(Q < top, top - Q, 0) - np.where(Q >= top, .010 * np.minimum(1, hang / .02) + np.maximum(f, 0) + .004, 0); Z = np.where(Q < top, .006, .006 - hang + .02 * np.sin(U * 1.5) * hang); s.surf(mat, np.stack([X, Y, Z], -1), tint=tint, both=True)
def pleat_side(s): pass
def bed(s, w=1.7, d=2.05, cover='throw', headw=None, tint=None):
    """head at y=d, foot at y=0, origin at corner"""
    s.bbox('teak', (.0, .02, .16), (w, d, .27), .008, 'x', tess=.2); [leg(s, 'walnut', (x, y, .17), (x, y, 0), .022, .013) for x in (.12, w - .12) for y in (.16, d - .16)]; s.push(w / 2, d / 2 + .01, .395); s.cushion('linen', w - .01, d - .03, .25, n=16, e=.35, nu=30, nv=8, wob=.003); s.pop()
    s.bbox('teak', (-.05, d, .1), (w + .05, d + .045, .95), .01, 'x', tess=.16)
    if cover == 'throw': duvetsurf(s, w); throwsurf(s, w)
    else: u, v = np.meshgrid(np.linspace(-1, 1, 41), np.linspace(0, 1, 41), indexing='ij'); ov = np.clip((np.abs(u) - .83) / .17, 0, 1); X = w / 2 + (w / 2 + .012) * np.clip(u / .83, -1, 1) + np.sign(u) * .02 * ov; Z = .562 - .37 * ov + .008 * np.sin(u * 9 + v * 4) * np.sin(v * 11); Y = .0 + 1.5 * v; X += .012 * np.sin(v * 26) * ov; s.surf(cover, np.stack([X, Y, Z], -1), tint=tint)
    for i, (x, y, z, a, b) in enumerate(((.45, d - .22, .66, .95, .08), (1.27, d - .22, .66, .95, -.06), (.42, d - .50, .635, .62, -.10), (1.24, d - .52, .635, .60, .12))): s.push(x * w / 1.7, y, z, rx=a, rz=b); pillow(s, 'linen', .74, .50, .19); s.pop()
    s.collide(0, 0, w, d + .05, 0, .7, 'soft')
def drapemap(a, b, w, top, off=0., R=.075, amp=.016, seed=0, puff=.012):
    """map unfolded cloth coordinates (a across, b along; foot edge at b=0) onto a bed of width w"""
    x0, x1, y0 = R, w - R, R; ox = np.where(a < x0, a - x0, np.where(a > x1, a - x1, 0)); oy = np.where(b < y0, b - y0, 0); q = np.hypot(ox, oy) + 1e-9; dx, dy = ox / q, oy / q; Ro = R + off; an = np.minimum(q / R, np.pi / 2); drop = np.maximum(0, q - R * np.pi / 2)
    out = Ro * np.sin(an); down = Ro * (1 - np.cos(an)) + drop; pr = b * np.abs(dx) * np.sign(ox + 1e-9) + a * np.abs(dy) + np.arctan2(dy, dx) * .25; k = np.clip(drop / .16, 0, 1); fold = np.sin(pr * 23 + 1.7 * np.sin(pr * 5.1 + seed)) * .7 + .4 * np.sin(pr * 47 + seed * 2); out = out + k * (amp * (fold + .9) + .010)
    soft = np.sin(a * 7.1 + 1.3 * np.sin(b * 3.7 + seed) + seed) * np.sin(b * 6.3 + 1.1 * np.sin(a * 4.9)) + .45 * np.sin(a * 15 + b * 9 + 2 * np.sin(b * 5)) ; z = top + off - down + puff * soft * (1 - .7 * np.clip(q / R, 0, 1)); return np.stack([np.clip(a, x0, x1) + dx * out, np.maximum(b, y0) + dy * out, z], -1)
def duvetsurf(s, w, L=1.50, hang=.34, mat='linen', top=.585):
    a, b = np.meshgrid(np.concatenate([np.linspace(-hang, .1, 18), np.linspace(.1, w - .1, 40)[1:-1], np.linspace(w - .1, w + hang, 18)]), np.concatenate([np.linspace(-hang, .1, 18), np.linspace(.1, L, 34)[1:]]), indexing='ij'); P = drapemap(a, b, w, top); t = np.clip((b - (L - .06)) / .06, 0, 1); P[..., 2] -= .035 * t ** 2; s.surf(mat, P, both=True)
    s.push(0, L - .02, top - .005); xs = np.linspace(-.03, w + .03, 40); th = np.linspace(-.35, np.pi + .2, 9); X, T_ = np.meshgrid(xs, th, indexing='ij'); q = .022 + .004 * np.sin(X * 11); e = np.clip(np.minimum(X + .03, w + .03 - X) / .12, 0, 1); s.surf(mat, np.stack([X, .10 - .16 + .16 * np.cos(T_ * 0) + np.cos(T_) * q * 1.4, np.sin(T_) * q - .09 * (1 - e) ** 2 + .008 * np.sin(X * 7.1)], -1), flip=True); s.pop()
def throwsurf(s, w, top=.585):
    u, v = np.meshgrid(np.linspace(0, 1, 90), np.linspace(0, 1, 34), indexing='ij'); an = .13; x = -.36 + (w + .70) * u; y = .16 + .60 * v; a = x * math.cos(an) - (y - .4) * math.sin(an); b = .4 + x * math.sin(an) + (y - .4) * math.cos(an) - .06; ruck = .020 * np.maximum(0, np.sin(v * 15 + 2.1 * np.sin(u * 5) + 1)) ** 1.5 + .010 * np.maximum(0, np.sin(v * 31 + 3 * np.sin(u * 7)))
    P = drapemap(a, b, w, top, .016, amp=.017); du = np.gradient(P, axis=0); dv = np.gradient(P, axis=1); n = np.cross(du, dv); n /= np.linalg.norm(n, axis=-1, keepdims=True); P = P + n * ruck[..., None]; s.surf('mohair', P, both=True)
    for e, sg in ((P[0], P[0] - P[1]), (P[-1], P[-1] - P[-2])):
        sg = sg / np.linalg.norm(sg, axis=1, keepdims=True)
        for i in np.linspace(0, len(e) - 1.01, 110): j = int(i); p = e[j] + (e[j + 1] - e[j]) * (i - j); s.tube('mohair', [p, p + sg[j] * .025 + Rr.normal(0, .004, 3), p + sg[j] * .055 + Rr.normal(0, .010, 3)], [.0022, .002, .0008], 3, cap=False)
def nightstand(s): s.bbox('teak', (-.24, 0, .30), (.24, .40, .50), .006, 'x'); drawers(s, -.235, .235, .305, .495, 0, [(1, 1, 'd')], 'teak'); [leg(s, 'walnut', (x, y, .30), (x * 1.06, y, 0), .017, .010) for x in (-.2, .2) for y in (.05, .35)]; s.collide(-.24, 0, .24, .4, 0, .6, 'soft')
def dresser(s, w, h=.80, d=.46, cols=((1, 3, 'd'), (1, 3, 'd'), (1, 3, 'd')), mat='teak', legs=.17, pull='alu'):
    s.bbox(mat, (0, 0, legs), (w, d, h), .006, 'x', tess=.12); drawers(s, .02, w - .02, legs + .02, h - .025, 0, cols, mat, pull=pull); [leg(s, 'walnut', (x, y, legs + .01), (x, y, 0), .022, .013) for x in (.09, w - .09) for y in (.06, d - .06)]; s.collide(0, -.02, w, d, 0, h, 'soft')
def roundmirror(s, r): s.push(0, 0, r, rx=math.pi / 2 - .12); s.lathe('mirror', [(r - .008, .012), (.0001, .012)], 64); s.lathe('blacksteel', [(.0001, 0), (r, 0), (r, .014), (r - .008, .014), (r - .008, .012)], 64); s.pop()
def cabinet_run(s, L, mat='counterwood', top='terrazzo', d=.64, h=.90, cols=None, upst=.12):
    s.bbox(mat, (0, .06, 0), (L, d, .10), .003, 'x'); s.bbox('blackout', (0, .025, .10), (L, d, h - .055), .002); drawers(s, 0, L, .10, h - .075, .02, cols, mat, y=.02, pull=''); s.bbox(top, (-.0, -.015, h - .045), (L, d, h), .005, 'x', tess=.10)
    if upst: s.bbox(top, (0, d - .022, h), (L, d, h + upst), .004, 'x', tess=.12)
    s.collide(0, 0, L, d, 0, h, 'soft')
def crockery(s, L, seed, z):
    r = np.random.default_rng(seed); x = .12
    while x < L - .1:
        k = r.integers(0, 9); s.push(x, .14 + r.normal(0, .01), z, rz=r.uniform(-1, 1)); c = list(G)[r.integers(0, 9)]
        if k == 0: bowl(s, .115, .075, 'ochre'); w = .25
        elif k == 1: [plate_(s, .115, 'sand', i * .013) for i in range(6)]; w = .26
        elif k == 2: [(s.push(0, 0, i * .034), bowl(s, .10, .065, 'brown'), s.pop()) for i in range(3)]; w = .23
        elif k == 3: [plate_(s, .125, 'oxblood', i * .014, 'glaze') for i in range(5)]; w = .28
        elif k == 4: jug(s, 1.0, 'olive'); w = .20
        elif k == 5: [plate_(s, .12, 'brown', i * .013) for i in range(5)]; w = .27
        elif k == 6: mug(s, .045, .085, 'ochre', handle=False); s.push(0, .0, .087); mug(s, .045, .085, 'ochre', handle=False); s.pop(); w = .13
        elif k == 7: mug(s, .042, .08, 'rust' if r.random() < .5 else 'brown'); w = .16
        else: s.lathe('ceramic', [(.0001, 0), (.055, 0), (.075, .05), (.07, .12), (.035, .17), (.04, .19), (.034, .19), (.0001, .18)], 24, tint=G['grey']); w = .18
        s.pop(); x += w + r.uniform(.0, .06)
def loaf(s): a = np.linspace(0, 2 * np.pi, 33); b = np.linspace(-np.pi / 2, np.pi / 2, 17); A, B = np.meshgrid(a, b, indexing='ij'); X = .155 * np.cos(B) * np.cos(A); Y = .10 * np.cos(B) * np.sin(A); Z = .085 * np.where(B > 0, np.sin(B) ** .8 if False else np.abs(np.sin(B)) ** .9, -.25 * np.abs(np.sin(B)) ** .5) + .022; cut = sum(np.exp(-(((X * .8 + Y * .6) - c) / .008) ** 2) for c in (-.07, -.01, .05)) * (B > .4); Z = Z - .008 * cut + .002 * np.sin(X * 90) * np.sin(Y * 110); t = np.ones(X.shape + (3,)) * np.array([1, .92, .8]); t = t * (1 + .75 * cut[..., None]) * (1 - .35 * (Z < .02))[..., None]; t[..., 1:] *= (1 + .12 * np.sin(X * 60 + Y * 40))[..., None]; s.surf('bread', np.stack([X, Y, Z], -1), tint=t)
def piano(s):
    """baby grand, keyboard side at y=0, tail towards +y"""
    o = [(-.74, .22), (.74, .22), (.74, .75), (.70, 1.0), (.52, 1.22), (.30, 1.36), (.12, 1.52), (.02, 1.62), (-.18, 1.70), (-.45, 1.70), (-.66, 1.62), (-.74, 1.45)]; P = np.array(o); c = np.concatenate([P, P[:1]]); s.poly('blackglass', o, .68, .98, smooth=50); s.poly('blackglass', [(x, y) for x, y in o], .985, 1.005, smooth=50) if False else None
    s.push(-.74, .30, .985, ry=-.62); s.poly('blackglass', [(x + .74, y - .30) for x, y in o if y > .3 or True], 0, .018, smooth=50); s.pop(); s.tube('blackglass', [(.60, .75, .97), (.38, .75, 1.76)], .010, 8); s.poly('brass', [(x * .93 - .0, .30 + (y - .30) * .93) for x, y in o], .982, .984, tint=(.8, .75, .7))
    s.bbox('blackglass', (-.74, 0, .60), (.74, .25, .70), .01); s.bbox('blackglass', (-.74, 0, .70), (-.66, .25, .80), .01); s.bbox('blackglass', (.66, 0, .70), (.74, .25, .80), .01); s.bbox('blackglass', (-.66, .20, .70), (.66, .23, .92), .006); s.bbox('porcelain', (-.655, .02, .70), (.655, .18, .722), .003, tess=.0252)
    for i in range(52):
        x = -.655 + i * 1.31 / 52
        s.bbox('soot', (x - .0006, .018, .7225), (x + .0006, .18, .7228), .0002, tess=1) 
        if i % 7 not in (1, 4) and i: s.bbox('plastic_black', (x - .006, .08, .72), (x + .006, .18, .735), .002, tess=1)
    for x, y in ((-.62, .30), (.62, .30), (-.25, 1.45)): s.tube('blackglass', [(x, y, .68), (x, y, .30), (x, y, .05)], [.045, .032, .024], 10); s.push(x, y, 0); s.cyl('brass', .018, .05, seg=10); s.pop()
    s.bbox('blackglass', (-.30, .32, 1.0), (.30, .335, 1.22), .004); s.push(0, -.42, 0); s.push(0, 0, .50); s.cushion('leather_black', .62, .34, .07, n=8, nu=24, nv=8); s.pop(); s.bbox('blackglass', (-.30, -.16, .42), (.30, .16, .47), .006); [leg(s, 'blackglass', (x, y, .42), (x, y, 0), .018, .014) for x in (-.27, .27) for y in (-.13, .13)]; s.pop(); s.collide(-.76, -.02, .76, 1.68, 0, 1, 'soft'); s.collide(-.32, -.6, .32, -.24, 0, .5, 'chair')

def build(s):
    # ============================================================ LIVING
    s.zone = 'living'; zs = [.76 + i * .222 for i in range(7)]
    with s.at(.5, 6.8, 0, rz=-math.pi / 2) if False else s.at(.82, 3.35, 0, rz=math.pi / 2):   # west wall bookcase, front looks +x
        shelving(s, 3.43, zs, .315, 3, .76, 2.32); s.bbox('cherry', (0, -.10, 0), (3.43, .315, .76), .004, 'x', tess=.15); drawers(s, .01, 3.42, .07, .745, 0, [(1, 1, 'c')] * 6, 'cherry', y=-.10, pull='wood')
    s.collide(.5, 3.35, .92, 6.8, 0, 2.3)
    with s.at(.85, 6.48, 0): shelving(s, 2.95, zs, .315, 3, .76, 2.32); s.bbox('cherry', (.1, -.10, 0), (2.95, .315, .76), .004, 'x', tess=.15); drawers(s, .12, 2.94, .07, .745, 0, [(1, 1, 'c')] * 5, 'cherry', y=-.10, pull='wood')
    s.collide(.5, 6.38, 3.8, 6.8, 0, 2.3)
    with s.at(1.62, 3.68, 0, rz=math.pi / 2): sofa(s, 'velvet_green', 2.75)          # looks +x
    s.collide(.6, 2.3, 1.65, 5.06, 0, .75, 'soft')
    rugm(s, 1.45, 2.0, 5.9, 6.05, 0)
    with s.at(.98, 2.05, 0): s.bbox('cherry', (-.24, -.22, .50), (.24, .22, .53), .004); [s.bbox('cherry', (x - .015, y - .015, 0), (x + .015, y + .015, .5), .003) for x in (-.21, .21) for y in (-.19, .19)]; s.push(0, 0, .53); lamp_pleated(s, 1.0, 10); s.pop()
    with s.at(1.55, 5.55, 0): s.bbox('teak', (-.32, -.34, .47), (.32, .34, .50), .004); [s.bbox('teak', (x - .018, y - .018, 0), (x + .018, y + .018, .47), .003) for x in (-.28, .28) for y in (-.3, .3)]; s.push(-.08, .05, .50); lamp_pleated(s, 1.42, 16, 'shade_orange', 'doorwood'); s.pop(); s.push(.14, -.22, .50); bowl(s, .07, .035, 'dark'); s.pop(); s.push(.20, .16, .50); s.lathe('ceramic', [(.0001, 0), (.035, 0), (.05, .04), (.048, .075), (.03, .095), (.034, .10), (.0001, .09)], 24, tint=G['dark']); s.pop(); bookstack(s, .20, -.02, .50, 1, .18, .24, seed=4); s.collide(-.32, -.34, .32, .34, 0, .5, 'soft')
    with s.at(3.35, 6.22, 0): sofa(s, 'velvet_green', 1.75, .92, seatn=2, pillows=False) if False else None
    with s.at(2.95, 5.45, 0): s.push(0, .38, .29); s.cushion('velvet_green', 1.25, .72, .24, n=8, e=.42, nu=40, nv=12, tuft=[((i - 2) * .22, y) for i in range(5) for y in (-.15, .15)]); s.pop(); s.bbox('velvet_green', (-.60, .05, .08), (.60, .71, .22), .02); [s.bbox('teak', (x - .03, y - .03, 0), (x + .03, y + .03, .08), .003) for x in (-.5, .5) for y in (.12, .64)]; s.collide(-.62, .02, .62, .74, 0, .45, 'soft')
    with s.at(3.45, 3.72, .02):                                                            # travertine table
        s.bbox('travertine', (-.66, -.72, .325), (.66, .72, .375), .004, 'y', tess=.10); s.bbox('travertine', (-.36, -.46, 0), (-.24, .30, .325), .003, 'y'); s.bbox('travertine', (-.24, .06, 0), (.40, .18, .325), .003, 'x'); s.collide(-.66, -.72, .66, .72, 0, .38, 'soft')
        z = .375; bookstack(s, -.28, -.35, z, 2, .27, .34, .15, seed=1); bookstack(s, .32, .28, z, 3, .27, .36, -.25, seed=2); s.push(-.20, .22, z); bowl(s, .165, .085, 'dark'); s.pop(); s.push(.15, -.30, z); [s.tube('ceramic', [(.03 * math.cos(a), .03 * math.sin(a), 0), (.034 * math.cos(a), .034 * math.sin(a), .05)], .010, 6, tint=G['dark']) for a in (0, 2.1, 4.2)]; s.push(0, 0, .045); bowl(s, .075, .042, 'dark'); s.pop(); s.pop(); s.push(.28, -.12, z); s.lathe('amberglass', [(.0001, 0), (.028, 0), (.028, .05), (.012, .058), (.012, .07)], 14, tint=(.7, 1, .4)); s.sphere('brass', .012, seg=8) if False else None; s.pop()
    with s.at(5.15, 2.55, 0, rz=-1.05 - math.pi / 2 + math.pi * 2 - .35): clubchair(s)
    # east half: piano, sideboard with record player, reading corner
    with s.at(8.75, 2.75, 0, rz=.0): piano(s)
    with s.at(5.25, 6.36, 0): dresser(s, 2.6, .66, .43, ((1, 1, 'c'), (1, 3, 'd'), (1, 1, 'c')), 'teak', .15, 'wood'); s.push(.45, .22, .66); lamp_drum(s, .95, 9, 'ceramic', [(.0001, 0), (.055, 0), (.08, .04), (.085, .12), (.06, .20), (.022, .235), (.022, .26)]); s.pop(); bookstack(s, .95, .2, .66, 3, seed=9); s.bbox('walnut', (1.45, .05, .66), (1.92, .39, .76), .006); s.push(1.63, .22, .762); s.cyl('plastic_black', .145, .012, seg=40); s.push(0, 0, .012); s.cyl('oxide' if False else 'paint', .045, .001, tint=(.7, .25, .1), seg=24); s.pop(); s.pop(); s.tube('chrome', [(1.85, .32, .78), (1.85, .32, .81), (1.72, .16, .795)], .004, 6); s.push(2.3, .22, .66); s.lathe('ceramic', [(.0001, 0), (.05, 0), (.09, .10), (.07, .22), (.03, .30), (.04, .33), (.033, .33), (.0001, .3)], 28, tint=G['olive']); bouquet(s, 'fennel', 'f_beech', 7, .16, .22, .05, z=.32, leafn=7, seed=8); s.pop()
    s.push(6.5, 6.785, 1.52); frame(s, 'walnut', 'art1', .82, 1.02); s.pop(); s.push(7.42, 6.785, 1.55); frame(s, 'walnut', 'art3', .48, .62, mw=.03); s.pop()
    with s.at(7.05, 4.55, 0, rz=2.5): velvetchair(s)
    with s.at(6.45, 5.35, 0): s.cyl('blacksteel', .13, .02, seg=24); s.tube('brass', [(0, 0, .02), (0, 0, 1.3), (.05, 0, 1.42), (.15, 0, 1.47)], .009, 8); s.push(.17, 0, 1.18); shade(s, .19, .13, .22, 0); s.lamp((0, 0, .10), (1, .60, .28), 14, .06); s.pop(); s.collide(-.12, -.12, .12, .12, 0, 1.5, 'soft')
    rugm(s, 6.2, 3.55, 7.9, 5.9, 0, 'wool_grey', .010, 2)
    s.push(10.385, 3.3, 1.55, rz=-math.pi / 2); frame(s, 'teak', 'art2', 1.0, 1.24, mw=0); s.pop()
    with s.at(9.95, 6.35, 0): pot(s, 1.25, 'pot_orange'); s.push(0, 0, .28); bigplant(s, 1.55, 6); s.pop(); s.collide(-.2, -.2, .2, .2, 0, 1.5, 'soft')
    # ============================================================ DINING
    s.zone = 'dining'; X, Y = 8.55, 9.35
    with s.at(X, Y, 0):
        disc(s, 'teak', 1.28, .56, .735, 72, 9, exp=2.35, thick=.026); s.bbox('blackout', (-.0012, -.555, .7352), (.0012, .555, .7356), .0003, tess=.3); s.bbox('teak', (-.88, -.33, .64), (.88, .33, .71), .01, 'x', tess=.2)
        for x in (-.86, .86):
            for y in (-.33, .33): s.tube('teak', [(x * .96, y * .96, .715), (x, y, .35), (x * 1.06, y * 1.10, 0)], [.036, .027, .015], 12)
        s.collide(-1.2, -.52, 1.2, .52, 0, .74, 'soft'); z = .735
        s.push(-.42, .02, z); s.lathe('glaze', [(.0001, 0), (.060, 0), (.066, .01), (.088, .075)], 32, tint=(.86, .72, .50)); s.lathe('glaze', [(.088, .075), (.098, .13), (.088, .19), (.060, .235), (.055, .26), (.066, .285), (.060, .285), (.048, .26), (.0001, .24)], 32, tint=(.42, .40, .13)); s.tube('glaze', [(.055, .02, .265), (.115, .045, .255), (.125, .05, .20), (.09, .035, .15)], .012, 8, tint=(.42, .40, .13)); bouquet(s, 'hydrangea', 'f_shrub', 6, .25, .22, .105, z=.27, leafn=13, seed=5, ls=.21, lt=(.85, .95, .85)); s.pop()
        s.push(.33, -.20, z, rz=.35); [s.add('news', [(-.2, -.15, q), (.2, -.15, q), (.2, .15, q + .004), (-.2, .15, q + .004)], [(0, 1, 2), (0, 2, 3)], [(0, 0, 1)] * 4, [(0, .5), (1, .5), (1, 1), (0, 1)]) for q in (.012,)]; s.bbox('pages', (-.2, -.15, 0), (.2, .15, .011), .003); s.pop(); s.push(.50, .12, z); mug(s, .046, .075, 'cream'); s.pop()
    for x, y, a in ((-.72, -.62, 0), (0, -.66, .05), (.72, -.62, -.06), (-.72, .62, math.pi), (0, .66, math.pi + .08), (.68, .68, math.pi - .1), (1.50, .12, math.pi / 2 + .25), (-1.52, .0, -math.pi / 2)):
        s.push(X + x, Y + y, 0, rz=a); s.push(0, -.20, 0); diningchair(s); s.pop(); s.pop()
    with s.at(6.03, 7.35, 0, rz=math.pi / 2):                                               # long sideboard, front +x
        dresser(s, 3.75, .78, .46, ((1, 1, 'c'), (1, 1, 'c'), (1.15, 3, 'd'), (1, 1, 'c')), 'cherry', .16, 'wood'); z = .78
        s.push(3.28, .22, z); lamp_drum(s, 1.12, 12); s.pop(); bookstack(s, 3.62, .2, z, 1, .15, .2, seed=22); bookstack(s, 2.86, .17, z, 2, .26, .36, 1.4, seed=21); bookstack(s, 2.35, .20, z, 2, .2, .26, 1.5, seed=23); s.push(1.98, .16, z); plate_(s, .10, 'sand'); s.push(-.01, 0, .012); cupsaucer(s) if False else mug(s, .032, .05, 'cream', handle=False); s.pop(); s.push(.05, .04, .01); mug(s, .024, .035, 'rust', handle=False); s.pop(); s.pop(); bookstack(s, .95, .22, z, 4, .22, .30, .1, seed=24)
        s.push(.15, .10, 0); [book(s, .02 + i * .042, z, .036, .27 - .02 * (i % 3), .2, 0, 20 + i) for i in range(9)]; s.pop()
    with s.at(5.82, 7.35, 0, rz=math.pi / 2): shelving(s, 2.35, [1.32, 1.62, 1.92], .262, 3, 1.32, 2.22, 'walnut', .024)
    s.push(5.565, 10.35, 1.60, rz=math.pi / 2); frame(s, 'walnut', 'art_still', .86, .80, mw=.13); s.pop()
    s.push(9.0 + 1.9, 6.965, 1.5, rz=math.pi); s.pop()
    # ============================================================ KITCHEN
    s.zone = 'kitchen'
    with s.at(17.76, 8.3, 0, rz=-math.pi / 2) if False else s.at(17.76, 11.5, 0, rz=-math.pi / 2):  # front looks -x; local x runs 11.5 -> 8.2
        cabinet_run(s, 3.3, cols=[(.55, 1, 'c'), (.6, 1, 'c'), (1.0, 1, 'c'), (1.15, 3, 'd')]); z = .90; s.bbox('blackglass', (.95, .08, z), (1.78, .56, z + .005), .002); s.push(1.22, .30, z + .005); s.lathe('copper', [(.0001, 0), (.088, 0), (.092, .008), (.092, .095), (.096, .098)], 36); s.lathe('copper', [(.094, .098), (.09, .106), (.05, .116), (.0001, .118)], 36); s.tube('brass', [(-.03, 0, .115), (-.028, 0, .135), (.028, 0, .135), (.03, 0, .115)], .004, 7); s.tube('copper', [(-.09, .03, .08), (-.19, .09, .125), (-.27, .13, .16)], [.008, .007, .006], 8); s.pop()
        s.push(.42, .44, z); s.lathe('ceramic', [(.0001, 0), (.062, 0), (.068, .01), (.068, .15), (.063, .155), (.060, .15), (.0001, .13)], 28, tint=G['sand']); [(lambda a, l: (s.tube('oldoak', [(0, 0, .02), (.05 * math.cos(a), .05 * math.sin(a), l)], .006, 6), s.push(.056 * math.cos(a), .056 * math.sin(a), l + .02, rz=a), s.sphere('oldoak', .028, (.35, .9, 1.35), 10), s.pop()))(a, l) for a, l in ((.3, .24), (1.4, .26), (2.6, .25), (3.7, .23), (5.0, .27))]; s.pop(); s.push(.64, .42, z); bowl(s, .07, .045, 'brown'); s.pop(); s.push(.84, -.015, z); hangtowel(s, 'linen', .26, .16, .42); s.pop()
        s.push(2.4, .30, z); s.bbox('oldoak', (-.22, -.15, 0), (.22, .15, .022), .006); s.push(-.05, 0, .022); s.sphere('lemon', .034, (1.25, 1, 1), 14); s.pop(); s.push(.05, .04, .022 + .03); s.sphere('lemon', .034, (1.2, 1, 1), 14); s.pop(); s.pop()
        for i, zz in enumerate((1.52, 1.98)): s.bbox('cherry', (.0 if i == 0 else .0, .36, zz), (3.3, .64, zz + .055), .004, 'x', tess=.11); s.push(0, .36, 0); crockery(s, 3.2, 3 + i * 5, zz + .055); s.pop()
    s.push(17.88, YB - .06, 1.66); s.push(0, 0, 0, rx=math.pi / 2); s.cyl('blacksteel', .042, .02, seg=20); s.pop(); s.tube('blacksteel', [(0, -.02, 0), (0, -.10, .0), (0, -.115, -.02)], .008, 8); s.push(0, -.115, -.06); s.cyl('blacksteel', .022, .045, seg=14); s.pop(); s.push(0, -.115, -.20); s.lathe('amberglass', [(.020, .145), (.045, .12), (.052, .09), (.05, .02), (.035, 0)], 20, tint=(2.2, 3.2, 3)); s.sphere('bulb', .014, (1, 1, 2.4), 8); s.lamp((0, -.03, .05), (1, .58, .24), 9, .03); s.pop(); s.pop()
    with s.at(15.75, 9.75, 0): table_round(s, 'oldoak', .60, .75, tint=(1.05, 1, .95)); z = .75; s.collide(-.55, -.55, .55, .55, 0, .75, 'soft'); s.bbox('doorwood', (-.34, -.20, z), (.20, .08, z + .02), .006); s.bbox('doorwood', (.20, -.09, z), (.33, -.03, z + .02), .006); s.push(-.12, -.04, z + .02, rz=.3); loaf(s); s.pop(); [(s.push(x, y, z + .027), s.sphere('plum', .029, (1, 1, .95), 16), s.pop()) for x, y in ((.10, .23), (.02, .28), (.27, -.22), (.18, -.30))]; s.push(-.06, .33, z); s.lathe('clearglass', [(.035, 0), (.045, .01), (.045, .14), (.028, .17), (.030, .20)], 24, mode='no'); bouquet(s, 'fennel', 'f_beech', 9, .16, .26, .05, z=.04, leafn=9, seed=12, lt=(.9, 1, .9)); s.pop(); s.push(.36, -.12, z + .004, rz=-.5); s.bbox('alu', (-.09, -.010, 0), (.02, .010, .0015), .0005); s.bbox('oldoak', (.02, -.009, -.003), (.12, .009, .012), .004); s.pop()
    s.push(15.0, 10.25, 0, rz=1.0); windsor(s, tint=(.62, .52, .48)); s.pop(); s.push(16.35, 9.25, 0, rz=3.75); windsor(s, tint=(1.05, 1, .92)); s.pop()
    s.bbox('terrazzo_green', (13.15, 9.0, 0), (13.95, 10.6, .91), .006, 'y', tess=.12); s.collide(13.15, 9.0, 13.95, 10.6, 0, .91, 'soft'); s.push(13.42, 10.1, .91); s.bbox('alu', (-.16, -.24, .0005), (.20, .24, .002), .0005); s.bbox('soot', (-.14, -.22, .002), (.18, .22, .0025), .0005); s.tube('brass', [(-.21, 0, 0), (-.21, 0, .30), (-.15, 0, .355), (-.06, 0, .335), (-.03, 0, .27)], .010, 10); s.pop(); s.push(13.6, 9.35, .91); bowl(s, .15, .075, 'cream'); [(s.push(x, y, .06), s.sphere('lemon', .036, (1.2, 1, 1), 12, tint=t), s.pop()) for x, y, t in ((-.05, 0, (1, 1, 1)), (.04, .04, (1, 1, 1)), (.03, -.05, (.9, .45, .3)))]; s.pop()
    for i, (a, b) in enumerate(((14.0, 14.62), (14.62, 15.24), (15.24, 15.86), (15.86, 16.48))): s.bbox('counterwood', (a + .002, 6.95, .10), (b - .002, 7.53, 2.45), .003, 'z', tess=.2); (s.bbox('blackglass', (a + .02, 7.53, .85), (b - .02, 7.545, 1.42), .003), s.tube('alu', [(a + .08, 7.575, 1.36), (b - .08, 7.575, 1.36)], .008, 8)) if i == 1 else s.bbox('brass', (b - .07 if i % 2 == 0 else a + .055, 7.53, 1.0), (b - .055 if i % 2 == 0 else a + .07, 7.55, 1.25), .003)
    s.bbox('counterwood', (14.0, 6.95, 0), (16.48, 7.45, .10), .003); s.collide(14.0, 6.95, 16.48, 7.55, 0, 2.5); spots(s, HC, [(13.55, 9.4), (13.55, 10.3)], 9)
    # ============================================================ STUDIO (double height)
    s.zone = 'studio'; rugm(s, 1.5, 7.9, 4.1, 10.7, 0, seed=6)
    s.push(.515, 9.1, 2.9, rz=math.pi / 2); frame(s, 'walnut', 'art4', 1.75, 2.55, mw=0, d=.04); s.pop()
    with s.at(3.35, 8.45, 0, rz=math.pi * .80 + .0): clubchair(s, 'leather_tan')
    with s.at(2.0, 10.35, 0, rz=.62 + 0): velvetchair(s, 'velvet_olive')
    with s.at(2.75, 9.55, 0): disc(s, 'teak', .38, .38, .42, 40, 4, thick=.024); [leg(s, 'teak', (.22 * math.cos(a), .22 * math.sin(a), .40), (.30 * math.cos(a), .30 * math.sin(a), 0), .015, .010) for a in (.5, 2.6, 4.7)]; bookstack(s, -.08, .06, .42, 2, seed=31); s.push(.16, -.12, .42); cupsaucer(s); s.pop(); s.collide(-.3, -.3, .3, .3, 0, .42, 'soft')
    with s.at(.80, 7.45, 0, rz=0): pot(s, 1.5, 'ceramic'); s.push(0, 0, .33); bigplant(s, 2.6, 11, n=110, w=.95); s.pop(); s.collide(-.22, -.22, .22, .22, 0, 2, 'soft')
    with s.at(2.0, 6.97, 0): s.bbox('teak', (-.0, 0, .72), (1.55, .62, .75), .005, 'x', tess=.12); [leg(s, 'teak', (x, y, .72), (x * 1.0, y, 0), .020, .012) for x in (.07, 1.48) for y in (.07, .55)]; s.bbox('teak', (.05, .06, .60), (.60, .56, .72), .004, 'x'); s.push(.25, .20, .75); lamp_mushroom(s, 1, 6); s.pop(); bookstack(s, 1.3, .22, .75, 4, seed=33); s.bbox('pages', (.60, .28, .75), (.90, .50, .756), .001); s.collide(0, 0, 1.55, .62, 0, .75, 'soft')
    s.push(2.75, 7.95, 0, rz=.15); diningchair(s, 'leather_black'); s.pop(); pendant(s, 2.7, 9.3, 3.5, H1, .24, 26); s.push(2.9, 6.965, 1.65, rz=math.pi); frame(s, 'teak', 'art5', 1.0, .72, mw=.05); s.pop()
    s.push(4.86, 11.18 - .85 + .0, 1.17, rz=-math.pi / 2); s.pop()
    with s.at(5.0, 9.32, 0): [(s.push(0, .05 * i - .05, .05 + .085 * (i % 1)), s.pop()) for i in range(1)]; [s.tube('logs', [(-.18, -.12 + .1 * (j % 3) + (.05 if j // 3 % 2 else 0), .05 + .085 * (j // 3)), (.18, -.12 + .1 * (j % 3) + (.05 if j // 3 % 2 else 0), .05 + .085 * (j // 3))], .046, 9) for j in range(9)]
    # ============================================================ HALL
    s.zone = 'hall'
    with s.at(13.62, 3.35, 0): s.bbox('teak', (0, 0, .70), (.36, 1.15, .74), .006, 'y'); [leg(s, 'teak', (x, y, .7), (x, y, 0), .018, .012) for x in (.05, .31) for y in (.06, 1.09)]; s.push(.18, .30, .74); lamp_drum(s, 1.0, 11, 'ceramic', [(.0001, 0), (.05, 0), (.075, .05), (.065, .14), (.025, .20), (.022, .24)]); s.pop(); s.push(.18, .80, .74); bowl(s, .10, .05, 'olive'); s.pop(); s.collide(0, 0, .38, 1.15, 0, .75, 'soft')
    s.push(13.985, 3.95, 1.58, rz=-math.pi / 2); frame(s, 'teak', 'art3', .60, .78, mw=.04); s.pop(); s.bbox('coir', (11.0, 1.72, 0), (11.95, 2.32, .018), .006); s.bbox('coir', (10.98, .72, 0), (11.9, 1.32, .02), .006)
    s.bbox('teak', (10.55, 2.6, 1.62), (10.575, 3.9, 1.74), .004, 'y'); [s.tube('brass', [(10.57, y, 1.68), (10.63, y, 1.67), (10.645, y, 1.70)], .007, 8) for y in np.linspace(2.72, 3.78, 6)]; coat(s, 10.66, 2.94, 1.66, (.95, .82, .62)); coat(s, 10.66, 3.57, 1.66, (.55, .62, .70)); s.bbox('teak', (10.58, 2.6, .40), (10.92, 3.9, .44), .006, 'y'); [s.bbox('teak', (10.62, y - .015, 0), (10.88, y + .015, .40), .004) for y in (2.75, 3.75)]; s.collide(10.55, 2.6, 10.92, 3.9, 0, .5, 'soft')
    for x, y, z, r in ((11.55, 3.2, 3.6, .22), (11.15, 4.1, 4.1, .16), (11.9, 4.6, 3.95, .13)): pendant(s, x, y, z, H1, r, 70 * r)
    # ============================================================ MASTER
    s.zone = 'master'
    with s.at(0, 0, F1):
        rugm(s, 1.25, 2.05, 5.6, 5.2, 0, seed=8); s.push(2.55, 4.70, 0); bed(s); s.pop()
        for x in (2.15, 4.62): s.push(x, 6.38, 0); nightstand(s); s.push(-.02, .20, .50); lamp_mushroom(s, 1.0, 7); s.pop(); s.pop()
        with s.at(1.02, 2.55, 0, rz=math.pi / 2): dresser(s, 1.95, .86, .47); s.push(.42, .36, .86); roundmirror(s, .29); s.pop(); bookstack(s, 1.02, .24, .86, 4, .20, .28, 1.5, seed=41); s.push(1.55, .26, .86); lamp_mushroom(s, 1.05, 7); s.pop()
        with s.at(5.0, 4.05, 0, rz=math.pi / 2 + .3 + math.pi): velvetchair(s)
        s.push(7.085, 4.6, 1.5, rz=-math.pi / 2); frame(s, 'teak', 'art2', .72, .90, mw=.05); s.pop(); s.push(6.75, 2.0, 0); pot(s, 1.2, 'pot_orange'); s.push(0, 0, .28); bigplant(s, 1.2, 14, n=45); s.pop(); s.pop()
    # ============================================================ DRESSING / SITTING
    s.zone = 'dress'
    with s.at(0, 0, F1):
        for i in range(3): a = 7.27 + i * .66; s.bbox('teak', (a, 6.2, .0), (a + .656, 6.79, 2.35), .004, 'z', tess=.2); s.bbox('blackout', (a + .325, 6.196, .04), (a + .331, 6.2, 2.31), .001); [s.bbox('brass', (a + .328 + q * .035 - .005, 6.18, 1.0), (a + .328 + q * .035 + .005, 6.2, 1.2), .002) for q in (-1, 1)]
        s.collide(7.25, 6.18, 9.25, 6.8, 0, 2.4); rugm(s, 7.8, 2.4, 9.9, 5.0, 0, 'wool_grey', .012, 3); s.push(8.05, 4.95, 0, rz=.55); velvetchair(s, 'velvet_green'); s.pop() if True else None
        with s.at(9.9, 3.9, 0): dresser(s, .001) if False else None; 
        with s.at(9.92, 4.4, 0, rz=-math.pi / 2): dresser(s, 1.5, .74, .44, ((1, 2, 'd'), (1, 2, 'd')), 'teak'); s.push(.75, .30, .74); roundmirror(s, .34); s.pop(); s.push(1.25, .2, .74); lamp_mushroom(s, .95, 7); s.pop()
        s.push(9.3, 3.55, 0, rz=-math.pi / 2); s.push(0, 0, .42); s.cushion('linen_beige', .5, .36, .10, n=8, nu=20, nv=8); s.pop(); [leg(s, 'walnut', (x, y, .38), (x * 1.1, y * 1.1, 0), .015, .010) for x in (-.19, .19) for y in (-.12, .12)]; s.pop(); s.push(7.265, 3.6, 1.5, rz=math.pi / 2); frame(s, 'walnut', 'art1', .60, .76); s.pop()
    # ============================================================ CORRIDOR
    s.zone = 'corridor'
    with s.at(0, 0, F1): rugm(s, 6.2, 7.22, 9.9, 7.92, 0, 'mohair', .008, 4) if False else rugm(s, 15.6, 7.22, 21.2, 7.92, 0, 'wool_grey', .008, 4); rugm(s, 6.4, 7.25, 10.3, 7.92, 0, 'wool_grey', .008, 5); [(s.push(x, 8.185, 1.5), frame(s, 'walnut', a, w, h, mw=.05), s.pop()) for x, a, w, h in ((7.3, 'art5', .84, .62), (12.6, 'art1', .6, .75), (17.2, 'art3', .55, .70), (18.8, 'art2', .55, .70), (20.4, 'art1', .55, .70))]; s.push(22.28, 7.575, 1.5, rz=-math.pi / 2); frame(s, 'teak', 'art4', .62, .92, mw=.03); s.pop()
    spots(s, H1, [(8.0, 7.58), (16.5, 7.58), (19.5, 7.58)], 8)
    # ============================================================ GUEST
    s.zone = 'guest'
    with s.at(0, 0, F1):
        rugm(s, 17.2, 2.7, 21.6, 5.6, 0, seed=10); s.push(18.6, 4.68, 0); bed(s, cover='wool_grey', tint=(.78, .86, .62)); s.pop(); [(s.push(x, 6.36, 0), nightstand(s), s.push(0, .2, .5), lamp_mushroom(s, .95, 6), s.pop(), s.pop()) for x in (18.25, 20.7)]
        with s.at(14.63, 2.4, 0, rz=math.pi / 2): dresser(s, 1.8, .80, .46); s.push(.35, .22, .80); lamp_drum(s, .8, 7); s.pop(); bookstack(s, 1.1, .2, .8, 3, seed=52)
        s.push(14.165, 3.3, 1.65, rz=math.pi / 2); frame(s, 'walnut', 'art2', .8, 1.0, mw=.06); s.pop()
        for i in range(2): a = 3.9 + i * .72; s.bbox('teak', (21.7, a, 0), (22.29, a + .716, 2.3), .004, 'z', tess=.2); s.bbox('brass', (21.68, a + (.64 if i == 0 else .06), 1.0), (21.7, a + (.65 if i == 0 else .07), 1.2), .002)
        s.collide(21.68, 3.9, 22.3, 5.35, 0, 2.3); s.push(16.1, 2.95, 0, rz=2.7 + math.pi); velvetchair(s, 'velvet_olive'); s.pop()
    # ============================================================ BED 2
    s.zone = 'bed2'
    with s.at(0, 0, F1):
        rugm(s, 6.4, 9.1, 9.2, 10.9, 0, seed=12); s.push(5.6, 11.3, 0, rz=-math.pi / 2) if False else s.push(7.6, 9.3, 0, rz=math.pi / 2); s.pop(); s.push(7.62, 8.95, 0, rz=math.pi / 2); bed(s, 1.4, 2.0, 'mohair', tint=(.85, 1.6, 1.5)); s.pop(); s.push(5.80, 8.55, 0, rz=math.pi / 2 - math.pi / 2); s.pop()
        with s.at(9.9, 11.3, 0, rz=-math.pi / 2): s.bbox('teak', (0, 0, .71), (1.35, .55, .74), .005, 'x'); [leg(s, 'teak', (x, y, .71), (x, y, 0), .018, .011) for x in (.06, 1.29) for y in (.06, .49)]; s.push(.25, .3, .74); lamp_mushroom(s, .95, 6); s.pop(); bookstack(s, .8, .3, .74, 3, seed=61); s.collide(0, 0, 1.35, .55, 0, .74, 'soft')
        s.push(9.05, 10.6, 0, rz=math.pi / 2 + .2); diningchair(s, 'leather_tan'); s.pop(); s.push(5.60, 9.0, 0); s.pop(); s.push(7.2, 8.365, 1.5, rz=math.pi); frame(s, 'teak', 'art5', .8, .58, mw=.04); s.pop()
    # ============================================================ BATH
    s.zone = 'bath'
    with s.at(0, 0, F1):
        with s.at(12.1, 10.75, 0):                                                      # freestanding tub
            A, Q = np.meshgrid(np.linspace(0, 2 * np.pi, 65), np.linspace(0, 1, 12), indexing='ij'); e = 2 / 2.7; cx, cy = np.sign(np.cos(A)) * np.abs(np.cos(A)) ** e, np.sign(np.sin(A)) * np.abs(np.sin(A)) ** e; f = .80 + .20 * Q ** .7; s.surf('porcelain', np.stack([.85 * f * cx, .39 * f * cy, .56 * Q], -1)); f = .62 + .33 * Q ** .5; s.surf('porcelain', np.stack([.85 * f * cx, .39 * f * cy, .14 + .42 * Q ** 1.2], -1), flip=True); s.surf('porcelain', np.stack([.85 * .62 * Q * cx, .39 * .62 * Q * cy, 0 * A + .14], -1), flip=True); k = 1 - .05 * Q; s.surf('porcelain', np.stack([.85 * k * cx, .39 * k * cy, .56 + .016 * np.sin(Q * np.pi)], -1), flip=True); s.collide(-.85, -.39, .85, .39, 0, .6, 'soft'); s.tube('brass', [(.98, 0, 0), (.98, 0, .80), (.93, 0, .86), (.80, 0, .86), (.77, 0, .80)], .013, 10); s.push(-.3, -.39, .57); hangtowel(s, 'towel', .42, .02, .34, 3); s.pop()
        with s.at(13.6, 10.1, 0, rz=-math.pi / 2): dresser(s, 1.45, .82, .48, ((1, 2, 'd'), (1, 2, 'd')), 'teak'); s.bbox('terrazzo', (-.01, -.02, .82), (1.46, .5, .85), .004, 'x', tess=.1); s.push(.72, .24, .85); s.lathe('porcelain', [(.0001, 0), (.12, 0), (.21, .12), (.20, .125), (.11, .02), (.0001, .015)], 40); s.pop(); s.tube('brass', [(.72, .47, .85), (.72, .47, 1.08), (.72, .42, 1.11), (.72, .34, 1.09)], .010, 9); s.push(.25, .25, .85); s.lathe('amberglass', [(.0001, 0), (.034, 0), (.034, .11), (.013, .13), (.013, .155)], 18); s.pop()
        s.push(14.085, 9.38, 1.62, rz=-math.pi / 2); s.push(0, 0, 0, rx=math.pi / 2); s.lathe('mirror', [(.0001, .02), (.37, .02)][::-1], 56); s.lathe('brass', [(.37, 0), (.385, 0), (.385, .024), (.37, .024)], 56); s.pop(); s.pop(); [(s.push(14.02, y, 1.7), s.sphere('shade_glass', .06, seg=18), s.lamp((-.12, 0, 0), (1, .66, .36), 6, .05), s.pop()) for y in (8.85, 9.9)]
        with s.at(10.52, 9.9, 0, rz=math.pi / 2): s.bbox('porcelain', (-.18, .22, .40), (.18, .40, .80), .03); s.push(0, 0, .0); [s.lathe('porcelain', [(.0001, 0), (.12, 0), (.13, .2), (.19, .36), (.195, .40), (.0001, .405)], 36), s.lathe('white', [(.0001, .425), (.19, .425), (.2, .415), (.2, .405)][::-1], 36)]; s.pop(); s.bbox('porcelain', (-.1, 0, 0), (.1, .4, .36), .03); s.collide(-.2, -.2, .2, .4, 0, .8, 'soft')
        s.push(13.75, 11.1, 0); pot(s, .9, 'ceramic'); s.push(0, 0, .2); bigplant(s, 1.0, 17, 'f_fern', 26, .4); s.pop(); s.pop(); rugm(s, 11.5, 9.55, 12.7, 10.2, 0, 'towel', .014, 7); s.push(11.05, 10.4, 0); s.cyl('teak', .17, .03, z0=.42, seg=28, bev=.006); [leg(s, 'teak', (.1 * math.cos(a), .1 * math.sin(a), .42), (.15 * math.cos(a), .15 * math.sin(a), 0), .013, .010) for a in (.5, 2.6, 4.7)]; s.push(0, 0, .45); [s.bbox('towel', (-.12, -.09, i * .035), (.12, .09, .034 + i * .035), .012) for i in range(3)]; s.pop(); s.pop()
    spots(s, H1, [(11.2, 9.3), (13.0, 9.3)], 9)
    # ============================================================ ATELIER
    s.zone = 'atelier'
    with s.at(0, 0, F1):
        with s.at(17.4, 10.25, 0): s.push(0, 0, .92, rx=.22); s.bbox('doorwood', (0, -.42, 0), (1.7, .42, .03), .005, 'x', tess=.12); s.add('art5', [(.3, -.34, .032), (1.26, -.34, .032), (1.26, .30, .032), (.3, .30, .032)], [(0, 1, 2), (0, 2, 3)], [(0, 0, 1)] * 4, [(0, 0), (1, 0), (1, 1), (0, 1)]); s.tube('alu', [(.02, -.1, .045), (1.68, -.1, .045)], .008, 8); s.pop(); [s.tube('oldoak', [(x, -.34, 0), (x, 0, .9)], .017, 6) or s.tube('oldoak', [(x, .34, 0), (x, 0, .9)], .017, 6) for x in (.12, 1.58)]; s.tube('oldoak', [(.12, .2, .37), (1.58, .2, .37)], .015, 6); s.collide(0, -.45, 1.7, .45, 0, 1, 'soft'); s.push(1.6, .3, .98); s.tube('blacksteel', [(0, 0, 0), (0, 0, .35), (-.32, -.1, .62)], .007, 8); s.push(-.36, -.11, .56); s.lathe('blacksteel', [(.075, 0), (.04, .07), (.015, .09)], 20); s.lathe('bulb', [(.05, .03), (.0001, .03)][::-1], 12); s.lamp((0, 0, -.02), (1, .72, .45), 8, .04); s.pop(); s.pop()
        s.push(18.2, 9.45, 0); s.cyl('walnut', .18, .035, z0=.62, seg=28, bev=.008); [leg(s, 'blacksteel', (.12 * math.cos(a), .12 * math.sin(a), .62), (.2 * math.cos(a), .2 * math.sin(a), 0), .010, .009) for a in (.4, 1.97, 3.54, 5.1)]; s.collide(-.18, -.18, .18, .18, 0, .65, 'chair'); s.pop()
        with s.at(22.28, 10.9, 0, rz=-math.pi / 2): s.push(0, -.32, 0); shelving(s, 2.3, [.02, .40, .76, 1.10, 1.42, 1.72], .315, 3, 0, 2.1, 'oldoak'); s.pop(); s.collide(0, -.32, 2.3, 0, 0, 2.1)
        with s.at(15.2, 10.6, 0, rz=.6): [s.tube('oldoak', p, .015, 6) for p in ([(-.32, -.10, 0), (0, .12, 1.75)], [(.32, -.10, 0), (0, .12, 1.75)], [(0, .75, 0), (0, .14, 1.65)])]; s.bbox('oldoak', (-.36, -.04, .72), (.36, .04, .75), .004); s.push(0, .03, 1.16, rx=-.13); frame(s, 'oldoak', 'art2', .66, .82, mw=0, fw=.004); s.pop(); s.collide(-.35, -.1, .35, .7, 0, 1.7, 'soft')
        with s.at(19.6, 8.36, 0): dresser(s, 1.5, .78, .62, ((1, 6, 'd'),), 'oldoak', .10); 
        s.push(20.35, 8.365, 1.5, rz=math.pi); frame(s, 'walnut', 'art1', .7, .86); s.pop(); s.push(17.4, 8.365, 1.55, rz=math.pi); frame(s, 'walnut', 'art5', 1.3, .92, mw=.06); s.pop(); rugm(s, 16.9, 9.0, 19.4, 10.9, 0, 'wool_grey', .010, 9); s.push(21.7, 11.05, 0) if False else None
    spots(s, H1, [(17.0, 9.6), (20.0, 9.6)], 9)
    # ============================================================ UTILITY
    s.zone = 'util'
    with s.at(18.6, 11.45, 0, rz=-math.pi / 2) if False else s.at(22.26, 11.3, 0, rz=-math.pi / 2):
        s.push(0, -.40, 0); shelving(s, 4.2, [.95, 1.35, 1.75], .38, 4, .90, 2.15, 'oldoak', back=False, books=False); r = np.random.default_rng(6)
        for z in (.973, 1.373, 1.773):
            x = .12
            while x < 4.0:
                k = r.random(); s.push(x, .2, z)
                if k < .5: s.lathe('clearglass', [(.045, 0), (.05, .01), (.05, .15), (.04, .17)], 18, mode='no'); s.cyl('ceramic', .045, .11 * r.uniform(.5, 1.2), z0=.004, seg=14, tint=[(.8, .5, .2), (.55, .2, .1), (.85, .78, .6), (.35, .38, .15)][r.integers(0, 4)]); s.cyl('alu', .044, .02, z0=.168, seg=16)
                elif k < .8: s.lathe('ceramic', [(.0001, 0), (.06, 0), (.075, .08), (.06, .17), (.065, .19), (.0001, .19)], 20, tint=list(G.values())[r.integers(0, 9)])
                else: s.bbox('coir', (-.08, -.12, 0), (.14, .12, .2), .01); x += .1
                s.pop(); x += r.uniform(.14, .2)
        s.bbox('oldoak', (0, -.18, .86), (4.2, .38, .90), .005, 'x', tess=.2)
        for i, x in enumerate((.05, .70)): s.bbox('white', (x, -.20, .01), (x + .6, .36, .85), .012); s.push(x + .3, -.205, .42, rx=math.pi / 2); s.lathe('chrome', [(.20, 0), (.20, .02), (.17, .03), (.165, .015)], 36); s.lathe('blackglass', [(.165, .012), (.10, .03), (.0001, .035)], 32); s.pop(); s.bbox('blackglass', (x + .40, -.206, .74), (x + .56, -.20, .80), .002)
        for x in (1.5, 2.2, 2.9, 3.55): s.bbox('coir', (x, -.12, .02), (x + .5, .32, .34), .03, tess=.1)
        s.collide(0, -.2, 4.2, .4, 0, 2.1); s.pop()
    spots(s, HC, [(20.2, 9.2)], 10); s.push(18.57, 10.2, 1.7, rz=math.pi / 2); s.bbox('teak', (-.6, -.03, 0), (.6, 0, .10), .004); [coat(s, 0, 0, 0, (.4, .3, .2)) if False else s.tube('brass', [(x, -.03, .05), (x, -.09, .04), (x, -.10, .07)], .007, 7) for x in (-.45, -.15, .15, .45)]; s.pop()
    # ============================================================ GARAGE
    s.zone = 'garage'
    with s.at(14.95, 3.2, -1.2, rz=math.pi / 2): s.bbox('oldoak', (0, 0, .85), (2.4, .62, .91), .006, 'x', tess=.2); [s.bbox('oldoak', (x - .04, y - .04, 0), (x + .04, y + .04, .85), .005) for x in (.1, 2.3) for y in (.08, .54)]; s.bbox('oldoak', (.05, .08, .22), (2.35, .58, .25), .004); s.bbox('oldoak', (0, .60, 1.15), (2.4, .625, 2.05), .004, 'x'); [s.bbox('steel' if i % 2 else 'cherry', (.15 + i * .2, .57, 1.35 + .1 * (i % 3)), (.18 + i * .2, .60, 1.75 + .05 * (i % 2)), .004) for i in range(11)]; s.bbox('car_green', (.2, .15, .91), (.65, .40, 1.12), .012); s.bbox('steel', (1.7, .05, .91), (1.95, .3, 1.02), .01); s.push(1.2, .3, .91); lamp_mushroom(s, .8, 0) if False else None; s.pop(); s.collide(0, 0, 2.4, .62, 0, .95, 'soft')
    for i in range(3): s.push(21.75, 6.35, -1.2 + i * .2); s.lathe('rubber', [(.20, .0), (.31, .0), (.335, .03), (.335, .17), (.31, .2), (.20, .2), (.19, .17), (.19, .03)][::1], 36); s.pop()
    s.collide(21.4, 6.0, 22.1, 6.7, -1.2, -.6, 'soft'); spots(s, HC, [(16.6, 3.4), (19.6, 3.4)], 20)
    # ============================================================ BALCONY + TERRACE
    s.zone = 'ext'
    s.push(8.05, .72, F1, rz=.55 + math.pi * 0 - 1.2); deckchair(s); s.pop(); [(s.push(x, y, F1), pot(s, k, 'pot_orange'), s.push(0, 0, .23 * k), geranium(s, 1.05, sd, heads=4), s.pop(), s.pop()) for x, y, k, sd in ((9.72, .42, .92, 1), (10.18, .55, .95, 2), (4.35, .5, .9, 3), (.98, .55, .95, 4))]
    s.push(2.3, .8, F1, rz=.3); windsor(s, tint=(.34, .24, .22)); s.pop()
    for x, y, k, sd in ((10.0, 14.55, 1.35, 5), (10.52, 14.35, 1.25, 6)): s.push(x, y, -.05); pot(s, k); s.push(0, 0, .23 * k); geranium(s, 1.55, sd, heads=8); s.pop(); s.collide(-.2, -.2, .2, .2, 0, .6, 'soft'); s.pop()
    # built-in bench: along the glazing and returning along the fireplace blade
    s.bbox('concrete', (5.45, YB + .12, -.08), (7.5, YB + .86, .30), .012); [(s.push(x, YB + .50, .39), s.cushion('linen_beige', .66, .72, .17, n=9, e=.42, nu=28, nv=10), s.pop()) for x in (5.80, 6.47, 7.14)]; [(s.push(x, YB + .25, .64, rx=1.32), s.cushion('linen_beige', .58, .44, .17, n=6, e=.5, nu=26, nv=10, wob=.012), s.pop()) for x in (5.78, 6.38, 6.98)]; s.collide(5.4, YB, 7.55, YB + .88, 0, .6, 'soft')
    with s.at(6.75, 13.35, -.05): table_round(s, 'walnut', .40, .38, legs=4, ap=.05, lr=.02); s.collide(-.4, -.4, .4, .4, 0, .4, 'soft'); s.push(-.05, .06, .38); s.lathe('ceramic', [(.0001, 0), (.055, 0), (.085, .05), (.075, .10), (.04, .125), (.045, .13), (.012, .14), (.014, .155), (.0001, .16)], 28, tint=G['brown']); s.tube('ceramic', [(-.07, 0, .06), (-.12, 0, .085), (-.145, 0, .125)], [.012, .009, .007], 8, tint=G['brown']); s.tube('ceramic', [(.07, 0, .10), (.12, 0, .11), (.125, 0, .06), (.08, 0, .04)], .006, 8, tint=G['brown']); s.pop(); s.push(.16, -.10, .38); cupsaucer(s); s.pop()
    s.push(8.35, 13.65, -.05, rz=2.3 + math.pi / 2 + 1.3); deckchair(s); s.pop()
    with s.at(11.9, 16.32, -.05, rz=0): P = np.load(f'{CA}/pooltowel.npy').astype(float); P = P - [.3, 0, .04]; s.surf('towel', P * [1, 1, 1], both=True); [(s.push(.12, -.15, .035 + i * .035, rz=.1 * i), s.cushion('towel', .34 - .02 * i, .24, .038, n=8, nu=20, nv=6, seam=False), s.pop()) for i in range(2)]; s.push(-.42, -.1, 0); cupsaucer(s); s.pop()
    s.bbox('coir', (8.6, 11.8, -.05), (9.9, 12.45, -.03), .006)

def coat(s, x, y, z, tint):
    u, v = np.meshgrid(np.linspace(0, 2 * np.pi, 49), np.linspace(0, 1, 18), indexing='ij'); w = .05 + .16 * np.minimum(1, v * 4) ** .5 + .04 * v; d = .025 + .055 * np.minimum(1, v * 3); f = 1 + .10 * np.sin(u * 7) * v; s.surf('wool_grey', np.stack([x + d * np.cos(u) * f, y + w * np.sin(u) * f, z - .02 - 1.0 * v], -1), tint=tint, closeu=True, flip=True)
