"""Generates every PBR texture used by the house.  python textures.py [name ...]"""
import sys
from texlib import *
want = set(sys.argv[1:]); REG = {}
def tex(f): REG[f.__name__] = f; return f
N = 2048

def wood_color(W, stops, tone=.10, pore=.35, hue=10):
    c = ramp(W['t'] + tone * W['tone'], stops)
    c = c * (1 - pore * W['pores'])[..., None] * (1 + .035 * W['fig'])[..., None]
    c[..., 0] += hue * .25 * W['hue']; c[..., 2] -= hue * .35 * W['hue']
    return c

def planks(name, seed, L, bw, stops, groove=.004, gdepth=.004, lens=None, tone=.12, rough=(.42, .2), vgroove=False, wear=0, rings=170, arch=.05, contrast=1, bevel=.002, dark=.12, scratches=0, size=None):
    x, y = grid(N); X, Y = x * L, y * L
    nb = round(L / bw); bw = L / nb
    row = np.floor(Y / bw).astype(int); fy = Y - row * bw
    rng = np.random.default_rng(seed)
    if lens:
        off = rng.uniform(0, L, nb)[row]; k = round(L / lens); ln = L / k
        xs = (X + off) % L; col = np.floor(xs / ln).astype(int); fx = xs - col * ln
        pid = row * k + col; np_ = nb * k
        ex = np.minimum(fx, ln - fx)
    else: pid = row; np_ = nb; ex = np.full_like(X, 9.)
    W = Wood(seed, N, L).boards(X, fy - bw / 2, pid, np_, rings=rings, arch=arch, contrast=contrast)
    ey = np.minimum(fy, bw - fy); e = np.minimum(ey, ex + .0006)
    g = 1 - smooth(groove * .25, groove * .5 + bevel, e)
    c = wood_color(W, stops, tone)
    c = c * (1 - (1 - dark) * g ** 1.2)[..., None]
    h = -gdepth * g - .00025 * W['pores'] - .00012 * W['late'] + .0004 * W['fig'] * .2
    h = h + rng.normal(0, .0004, np_)[pid] * (1 - g)
    r = rough[0] + rough[1] * (.5 * W['pores'] + .25 * W['late'] - .25) + .035 * noise(N, seed + 90, 2, 80, 1.5) + .3 * g
    if wear:
        w = smooth(.3, 2.2, noise(N, seed + 91, 2, 200, 1.4, sx=1.5)); c = lerp(c, c * 1.18 + 9, w * wear); r += .12 * w * wear
    if scratches:
        s = np.zeros((N, N), np.float32)
        for i in range(scratches):
            a = rng.uniform(0, 2 * np.pi); l = rng.uniform(20, 160); x0, y0 = rng.uniform(0, N, 2); t = np.arange(l)
            cu = rng.normal(0, .003)
            s[((y0 + np.sin(a + cu * t) * t) % N).astype(int), ((x0 + np.cos(a + cu * t) * t) % N).astype(int)] = rng.uniform(.2, 1)
        s = blur(s, .6) * 1.6; c = lerp(c, c * 1.5 + 18, np.clip(s, 0, 1) * .5); r += s * .15
    save(name, c, h, N / L, np.clip(r, .12, .95), 1 - .75 * g, size=size)

@tex
def wood_panel():   # library / dining wall panelling: dark walnut-mahogany, v-groove
    planks('wood_panel', 11, 2.24, .14, [(0, (142, 84, 48)), (.45, (105, 57, 32)), (.8, (72, 36, 21)), (1, (48, 24, 15))], groove=.005, gdepth=.005, tone=.17, rough=(.40, .22), bevel=.0022, dark=.1)
@tex
def wood_ceiling(): # cedar soffit / bedroom ceiling
    planks('wood_ceiling', 23, 2.0, .1, [(0, (196, 122, 62)), (.4, (164, 90, 42)), (.8, (124, 60, 27)), (1, (92, 42, 20))], groove=.005, gdepth=.006, tone=.13, rough=(.42, .2), rings=150, arch=.035, contrast=.8, dark=.09)
@tex
def wood_floor():   # upstairs + library floor: reddish brown strip floor
    planks('wood_floor', 37, 2.64, .11, [(0, (150, 96, 62)), (.45, (112, 65, 40)), (.8, (78, 42, 26)), (1, (54, 29, 19))], groove=.0022, gdepth=.0018, lens=1.32, tone=.12, rough=(.33, .22), wear=.4, scratches=500, dark=.22, bevel=.0008)
@tex
def wood_deck():
    planks('wood_deck', 41, 2.4, .12, [(0, (168, 122, 100)), (.45, (138, 90, 70)), (.8, (106, 62, 46)), (1, (84, 48, 36))], groove=.007, gdepth=.012, tone=.1, rough=(.62, .2), wear=.7, dark=.06)
