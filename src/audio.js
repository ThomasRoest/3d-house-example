// The soundscape. Every sound is synthesised by tools/sounds.py; this file decides what is heard, from where and through which openings.
// Coordinates are plan metres: x along the street, y towards the garden, z up.

// Openings between zones: [zone, zone, x, y, z, extra metres it costs a sound to squeeze through]
const OPENINGS = [
  ['living', 'studio', 4.45, 6.88, 1.2, 1.4], ['living', 'dining', 9, 6.88, 1.2, .8], ['living', 'hall', 10.48, 5.15, 1.2, .9], ['hall', 'dining', 11.25, 6.88, 1.2, 1.2], ['dining', 'kitchen', 11.98, 8.15, 1.2, .8], ['kitchen', 'util', 18.48, 7.5, 1.2, 1.4],
  ['hall', 'corridor', 12.2, 6.9, 3.9, .8], ['corridor', 'studio', 5.48, 7.6, 3.9, .8], ['corridor', 'master', 6.3, 6.88, 3.9, 1.6], ['corridor', 'dress', 9.7, 6.88, 3.9, 1.6], ['corridor', 'guest', 15, 6.88, 3.9, 1.6], ['corridor', 'bed2', 9.3, 8.28, 3.9, 1.6], ['corridor', 'bath', 10.9, 8.28, 3.9, 1.6], ['corridor', 'atelier', 15.1, 8.28, 3.9, 1.6],
  ['studio', 'garden', 2.95, 11.6, 1.2, .9], ['dining', 'garden', 9.8, 11.6, 1.2, .3], ['kitchen', 'garden', 12.6, 11.6, 1.2, .9], ['util', 'garden', 20.45, 11.5, 1.2, 1], ['dress', 'front', 9.9, 1.5, 3.9, .9], ['garage', 'front', 18, 1.6, 0, .3],
  ['hall', 'front', 11.3, 1.5, 1.1, 0],                                                       // the front door; see door()
  ['front', 'garden', -1.2, 7, 1, 5], ['front', 'garden', 23.6, 7, 1, 5],                     // around the house
];
const DOOR = 20;
// Room acoustics: how much of the small, soft room and of the hard, tall one
const ROOM = { living: [.16, 0], studio: [.14, .08], dining: [.18, .03], hall: [.05, .22], kitchen: [.08, .16], util: [.08, .16], garage: [0, .30], corridor: [.16, .04], master: [.13, 0], dress: [.15, 0], guest: [.14, 0], bed2: [.15, 0], bath: [.06, .30], atelier: [.18, .02], front: [0, .02], garden: [0, .015] };
const RUGS = [[1.45, 2, 5.9, 6.05, 0], [6.2, 3.55, 7.9, 5.9, 0], [1.5, 7.9, 4.1, 10.7, 0], [1.25, 2.05, 5.6, 5.2, 2.9], [7.8, 2.4, 9.9, 5, 2.9], [15.6, 7.22, 21.2, 7.92, 2.9], [6.4, 7.25, 10.3, 7.92, 2.9], [17.2, 2.7, 21.6, 5.6, 2.9], [6.4, 9.1, 9.2, 10.9, 2.9], [11.5, 9.55, 12.7, 10.2, 2.9], [16.9, 9, 19.4, 10.9, 2.9]];
const GRASS = [[-9, 21.35, 36, 40], [19.6, 13.6, 36, 21.35], [-9, 12.4, -.8, 21.35], [-14, -10.6, 7.6, -9.25], [21.3, -10.6, 34, -9.25], [-60, -40, 70, -17.3]];
const within = (L, x, y) => L.some(r => x > r[0] && x < r[2] && y > r[1] && y < r[3]);
export function surface(p, room) {
  if (room === 'front' || room === 'garden') return p.z > 2 ? 'deck' : within(GRASS, p.x, p.y) ? 'grass' : 'stone';
  if (p.x > 12.3 && p.x < 13.4 && p.y > 2.4 && p.y < 6.98 && p.z > .1 && p.z < 2.8) return 'stair';
  if (RUGS.some(r => p.x > r[0] && p.x < r[2] && p.y > r[1] && p.y < r[3] && Math.abs(p.z - r[4]) < .3)) return 'carpet';
  return ['kitchen', 'util', 'garage', 'bath'].includes(room) || (room === 'hall' && p.z < 1) ? 'stone' : 'wood';
}

