import * as THREE from 'three';
import { loadAssets, buildWorld, roomAt, b2t } from './world.js';
import { Renderer, makeUniforms, TIMES } from './render.js';
import { Player } from './player.js';
import { Sound } from './audio.js';
import { VIEWS, ROOM_NAMES } from './views.js';

const $ = s => document.querySelector(s), P = new URLSearchParams(location.search), touch = matchMedia('(pointer: coarse)').matches;
const PRESET = { low: { tex: 1024, shadow: 2048, msaa: 0, aniso: 2, block: 6, pcf: 8, mirror: 0, grass: .25, dpr: 1 }, medium: { tex: 1024, shadow: 4096, msaa: 4, aniso: 8, block: 8, pcf: 12, mirror: 1, grass: .6, dpr: 1.25 }, high: { tex: 2048, shadow: 4096, msaa: 4, aniso: 16, block: 12, pcf: 28, mirror: 2, grass: 1, dpr: 2 } };
const saved = (() => { try { return localStorage.getItem('house-quality'); } catch { return null; } })(), qn = P.get('q') || saved || (touch ? 'low' : 'high'), q = { ...(PRESET[qn] || PRESET.high), shot: P.has('shot') }; for (const k of ['tex', 'shadow', 'msaa', 'grass', 'mirror', 'pcf', 'block']) if (P.has(k)) q[k] = +P.get(k); if (P.has('probes')) q.probes = P.get('probes').split(',');
const app = window.__app = { q, ready: false }; let R, U, W, pl, snd = new Sound(), time = P.get('t') || 'afternoon', lamps = true, started = false, trans = null, room = 'front', lastRoom = '';