@tex
def wood_clad():    # near black-brown stained softwood
    planks('wood_clad', 53, 2.4, .12, [(0, (74, 56, 47)), (.45, (56, 42, 36)), (.8, (43, 32, 28)), (1, (33, 25, 22))], groove=.006, gdepth=.012, tone=.09, rough=(.62, .18), rings=110, arch=.08, dark=.12)
def veneer(name, seed, stops, L=2.0, rings=210, contrast=1.0, rough=(.36, .2), size=1024, arch=.06, tone=.05):
    x, y = grid(N); X, Y = x * L, y * L
    k = 5; row = np.floor(y * k).astype(int)            # flitches of matched veneer, no groove
    W = Wood(seed, N, L).boards(X, Y - (row + .5) * L / k, row, k, rings=rings, contrast=contrast, arch=arch)
    c = wood_color(W, stops, tone, pore=.3, hue=5)
    save(name, c, -.00018 * W['pores'], N / L, np.clip(rough[0] + rough[1] * (.6 * W['pores'] + .2 * W['late'] - .1), .1, .95), size=size)
@tex
def teak(): veneer('teak', 61, [(0, (176, 108, 62)), (.45, (142, 80, 43)), (.8, (106, 55, 29)), (1, (76, 38, 21))])
@tex
def cherry(): veneer('cherry', 67, [(0, (170, 88, 50)), (.45, (140, 64, 35)), (.8, (110, 46, 25)), (1, (82, 34, 19))], contrast=.7)
@tex
def oldoak(): veneer('oldoak', 71, [(0, (178, 126, 80)), (.45, (146, 96, 58)), (.8, (106, 64, 37)), (1, (66, 40, 24))], contrast=1.1, rough=(.45, .25))
@tex
def doorwood():
    x, y = grid(N); L = 1.2; X, Y = x * L, y * L
    k = 10; row = np.floor(y * k).astype(int)
    W = Wood(75, N, L).boards(X, Y - (row + .5) * L / k, row, k, rings=260, contrast=.75, arch=.03, depth=(.05, .2))
    c = wood_color(W, [(0, (212, 134, 62)), (.45, (180, 98, 38)), (.8, (142, 70, 25)), (1, (108, 50, 19))], .13, .2, 8)
    fy = np.abs((y * k + .5) % 1 - .5) * L / k; g = 1 - smooth(.0004, .0014, fy)
    save('doorwood', c * (1 - .45 * g)[..., None], -.00015 * W['pores'] - .0004 * g, N / L, np.clip(.32 + .1 * W['pores'], 0, 1), size=1024)

@tex
def parquet():
    L = 2.4; t = .3; ns = 5; x, y = grid(N); X, Y = x * L, y * L
    k = round(L / t); cx, cy = np.floor(X / t).astype(int), np.floor(Y / t).astype(int); fx, fy = X - cx * t, Y - cy * t
    alt = (cx + cy) % 2 == 1
    a, b = np.where(alt, fy, fx), np.where(alt, fx, fy)
    s = np.minimum(np.floor(b / t * ns).astype(int), ns - 1); fb = b - s * t / ns
    pid = (cy * k + cx) * ns + s
    W = Wood(83, N, 4.).boards(a, fb - t / ns / 2, pid, k * k * ns, rings=230, arch=.05, contrast=1.05)
    rng = np.random.default_rng(83); tile = rng.normal(0, .11, k * k)[cy * k + cx]; W['t'] = W['t'] + tile
    c = wood_color(W, [(0, (176, 122, 76)), (.35, (134, 86, 52)), (.7, (92, 56, 35)), (1, (54, 33, 23))], .15, .45)
    e = np.minimum(np.minimum(a, t - a), np.minimum(fb, t / ns - fb)); g = 1 - smooth(.0004, .0019, e)
    c = c * (1 - .72 * g)[..., None]; wear = smooth(.4, 2.2, noise(N, 84, 2, 220, 1.3)); c = lerp(c, c * 1.15 + 8, wear * .5)
    h = -.0012 * g - .0002 * W['pores'] + rng.normal(0, .0003, k * k * ns)[pid] * (1 - g)
    save('parquet', c, h, N / L, np.clip(.34 + .22 * W['pores'] + .1 * wear + .3 * g + .04 * noise(N, 85, 2, 60, 1.5), .15, .95), 1 - .6 * g)

