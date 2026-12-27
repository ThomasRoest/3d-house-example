"""python sounds.py  -- synthesises every sound of the house -> assets/snd/*.mp3 + index.json. No recordings are used."""
import os, json, subprocess, numpy as np
from scipy.signal import butter, sosfilt, fftconvolve, lfilter
SR = 44100; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'snd'); os.makedirs(OUT, exist_ok=True)
db = lambda x: 10 ** (x / 20)
def bp(x, lo, hi, n=2): return sosfilt(butter(n, [lo, hi], 'bandpass', fs=SR, output='sos'), x)
def lp(x, f, n=2): return sosfilt(butter(n, f, 'lowpass', fs=SR, output='sos'), x)
def hp(x, f, n=2): return sosfilt(butter(n, f, 'highpass', fs=SR, output='sos'), x)
def lufs(x):
    """gated loudness of a mono signal (ITU-R BS.1770)"""
    from scipy.signal import resample_poly
    y = resample_poly(x, 160, 147); y = lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585], y); y = lfilter([1, -2, 1], [1, -1.99004745483398, .99007225036621], y)
    n, h = 19200, 4800; e = np.array([np.mean(y[i:i + n] ** 2) for i in range(0, max(1, len(y) - n), h)]) + 1e-14; l = -.691 + 10 * np.log10(e); g = e[l > -70]
    if not len(g): return -99.
    r = -.691 + 10 * np.log10(g.mean()) - 10; g = e[(l > -70) & (l > r)]; return -.691 + 10 * np.log10(g.mean())
def slow(T, lo, hi, r, k=24):
    """smooth random curve, roughly unit variance, made of periods between lo and hi seconds"""
    t = np.arange(int(T * SR / 64) + 2) * 64 / SR; y = sum(np.sin(2 * np.pi * t / p + r.uniform(0, 7)) for p in np.exp(r.uniform(np.log(lo), np.log(hi), k))) / np.sqrt(k / 2); return np.interp(np.arange(int(T * SR)) / SR, t, y)
def scatter(n, at, amp, bank, r):
    out = np.zeros(n + 8192)
    for i, a, j in zip(at, amp, r.integers(0, len(bank), len(at))): g = bank[j]; out[i:i + len(g)] += g * a
    return out[:n]
def tail(T, d, lo, hi, r): t = np.arange(int(T * SR)) / SR; return bp(r.normal(size=len(t)) * np.exp(-t * 6.9 / d), lo, hi)
def modes(f, d, a, n, r): t = np.arange(n) / SR; return sum(A * np.sin(2 * np.pi * F * t + r.uniform(0, 6.3)) * np.exp(-t / D) for F, D, A in zip(f, d, a))
def fade(x, a=.002, b=.01): x = x.copy(); i, j = int(a * SR), int(b * SR); x[:i] *= np.linspace(0, 1, i); x[-j:] *= np.linspace(1, 0, j); return x

# ---------------------------------------------------------------- foliage: thousands of separate leaf contacts, thick in a gust, a few ticks in a lull
def leaves(T, seed, lo, hi, top):
    r = np.random.default_rng(seed); n = int(T * SR); g = np.clip(slow(T, 7, 26, r) * .42 + .30, 0, 1) ** 1.5; fl = np.clip(1 + .35 * slow(T, .35, 1.6, r), .2, 2); env = .05 + .95 * g * fl
    bank = []
    for _ in range(160):
        m = int(.012 * SR); f = np.exp(r.uniform(np.log(lo), np.log(hi), 3)); q = modes(f, r.uniform(.0007, .0032, 3), r.uniform(.3, 1, 3), m, r); k = int(.0006 * SR); q[:k] *= np.linspace(0, 1, k); bank.append(q)
    rate = 8 + .55 * top * env ** 1.35; cum = np.cumsum(rate) / SR; N = int(cum[-1]); at = np.searchsorted(cum, np.sort(r.uniform(0, cum[-1], N))); at = np.minimum(at, n - 1); amp = np.exp(r.normal(0, .65, N)) * env[at] ** .3
    x = scatter(n, at, amp, bank, r); x = .45 * x + 1.1 * fftconvolve(x, tail(.12, .09, 900, 6500, r))[:n] * .12       # the crown itself blurs the ticks
    body = bp(r.normal(size=n), 260, 1500, 1) * env ** 2.6; return lp(x / x.std() + .12 * body / body.std(), 7500, 1)