function fail(m) { $('#load').classList.add('err'); $('#msg').textContent = m; }
async function boot() {
  const canvas = $('#c'); try { R = new Renderer(canvas, q); } catch (e) { return fail('This house needs WebGL 2. Please enable hardware acceleration or try another browser.'); }
  if (!R.r.getContext().getExtension('EXT_color_buffer_float')) return fail('This device cannot render floating-point light, which the house relies on.');
  let A; try { A = await loadAssets(q, (f, l) => { $('#bar i').style.transform = `scaleX(${f * .92})`; if (l) $('#msg').textContent = l; }); } catch (e) { console.error(e); return fail(location.protocol === 'file:' ? 'Open this through a local web server – see the README.' : 'Something did not load: ' + e.message); }
  $('#msg').textContent = 'Opening the curtains'; await new Promise(r => setTimeout(r, 30));
  U = makeUniforms(); W = buildWorld(A, U, q); R.init(A, W, U); pl = new Player(W.man, R.cam, canvas); pl.onstep = () => { if (started) snd.step(pl.p, room, Math.hypot(pl.v.x, pl.v.y)); };
  W.doorC = pl.C.filter(c => { const b = c.b, r = W.man.nodes.frontdoor.r; return b[0] < r[2] && b[3] > r[0] && b[1] < r[3] + .1 && b[4] > r[1] - .1 && b[2] < 1.5 && b[5] > .5 && b[3] - b[0] < 1.6; }); if (!W.doorC.length) { const r = W.man.nodes.frontdoor.r, c = { b: [r[0], r[1], 0, r[2], r[3], 2.1, 'door'], on: true }; pl.C.push(c); W.doorC = [c]; }
  Object.assign(app, { R, U, W, pl, THREE, step, setTime, goto, toggleDoor, setLamps, TIMES, VIEWS, b2t }); app.sound = snd;
  R.setState(TIMES[time]); R.shadows(); const v = P.has('v') ? VIEWS.find(x => x.id === P.get('v')) : VIEWS[1]; resize(); goto(v, 0); room = roomAt(R.cam.position); R.queueProbes(room); await R.r.compileAsync?.(R.scene, R.cam).catch(() => { });
  if (q.shot) { document.body.classList.add('shot'); app.ready = true; return; } const n = R.probeQ.length; while (R.probeQ.length) { R.probe(R.probeQ.shift()); $('#bar i').style.transform = `scaleX(${.92 + .08 * (1 - R.probeQ.length / n)})`; await new Promise(requestAnimationFrame); } R.queueProbes(room);
  app.ready = true; addEventListener('resize', resize); ui(); requestAnimationFrame(loop); $('#load').classList.add('done'); $('#intro').classList.add('on');
}
let scale = 1; function resize() { const w = innerWidth, h = innerHeight; if (q.shot) { R.size(+P.get('w') || w, +P.get('h') || h, 1); return; } R.size(w, h, Math.min(devicePixelRatio || 1, q.dpr) * scale); fov(); }
function fov() { const a = R.cam.aspect, f = pl.fov || 58; R.cam.fov = a < 1 ? f : Math.min(f, 2 * Math.atan(Math.tan(f * Math.PI / 360) * 1.05) * 180 / Math.PI); R.cam.updateProjectionMatrix(); }
function goto(v, glide = 1.6) { const same = Math.hypot(v.p[0] - pl.p.x, v.p[1] - pl.p.y) < 6 && Math.abs(v.p[2] - pl.eye) < 1.5; if (glide && !same) { veil(() => { pl.jump(v.p, v.t, v.fov, 0); fov(); R.exp = R.expT; }); } else { pl.fov = v.fov; pl.jump(v.p, v.t, v.fov, glide); fov(); } app.view = v; }
function veil(fn) { const e = $('#veil'); e.classList.add('on'); setTimeout(() => { fn(); setTimeout(() => e.classList.remove('on'), 90); }, 330); }
// time of day: dim the sun out, swap the shadow map, bring the new light up
function setTime(k, instant) { if (k === time && !instant) return; const from = TIMES[time], to = TIMES[k]; time = k; document.querySelectorAll('[data-time]').forEach(b => b.setAttribute('aria-pressed', b.dataset.time === k)); if (instant) { R.setState(to, 1, lamps ? 1 : 0); R.shadows(); R.queueProbes(room); return; } trans = { t: 0, from, to, half: false }; }
const mix3 = (a, b, k) => a.map((x, i) => Array.isArray(x) ? mix3(x, b[i], k) : x + (b[i] - x) * k);
function blend(a, b, k) { const o = { ...a, dir: k < .5 ? a.dir : b.dir }; for (const n of ['L', 'sky', 'zen', 'hor', 'glow', 'fog']) o[n] = mix3(a[n], b[n], k); for (const n of ['mix', 'fogk', 'night', 'bounce', 'ev']) o[n] = a[n] + (b[n] - a[n]) * k; o.sun = (k < .5 ? a : b).sun.map(x => x * Math.abs(1 - 2 * k)); return o; }
let lampK = 1, lampT = null; function setLamps(on) { lamps = on; lampT = on ? 1 : 0; $('#lamps')?.setAttribute('aria-pressed', on); }
function toggleDoor(force) { const n = W.nodes.frontdoor; const was = n.userData.to; n.userData.to = force ?? (was ? 0 : 1); if (n.userData.to !== was) snd.door(!!n.userData.to, n.userData.to ? 0 : Math.max(0, n.userData.k * 1.1 - .06)); W.doorC.forEach(c => c.on = !n.userData.to); }
function nearDoor() { const d = W.man.nodes.frontdoor.p; return Math.hypot(pl.p.x - d[0] - .5, pl.p.y - d[1]) < 1.9 && Math.abs(pl.p.z) < .6; }
function step(dt) {
  U.uTime.value += dt; pl.update(dt); const dn = W.nodes.frontdoor, D = dn.userData; if (D.k !== D.to) { D.k += Math.sign(D.to - D.k) * Math.min(Math.abs(D.to - D.k), dt / 1.1); const e = D.k * D.k * (3 - 2 * D.k); dn.rotation.y = D.d.ang * e; }
  if (trans) { trans.t += dt / 1.8; const k = Math.min(1, trans.t); R.setState(blend(trans.from, trans.to, k), 1, lampK); if (k >= .5 && !trans.half) { trans.half = true; R.shadows(); } if (k >= 1) { R.setState(trans.to, 1, lampK); trans = null; R.queueProbes(room); } }
  if (lampT !== null) { lampK += Math.sign(lampT - lampK) * Math.min(Math.abs(lampT - lampK), dt * 3); if (!trans) R.setState(TIMES[time], 1, lampK); if (lampK === lampT) { lampT = null; R.queueProbes(room); } }
  room = roomAt(R.cam.position); R.frame(dt, room);
}
let last = 0, acc = 0, cnt = 0, slow = 0; function loop(t) { requestAnimationFrame(loop); const dt = Math.min(.05, (t - last) / 1000 || .016); acc += t - last; last = t; if (document.hidden) return; step(dt);
  if (++cnt >= 45) { const ms = acc / cnt; acc = cnt = 0; if (started && !R.probeQ.length) { if (ms > 24 && scale > .55) { if (++slow > 1) { scale = Math.max(.55, scale * .85); slow = 0; resize(); } } else if (ms < 13 && scale < 1 && ++slow > 5) { scale = Math.min(1, scale * 1.1); slow = 0; resize(); } } app.ms = ms; }
  snd.update({ p: pl.p, eye: pl.eye, yaw: pl.yaw, pitch: pl.pitch, room, time, door: W.nodes.frontdoor.userData.k }); if (room !== lastRoom) { lastRoom = room; const e = $('#where'); e.textContent = ROOM_NAMES[room]; e.classList.remove('on'); void e.offsetWidth; e.classList.add('on'); }
  $('#hint').classList.toggle('on', started && nearDoor()); }