def rock_height(n, seed, L, facets=900, amp=.02):
    """conchoidal rock-face relief: warped cellular ridges + fbm"""
    rng = np.random.default_rng(seed); p = rng.uniform(0, 1, (facets, 2)) * np.array([1, 1])
    x, y = grid(n); w1, w2 = noise(n, seed + 1, 3, 60, 1.8), noise(n, seed + 2, 3, 60, 1.8)
    q = np.stack([(x + .010 * w1) % 1, (y + .006 * w2) % 1], -1).reshape(-1, 2)
    sc = np.array([1, 2.0]); T = cKDTree((p * sc) % sc, boxsize=sc); d, i = T.query((q * sc) % sc, k=2)
    d = d.reshape(n, n, 2); i = i.reshape(n, n, 2)
    slope = rng.normal(0, 1, (facets, 2)); ph = rng.normal(0, 1, facets)
    dx = (q[:, 0].reshape(n, n) - p[i[..., 0], 0] + .5) % 1 - .5; dy = (q[:, 1].reshape(n, n) - p[i[..., 0], 1] + .5) % 1 - .5
    cs = np.sqrt(1 / facets)
    plane = ph[i[..., 0]] * .7 + (slope[i[..., 0], 0] * dx + slope[i[..., 0], 1] * dy * 2) / cs * .55
    edge = smooth(0, .35 * cs, d[..., 1] - d[..., 0])
    h = blur(plane.astype(np.float32), 2.0) * .8 + .25 * edge + .5 * noise(n, seed + 3, 3, 40, 2.0) + .10 * noise(n, seed + 4, 20, None, 1.7) + .05 * noise(n, seed + 5, 150, None, .6)
    return h / h.std() * amp
@tex
def sandrock():     # rock-faced sandstone without joints: tinted per block by vertex colour
    L = 1.6; h = rock_height(N, 101, L, 420, .0062)
    n1, n2, n3 = noise(N, 102, 1, 60, 1.7, sx=.6, sy=2.2), noise(N, 103, 30, None, .5), noise(N, 104, 4, 300, 1.4)
    c = ramp(.5 + .17 * n1 + .05 * n2 + .08 * n3, [(0, (150, 108, 92)), (.4, (188, 144, 124)), (.7, (208, 168, 146)), (1, (226, 196, 172))])
    cav = cavity(h, 14, 60); c = c * (.55 + .45 * cav)[..., None]
    li = smooth(1.5, 2.3, noise(N, 105, 6, 400, 1.0)) * smooth(.2, 1.2, noise(N, 106, 1, 12, 1.5)); c = lerp(c, np.array([196, 196, 178.]), li * .55)
    save('sandrock', c, h, N / L, np.clip(.86 + .05 * n3, .6, 1), cav, nstr=1.0)
@tex
def mortar():
    h = .0012 * noise(1024, 111, 6, 300, 1.2); n = noise(1024, 112, 2, 60, 1.6)
    save('mortar', ramp(.5 + .15 * n + .1 * noise(1024, 113, 60, None, .2), [(0, (118, 110, 100)), (1, (176, 168, 155))]), h, 1024 / 1.0, np.full((1024, 1024), .95), size=512)

def slabs(L, rows, colsrange, seed, joint):
    """random-course ashlar paving layout; returns id, edge distance (m), count"""
    rng = np.random.default_rng(seed); x, y = grid(N); X, Y = x * L, y * L
    hs = rng.uniform(.75, 1.25, rows); ys = np.concatenate([[0], np.cumsum(hs / hs.sum() * L)])
    pid = np.zeros((N, N), int); e = np.zeros((N, N)); cnt = 0
    for r in range(rows):
        m = (Y >= ys[r]) & (Y < ys[r + 1]); k = rng.integers(*colsrange); ws = rng.uniform(.6, 1.4, k); xs = np.cumsum(ws / ws.sum() * L); off = rng.uniform(0, L)
        xx = (X[m] - off) % L; j = np.searchsorted(xs, xx); j = np.minimum(j, k - 1); lo = np.concatenate([[0], xs])[j]
        pid[m] = cnt + j; ey = np.minimum(Y[m] - ys[r], ys[r + 1] - Y[m]); e[m] = np.minimum(np.minimum(xx - lo, xs[j] - xx), ey); cnt += k
    return pid, e, cnt
@tex
def sandflags():    # reddish sandstone flags, wet patches
    L = 3.2; pid, e, c_ = slabs(L, 5, (3, 5), 121, .01); rng = np.random.default_rng(121)
    w = noise(N, 122, 10, 200, 1.4); e = e + .0018 * w; g = 1 - smooth(.003, .009, e)
    cl = rock_height(N, 123, L, 160, .0016) + .0009 * noise(N, 124, 20, None, 1.3)
    t = .5 + .16 * rng.normal(0, 1, c_)[pid] + .10 * noise(N, 125, 2, 60, 1.6) + .05 * noise(N, 126, 60, None, .3)
    c = ramp(t, [(0, (112, 70, 58)), (.45, (150, 100, 84)), (.75, (174, 128, 108)), (1, (196, 156, 134))])
    c = c * warm(rng, c_, .05)[pid]; wet = smooth(.15, .75, noise(N, 127, 1.5, 40, 2.0) + .25 * noise(N, 128, 20, 200, 1.2))
    c = lerp(c, c * np.array([.56, .50, .48]), wet); moss = g * smooth(-.3, .9, noise(N, 129, 3, 60, 1.5))
    c = lerp(c, np.array([54, 50, 40.]) , g); c = lerp(c, np.array([72, 82, 34.]), moss * .7)
    h = cl * (1 - .75 * wet) * (1 - g) - .006 * g
    save('sandflags', c, h, N / L, np.clip(.82 - .68 * wet * (1 - g) + .04 * w, .08, 1), 1 - .6 * g)
