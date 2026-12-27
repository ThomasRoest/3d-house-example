"""Tileable noise + PBR texture helpers (numpy). Everything wraps on both axes."""
import numpy as np, os
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'tex')
os.makedirs(OUT, exist_ok=True)

def noise(n, seed, lo=1.0, hi=None, beta=1.8, sx=1.0, sy=1.0, m=None):
    """Band-limited 1/f^beta noise, unit std. sx,sy >1 stretch the features along x / y."""
    m = m or n
    rng = np.random.default_rng(seed)
    fy = np.fft.fftfreq(m)[:, None] * m * sy
    fx = np.fft.rfftfreq(n)[None, :] * n * sx
    f = np.sqrt(fx * fx + fy * fy)
    amp = np.where(f >= lo, 1.0 / np.maximum(f, 1e-6) ** (beta / 2 + .5), 0)
    if hi: amp = amp * np.exp(-(f / hi) ** 2)
    ph = rng.uniform(0, 2 * np.pi, f.shape)
    a = np.fft.irfft2(amp * np.exp(1j * ph), s=(m, n))
    a -= a.mean()
    return (a / (a.std() + 1e-12)).astype(np.float32)

def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def ramp(t, stops):
    t = np.clip(t, 0, 1); xs = [s[0] for s in stops]
    c = np.array([s[1] for s in stops], float)
    return np.stack([np.interp(t, xs, c[:, i]) for i in range(3)], -1)

def lerp(a, b, t):
    if np.ndim(t) == 2: t = t[..., None]
    return a + (b - a) * t

def samp(f, y, x):
    return ndi.map_coordinates(f, [y, x], order=1, mode='grid-wrap')

def blur(a, s):
    if a.ndim == 3: return np.stack([ndi.gaussian_filter(a[..., i], s, mode='wrap') for i in range(3)], -1)
    return ndi.gaussian_filter(a, s, mode='wrap')

def normal(h, px_per_m, strength=1.0):
    """height in metres -> OpenGL tangent normal (+Y up in image space)."""
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * .5 * px_per_m * strength
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * .5 * px_per_m * strength
    n = np.stack([-dx, dy, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n

def cavity(h, s, k):
    """cheap AO from height: how far below the local mean."""
    return np.clip(1 - np.maximum(blur(h, s) - h, 0) * k, 0, 1)

def u8(a): return (np.clip(a, 0, 1) * 255 + np.random.default_rng(1).uniform(0, 1, a.shape)).clip(0, 255).astype(np.uint8)

def save(name, col=None, h=None, ppm=512, rough=None, ao=None, nstr=1.0, metal=None, q=88, size=None):
    def wr(a, suf, qq):
        im = Image.fromarray(u8(a))
        if size: im = im.resize((size, size), Image.LANCZOS)
        im.save(f'{OUT}/{name}_{suf}.webp', quality=qq, method=5)
    if col is not None: wr(np.clip(col, 0, 255) / 255, 'c', q)
    if h is not None: wr(normal(h.astype(np.float32), ppm, nstr) * .5 + .5, 'n', 90)
    if rough is not None:
        ao = np.ones_like(rough) if ao is None else ao
        wr(np.stack([ao, rough, np.zeros_like(rough) if metal is None else metal], -1), 'r', 82)
    print('tex', name, flush=True)

def grid(n, m=None):
    m = m or n
    return np.meshgrid((np.arange(m) + .5) / m, (np.arange(n) + .5) / n)  # x,y in 0..1  (y rows)

class Wood:
    """Plain-sawn board simulation. x along grain, y across, both metres. pid = per-pixel board index."""
    def __init__(s, seed, n=2048, L=4.0):
        s.n, s.L = n, L
        s.rng = np.random.default_rng(seed)
        s.a1 = noise(n, seed + 1, 1, 5, 2.4, sx=1.0, sy=.6)
        s.warp = noise(n, seed + 2, 2, 60, 2.0, sx=3.0, sy=1.0)
        s.streak = noise(n, seed + 3, 8, None, .6, sx=60, sy=1.0)
        s.fine = noise(n, seed + 4, 60, None, 0.0, sx=26, sy=1.0)
        s.pore = noise(n, seed + 5, 120, None, -.4, sx=14, sy=1.0)
        s.blotch = noise(n, seed + 6, 1, 20, 1.6, sx=2.5)
        s.fig = noise(n, seed + 7, 6, 60, .8, sx=.5, sy=4)
    def boards(s, x, y, pid, npid, rings=170, arch=.05, depth=(.012, .10), contrast=1.0, knots=0):
        r = s.rng
        oy, ox = r.uniform(0, s.n, npid)[pid], r.uniform(0, s.n, npid)[pid]
        k = s.n / s.L
        yy, xx = y * k + oy, x * k + ox
        y0 = r.normal(0, .05, npid)[pid]; d = r.uniform(*depth, npid)[pid]
        # one slow curve per board: sample noise on a fixed row so the arches run along the grain
        slow = samp(s.a1, oy, xx)
        w = samp(s.warp, yy, xx)
        hh = d + arch * slow
        rad = np.sqrt((y - y0 + .0035 * w) ** 2 + hh ** 2) + .0018 * w
        ring = rad * rings * r.uniform(.8, 1.25, npid)[pid]
        fr = ring - np.floor(ring)
        late = smooth(.35, .92, fr) * (1 - smooth(.94, 1.0, fr))
        kn = 0
        t = .42 * late + .16 * samp(s.streak, yy, xx) + .09 * samp(s.fine, yy, xx) + .13 * samp(s.blotch, yy, xx) + .25
        pores = smooth(1.35, 2.4, samp(s.pore, yy, xx))
        fig = samp(s.fig, yy, xx)
        t = .5 + (t - .5) * contrast
        return dict(t=t, late=late, pores=pores, fig=fig, tone=r.normal(0, 1, npid)[pid], hue=r.normal(0, 1, npid)[pid])

def warm(rng, n, s):
    """per-element warm/cool shift + brightness, no green/magenta drift"""
    a, b = rng.normal(0, s, n), rng.normal(0, s, n)
    return np.stack([1 + a + b, 1 + .25 * a + b * .9, 1 - a + b * .8], -1)
