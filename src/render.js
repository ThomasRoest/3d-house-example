// Lighting state, shadow maps, reflection probes, pool mirror, and the HDR post chain.
import * as THREE from 'three';
import * as SH from './shaders.js';
import { ROOMS, roomAt, b2t } from './world.js';
const V3 = (x, y, z) => new THREE.Vector3(x, y, z), v = x => ({ value: x });

// Baked light is split into sky / low front sun / evening garden sun / lamps; a time of day is a set of weights.
export const TIMES = {
  afternoon: { label: 'Late afternoon', dir: [.42, -.86, .50], sun: [5.6, 4.5, 3.2], L: [[1.12, 1.08, 1], [1, 1, 1], [0, 0, 0], [.30, .30, .30]], bounce: 1.3, sky: [2.0, 1.96, 1.86], zen: [.62, .76, .95], hor: [1.05, .99, .88], mix: .55, glow: [.7, .52, .3], fog: [.50, .53, .38], fogk: .0014, night: 0, ev: 0 },
  evening: { label: 'Golden hour', dir: [.75, .66, .40], sun: [5.4, 3.2, 1.55], L: [[.62, .60, .70], [0, 0, 0], [1.1, 1.05, 1], [.5, .5, .5]], bounce: 1.3, sky: [1.35, 1.2, 1.15], zen: [.50, .62, .92], hor: [1.25, .82, .52], mix: .85, glow: [1.5, .75, .28], fog: [.62, .46, .32], fogk: .0026, night: 0, ev: -.05 },
  night: { label: 'After dark', dir: [.42, -.86, .50], sun: [.050, .066, .10], L: [[.030, .042, .075], [.010, .017, .038], [0, 0, 0], [.75, .75, .75]], bounce: 1, sky: [.026, .038, .070], zen: [.5, .7, 1], hor: [1, 1, 1], mix: .8, glow: [0, 0, 0], fog: [.010, .015, .026], fogk: .0026, night: 1, ev: -.75 },
};

export function makeUniforms() {
  return { uSunDir: v(V3(0, 1, 0)), uSunCol: v(V3(0, 0, 0)), uSunR: v(.013), sShadow0: v(null), sShadow1: v(null), sDepth0: v(null), uShMat0: v(new THREE.Matrix4()), uShMat1: v(new THREE.Matrix4()), uShInfo: v(new THREE.Vector4()), uTime: v(0), uWind: v(1), uProbe: v(0), uELod: v(new THREE.Vector2(5, 0)), uFog: v(V3(.6, .6, .5)), uFogK: v(.004), uClip: v(new THREE.Vector4(0, 0, 0, 0)), uLCol: v([V3(1, 1, 1), V3(0, 0, 0), V3(0, 0, 0), V3(0, 0, 0)]), uLMax: v([1, 1, 1, 1]), tLM: v(null), uFire: v([new THREE.Vector4(0, -99, 0, 0), new THREE.Vector4(0, -99, 0, 0)]), uFireC: v(V3(1, .42, .12)), uLampK: v(1), uDebug: v(0), tGEnv: v(null), uGPos: v(V3(0, 0, 0)), uGLo: v(V3(0, 0, 0)), uGHi: v(V3(0, 0, 0)), uGBox: v(0) };
}