@tex
def terrace():      # pale grey-beige limestone pavers
    L = 3.2; pid, e, c_ = slabs(L, 6, (3, 5), 133, .006); rng = np.random.default_rng(133)
    w = noise(N, 134, 10, 300, 1.4); e = e + .0006 * w; g = 1 - smooth(.0022, .0055, e)
    t = .52 + .17 * rng.normal(0, 1, c_)[pid] + .07 * noise(N, 135, 2, 80, 1.6) + .06 * noise(N, 136, 80, None, .2)
    c = ramp(t, [(0, (146, 128, 108)), (.4, (180, 168, 152)), (.75, (200, 192, 178)), (1, (214, 208, 196))]) * warm(rng, c_, .022)[pid]
    st = smooth(.7, 1.8, noise(N, 137, 2, 90, 1.7)); c = lerp(c, c * np.array([.78, .72, .66]), st * .6)
    c = lerp(c, np.array([104, 94, 80.]), g * .85)
    save('terrace', c, .0009 * noise(N, 138, 12, None, 1.5) * (1 - g) - .003 * g, N / L, np.clip(.72 - .28 * st + .05 * w, .2, 1), 1 - .5 * g)
@tex
def slate():        # riven kitchen floor
    L = 3.6; x, y = grid(N); rows, cols = 6, 4; tw, th = L / cols, L / rows; rng = np.random.default_rng(141)
    r = np.floor(y * rows).astype(int); off = (r % 2) * .5 * tw; X = (x * L + off) % L; c1 = np.floor(X / tw).astype(int); pid = r * cols + c1
    e = np.minimum(np.minimum(X - c1 * tw, (c1 + 1) * tw - X), np.minimum(y * L - r * th, (r + 1) * th - y * L)); w = noise(N, 142, 8, 200, 1.5); e = e + .0012 * w
    g = 1 - smooth(.0045, .0085, e); cl = noise(N, 143, 2, 30, 2.2); ter = cl * 3 + .3 * w; step = np.floor(ter) + smooth(.75, 1., ter - np.floor(ter))
    h = .0011 * step + .0007 * noise(N, 144, 10, None, 1.7); vein = smooth(.955, .99, 1 - np.abs(noise(N, 145, 3, 120, 1.7)) * .35) * smooth(0, 1.2, noise(N, 146, 2, 20, 1.5))
    t = .45 + .14 * rng.normal(0, 1, rows * cols)[pid] + .10 * noise(N, 147, 2, 100, 1.6) + .04 * step + .04 * noise(N, 148, 60, None, .2)
    c = ramp(t, [(0, (62, 57, 50)), (.45, (92, 86, 76)), (.8, (120, 113, 101)), (1, (146, 138, 124))]) * warm(rng, rows * cols, .03)[pid]
    c = lerp(c, np.array([176, 168, 152.]), vein * .45); c = lerp(c, np.array([158, 148, 132.]), g)
    save('slate', c, h * (1 - g) - .0025 * g, N / L, np.clip(.42 + .1 * w * .4 + .12 * noise(N, 149, 3, 200, 1.4) * .5 + .4 * g, .2, 1), 1 - .3 * g, nstr=1.1)
@tex
def setts():
    L = 2.4; rows = 20; x, y = grid(N); rng = np.random.default_rng(151); X, Y = x * L, y * L
    Y2 = (Y + .006 * noise(N, 152, 1, 6, 2)) % L; rh = L / rows; r = np.floor(Y2 / rh).astype(int) % rows; cols = 17; tw = L / cols
    off = rng.uniform(0, tw, rows)[r]; jit = rng.uniform(-.18, .18, (rows, cols)) * tw; X2 = (X + off) % L; c1 = np.floor(X2 / tw).astype(int)
    lo = c1 * tw + jit[r, c1]; c0 = np.where(X2 < lo, c1 - 1, c1); hi = (c1 + 1) * tw + jit[r, (c1 + 1) % cols]; c0 = np.where(X2 > hi, c1 + 1, c0)
    lo = c0 * tw + jit[r, c0 % cols]; hi = (c0 + 1) * tw + jit[r, (c0 + 1) % cols]; pid = r * cols + c0 % cols
    a = (X2 - lo) / (hi - lo) * 2 - 1; b = (Y2 % rh) / rh * 2 - 1; w = noise(N, 153, 12, 200, 1.4)
    q = (np.abs(a) ** 4 + np.abs(b) ** 4) ** .25 + .035 * w; dome = 1 - smooth(.62, .98, q); g = 1 - smooth(.0, .35, dome)
    n = rows * cols; tilt = rng.normal(0, 1, (n, 2)); h = .013 * dome + (tilt[pid, 0] * a + tilt[pid, 1] * b) * .0016 * dome + .0011 * noise(N, 154, 16, None, 1.5)
    t = .5 + .17 * rng.normal(0, 1, n)[pid] + .07 * noise(N, 155, 30, None, .6); c = ramp(t, [(0, (92, 84, 76)), (.5, (132, 122, 111)), (1, (170, 160, 146))]) * warm(rng, n, .03)[pid]
    m = smooth(-.7, .8, noise(N, 156, 2, 40, 1.6)); soil = lerp(np.full((N, N, 3), (62, 52, 42.)), np.array([80, 86, 36.]), m); c = lerp(c, soil, g)
    save('setts', c, h, N / L, np.clip(.62 + .3 * g + .06 * w - .16 * smooth(.5, 1.5, noise(N, 157, 1, 12, 2)), .2, 1), .45 + .55 * smooth(0, .6, dome))