function ui() {
  const enter = () => { started = true; pl.enabled = true; document.body.classList.add('in'); $('#intro').classList.remove('on'); snd.start(); if (!touch) { try { $('#c').requestPointerLock()?.catch?.(() => { pl.nolock = true; }); } catch { pl.nolock = true; } } };
  $('#enter').onclick = enter; pl.ontap = () => { if (nearDoor()) toggleDoor(); }; const strip = $('#views'); VIEWS.forEach((v, i) => { const b = document.createElement('button'); b.innerHTML = `<img src="assets/thumbs/${v.ref}.webp" alt="" width="54" height="68" loading="lazy"><span>${v.name}</span>`; b.title = `${v.name} (${(i + 1) % 10})`; b.onclick = () => { goto(v); b.blur(); }; strip.append(b); });
  const times = Object.keys(TIMES); document.querySelectorAll('[data-time]').forEach(b => { b.onclick = () => setTime(b.dataset.time); b.setAttribute('aria-pressed', b.dataset.time === time); }); $('#lamps').onclick = () => flick(); $('#snd').onclick = () => { snd.set(!snd.on); $('#snd').setAttribute('aria-pressed', snd.on); }; $('#helpb').onclick = () => $('#help').classList.toggle('on'); $('#help').onclick = e => { if (e.target.id === 'help') $('#help').classList.remove('on'); }; document.querySelectorAll('[data-q]').forEach(b => { b.setAttribute('aria-pressed', b.dataset.q === qn); b.onclick = () => { try { localStorage.setItem('house-quality', b.dataset.q); } catch {} location.reload(); }; }); $('#act').onclick = () => toggleDoor();
  const flick = () => { snd.click(); setLamps(!lamps); }, vol = $('#vol'); vol.value = snd.vol; vol.oninput = () => { snd.volume(+vol.value); if (!snd.on) $('#snd').click(); }; document.addEventListener('visibilitychange', () => snd.sleep(document.hidden)); snd.preload();
  const cmp = on => { const v = app.view; if (!v) return; const e = $('#photo'); if (on) e.style.backgroundImage = `url(reference/${v.file})`; e.classList.toggle('on', on); };
  addEventListener('keydown', e => { if (e.repeat || e.ctrlKey || e.metaKey) return; const k = e.code; if (!started) { if (k === 'Enter' || k === 'Space') { e.preventDefault(); enter(); } return; } if (/^Digit\d$/.test(k)) goto(VIEWS[(+k[5] + 9) % 10]); if (k === 'KeyT') setTime(times[(times.indexOf(time) + 1) % times.length]); if (k === 'KeyL') flick(); if (k === 'KeyE' && nearDoor()) toggleDoor(); if (k === 'KeyM') $('#snd').click(); if (k === 'KeyH') $('#help').classList.toggle('on'); if (k === 'KeyP') cmp(true); if (k === 'KeyU') document.body.classList.toggle('bare'); if (k === 'Escape') $('#help').classList.remove('on'); }); addEventListener('keyup', e => { if (e.code === 'KeyP') cmp(false); });
  const j = $('#joy'), n = $('#joy i'); let id = null; const mv = e => { const r = j.getBoundingClientRect(); let x = (e.clientX - r.left) / r.width * 2 - 1, y = (e.clientY - r.top) / r.height * 2 - 1; const m = Math.hypot(x, y); if (m > 1) { x /= m; y /= m; } pl.stick.x = x; pl.stick.y = -y; pl.fly = null; n.style.transform = `translate(${x * 34}px,${y * 34}px)`; }; j.addEventListener('pointerdown', e => { id = e.pointerId; j.setPointerCapture(id); mv(e); }); j.addEventListener('pointermove', e => e.pointerId === id && mv(e)); const end = () => { id = null; pl.stick.x = pl.stick.y = 0; n.style.transform = ''; }; j.addEventListener('pointerup', end); j.addEventListener('pointercancel', end);
}
boot().catch(e => { console.error(e); fail('Something went wrong: ' + e.message); });