# ---------------------------------------------------------------- birds
def tone(f, a, harm=(1, .035, .012), vib=0, r=None):
    f = np.asarray(f, float); ph = 2 * np.pi * np.cumsum(f) / SR; return sum(h * np.sin((k + 1) * ph) for k, h in enumerate(harm)) * a
def bell(n, a=.18, b=.45):
    t = np.linspace(0, 1, n); return np.clip(t / a, 0, 1) ** .8 * np.clip((1 - t) / b, 0, 1) ** 1.3 if a else t
def gl(p, n): x = np.linspace(0, 1, len(p)); t = np.linspace(0, 1, n); q = np.interp(t, x, np.log(p)); k = max(3, n // 9); w = np.hanning(k); return np.exp(np.convolve(np.pad(q, k, 'edge'), w / w.sum(), 'same')[k:-k])
def seq(items):
    """items: (start, samples)"""
    n = max(int(s * SR) + len(x) for s, x in items); o = np.zeros(n)
    for s, x in items: i = int(s * SR); o[i:i + len(x)] += x
    return o
def note(p, d, amp, harm=(1, .035, .012), a=.15, b=.4): n = int(d * SR); return tone(gl(p, n), amp * bell(n, a, b), harm)
def tit(r):
    k = r.uniform(.94, 1.06); m = r.integers(4, 7); dt = r.uniform(.36, .42); it = []
    for i in range(m): v = .75 + .25 * min(1, i / 2); it += [(i * dt, note([5150 * k, 5050 * k, 4950 * k], .10, .75 * v)), (i * dt + .15, note([3950 * k, 3780 * k, 3740 * k], .15, 1. * v))]
    return seq(it)
def chaffinch(r):
    k = r.uniform(.93, 1.05); it = []; t = 0; f = 5400 * k; g = .165
    for i in range(r.integers(10, 13)): d = .075 + .01 * r.random(); it.append((t, note([f * 1.12, f, f * .74], d, .45 + .05 * i, a=.1))); t += g; g *= .945; f *= .955
    it += [(t + .02, note([2700 * k, 4300 * k, 3900 * k], .09, .9)), (t + .13, note([4700 * k, 3000 * k, 2500 * k], .16, 1.)), (t + .31, note([2900 * k, 3900 * k], .10, .6))]; return seq(it)
def blackbird(r):
    it = []; t = 0; base = r.uniform(1750, 2050); sc = np.array([1, 9 / 8, 5 / 4, 4 / 3, 3 / 2, 1.19])
    for i in range(r.integers(4, 7)):
        d = r.uniform(.13, .34); a, b = base * r.choice(sc, 2); n = int(d * SR); q = [a, a * r.uniform(.98, 1.02), b, b * r.uniform(.93, 1.05)] if r.random() < .55 else [a * .96, a, a * r.uniform(.97, 1.03)]; f = gl(q, n) * (1 + .010 * np.sin(2 * np.pi * r.uniform(16, 26) * np.arange(n) / SR)); it.append((t, tone(f, r.uniform(.7, 1) * bell(n, .16, .35), (1, .10, .03)))); t += d + r.uniform(.02, .09)
    for i in range(r.integers(5, 10)): d = r.uniform(.03, .06); f = r.uniform(4200, 6400); it.append((t, note([f, f * r.uniform(.75, 1.3)], d, r.uniform(.07, .17)))); t += d + r.uniform(.01, .035)
    return seq(it)
def robin(r):
    it = []; t = 0
    for i in range(r.integers(2, 4)): d = r.uniform(.12, .26); f = r.uniform(5600, 6900); it.append((t, note([f, f * r.uniform(.94, 1.03)], d, r.uniform(.3, .5)))); t += d + r.uniform(.03, .1)
    for g in range(r.integers(2, 4)):
        f = r.uniform(3300, 4800); s = r.uniform(.90, .97); d = r.uniform(.045, .075); z = r.uniform(.7, 1.35)
        for i in range(r.integers(4, 9)): it.append((t, note([f, f * z], d, r.uniform(.5, .85)))); f *= s; t += d * 1.12
        t += r.uniform(.05, .16)
    return seq(it)
def pigeon(r):
    it = []; t = 0; f0 = r.uniform(455, 490)
    for rep in range(r.integers(2, 4)):
        for d, a, p, gap in ((.30, .55, 1., .06), (.62, 1., 1.07, .10), (.52, .8, 1.02, .24), (.26, .55, 1.03, .05), (.36, .6, .98, .32)):
            n = int(d * SR); f = gl([f0 * p * .96, f0 * p, f0 * p * .97], n); e = bell(n, .25, .4); it.append((t, tone(f, a * e, (1, .16, .05, .01)) + bp(r.normal(size=n), 380, 900) * e * a * .10)); t += d + gap
    return seq(it)
def owl(r):
    def hoo(d, f, a, trem=0): n = int(d * SR); q = np.arange(n) / SR; return tone(gl([f * .97, f, f * .955], n), a * bell(n, .22, .4) * (1 - trem * (.5 + .5 * np.sin(2 * np.pi * 13.5 * q)) * np.clip(1 - q / d * .8, 0, 1)), (1, .05, .02))
    f = r.uniform(735, 790); g = r.uniform(2.6, 3.4); return seq([(0, hoo(.75, f, .9)), (g, hoo(.10, f * .97, .4)), (g + .62, hoo(.95, f * 1.01, 1., .55))])
def woods(x, r, wet=.5, d=1.0, top=6500):
    """a little of the wood around the bird: scattered, darker reflections"""
    x = np.r_[x, np.zeros(int(1.1 * SR))]; ir = np.r_[np.zeros(int(.018 * SR)), tail(1.1, d, 500, 3800, r)]; ir /= np.sqrt((ir ** 2).sum()); y = lp(x, top, 1) + wet * db(-6) * fftconvolve(x, ir)[:len(x)]; return y / np.abs(y).max()

# ---------------------------------------------------------------- night
def crickets(T, seed):
    r = np.random.default_rng(seed); n = int(T * SR); o = np.zeros(n)
    for j in range(5):
        f = r.uniform(4150, 4900); per = r.uniform(.34, .52); lev = [1, .55, .35, .25, .2][j]; m = int(.017 * SR); sing = np.clip(slow(T, 5, 17, r) * .8 + .75, 0, 1); x = np.zeros(n); t = r.uniform(0, per)
        while t < T - .3:
            for i in range(3 + (r.random() < .3)): s = int((t + i * .034) * SR); q = np.arange(m) / SR; x[s:s + m] += np.sin(2 * np.pi * f * (q - .9 * q * q)) * np.hanning(m) * (.6 + .2 * i) * sing[s]
            t += per * r.uniform(.94, 1.07)
        o += lev * (x + .5 * fftconvolve(x, tail(.3, .25, 2500, 6000, r))[:n] * .05)
    return lp(o, 5200, 1)

# ---------------------------------------------------------------- fire: mostly quiet embers, small soft ticks in clusters, a pop now and then
def fire(T, seed):
    r = np.random.default_rng(seed); n = int(T * SR); act = np.clip(slow(T, 2.5, 11, r) * .45 + .5, .08, 1.2)
    def bank(k, lo, hi, d0, d1, m): 
        o = []
        for _ in range(k): f = np.exp(r.uniform(np.log(lo), np.log(hi), 5)); L = int(m * SR); q = modes(f, r.uniform(d0, d1, 5), 1 / np.arange(1, 6) ** .5, L, r) + r.normal(size=L) * np.exp(-np.arange(L) / SR / .0007) * .5; a = int(.0004 * SR); q[:a] *= np.linspace(0, 1, a); o.append(q / np.abs(q).max())
        return o
    def events(rate, clump):
        c = np.cumsum(rate * act) / SR; t = np.searchsorted(c, np.sort(r.uniform(0, c[-1], int(c[-1])))); return np.sort(np.concatenate([np.clip(t0 + np.r_[0, np.cumsum(r.exponential(.028, r.poisson(clump)))] * SR, 0, n - 1) for t0 in t]).astype(int))
    a = events(2.2, 2.2); tick = scatter(n, a, np.minimum(np.exp(r.normal(-1.2, .75, len(a))), 1.1), bank(90, 1300, 5200, .0008, .003, .02), r)
    b = events(.28, .5); snap = scatter(n, b, np.minimum(np.exp(r.normal(-.75, .4, len(b))), .9), bank(40, 520, 2400, .003, .010, .06), r)
    c = events(.05, 0); pop = scatter(n, c, r.uniform(.5, .9, len(c)), bank(12, 130, 520, .012, .03, .14), r)
    fl = lp(r.normal(size=n), 190, 2); fl = hp(fl / fl.std(), 45, 1) * np.clip(.55 + .30 * slow(T, .09, .45, r, 40) + .2 * slow(T, 1.5, 6, r), .05, 2) ** 1.4
    x = tick * .55 + snap * .75 + pop * .5; box = tail(.10, .07, 250, 3200, r); box /= np.sqrt((box ** 2).sum()); x = .6 * lp(x, 5200, 1) + .55 * fftconvolve(x, box)[:n]; x = lp(x, 4200, 1); return np.tanh(x / .16) * .16 + .016 * fl      # rounded off: embers, not firecrackers

# ---------------------------------------------------------------- still water: a lap against the stone, with a few round bubbles in it
def pool(T, seed):
    r = np.random.default_rng(seed); n = int(T * SR); x = np.zeros(n + SR); t = .3
    while t < T - 1.5:
        s = r.uniform(.35, 1); d = r.uniform(.5, 1.1); m = int(d * SR); q = np.linspace(0, 1, m); w = bp(r.normal(size=m), 320, 1300, 1) * np.sin(np.pi * q ** .6) ** 2 * (1 + .5 * np.sin(2 * np.pi * (r.uniform(5, 9) * q + r.random()))); i = int(t * SR); x[i:i + m] += w * s * .09
        for _ in range(r.poisson(3.5 * s)):
            k = i + int(r.uniform(.1, .9) * m); L = int(.12 * SR); z = np.arange(L) / SR; f = np.exp(r.uniform(np.log(420), np.log(1250))); D = 9 / f; x[k:k + L] += np.sin(2 * np.pi * f * z * (1 + 1.1 * z)) * np.exp(-z / D) * (1 - np.exp(-z / .0015)) * r.uniform(.08, .5) * s
        t += r.uniform(.8, 3.1)
    return np.tanh(lp(x[:n], 3200, 1) / .14) * .14

# ---------------------------------------------------------------- footsteps (soft soles) and small things
def step(kind, r):
    n = int(.36 * SR); t = np.arange(n) / SR; o = np.zeros(n); toe = r.uniform(.075, .105)
    def hit(at, k):
        i = int(at * SR); m = n - i; q = np.arange(m) / SR; N = r.normal(size=m); e = lambda a, d: (1 - np.exp(-q / a)) * np.exp(-q / d); w = r.uniform(.94, 1.06)
        if kind in ('wood', 'stair', 'deck'):
            f = {'wood': (92, 148, 236, 371, 590), 'stair': (118, 196, 322, 505, 810), 'deck': (84, 131, 262, 420, 700)}[kind]; d = {'wood': (.040, .032, .022, .012, .007), 'stair': (.055, .050, .034, .018, .009), 'deck': (.05, .036, .022, .012, .006)}[kind]
            y = modes(np.array(f) * w, d, (.34, .55, .50, .30, .17), m, r) * (1 - np.exp(-q / .0025)) + bp(N, 350, 1900, 1) * e(.001, .008) * .34
        elif kind == 'stone': y = modes(np.array((105, 178)) * w, (.018, .012), (.30, .24), m, r) * (1 - np.exp(-q / .002)) + bp(N, 700, 2600, 1) * e(.0007, .006) * .42 + bp(N, 1800, 5000, 1) * e(.004, .028) * .035
        elif kind == 'carpet': y = lp(N, 170, 2) * e(.006, .032) * 3.0 + bp(N, 700, 2600, 1) * e(.012, .035) * .10
        else: y = lp(N, 210, 2) * e(.005, .028) * 1.6 + bp(N, 900, 4200, 1) * e(.010, .040) * .16 * (1 + .6 * np.sin(q * 2 * np.pi * r.uniform(24, 45)))
        o[i:] += y * k
    hit(.004, 1.); hit(toe, r.uniform(.34, .5))
    if kind == 'grass': g = [modes(np.exp(r.uniform(np.log(1500), np.log(5000), 2)), (.001, .002), (1, .6), 500, r) for _ in range(20)]; o += scatter(n, (np.abs(r.normal(.06, .05, 40)) * SR).astype(int), r.uniform(.01, .05, 40), g, r)
    return fade(lp(o, 5200, 1), .001, .06)
def metal(f, d, a, n, r): return modes(f, d, a, n, r) + r.normal(size=n) * np.exp(-np.arange(n) / SR / .0009) * .35
def latch(r): n = int(.22 * SR); k = r.uniform(.97, 1.03); a = lp(metal(np.array((820, 1730, 2950)) * k, (.007, .005, .004), (1, .6, .35), n, r), 3800, 1); b = np.zeros(n); i = int(.075 * SR); b[i:] = lp(metal(np.array((610, 1420, 2500)) * k, (.009, .006, .004), (1, .55, .3), n - i, r), 3300, 1); return a * .5 + b * .8
def hinge(r):
    """stick-slip of a heavy, oiled hinge: barely a creak"""
    T = .95; n = int(T * SR); q = np.linspace(0, 1, n); f = 58 + 34 * np.sin(np.pi * q) + 6 * np.interp(q, np.linspace(0, 1, 14), r.normal(size=14)); ph = np.cumsum(f) / SR; p = np.r_[0, np.diff(np.floor(ph))]; ir = modes((310, 540, 905, 1380), (.010, .008, .005, .003), (1, .7, .35, .15), 1800, r); y = fftconvolve(p * (.6 + .4 * r.random(n)), ir)[:n]; return y * np.sin(np.pi * q ** .8) ** 2
def opening(r): return fade(seq([(0, latch(r) * .55), (.16, hinge(r) * .07), (.12, lp(r.normal(size=int(.8 * SR)), 240, 2) * np.hanning(int(.8 * SR)) * .35)]), .001, .08)
def closing(r): n = int(.5 * SR); q = np.arange(n) / SR; th = modes((62, 97, 154, 248), (.07, .055, .035, .02), (1, .9, .5, .25), n, r) * (1 - np.exp(-q / .004)) + lp(r.normal(size=n), 420, 2) * np.exp(-q / .018) * 1.1; return fade(seq([(0, th * .75), (.035, latch(r) * .30)]), .001, .08)
def switch(r): n = int(.09 * SR); a = lp(metal((1150, 2300, 3600), (.004, .003, .002), (1, .7, .4), n, r), 4200, 1); return fade(seq([(0, a * .8), (.022, a * .35)]), .0005, .02)

def mp3(x, name, rate):
    p = np.clip(x, -1, 1); subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'libmp3lame', '-b:a', f'{rate}k', f'{OUT}/{name}.mp3'], input=p.astype('<f4').tobytes(), check=True)