@tex
def asphalt():
    L = 4.0; a = noise(N, 161, 90, 700, .1); big = noise(N, 162, 1, 14, 1.8); st = smooth(.6, 2.2, a)
    x, y = grid(N); cr = np.abs(noise(N, 163, 2, 90, 1.9)); crack = (1 - smooth(.004, .02, cr)) * smooth(.5, 1.1, noise(N, 164, 1, 8, 1.6))
    c = ramp(.45 + .10 * a + .12 * big, [(0, (66, 60, 55)), (.5, (94, 86, 79)), (1, (126, 117, 108))]); c = lerp(c, np.array([150, 142, 132.]), st * .35); c = c * (1 - .6 * crack)[..., None]
    wet = smooth(.5, 1.1, noise(N, 165, 1, 26, 2.1)); c = lerp(c, c * .55, wet)
    save('asphalt', c, (.0011 * np.maximum(a, -1)) * (1 - .6 * wet) - .004 * crack, N / L, np.clip(.86 - .60 * wet, .1, 1), 1 - .5 * crack)
@tex
def plaster():
    n = 1024; h = .00025 * noise(n, 171, 3, 120, 1.7) + .00006 * noise(n, 172, 80, None, .3)
    v = 1 + .012 * noise(n, 173, 1, 40, 1.7); save('plaster', np.stack([v * 228, v * 216, v * 198], -1), h, n / 2., np.clip(.9 + .02 * noise(n, 174, 2, 60, 1.5), .7, 1))
@tex
def concrete():
    n = 1024; a = noise(n, 181, 2, 80, 1.7); p = smooth(2.3, 3.0, noise(n, 182, 60, 400, .2))
    save('concrete', ramp(.5 + .13 * a + .05 * noise(n, 183, 80, None, .2) - .5 * p, [(0, (120, 114, 104)), (.5, (166, 158, 146)), (1, (196, 188, 176))]), .0004 * a - .002 * p, n / 1.6, np.clip(.82 + .04 * a, 0, 1), 1 - .4 * p)
@tex
def terrazzo():
    L = 1.0; n = N; rng = np.random.default_rng(191); x, y = grid(n); w = .0035 * noise(n, 192, 10, 200, 1.2); w2 = .0035 * noise(n, 193, 10, 200, 1.2)
    c = ramp(.5 + .1 * noise(n, 194, 2, 60, 1.5) + .05 * noise(n, 195, 100, None, .1), [(0, (196, 186, 160)), (1, (222, 214, 190))]); ch = np.zeros((n, n))
    pal = np.array([(92, 82, 70), (138, 116, 88), (168, 92, 64), (70, 74, 62), (120, 132, 104), (232, 226, 210), (48, 42, 38), (150, 140, 124), (186, 150, 108)], float)
    for cnt, rad in ((90, .016), (420, .0085), (2600, .0036), (9000, .0014)):
        p = rng.uniform(0, 1, (cnt, 2)); d, i = cKDTree(p, boxsize=1.).query(np.stack([(x + w) % 1, (y + w2) % 1], -1).reshape(-1, 2), k=1); d = d.reshape(n, n); i = i.reshape(n, n)
        ang = rng.uniform(0, 6.28, cnt)[i]; dx = (x - p[i, 0] + .5) % 1 - .5; dy = (y - p[i, 1] + .5) % 1 - .5; u, v = np.cos(ang) * dx + np.sin(ang) * dy, -np.sin(ang) * dx + np.cos(ang) * dy
        dd = np.maximum(np.maximum(np.abs(u), np.abs(v) * rng.uniform(1.0, 2.2, cnt)[i]), (np.abs(u) + np.abs(v) * 1.3) * .75) + w * .6; m = 1 - smooth(rad * .92, rad, dd / rng.uniform(.5, 1.2, cnt)[i])
        col = pal[rng.integers(0, len(pal), cnt)] * rng.uniform(.85, 1.1, (cnt, 1)); c = lerp(c, col[i], m); ch = np.maximum(ch, m)
    save('terrazzo', c, .00002 * noise(n, 196, 20, None, 1), n / L, np.clip(.24 + .04 * noise(n, 197, 2, 60, 1.4) - .04 * ch, .1, 1), size=1024)