// Crowns that rustle: [bus, buffer, x, y, z, level]
const TREES = [['front', 'leaves1', 4.6, -9.9, 6, 1], ['front', 'leaves2', 21.3, -9.6, 6, .9], ['front', 'leaves2', -2.6, -2.9, 4, .7], ['garden', 'leaves2', -5.6, 13.6, 4, .8], ['garden', 'leaves1', 9, 30, 7, 1], ['garden', 'leaves1', 24, 25.6, 6, .9]];
const PERCH = { front: [[4.6, -9.9, 8], [21.3, -9.6, 7], [-13, -9.9, 8], [2, -24, 11], [38, -9.9, 8]], garden: [[22.6, 25.6, 8], [-5.6, 13.6, 6], [1.5, 35.5, 9], [17.5, 37, 9], [26.6, 9, 9], [-12.6, 14.5, 8], [10.5, 40, 11]] };
// Who sings when: level, songs in a row, seconds between songs, seconds of rest afterwards
const SONG = { tit: [.5, [2, 4], [3.5, 7], [25, 70]], chaffinch: [.55, [2, 5], [6, 11], [30, 80]], blackbird: [.62, [4, 9], [4, 8], [18, 50]], robin: [.42, [2, 5], [5, 9], [25, 70]], pigeon: [.4, [1, 2], [9, 14], [45, 120]], owl: [.34, [1, 2], [14, 24], [60, 150]] };
const DAY = { afternoon: { birds: ['tit', 'chaffinch', 'pigeon', 'robin'], wind: 1, crickets: 0 }, evening: { birds: ['blackbird', 'blackbird', 'robin', 'pigeon'], wind: .6, crickets: .12 }, night: { birds: ['owl'], wind: .4, crickets: 1 } };
const LEVEL = { master: 1, wind: .20, birds: .13, crickets: .10, fire: .21, pool: .22, step: .085, door: .16, click: .06 };
const rnd = (a, b) => a + Math.random() * (b - a), dB = x => 10 ** (x / 20), pick = a => a[Math.random() * a.length | 0];