def loop(name, x, rate, level=-30):
    x = hp(x, 40, 1); x = x * db(level - lufs(x)); pk = np.abs(x).max(); print(f'{name:9s} loop {len(x) / SR:5.1f}s  {lufs(x):6.1f} LUFS  peak {20 * np.log10(pk):6.1f} dB', flush=True); assert pk < 1; mp3(x, name, rate)
def sprite(name, sets, rate, idx):
    parts = []; t = .1
    for k, L in sets.items():
        pk = max(np.abs(x).max() for x in L); idx[k] = []
        for x in L: idx[k].append([name, round(t, 4), round(len(x) / SR, 4)]); parts.append((t, x / pk * .7)); t += len(x) / SR + .15
    mp3(np.r_[seq(parts), np.zeros(SR // 4)], name, rate); print(f'{name:9s} {sum(map(len, sets.values()))} sounds {t:.1f}s', flush=True)
if __name__ == '__main__':
    R = lambda s: np.random.default_rng(s); idx = {}
    loop('leaves1', leaves(47, 11, 1300, 5600, 950), 72); loop('leaves2', leaves(59, 23, 1700, 7000, 1250), 72); loop('crickets', crickets(37, 5), 72); loop('fire', fire(53, 8), 96); loop('pool', pool(41, 3), 56)
    B = {}; [B.__setitem__(k, [woods(f(q), q, w, d, top) for q in (R(100 * j + i) for i in range(m))]) for j, (k, f, m, w, d, top) in enumerate((('tit', tit, 3, .5, .9, 6500), ('chaffinch', chaffinch, 3, .5, .9, 6500), ('blackbird', blackbird, 7, .6, 1.0, 6000), ('robin', robin, 5, .55, .9, 6500), ('pigeon', pigeon, 2, .8, 1.0, 3000), ('owl', owl, 2, 1.0, 1.1, 2500)))]; sprite('birds', B, 72, idx)
    F = {k: [step(k, R(900 + 31 * j + i)) for i in range(7)] for j, k in enumerate(('wood', 'stair', 'deck', 'stone', 'carpet', 'grass'))}; F['open'] = [opening(R(5))]; F['close'] = [closing(R(6))]; F['switch'] = [switch(R(7))]; sprite('foley', F, 112, idx)
    json.dump(idx, open(f'{OUT}/index.json', 'w'), separators=(',', ':'))