@tex
def travertine():
    L = 1.6; n = N; band = noise(n, 201, 2, None, 1.3, sx=7); x, y = grid(n); b2 = noise(n, 202, 3, 80, 1.6, sx=5)
    hole = smooth(1.5, 2.1, noise(n, 203, 14, 260, .9, sx=3.2)) * smooth(-.2, .9, b2)
    c = ramp(.5 + .16 * band + .12 * b2, [(0, (178, 148, 112)), (.4, (208, 184, 148)), (.75, (224, 206, 174)), (1, (238, 224, 198))]); c = lerp(c, np.array([128, 98, 66.]), hole * .8)
    save('travertine', c, -.0025 * hole, n / L, np.clip(.36 + .4 * hole + .03 * band, .1, 1), 1 - .55 * hole, size=1024)

# ---- textiles -------------------------------------------------------------
@tex
def rug():          # chunky wool loops
    L = .8; k = 46; n = N; x, y = grid(n); rng = np.random.default_rng(211); w1, w2 = noise(n, 212, 2, 40, 1.7), noise(n, 213, 2, 40, 1.7)
    gx, gy = np.meshgrid(np.arange(k), np.arange(k)); p = np.stack([(gx + (gy % 2) * .5 + .5) / k, (gy + .5) / k], -1).reshape(-1, 2) + rng.normal(0, .15 / k, (k * k, 2)); p %= 1
    q = np.stack([(x + .003 * w1) % 1, (y + .003 * w2) % 1], -1).reshape(-1, 2); d, i = cKDTree(p, boxsize=1.).query(q); d = d.reshape(n, n) * k; i = i.reshape(n, n)
    dome = np.sqrt(np.clip(1 - (d / .86) ** 2, 0, 1)); fib = noise(n, 214, 90, 700, .2)
    h = .0075 * dome * rng.uniform(.75, 1.15, k * k)[i] + .0007 * fib; t = .62 + .10 * rng.normal(0, 1, k * k)[i] + .05 * fib
    c = ramp(t, [(0, (176, 160, 134)), (.5, (214, 201, 178)), (1, (236, 227, 208))]) * (.68 + .32 * smooth(0, .6, dome))[..., None]
    save('rug', c, h, n / L, np.full((n, n), .97), .4 + .6 * smooth(0, .8, dome), size=1024)
@tex
def linen():
    n = 1024; L = .25; k = 110; x, y = grid(n); a, b = noise(n, 221, 4, 200, 1, sx=8), noise(n, 222, 4, 200, 1, sy=8)
    wx = np.sin((x * k + .12 * b) * 2 * np.pi); wy = np.sin((y * k + .12 * a) * 2 * np.pi); chk = ((np.floor(x * k * 2) + np.floor(y * k * 2)) % 2) * 2 - 1
    h = .00035 * (wx * chk * .4 + wy * .5) + .0001 * (a + b); v = 1 + .035 * a + .035 * b + .03 * wx * wy
    save('linen', np.stack([v * 226, v * 214, v * 194], -1), h, n / L, np.full((n, n), .92), size=512)
@tex
def velvet():       # neutral, tinted in material
    n = 1024; a = noise(n, 231, 2, 90, 1.7, sx=1.6); b = noise(n, 232, 200, None, 0); v = .82 + .07 * a + .035 * b
    save('velvet', np.repeat((v * 225)[..., None], 3, -1), .0004 * a + .00005 * b, n / 1., np.clip(.78 + .05 * a, 0, 1), size=512)
@tex
def mohair():
    n = 1024; a = noise(n, 241, 40, None, .5, sx=7); b = noise(n, 242, 3, 120, 1.4); v = .74 + .11 * a + .05 * b
    save('mohair', np.repeat((v * 225)[..., None], 3, -1), .0010 * a, n / .5, np.full((n, n), .95), size=1024)
@tex
def leather():
    n = N; L = .6; rng = np.random.default_rng(251); x, y = grid(n); p = rng.uniform(0, 1, (26000, 2)); w1 = .0018 * noise(n, 252, 20, 300, 1.2)
    d, i = cKDTree(p, boxsize=1.).query(np.stack([(x + w1) % 1, (y - w1) % 1], -1).reshape(-1, 2), k=2); e = ((d[:, 1] - d[:, 0]) * 160).reshape(n, n); peb = smooth(0, .8, e)
    cr = np.abs(noise(n, 253, 3, 130, 1.6)); cre = (1 - smooth(0, .06, cr)) * smooth(.0, 1.2, noise(n, 254, 2, 14, 1.5)); wear = noise(n, 255, 1, 50, 1.6)
    v = .80 + .05 * wear + .05 * peb + .10 * cre; save('leather', np.repeat((v * 225)[..., None], 3, -1), .00016 * peb - .0004 * cre, n / L, np.clip(.40 + .05 * wear + .12 * (1 - peb) + .06 * cre, .15, 1), size=1024)
