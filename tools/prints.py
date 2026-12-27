"""Book spines, book covers, artworks, newspaper, sky panorama."""
import sys
from texlib import *
from PIL import ImageDraw, ImageFont, ImageFilter
import subprocess, math
def fnt(fam, sz): return ImageFont.truetype(subprocess.check_output(['fc-match', '-f', '%{file}', fam]).decode(), sz)
F = ['FreeSerif:bold', 'FreeSerif', 'FreeSans:bold', 'Inter:bold', 'FreeSerif:italic']
T = 'Mountain,Waldhaus,The Quiet Garden,Architektur,Bauen in Holz,Der Steppenwolf,Sandstein,Letters,North,Collected Poems,Atlas,Glass & Light,A History of Rooms,Die Terrasse,Botanica,Farbe,Essays,Form,Winterreise,Modern Houses,The Oak,Stories,Neue Welt,Klang,Eight Centuries,Travels,Typografie,Kiefer,Plans & Sections,The Orchard,Le Jardin,Stein auf Stein,Summer,Interiors,Sea Charts,Lyrik,Licht,Brot,On Walking,Fugue,Paper,Das Haus am Wald,Herbarium,Still Life,Notes,Ferns'.split(',')
A = 'A. Lindt,M. Berger,H. Vogel,E. Sand,K. Rohe,J. Moor,L. Asch,R. Falk,T. Brandt,S. Weide,I. Holm,O. Kern'.split(',')
PAL = [(112, 34, 28), (134, 46, 34), (44, 58, 44), (34, 46, 40), (32, 40, 62), (62, 42, 30), (92, 62, 40), (150, 74, 42), (178, 150, 104), (206, 190, 156), (222, 212, 188), (188, 60, 40), (52, 50, 46), (70, 86, 66), (196, 160, 84), (120, 108, 88), (40, 74, 84), (160, 128, 92)]