export class Renderer {
  constructor(canvas, q) {
    const r = this.r = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false, depth: false, stencil: false, powerPreference: 'high-performance', preserveDrawingBuffer: q.shot }); r.toneMapping = THREE.NoToneMapping; r.outputColorSpace = THREE.LinearSRGBColorSpace; r.autoClear = false; r.shadowMap.enabled = false; r.info.autoReset = false; q.aniso = Math.min(q.aniso, r.capabilities.getMaxAnisotropy()); this.q = q; this.cam = new THREE.PerspectiveCamera(58, 1, .06, 420); this.cam.rotation.order = 'YXZ'; this.scene = new THREE.Scene(); this.scene.matrixWorldAutoUpdate = true;
    this.fs = { scene: new THREE.Scene(), cam: new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1) }; this.fsq = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); this.fsq.frustumCulled = false; this.fs.scene.add(this.fsq); this.exp = 1; this.expT = 1; this.black = new THREE.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1); this.black.needsUpdate = true;
  }
  pass(mat, rt) { this.fsq.material = mat; this.r.setRenderTarget(rt); this.r.render(this.fs.scene, this.fs.cam); }
  fsm(frag, u, extra) { return new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: SH.quadVert, fragmentShader: frag, uniforms: u, depthTest: false, depthWrite: false, ...extra }); }
  init(A, W, U) {
    this.W = W; this.U = U; this.A = A; const q = this.q, HF = THREE.HalfFloatType; this.scene.add(W.root);
    // composed lightmap: weights change -> one full-screen pass, so surfaces only ever sample one texture
    this.lmRT = new THREE.WebGLRenderTarget(2048, 2048, { type: HF, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter }); this.lmMat = this.fsm(SH.composeFrag, { t0: v(A.lm[0]), t1: v(A.lm[1]), t2: v(A.lm[2]), t3: v(A.lm[3]), uLCol: U.uLCol }); U.tLM.value = this.lmRT.texture;
    // shadows
    const sh = (n, colour) => { const d = new THREE.DepthTexture(n, n, THREE.FloatType); d.compareFunction = THREE.LessEqualCompare; d.minFilter = d.magFilter = THREE.LinearFilter; return new THREE.WebGLRenderTarget(n, n, { depthTexture: d, type: colour ? THREE.FloatType : THREE.UnsignedByteType, format: colour ? THREE.RedFormat : THREE.RGBAFormat, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }); };
    this.r.getContext().getExtension('OES_texture_float_linear'); this.sh = [sh(q.shadow, true), sh(q.shadow / 2, false)]; U.sShadow0.value = this.sh[0].depthTexture; U.sDepth0.value = this.sh[0].texture; U.sShadow1.value = this.sh[1].depthTexture; this.sun = [new THREE.OrthographicCamera(-24, 24, 24, -24, 0, 120), new THREE.OrthographicCamera(-85, 85, 85, -85, 0, 240)]; U.uShInfo.value.set(1 / q.shadow, 48, 120, 2 / q.shadow);
    // sky
    this.skyU = { tSky: v(A.tex.sky_c), uSkyCol: v(V3(1, 1, 1)), uZen: v(V3(1, 1, 1)), uHor: v(V3(1, 1, 1)), uSunGlow: v(V3(0, 0, 0)), uSunDir: U.uSunDir, uNight: v(0), uTime: U.uTime, uSkyMix: v(.5) }; const sky = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 24), new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: SH.skyVert, fragmentShader: SH.common + SH.skyFrag, uniforms: this.skyU, side: THREE.BackSide, depthWrite: false, depthFunc: THREE.LessEqualDepth })); sky.frustumCulled = false; sky.renderOrder = 3; this.scene.add(sky);
    // fire
    this.fires = ['fire_studio', 'fire_out'].map((k, i) => { const d = W.man.nodes[k], c = b2t(...d.p), g = []; for (let j = 0; j < 3; j++) { const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: SH.fireVert, fragmentShader: SH.common + SH.fireFrag, transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, uniforms: { uTime: U.uTime, uSeed: v(i * 9.1 + j * 3.7), uFireK: v(1), uC: v(c.clone().add(V3((j - 1) * .05, .015 + (j % 2) * .02, (j - 1) * d.w * .24))), uS: v(new THREE.Vector2(d.w * (.62 + .1 * j), d.h * (.95 - .14 * Math.abs(j - 1)))) } })); m.frustumCulled = false; m.renderOrder = 6; this.scene.add(m); g.push(m); } U.uFire.value[i].set(c.x, c.y + .22, c.z, 0); return g; });
    // pool
    const P = W.man.nodes.pool, w = P.q[0] - P.p[0], h = P.q[1] - P.p[1], wg = new THREE.PlaneGeometry(w, h); wg.rotateX(-Math.PI / 2); this.poolY = P.p[2]; this.mir = new THREE.WebGLRenderTarget(4, 4, { type: HF }); this.mirCam = new THREE.PerspectiveCamera(); this.mirCam.matrixAutoUpdate = false;
    this.poolU = { ...U, tMir: v(this.black), uHasMir: v(0), uMirror: v(new THREE.Matrix4()), uPool: v(new THREE.Vector4(P.p[0], -P.q[1], P.q[0], -P.p[1])), uBottom: v(P.q[2]), uWaterL: v(V3(1, 1, 1)) }; this.water = new THREE.Mesh(wg, new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, defines: { BLOCK_N: 6, PCF_N: 6 }, vertexShader: SH.waterVert, fragmentShader: SH.common + SH.sunLib + SH.waterFrag, uniforms: this.poolU, transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor })); this.water.position.set((P.p[0] + P.q[0]) / 2, this.poolY, -(P.p[1] + P.q[1]) / 2); this.water.renderOrder = 4; this.scene.add(this.water);
    // probes
    this.cube = new THREE.WebGLCubeRenderTarget(256, { type: HF, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }); this.cubeCam = new THREE.CubeCamera(.05, 200, this.cube); this.cubeL = new THREE.WebGLCubeRenderTarget(512, { type: HF, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }); this.cubeCamL = new THREE.CubeCamera(.05, 200, this.cubeL); this.pmrem = new THREE.PMREMGenerator(this.r); this.pmremL = new THREE.PMREMGenerator(this.r); const dummy = new THREE.WebGLCubeRenderTarget(4, { type: HF }); this.r.setRenderTarget(dummy, 0); for (let i = 0; i < 6; i++) { this.r.setRenderTarget(dummy, i); this.r.setClearColor(0x808080, 1); this.r.clear(); } this.r.setClearColor(0, 1); for (const k in W.probes) W.probes[k].env.value = dummy.texture; U.tGEnv.value = dummy.texture; this.probeQ = [];
    // post
    this.finU = { tI: v(null), tB: v(null), uExp: v(1), uTime: U.uTime, uBloom: v(.055), uFade: v(1), uWB: v(V3(1, 1, 1)), uPx: v(new THREE.Vector2()) }; this.fin = this.fsm('precision highp float;' + SH.common + SH.finalFrag, this.finU); this.dnU = { tI: v(null), uPx: v(new THREE.Vector2()), uFirst: v(0) }; this.dn = this.fsm(SH.downFrag, this.dnU); this.upU = { tI: v(null), tB: v(null), uPx: v(new THREE.Vector2()), uK: v(.6) }; this.up = this.fsm(SH.upFrag, this.upU);
    this.state = null;
  }
  size(w, h, dpr) {
    this.r.setPixelRatio(1); const W = Math.max(2, Math.round(w * dpr)), H = Math.max(2, Math.round(h * dpr)); if (this.w === W && this.h === H) return; this.w = W; this.h = H; this.r.setSize(W, H, false); this.r.domElement.style.width = '100%'; this.r.domElement.style.height = '100%'; this.cam.aspect = w / h; this.cam.updateProjectionMatrix(); const HF = THREE.HalfFloatType, o = { type: HF, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter };
    this.rt?.dispose(); this.ds?.forEach(t => t.dispose()); this.us?.forEach(t => t.dispose()); this.rt = new THREE.WebGLRenderTarget(W, H, { ...o, depthBuffer: true, samples: this.q.msaa }); this.ds = []; this.us = []; let a = W >> 1, b = H >> 1; for (let i = 0; i < 7 && Math.min(a, b) > 3; i++) { this.ds.push(new THREE.WebGLRenderTarget(a, b, o)); this.us.push(new THREE.WebGLRenderTarget(a, b, o)); a >>= 1; b >>= 1; } this.mir.setSize(W >> (this.q.mirror > 1 ? 0 : 1), H >> (this.q.mirror > 1 ? 0 : 1));
  }
  // ---- light state
  setState(s, sunK = 1, lampK = 1, only = false) {
    const U = this.U, S = this.skyU; U.uSunDir.value.copy(b2t(...s.dir)).normalize(); U.uSunCol.value.fromArray(s.sun).multiplyScalar(sunK); for (let i = 0; i < 4; i++) { const k = i === 3 ? lampK : i === 0 ? 1 : s.bounce * sunK; U.uLCol.value[i].fromArray(s.L[i]).multiplyScalar(k); } U.uLampK.value = lampK * (.8 + .4 * s.L[3][0]); U.uFog.value.fromArray(s.fog); U.uFogK.value = s.fogk; S.uSkyCol.value.fromArray(s.sky); S.uZen.value.fromArray(s.zen); S.uHor.value.fromArray(s.hor); S.uSunGlow.value.fromArray(s.glow); S.uNight.value = s.night; S.uSkyMix.value = s.mix; this.poolU.uWaterL.value.fromArray(s.L[0]).multiplyScalar(1 + sunK * .4); this.finU.uBloom.value = s.night ? .075 : .05; this.state = s;
    for (const I of this.W.inst) { const L = U.uLCol.value, a = I.light.array, q = I.src; for (let i = 0; i < I.n; i++) for (let c = 0; c < 3; c++) a[i * 3 + c] = q[i * 12 + c] * L[0].getComponent(c) + q[i * 12 + 3 + c] * L[1].getComponent(c) + q[i * 12 + 6 + c] * L[2].getComponent(c) + q[i * 12 + 9 + c] * L[3].getComponent(c); I.light.needsUpdate = true; }
    this.pass(this.lmMat, this.lmRT);
  }
  shadows() {
    const U = this.U, d = U.uSunDir.value, B = new THREE.Matrix4().set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1), W = this.W; for (const m of W.meshes) m.material = m.userData.depth; const hide = this.scene.children.filter(o => o !== W.root), vis = hide.map(o => o.visible), wind = U.uWind.value; hide.forEach(o => o.visible = false); W.glass.forEach(m => m.visible = false); W.meshes.forEach(m => { if (m.userData.small) m.visible = false; }); U.uWind.value = 0;
    this.sun.forEach((c, i) => { const ctr = i ? V3(8, 0, 0) : V3(10.5, 1, -6.5); c.position.copy(ctr).addScaledVector(d, i ? 120 : 60); c.up.set(0, 1, 0); c.lookAt(ctr); c.updateMatrixWorld(); c.updateProjectionMatrix(); this.r.setRenderTarget(this.sh[i]); this.r.setClearColor(0xffffff, 1); this.r.clear(); this.r.render(this.scene, c); U[i ? 'uShMat1' : 'uShMat0'].value.copy(B).multiply(c.projectionMatrix).multiply(c.matrixWorldInverse); });
    this.r.setClearColor(0, 1); for (const m of W.meshes) { m.material = m.userData.main; m.visible = true; } hide.forEach((o, i) => o.visible = vis[i]); W.glass.forEach(m => m.visible = true); U.uWind.value = wind;
  }
  queueProbes(first) { const k = Object.keys(this.W.probes).filter(n => !this.q.probes || this.q.probes.includes(n)); k.sort((a, b) => (b === first) - (a === first)); this.probeQ = k; }
  probe(k) {
    const P = this.W.probes[k], U = this.U, big = !P.box.value, cc = big ? this.cubeCamL : this.cubeCam; U.uProbe.value = 1; cc.position.copy(P.pos); cc.updateMatrixWorld(); this.r.setClearColor(0, 1); const ac = this.r.autoClear; this.r.autoClear = true; cc.update(this.r, this.scene); U.uProbe.value = 0; P.rt = (big ? this.pmremL : this.pmrem).fromCubemap((big ? this.cubeL : this.cube).texture, P.rt || null); P.env.value = P.rt.texture; this.r.autoClear = ac; this.r.setRenderTarget(null);
  }
  glassEnv(room) { const P = this.W.probes[room], U = this.U; U.tGEnv.value = P.env.value; U.uGPos.value = P.pos; U.uGLo.value = P.lo.value; U.uGHi.value = P.hi.value; U.uGBox.value = P.box.value; }
  mirror() {
    const c = this.cam, y = this.poolY, p = c.getWorldPosition(V3()), U = this.poolU; const seen = this.q.mirror > 0 && p.y > y && p.z < -11.0 && p.x > -12 && p.x < 40; let ok = seen; if (seen) { const f = new THREE.Frustum().setFromProjectionMatrix(new THREE.Matrix4().multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse)); ok = f.intersectsBox(new THREE.Box3().setFromObject(this.water)); }
    U.uHasMir.value = ok ? 1 : 0; if (!ok) { U.tMir.value = this.black; return; } const m = this.mirCam, F = new THREE.Matrix4().set(1, 0, 0, 0, 0, -1, 0, 2 * y, 0, 0, 1, 0, 0, 0, 0, 1);
    // reflect the camera; flip its local y too so winding stays correct, and undo that when projecting the lookup
    m.matrixWorld.copy(F).multiply(c.matrixWorld).multiply(new THREE.Matrix4().makeScale(1, -1, 1)); m.matrixWorldInverse.copy(m.matrixWorld).invert(); m.projectionMatrix.copy(c.projectionMatrix); m.projectionMatrixInverse.copy(c.projectionMatrixInverse); m.matrixWorldAutoUpdate = false; U.uMirror.value.multiplyMatrices(m.projectionMatrix, m.matrixWorldInverse);
    this.U.uClip.value.set(y - .02, 0, 0, 1); this.water.visible = false; U.tMir.value = this.black; const hid = this.W.meshes.filter(o => o.userData.small); hid.forEach(o => o.visible = false); this.r.setRenderTarget(this.mir); this.r.clear(); this.r.render(this.scene, m); hid.forEach(o => o.visible = true); this.water.visible = true; this.U.uClip.value.w = 0; U.tMir.value = this.mir.texture;
  }
  frame(dt, room) {
    const r = this.r, U = this.U; r.info.reset(); if (this.probeQ.length) this.probe(this.probeQ.shift()); this.glassEnv(room); const t = U.uTime.value; for (let i = 0; i < 2; i++) { const n = Math.sin(t * 11 + i * 4) * .35 + Math.sin(t * 17.3 + i) * .25 + Math.sin(t * 7.1 + i * 2) * .4; U.uFire.value[i].w = n * .055 * Math.min(1, U.uLCol.value[3].x * 1.4); }
    this.cam.updateMatrixWorld(); this.mirror(); r.setRenderTarget(this.rt); r.clear(); r.render(this.scene, this.cam); this.info = { calls: r.info.render.calls, tris: r.info.render.triangles };
    let src = this.rt.texture, pw = this.w, ph = this.h; this.ds.forEach((d, i) => { this.dnU.tI.value = src; this.dnU.uPx.value.set(1 / pw, 1 / ph); this.dnU.uFirst.value = i ? 0 : 1; this.pass(this.dn, d); src = d.texture; pw = d.width; ph = d.height; });
    for (let i = this.ds.length - 2, s = this.ds.at(-1); i >= 0; i--) { this.upU.tI.value = s.texture; this.upU.tB.value = this.ds[i].texture; this.upU.uPx.value.set(1 / s.width, 1 / s.height); this.upU.uK.value = .62; this.pass(this.up, this.us[i]); s = this.us[i]; }
    this.finU.tI.value = this.rt.texture; this.finU.tB.value = this.us[0].texture; this.finU.uPx.value.set(1 / this.w, 1 / this.h); this.meter(); this.exp += (this.expT - this.exp) * (1 - Math.exp(-dt * (this.expT > this.exp ? 1.6 : 2.6))); const ins = room !== 'front' && room !== 'garden', k = dt < .001 ? 1 : 1 - Math.exp(-dt * 1.8); this.finU.uWB.value.lerp(ins ? V3(.96, 1, 1.07) : V3(1.01, 1, .97), k); this.finU.uExp.value = this.exp; this.pass(this.fin, null);
  }
  // eye adaptation: read back a tiny mip, centre-weighted log average
  meter(sync) {
    if (this.reading && !sync) return; const d = this.ds.at(-2) || this.ds.at(-1), n = d.width * d.height, b = new Uint16Array(n * 4), calc = () => { let s = 0, w = 0; for (let y = 0; y < d.height; y++) for (let x = 0; x < d.width; x++) { const i = (y * d.width + x) * 4, f = THREE.DataUtils.fromHalfFloat, l = .2126 * f(b[i]) + .7152 * f(b[i + 1]) + .0722 * f(b[i + 2]), dx = x / d.width - .5, dy = y / d.height - .5, k = Math.exp(-(dx * dx + dy * dy) * 5) * (l > 1.2 ? .25 : 1); s += Math.log(Math.max(l, 5e-4)) * k; w += k; } const L = Math.exp(s / w); this.avg = L; this.expT = Math.min(26, Math.max(.35, .262 * Math.pow(L, -.80) * 2 ** (this.state?.ev || 0))); };
    if (sync) { this.r.readRenderTargetPixels(d, 0, 0, d.width, d.height, b); calc(); return; } this.reading = true; this.r.readRenderTargetPixelsAsync(d, 0, 0, d.width, d.height, b).then(calc).catch(() => { }).finally(() => { this.reading = false; });
  }
}
export { ROOMS, roomAt };