@tex
def canvas():
    n = 1024; L = .3; k = 90; x, y = grid(n); h = .0004 * (np.sin(x * k * 2 * np.pi) * np.sin(y * k * 2 * np.pi)); v = 1 + .04 * np.sin(x * k * 2 * np.pi) * np.sin(y * k * 2 * np.pi) + .02 * noise(n, 261, 2, 40, 1.5)
    save('canvas', np.stack([v * 226, v * 206, v * 178], -1), h, n / L, np.full((n, n), .9), size=512)

# ---- outdoors --------------------------------------------------------------
@tex
def bark_oak():
    L = 1.6; n = N; w = noise(n, 271, 2, 40, 1.8); x, y = grid(n); rng = np.random.default_rng(272); p = rng.uniform(0, 1, (420, 2)); sc = np.array([1, .22])
    q = np.stack([(x + .012 * w) % 1, y], -1).reshape(-1, 2); d, i = cKDTree((p * sc) % sc, boxsize=sc).query((q * sc) % sc, k=2); e = (d[:, 1] - d[:, 0]).reshape(n, n) * 26; ridge = smooth(0, .75, e)
    v = noise(n, 273, 8, None, 1.2, sy=5); h = .018 * ridge + .0032 * v; t = .22 + .42 * ridge + .10 * v + .06 * noise(n, 274, 2, 40, 1.6)
    c = ramp(t, [(0, (30, 25, 20)), (.4, (74, 63, 52)), (.75, (112, 99, 84)), (1, (146, 134, 116))]); lich = smooth(1.0, 1.9, noise(n, 275, 2, 140, 1.4)) * ridge; c = lerp(c, np.array([128, 134, 104.]), lich * .5)
    save('bark_oak', c, h, n / L, np.full((n, n), .92), .35 + .65 * ridge, size=1024)
@tex
def bark_pine():
    L = 1.6; n = N; w = noise(n, 281, 3, 60, 1.6); x, y = grid(n); rng = np.random.default_rng(282); p = rng.uniform(0, 1, (300, 2)); sc = np.array([1, .5])
    q = np.stack([(x + .012 * w) % 1, (y + .010 * noise(n, 283, 3, 60, 1.6)) % 1], -1).reshape(-1, 2); d, i = cKDTree((p * sc) % sc, boxsize=sc).query((q * sc) % sc, k=2); e = (d[:, 1] - d[:, 0]).reshape(n, n) * 20; i = i[:, 0].reshape(n, n); ridge = smooth(0.02, .4, e)
    fl = noise(n, 284, 6, None, 1.5, sx=1.8); step = np.floor(fl * 2) / 2; h = .012 * ridge + .0022 * step + .0010 * fl; t = .3 + .32 * ridge + .10 * step + .09 * rng.normal(0, 1, 300)[i]
    c = ramp(t, [(0, (52, 33, 26)), (.35, (112, 74, 58)), (.65, (156, 110, 88)), (1, (190, 148, 122))]); save('bark_pine', c, h, n / L, np.full((n, n), .9), .4 + .6 * ridge, size=1024)
@tex
def lawn():
    L = 2.0; n = N; rng = np.random.default_rng(291); img = np.zeros((n, n, 3), np.float32); hh = np.zeros((n, n), np.float32); import cv2
    img[:] = (34, 42, 16); pad = 60; I = np.zeros((n + 2 * pad, n + 2 * pad, 3), np.float32); I[:] = (30, 38, 14); H = np.zeros(I.shape[:2], np.float32)
    big = noise(n, 292, 1, 20, 1.7)
    for k in range(90000):
        x0, y0 = rng.uniform(0, n, 2); a = rng.uniform(0, 6.28); l = rng.uniform(14, 34); z = k / 90000; b = big[int(y0), int(x0)]
        c = np.array([88, 112, 40.]) * (.55 + .6 * z) * rng.uniform(.8, 1.2) * (1 + .06 * b); c[0] *= rng.uniform(.85, 1.3)
        p1 = np.array([x0, y0]); p2 = p1 + l * np.array([np.cos(a), np.sin(a)])
        for ox in ((0, n) if x0 < pad else (0, -n) if x0 > n - pad else (0,)):
            for oy in ((0, n) if y0 < pad else (0, -n) if y0 > n - pad else (0,)):
                q1 = tuple(int(v * 8) for v in p1 + pad + (ox, oy)); q2 = tuple(int(v * 8) for v in p2 + pad + (ox, oy)); cv2.line(I, q1, q2, c.tolist(), 2, cv2.LINE_AA, 3); cv2.line(H, q1, q2, float(z), 2, cv2.LINE_AA, 3)
    img = I[pad:-pad, pad:-pad]; hh = H[pad:-pad, pad:-pad]; save('lawn', img, .012 * blur(hh, .8), n / L, np.full((n, n), .85), .4 + .6 * hh, size=1024)