def spines(size=(2048, 1024), n=64, rows=2):
    rng = np.random.default_rng(5); im = Image.new('RGB', size); d = ImageDraw.Draw(im); w, h = size[0] // n, size[1] // rows
    for r in range(rows):
        sets = [(k, rng.integers(5, 9)) for k in range(0, n, 9)]
        for i in range(n):
            c = np.array(PAL[rng.integers(0, len(PAL))]) * rng.uniform(.85, 1.12)
            old = rng.random() < .45; x = i * w; y = r * h; cc = tuple(int(v) for v in c.clip(0, 255)); d.rectangle([x, y, x + w - 1, y + h - 1], fill=cc); lum = c.mean()
            ink = (206, 172, 98) if lum < 105 else (48, 34, 28)
            if not old and lum < 105 and rng.random() < .5: ink = (232, 226, 210)
            if old:
                for yy in np.linspace(.08, .92, rng.integers(5, 8)): d.rectangle([x, y + int(yy * h), x + w, y + int(yy * h) + 2], fill=ink); d.rectangle([x, y + int(yy * h) + 5, x + w, y + int(yy * h) + 5], fill=ink)
                if rng.random() < .6: lc = tuple(int(v) for v in np.array(PAL[rng.integers(0, 6)]) * .7); d.rectangle([x, y + int(.2 * h), x + w, y + int(.36 * h)], fill=lc); ink = (214, 182, 108)
            elif rng.random() < .5: b = tuple(int(v) for v in np.array(PAL[rng.integers(0, len(PAL))])); a = rng.uniform(0, .7); d.rectangle([x, y + int(a * h), x + w, y + int((a + rng.uniform(.08, .3)) * h)], fill=b)
            t = Image.new('L', (int(h * .62), w)); td = ImageDraw.Draw(t); f = fnt(F[rng.integers(0, 5)], rng.integers(15, 23)); s = T[rng.integers(0, len(T))]; td.text((4, w // 2), s.upper() if rng.random() < .5 else s, font=f, fill=255, anchor='lm'); t = t.rotate(-90 if rng.random() < .8 else 90, expand=True); im.paste(ink, (x, y + int(.13 * h)), t)
            f2 = fnt('FreeSans', 9); t = Image.new('L', (int(h * .2), w)); ImageDraw.Draw(t).text((2, w // 2), A[rng.integers(0, 12)], font=f2, fill=230, anchor='lm'); im.paste(ink, (x, y + int(.76 * h)), t.rotate(-90, expand=True))
    a = np.asarray(im).astype(float); nz = np.asarray(Image.effect_noise(size, 26)).astype(float) - 128; nz2 = noise(size[0], 9, 2, 200, 1.4, m=size[1]); a = a + nz[..., None] * .22 + nz2[..., None] * 4
    u = ((np.arange(size[0]) + .5) / w) % 1; round_ = np.clip(.55 + .6 * np.sin(np.pi * u) ** .5, 0, 1.08); a *= round_[None, :, None]; save('books', a, q=90)
def covers():
    S = 1024; k = 4; im = Image.new('RGB', (S, S)); d = ImageDraw.Draw(im); rng = np.random.default_rng(8); s = S // k
    for i in range(16):
        x, y = i % k * s, i // k * s; c = tuple(PAL[rng.integers(0, len(PAL))]); d.rectangle([x, y, x + s, y + s], fill=c); b = tuple(PAL[(rng.integers(0, len(PAL)))])
        m = i % 4
        if m == 0: d.rectangle([x + 20, y + 70, x + s - 20, y + s - 30], fill=b); d.ellipse([x + 70, y + 100, x + 180, y + 210], fill=c)
        if m == 1: d.rectangle([x, y + s // 2, x + s, y + s], fill=b)
        if m == 2: [d.rectangle([x + 30 + j * 34, y + 90 + (j * 37) % 60, x + 52 + j * 34, y + s - 30], fill=b) for j in range(6)]
        ink = (236, 228, 208) if sum(c) < 330 else (40, 32, 28); d.text((x + s // 2, y + 34), T[(i * 7) % len(T)], font=fnt(F[i % 5], 26), fill=ink, anchor='mm')
    save('covers', np.asarray(im).astype(float), q=88)
def paper(a, seed, k=3): a = np.asarray(a).astype(float); return a + (noise(a.shape[1], seed, 4, None, .8, m=a.shape[0]) * k)[..., None]
def art():
    rng = np.random.default_rng(21)
    # 1 mid-century geometric composition
    im = Image.new('RGB', (1024, 1280), (226, 214, 188)); d = ImageDraw.Draw(im, 'RGBA')
    for (x0, y0, x1, y1, c) in ((140, 180, 560, 820, (58, 74, 52)), (430, 420, 880, 700, (186, 92, 46)), (250, 700, 700, 1100, (202, 160, 82)), (600, 160, 850, 470, (44, 40, 38)), (640, 830, 900, 1090, (120, 44, 34))): d.rounded_rectangle([x0, y0, x1, y1], 60, fill=c + (232,))
    d.ellipse([360, 330, 640, 610], fill=(232, 222, 200, 235)); d.arc([200, 260, 820, 1010], 200, 30, fill=(40, 34, 30, 255), width=7); d.line([(150, 1130), (890, 1130)], fill=(40, 34, 30, 255), width=5); save('art1', paper(im, 1, 4), q=88)
    # 2 colour field
    y = np.linspace(0, 1, 1280)[:, None] * np.ones((1, 1024)); w = noise(1024, 31, 1, 30, 1.7, m=1280) * .012; yy = y + w; x = np.linspace(0, 1, 1024)[None] + noise(1024, 32, 1, 30, 1.7, m=1280) * .010
    c = np.full((1280, 1024, 3), (134, 52, 32.)); ins = smooth(.05, .085, x) * smooth(.95, .915, x)
    for a, b, col in ((.06, .40, (206, 118, 48)), (.44, .56, (70, 32, 28)), (.60, .94, (176, 66, 36))): c = lerp(c, np.array(col, float), ins * smooth(a, a + .03, yy) * smooth(b, b - .03, yy))
    c *= (1 + .035 * noise(1024, 33, 2, 200, 1.4, m=1280))[..., None]; save('art2', c, q=88)
    # 3 fern botanical plate from the real frond card
    im = Image.new('RGB', (1024, 1280), (232, 222, 200)); f = Image.open(OUT + '/fern_c.webp').resize((520, 1040)); g = np.asarray(f.convert('RGBA')).astype(float); g[..., :3] = g[..., :3] * .55 + 10; f = Image.fromarray(g.astype(np.uint8)).rotate(-7, expand=True, resample=Image.BICUBIC); im.paste(f, (180, 60), f); d = ImageDraw.Draw(im); d.text((512, 1190), 'Dryopteris filix-mas', font=fnt('FreeSerif:italic', 40), fill=(70, 56, 44), anchor='mm'); d.text((512, 1236), 'TAFEL XII', font=fnt('FreeSerif', 22), fill=(90, 76, 60), anchor='mm'); save('art3', paper(im, 3, 3), q=88)
    # 4 tall abstract landscape for the double-height studio
    H, Wd = 1536, 1024; y = np.linspace(0, 1, H)[:, None] * np.ones((1, Wd)); c = np.full((H, Wd, 3), (214, 200, 168.)); lv = [(.30, (190, 164, 112)), (.40, (150, 128, 72)), (.50, (92, 100, 60)), (.62, (58, 74, 52)), (.72, (142, 76, 42)), (.84, (72, 44, 34)), (.93, (38, 34, 32))]
    for i, (a, col) in enumerate(lv): e = a + .035 * noise(Wd, 50 + i, 1, 12, 2.2, m=H)[H // 2][None] + .004 * noise(Wd, 60 + i, 6, 200, 1.2, m=H); c = lerp(c, np.array(col, float), smooth(0, .004, y - e))
    c = lerp(c, np.array([206, 112, 50.]), (np.hypot(np.linspace(0, 1, Wd)[None] - .66, (y - .17) * 1.5) < .085).astype(float)); c *= (1 + .05 * noise(Wd, 71, 3, 300, 1.0, sx=6, m=H) + .02 * noise(Wd, 72, 60, None, .2, m=H))[..., None]; save('art4', c, .0004 * noise(1024, 73, 3, 300, 1.0, sx=6, m=H), 600, q=88)
    # 5 architect's elevation of this very house
    im = Image.new('RGB', (1536, 1024), (228, 218, 194)); d = ImageDraw.Draw(im); I = (58, 46, 38); s = 54; ox, oy = 120, 700; X = lambda v: ox + v * s; Z = lambda v: oy - v * s
    def R(x0, z0, x1, z1, **k): d.rectangle([X(x0), Z(z1), X(x1), Z(z0)], outline=I, width=2, **k)
    R(-.9, 5.5, 23.4, 5.87, fill=(120, 104, 88)); R(0, 0, .5, 5.5, fill=(188, 128, 104)); R(14.1, -1.2, 22.5, 2.9, fill=(196, 138, 112)); R(14.1, 2.9, 22.5, 5.5, fill=(108, 88, 76)); R(15, -1.2, 21, 1, fill=(70, 60, 54)); R(16.4, 3.6, 20.6, 5); R(18, 3.6, 19.2, 5); R(10.9, 0, 12, 2.1, fill=(204, 138, 74))
    for x in (3.6, 7.1, 10.6, 14.1): R(x - .08, 0, x + .08, 5.5, fill=I)
    d.rectangle([X(.5), Z(2.9), X(10.6), Z(2.7)], fill=I); [d.line([X(x), Z(3.9), X(x), Z(2.9)], fill=I, width=1) for x in np.arange(.5, 10.6, .14)]; d.line([X(.5), Z(3.9), X(10.6), Z(3.9)], fill=I, width=3); [d.line([X(x), Z(0), X(x), Z(5.5)], fill=I, width=1) for x in (2.6, 5.8, 9.3, 12, 13)]; d.line([20, Z(-.05), X(14.1), Z(-.05)], fill=I, width=3); d.line([X(14.1), Z(-1.2), 1500, Z(-1.2)], fill=I, width=3)
    for cx, r in ((-0.6, 90), (24.4, 120), (4, 60)): [d.arc([X(cx) - r * q, Z(6.2) - r * q, X(cx) + r * q, Z(6.2) + r * q], a, a + 120, fill=(122, 126, 92), width=2) for q, a in ((1, 0), (.8, 90), (.9, 200), (.6, 300), (.4, 40))]; d.line([X(cx), Z(6), X(cx), Z(-.2)], fill=(110, 90, 72), width=5)
    d.text((120, 880), 'HAUS AM WALD  ·  ANSICHT STRASSE  1:50', font=fnt('Inter', 24), fill=I); d.text((120, 916), '1959', font=fnt('Inter', 20), fill=I); save('art5', paper(im, 5, 3), q=88)
    # newspaper
    im = Image.new('RGB', (1024, 1024), (222, 214, 198)); d = ImageDraw.Draw(im); d.text((512, 90), 'Der Sonntag', font=fnt('FreeSerif:bold', 120), fill=(30, 28, 26), anchor='mm'); d.line([40, 170, 984, 170], fill=(40, 38, 34), width=4); r = np.random.default_rng(4); d.rectangle([400, 210, 984, 600], fill=(120, 114, 104)); d.ellipse([520, 260, 860, 600], fill=(74, 70, 64)); d.rectangle([400, 520, 984, 600], fill=(48, 46, 42))
    for cx in (40, 280, 520, 760):
        yy = 210 if cx < 400 else 640
        while yy < 980: d.line([cx, yy, cx + (220 if r.random() < .85 else r.integers(60, 200)), yy], fill=(96, 92, 84), width=5); yy += 13
    save('news', paper(im, 6, 3), q=88)
def sky():
    """Equirect sky: soft broken cloud, bright near the horizon. rows top=zenith."""
    W, H = 4096, 2048; el = (np.arange(H)[:, None] + .5) / H; up = np.clip(1 - 2 * el, 0, 1) * np.ones((1, W)); base = ramp(np.sin(up * np.pi / 2) ** .7, [(0, (246, 238, 226)), (.25, (222, 226, 230)), (.6, (164, 186, 212)), (1, (112, 146, 188))])
    # clouds on a dome plane, sampled in polar coords so they do not pinch
    n = 2048; big = noise(n, 41, 2, None, 2.1); det = noise(n, 42, 8, None, 1.5); az = (np.arange(W)[None] + .5) / W * 2 * np.pi; e = np.maximum(np.sin(up * np.pi / 2), .02); r = np.cos(up * np.pi / 2) / (e + .16) * 330
    den = samp(big + .28 * det, r * np.sin(az) + 700, r * np.cos(az) + 700); lit = samp(blur(big, 14) + .2 * det, r * np.sin(az) + 712, r * np.cos(az) + 716); m = smooth(-.55, 1.15, den); shade = np.clip(.80 + .16 * (den - lit) + .10 * (1 - m), .55, 1.05); cl = np.stack([255 * shade, 249 * shade, 241 * shade], -1); c = lerp(base, cl, m * .88 * smooth(0, .12, up)); c = np.where(el[..., None] > .5, np.array([92, 94, 78.]), c); save('sky', c, q=90)
if __name__ == '__main__':
    for f in (spines, covers, art, sky):
        if len(sys.argv) < 2 or f.__name__ in sys.argv[1:]: f()