export class Sound {
  constructor() { this.on = true; this.vol = .7; try { const v = parseFloat(localStorage.getItem('house-volume')); if (v >= 0 && v <= 1) this.vol = v; } catch { } this.files = {}; this.buf = {}; this.last = {}; }
  // fetch early, decode once the visitor has started: browsers only allow sound after a click
  preload() { const base = new URL('../assets/snd/', import.meta.url).href; this.index = fetch(base + 'index.json').then(r => r.json()); for (const n of ['leaves1', 'leaves2', 'crickets', 'fire', 'pool', 'birds', 'foley']) this.files[n] = fetch(`${base}${n}.mp3`).then(r => { if (!r.ok) throw new Error(n); return r.arrayBuffer(); }); this.index.catch(() => { }); Object.values(this.files).forEach(p => p.catch(() => { })); }
  async start(ctx) {
    if (this.c) { this.c.resume?.(); return; } const C = window.AudioContext || window.webkitAudioContext; if (!ctx && !C) return; const c = this.c = ctx || new C(); if (!this.index) this.preload();
    const G = (v, to) => { const g = c.createGain(); g.gain.value = v; if (to) g.connect(to); return g; }, F = (f, to) => { const b = c.createBiquadFilter(); b.type = 'lowpass'; b.frequency.value = f; b.Q.value = .4; b.connect(to); return b; };
    const lim = c.createDynamicsCompressor(); lim.threshold.value = -16; lim.knee.value = 8; lim.ratio.value = 6; lim.attack.value = .004; lim.release.value = .2; lim.connect(c.destination); this.m = G(0, lim);
    this.verb = [[.32, 2600], [1.15, 3800]].map(([T, f]) => { const v = c.createConvolver(); v.buffer = this.impulse(T, f); v.connect(this.m); return G(0, v); });
    this.bus = {}; for (const k of ['front', 'garden']) { const g = G(0, this.m), f = F(16000, g); this.bus[k] = { g, f }; }
    this.foley = G(1, this.m); this.verb.forEach(v => this.foley.connect(v)); this.G = G; this.F = F;
    const idx = this.idx = await this.index, names = Object.keys(this.files); await Promise.all(names.map(async n => { try { const b = await c.decodeAudioData(await this.files[n]); this.buf[n] = n === 'birds' || n === 'foley' ? b : this.seamless(b); } catch (e) { console.warn('sound', n, e.message); } })); this.files = {}; void idx;
    this.trees = TREES.map(([bus, n, x, y, z, l]) => ({ l, p: [x, y, z], bus, ...this.emitter(n, [x, y, z], this.bus[bus].f, 5200, rnd(.94, 1.05)) }));
    this.crick = [['garden', -4, 24, 0, 1], ['garden', 27, 17, 0, .8], ['front', 0, -13, -1, .7]].map(([bus, x, y, z, l], i) => ({ l, p: [x, y, z], ...this.emitter('crickets', [x, y, z], this.bus[bus].f, 4800, 1 - i * .035) }));
    this.water = this.emitter('pool', [9, 17, -.2], this.bus.garden.f, 3200, 1);
    this.fires = [['studio', 4.95, 10.6, .5], ['garden', 5.13, 13.25, .6]].map(([zone, x, y, z], i) => { const e = this.emitter('fire', [x, y, z], this.m, 7000, 1 - i * .04); e.g.connect(this.verb[0]); return { zone, p: [x, y, z], ...e }; });
    this.singers = [0, 1, 2].map(i => ({ t: c.currentTime + 2.5 + i * rnd(5, 12), left: 0 })); this.live = true; this.fadeIn = c.currentTime; this.level(1.2);
  }
  // a short, plain room: decaying noise whose highs die first
  impulse(T, f) { const c = this.c, n = c.sampleRate * T | 0, b = c.createBuffer(2, n, c.sampleRate); for (let k = 0; k < 2; k++) { const d = b.getChannelData(k); let y = 0, e = 0; for (let i = 0; i < n; i++) { const t = i / n, a = 1 - Math.exp(-6.2832 * f * (1 - .75 * t) / c.sampleRate); y += a * ((Math.random() * 2 - 1) - y); d[i] = y * Math.exp(-6.9 * t) * Math.min(1, i / (c.sampleRate * .004)); e += d[i] ** 2; } const s = 1 / Math.sqrt(e); for (let i = 0; i < n; i++) d[i] *= s; } return b; }
  // cut the encoder's padding off and fold the end into the beginning, so the loop has no seam
  seamless(b) { const c = this.c, sr = b.sampleRate, cut = sr * .1 | 0, x = sr * 2 | 0, s = b.getChannelData(0), n = s.length - 2 * cut - x, o = c.createBuffer(1, n, sr), d = o.getChannelData(0); for (let i = 0; i < n; i++) { let v = s[cut + i]; if (i < x) { const k = i / x * Math.PI / 2; v = v * Math.sin(k) + s[cut + n + i] * Math.cos(k); } d[i] = v; } return o; }
  place(pn, x, y, z) { const t = this.c.currentTime; if (pn.positionX) { pn.positionX.setTargetAtTime(x, t, .05); pn.positionY.setTargetAtTime(z, t, .05); pn.positionZ.setTargetAtTime(-y, t, .05); } else pn.setPosition(x, z, -y); }
  panner(p, to) { const n = this.c.createPanner(); n.panningModel = 'HRTF'; n.rolloffFactor = 0; if (n.positionX) { n.positionX.value = p[0]; n.positionY.value = p[2]; n.positionZ.value = -p[1]; } else n.setPosition(p[0], p[2], -p[1]); n.connect(to); return n; }
  emitter(name, p, to, cutoff, rate) { const g = this.G(0, to), pn = this.panner(p, g), f = this.F(cutoff, pn); if (this.buf[name]) { const s = this.c.createBufferSource(); s.buffer = this.buf[name]; s.loop = true; s.playbackRate.value = rate; s.connect(f); s.start(0, Math.random() * s.buffer.duration); } return { g, pn, f }; }
  shot(name, gain, to, { rate = 1, pos = null, pan = 0, cutoff = 0, when = 0 } = {}) {
    if (!this.live) return; const L = this.idx[name]; let i = Math.random() * L.length | 0; if (L.length > 1 && i === this.last[name]) i = (i + 1) % L.length; this.last[name] = i; const [file, at, len] = L[i], b = this.buf[file]; if (!b) return; const c = this.c, s = c.createBufferSource(); s.buffer = b; s.playbackRate.value = rate; let out = this.G(gain, to);
    if (pos) out = this.panner(pos, out); else if (pan) { const q = c.createStereoPanner?.(); if (q) { q.pan.value = pan; q.connect(out); out = q; } } if (cutoff) out = this.F(cutoff, out); s.connect(out); s.start(c.currentTime + when, Math.max(0, at - .01), len + .08); return len;
  }
  level(tau = .15) { if (this.m) this.m.gain.setTargetAtTime(this.on && !this.asleep ? LEVEL.master * (this.vol / .7) ** 2 : 0, this.c.currentTime, tau); }
  set(on) { this.on = on; this.level(); }
  volume(v) { this.vol = v; try { localStorage.setItem('house-volume', v); } catch { } this.level(.05); }
  sleep(yes) { this.asleep = yes; if (!this.c) return; clearTimeout(this.zz); if (yes) { this.level(.1); this.zz = setTimeout(() => this.c.suspend(), 600); } else { this.c.resume(); this.level(.5); } }