@tex
def soil():
    L = 1.6; n = N; h = np.zeros((n, n), np.float32); c = ramp(.5 + .2 * noise(n, 301, 3, 200, 1.4) + .1 * noise(n, 302, 80, None, .2), [(0, (34, 25, 18)), (.5, (62, 47, 35)), (1, (92, 72, 54))]); rng = np.random.default_rng(303); x, y = grid(n)
    pal = np.array([(96, 66, 42), (74, 52, 36), (120, 82, 48), (52, 38, 28), (110, 94, 62)], float); w = .004 * noise(n, 305, 10, 200, 1.2)
    for lay in range(5):
        p = rng.uniform(0, 1, (900, 2)); d, i = cKDTree(p, boxsize=1.).query(np.stack([(x + w) % 1, (y - w) % 1], -1).reshape(-1, 2)); i = i.reshape(n, n); dx = (x - p[i, 0] + .5) % 1 - .5; dy = (y - p[i, 1] + .5) % 1 - .5; a = rng.uniform(0, 6.28, 900)[i]
        u, v = np.cos(a) * dx + np.sin(a) * dy, -np.sin(a) * dx + np.cos(a) * dy; q = np.sqrt((u / .013) ** 2 + (v / rng.uniform(.002, .005, 900)[i]) ** 2); m = 1 - smooth(.85, 1, q); c = lerp(c, pal[rng.integers(0, 5, 900)][i] * (1.1 - .4 * q.clip(0, 1))[..., None], m); h = np.where(m > .5, lay * .0015 + .003 * (1 - q.clip(0, 1) ** 2), h)
    save('soil', c, h + .002 * noise(n, 306, 6, 300, 1.4), n / L, np.full((n, n), .95), cavity(h, 6, 90), size=1024)
@tex
def gravel():
    L = 1.0; n = 1024; rng = np.random.default_rng(311); x, y = grid(n); p = rng.uniform(0, 1, (2600, 2)); w = .003 * noise(n, 312, 8, 100, 1.2); d, i = cKDTree(p, boxsize=1.).query(np.stack([(x + w) % 1, (y - w) % 1], -1).reshape(-1, 2), k=2); e = (d[:, 1] - d[:, 0]).reshape(n, n) * 52; i = i[:, 0].reshape(n, n); dm = smooth(0, .7, e)
    c = ramp(.5 + .22 * rng.normal(0, 1, 2600)[i], [(0, (120, 74, 60)), (.5, (166, 116, 96)), (1, (206, 176, 156))]) * (.35 + .65 * dm)[..., None]; save('gravel', c, .008 * dm, n / L, np.full((n, n), .85), .3 + .7 * dm, size=512)
@tex
def poolfloor():    # dark green-grey stone tile
    L = 2.4; n = 1024; x, y = grid(n); k = 4; fx, fy = (x * k) % 1, (y * k + .5 * (np.floor(x * k) % 2)) % 1; e = np.minimum(np.minimum(fx, 1 - fx), np.minimum(fy, 1 - fy)); g = 1 - smooth(.004, .012, e); a = noise(n, 321, 2, 90, 1.6)
    c = ramp(.5 + .16 * a, [(0, (58, 74, 62)), (1, (106, 122, 104))]); save('poolfloor', lerp(c, c * .55, g), -.002 * g, n / L, np.full((n, n), .5), size=512)
@tex
def rawmetal():
    n = 512; a = noise(n, 331, 2, 120, 1.4); save('rawmetal', None, .00008 * a, n / .5, np.clip(.42 + .07 * a, 0, 1))
@tex
def ceramic():      # speckled stoneware, neutral tint
    n = 1024; sp = smooth(2.2, 2.9, noise(n, 341, 80, 420, .2)); a = noise(n, 342, 2, 60, 1.6); v = .87 + .04 * a - .35 * sp
    save('ceramic', np.repeat((v * 235)[..., None], 3, -1), .0002 * a, n / .4, np.clip(.36 + .06 * a + .2 * sp, .1, 1), size=512)
@tex
def terracotta():
    n = 1024; a = noise(n, 351, 2, 90, 1.7); lime = smooth(.3, 1.3, noise(n, 352, 2, 60, 1.8) + .3 * noise(n, 353, 20, 300, 1.2))
    c = lerp(ramp(.5 + .15 * a, [(0, (150, 78, 50)), (1, (196, 118, 82))]), np.array([222, 204, 184.]), lime * .8); save('terracotta', c, .0006 * noise(n, 354, 10, 300, 1.4) + .0004 * lime, n / .8, np.full((n, n), .88), size=512)

if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    names = [k for k in REG if not want or k in want]
    with ProcessPoolExecutor(4) as ex:
        fs = {k: ex.submit(REG[k]) for k in names}
        for k, f in fs.items():
            try: f.result()
            except Exception as e: print('FAIL', k, repr(e))