  // How sound reaches the listener: the cheapest way through the openings to every zone, in metres, and the opening it finally comes out of
  paths(p, room, door) {
    const best = { [room]: { d: 0, via: null } }, done = {}, at = { [room]: [p.x, p.y, p.z + 1.6] };
    for (; ;) {
      let z = null; for (const k in best) if (!done[k] && (z === null || best[k].d < best[z].d)) z = k; if (z === null) return best; done[z] = 1;
      OPENINGS.forEach((o, i) => { const to = o[0] === z ? o[1] : o[1] === z ? o[0] : null; if (!to || done[to]) return; const a = at[z], d = best[z].d + Math.hypot(a[0] - o[2], a[1] - o[3], a[2] - o[4]) + (i === DOOR ? .8 + 16 * (1 - door) : o[5]); if (!best[to] || d < best[to].d) { best[to] = { d, via: best[z].via || [o[2], o[3], o[4]] }; at[to] = [o[2], o[3], o[4]]; } });
    }
  }
  // footsteps
  step(p, room, speed) {
    if (!this.live) return; const k = surface(p, room), l = { wood: .8, stair: .95, deck: .75, stone: .62, carpet: .42, grass: .5 }[k]; this.foot = -(this.foot || 1);
    this.shot(k, LEVEL.step * l * (.55 + .45 * Math.min(1.6, speed / 1.75)) * rnd(.8, 1.08), this.foley, { rate: rnd(.95, 1.05), pan: this.foot * .10 });
  }
  door(open, when = 0) { this.shot(open ? 'open' : 'close', LEVEL.door * (open ? .55 : 1), this.foley, { pos: [11.7, 1.5, 1], when }); }
  click() { this.shot('switch', LEVEL.click, this.foley, {}); }

  update(s) { // { p, eye, yaw, pitch, room, time, door }
    if (!this.live || !this.on) return; const c = this.c, t = c.currentTime, set = (g, v, tau = .35) => g.setTargetAtTime(v, t, tau), L = c.listener, fx = -Math.sin(s.yaw) * Math.cos(s.pitch), fy = Math.sin(s.pitch), fz = -Math.cos(s.yaw) * Math.cos(s.pitch);
    if (L.forwardX) { L.positionX.setTargetAtTime(s.p.x, t, .03); L.positionY.setTargetAtTime(s.eye, t, .03); L.positionZ.setTargetAtTime(-s.p.y, t, .03); L.forwardX.setTargetAtTime(fx, t, .03); L.forwardY.setTargetAtTime(fy, t, .03); L.forwardZ.setTargetAtTime(fz, t, .03); } else { L.setPosition(s.p.x, s.eye, -s.p.y); L.setOrientation(fx, fy, fz, 0, 1, 0); }
    if (t < (this.tick || 0)) return; this.tick = t + .09; const W = this.paths(s.p, s.room, s.door), day = DAY[s.time], out = s.room === 'front' || s.room === 'garden', dist = q => Math.hypot(q[0] - s.p.x, q[1] - s.p.y, q[2] - s.eye); this.W = W; this.s = s;
    const v = ROOM[s.room]; this.verb.forEach((g, i) => set(g.gain, v[i] * 2.2, .25));
    // the outdoors: full in the open, a trickle through the openings, next to nothing through closed glass
    for (const k of ['front', 'garden']) { const d = W[k].d, g = d === 0 ? 1 : (out ? .8 : .62) / (1 + (d / 2.4) ** 1.35); set(this.bus[k].g.gain, Math.max(g, .05), .3); set(this.bus[k].f.frequency, d === 0 ? 16000 : Math.max(850, 9000 * Math.exp(-d / 6.5)), .3); }
    for (const e of this.trees) set(e.g.gain, LEVEL.wind * day.wind * e.l * 7 / (7 + dist(e.p)), 1.2);
    for (const e of this.crick) set(e.g.gain, LEVEL.crickets * day.crickets * e.l * 9 / (9 + dist(e.p)), 2);
    const wx = Math.max(1.5, Math.min(17, s.p.x)), wy = Math.max(16.9, Math.min(20.9, s.p.y)), wd = Math.hypot(wx - s.p.x, wy - s.p.y, s.eye); this.place(this.water.pn, wx, wy, -.2); set(this.water.g.gain, LEVEL.pool * (1.7 / Math.max(1.7, wd)) ** 1.3);
    // each fire is heard straight on in its own zone, elsewhere around the corner it comes from
    for (const f of this.fires) { const w = W[f.zone], here = w.d === 0, a = w.via, d = here ? dist(f.p) : w.d + Math.hypot(a[0] - f.p[0], a[1] - f.p[1], a[2] - f.p[2]), far = Math.max(0, 1 - d / 17); set(f.g.gain, LEVEL.fire * (here ? 1 : .7) * (1.4 / Math.max(1.4, d)) ** 1.25 * far); set(f.f.frequency, here ? 7000 : Math.max(500, 5200 * Math.exp(-w.d / 7))); if (here) this.place(f.pn, ...f.p); else this.place(f.pn, ...a); }
    // birds take turns: one perch, a few songs, then a long rest
    for (const b of this.singers) { if (t < b.t) continue; if (b.left <= 0 || !day.birds.includes(b.k)) { b.k = pick(day.birds); if (this.singers.some(o => o !== b && o.k === b.k && o.left > 0)) { b.t = t + rnd(6, 20); b.left = 0; continue; } b.bus = b.k === 'owl' ? pick(['garden', 'garden', 'front']) : pick(['garden', 'front']); b.at = pick(PERCH[b.bus]); b.left = Math.round(rnd(...SONG[b.k][1])); b.rate = rnd(.97, 1.03); }
      const [l, , gap, rest] = SONG[b.k], d = dist(b.at), len = this.shot(b.k, LEVEL.birds * l * rnd(.75, 1) * 12 / (12 + d), this.bus[b.bus].f, { pos: b.at, rate: b.rate, cutoff: Math.max(1800, 9000 - d * 130) }) || 3; b.left--; b.t = t + len + (b.left > 0 ? rnd(...gap) : rnd(...rest)); }
  }
}
