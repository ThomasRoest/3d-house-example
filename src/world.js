// Loads the baked house (geometry, light, textures) and turns it into three.js meshes with the uber material.
import * as THREE from 'three';
import { EXRLoader } from '../vendor/EXRLoader.js';
import { MeshoptDecoder } from '../vendor/meshopt_decoder.module.js';
import * as SH from './shaders.js';

export const b2t = (x, y, z) => new THREE.Vector3(x, z, -y);   // blender z-up -> three y-up
const lin = c => new THREE.Vector3(...c.map(v => (v / 255) ** 2.2));

// Every room gets a reflection probe: position and box in plan coordinates
export const ROOMS = {
  living: [[5.6, 4.0, 1.35], [.5, 1.5, 0, 10.4, 6.8, 2.6]], hall: [[11.5, 3.6, 1.7], [10.55, 1.5, 0, 14, 6.8, 5.5]], studio: [[2.9, 8.9, 1.6], [.5, 6.95, 0, 5.4, 11.6, 5.5]],
  dining: [[8.6, 7.6, 1.5], [5.55, 6.95, 0, 11.9, 11.6, 2.6]], kitchen: [[14.6, 8.0, 1.55], [12.05, 6.95, 0, 18.4, 11.6, 2.6]], util: [[20.4, 9, 1.5], [18.55, 6.95, 0, 22.3, 11.5, 2.6]], garage: [[15.6, 3.4, .5], [14.3, 1.8, -1.2, 22.3, 6.8, 2.6]],
  master: [[4.6, 2.9, 4.4], [.5, 1.5, 2.9, 7.1, 6.8, 5.5]], dress: [[8.8, 4.1, 4.4], [7.25, 1.5, 2.9, 10.4, 6.8, 5.5]], corridor: [[11.5, 7.6, 4.5], [5.55, 6.95, 2.9, 22.3, 8.2, 5.5]], guest: [[18.5, 4.6, 4.4], [14.15, 1.8, 2.9, 22.3, 6.8, 5.5]], bed2: [[8.6, 9.6, 4.4], [5.55, 8.35, 2.9, 9.95, 11.45, 5.5]],
  bath: [[12.6, 9.6, 4.5], [10.1, 8.35, 2.9, 14.1, 11.45, 5.5]], atelier: [[18.2, 9.6, 4.5], [14.25, 8.35, 2.9, 22.3, 11.45, 5.5]], front: [[15.4, -9.6, .7], null], garden: [[9.5, 14.7, 1.7], null],
};
export function roomAt(p) { // p: three.js position
  const x = p.x, y = -p.z, z = p.y; let best = null;
  for (const k in ROOMS) { const b = ROOMS[k][1]; if (b && x > b[0] - .08 && x < b[3] + .08 && y > b[1] - .08 && y < b[4] + .08 && z > b[2] - .1 && z < b[5] + .1) { best = k; break; } }
  return best || (y < 7 ? 'front' : 'garden');
}

export async function loadAssets(q, progress) {
  const base = new URL('../assets/', import.meta.url).href; let done = 0, total = 1;
  const tick = (n, l) => { done += n; progress(Math.min(done / total, 1), l); };
  const man = await (await fetch(base + 'house.json')).json(), mats = await (await fetch(base + 'materials.json')).json();
  const texNames = new Set(), used = new Set(man.groups.map(g => g.m)); for (const k of used) { const t = mats[k].tex; if (!t) continue; if (t !== 'rawmetal') texNames.add(t + '_c'); if (!mats[k].atlas) { texNames.add(t + '_n'); if (!mats[k].leaf) texNames.add(t + '_r'); } }
  texNames.add('art4_n'); total = 22 + texNames.size * .35 + 8;
  const bin = (async () => {
    const r = await fetch(base + 'house.bin'), len = +r.headers.get('content-length') || 0, rd = r.body.getReader(), parts = []; let n = 0;
    for (;;) { const { done: d, value } = await rd.read(); if (d) break; parts.push(value); n += value.length; tick(22 * value.length / Math.max(len, 17e6), 'Building the house'); }
    const out = new Uint8Array(n); let o = 0; for (const p of parts) { out.set(p, o); o += p.length; } return out;
  })();
  const tex = {}, names = [...texNames, 'sky_c'], bmpOpt = { imageOrientation: 'flipY', premultiplyAlpha: 'none', colorSpaceConversion: 'none' };
  const loadTex = async n => {
    const r = await fetch(`${base}tex/${n}.webp`); if (!r.ok) { tick(.35); return; } let bmp = await createImageBitmap(await r.blob(), bmpOpt); const cap = n === 'sky_c' ? 4096 : n.endsWith('_r') ? Math.min(q.tex, 1024) : n.endsWith('_n') ? Math.min(q.tex, 1024) : q.tex;
    if (Math.max(bmp.width, bmp.height) > cap) { const s = cap / Math.max(bmp.width, bmp.height); bmp = await createImageBitmap(bmp, { resizeWidth: bmp.width * s | 0, resizeHeight: bmp.height * s | 0, resizeQuality: 'high', premultiplyAlpha: 'none', colorSpaceConversion: 'none' }); }
    const t = new THREE.Texture(bmp); t.flipY = false; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = n.endsWith('_c') ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.anisotropy = q.aniso; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.needsUpdate = true; tex[n] = t; tick(.35, 'Laying parquet and sandstone');
  };
  const queue = names.slice(); const work = Array.from({ length: 6 }, async () => { while (queue.length) await loadTex(queue.shift()); });
  const exr = new EXRLoader(); exr.setDataType(THREE.HalfFloatType);
  const lms = Promise.all(['sky', 'sunA', 'sunB', 'lamps'].map(async c => { const r = await fetch(`${base}lm_${c}.exr`); let t; if (r.ok) { const d = exr.parse(await r.arrayBuffer()); t = new THREE.DataTexture(d.data, d.width, d.height, d.format, d.type); t.minFilter = t.magFilter = THREE.LinearFilter; t.generateMipmaps = false; } else t = new THREE.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1); t.needsUpdate = true; tick(2, 'Letting the light settle'); return t; }));
  const [b, lm] = await Promise.all([bin, lms, ...work]); await MeshoptDecoder.ready; return { man, mats, bin: b, tex, lm };
}

const attr = (a, n, norm = true) => new THREE.BufferAttribute(a, n, norm);
function geometry(g, bin) {
  const V = new Uint8Array(g.nv * 32), I = g.nv > 65535 ? new Uint32Array(g.ni) : new Uint16Array(g.ni); MeshoptDecoder.decodeVertexBuffer(V, g.nv, 32, bin.subarray(g.v[0], g.v[0] + g.v[1])); MeshoptDecoder.decodeIndexBuffer(new Uint8Array(I.buffer), g.ni, I.BYTES_PER_ELEMENT, bin.subarray(g.i[0], g.i[0] + g.i[1]));
  const n = g.nv, D = new DataView(V.buffer), P = new Uint16Array(n * 4), N = new Int8Array(n * 4), U = new Uint16Array(n * 2), T = new Uint8Array(n * 4), L = new Uint8Array(n * 12);
  for (let i = 0; i < n; i++) { const o = i * 32; for (let k = 0; k < 3; k++) { P[i * 4 + k] = D.getUint16(o + k * 2, true); N[i * 4 + k] = D.getInt8(o + 8 + k); T[i * 4 + k] = V[o + 16 + k]; } U[i * 2] = D.getUint16(o + 12, true); U[i * 2 + 1] = D.getUint16(o + 14, true); for (let k = 0; k < 12; k++) L[i * 12 + k] = V[o + 20 + k]; }
  const G = new THREE.BufferGeometry(); G.setIndex(new THREE.BufferAttribute(I, 1)); G.setAttribute('position', attr(P, 4)); G.setAttribute('aNrm', attr(N, 4)); G.setAttribute('uv', attr(U, 2)); G.setAttribute('aTint', attr(T, 4));
  if (g.t === 'vc') { const b = new THREE.InterleavedBuffer(L, 12); for (let k = 0; k < 4; k++) G.setAttribute('aL' + k, new THREE.InterleavedBufferAttribute(b, 3, k * 3, true)); }
  if (g.t === 'lm') { const q = new Uint16Array(n * 2), W = new Uint16Array(L.buffer); for (let i = 0; i < n; i++) { q[i * 2] = W[i * 6]; q[i * 2 + 1] = W[i * 6 + 1]; } G.setAttribute('aLm', attr(q, 2)); }
  const lo = new THREE.Vector3(...g.lo), ex = new THREE.Vector3(...g.ex); G.boundingSphere = new THREE.Sphere(lo.clone().addScaledVector(ex, .5), ex.length() / 2 + .01); G.boundingBox = new THREE.Box3(lo, lo.clone().add(ex)); return G;
}

export function buildWorld(A, U, q) {
  const { man, mats, bin, tex } = A, root = new THREE.Group(), white = new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1); white.needsUpdate = true; U.uLMax.value = man.lmax;
  const W = { root, meshes: [], casters: [], glass: [], nodes: {}, inst: [], probes: {}, man };
  for (const k in ROOMS) { const [p, b] = ROOMS[k], c = b2t(...p); W.probes[k] = { name: k, pos: c, env: { value: null }, box: { value: b ? 1 : 0 }, lo: { value: b ? new THREE.Vector3(b[0], b[2], -b[4]) : new THREE.Vector3() }, hi: { value: b ? new THREE.Vector3(b[3], b[5], -b[1]) : new THREE.Vector3() }, epos: { value: c } }; }
  const shared = keys => Object.fromEntries(keys.map(k => [k, U[k]])), G_ = ['uSunDir', 'uSunCol', 'uSunR', 'sShadow0', 'sShadow1', 'sDepth0', 'uShMat0', 'uShMat1', 'uShInfo', 'uJit', 'uTime', 'uWind', 'uProbe', 'uELod', 'uFog', 'uFogK', 'uClip', 'uLCol', 'uLMax', 'tLM', 'uFire', 'uFireC', 'uLampK', 'uDebug'];
  const quality = { BLOCK_N: q.block, PCF_N: q.pcf }, frag0 = SH.common + SH.sunLib + SH.uberFrag, sway = { oak: .010, oak2: .010, beech: .012, beech2: .012, maple: .02, pine: .006, pine1: .006, spruce: .004, fern_big: .035, fern_small: .04, hosta: .03, hydrangea: .02, tuft: .5, shrub: .015, rhodo: .008, far_oak: .008, far_beech: .009, far_beech2: .009 };
  function material(g, tag) {
    const m = mats[g.m], D = { ...quality }, t = m.tex; if (tag === 'lm') D.LM = ''; if (tag === 'vc') D.VC = ''; if (tag === 'inst') { D.INST = ''; D.WINDAMP = (sway[g.z] || 0).toFixed(4); D.FLUTTER = m.leaf && sway[g.z] ? '.006' : '.0'; }
    const tc = t && tex[t + '_c'], tn = t && tex[t + '_n'], tr = t && tex[t + '_r']; if (tc) D.MAP = ''; if (tn && !(tag === 'inst' && m.leaf && g.z.startsWith('far'))) D.NMAP = ''; if (tr) D.RMAP = ''; if (m.leaf) { D.LEAF = ''; D.A2C = q.msaa > 0 ? '.02' : '.5'; } if (m.double || m.leaf) D.DOUBLE = ''; if (m.sheen) D.SHEEN = ''; if (m.coat) D.COAT = ''; if (m.glow) D.GLOW = ''; if ({ frame: 1, frame_red: 1, steel: 1 }[g.m]) D.MATTE = '.3'; if ({ sandflags: 1, asphalt: 1, walkway: 1, setts: 1, sandslab: 1 }[g.m] && g.z !== 'living') D.WET = { sandflags: '.95', asphalt: '.75', walkway: '.75', setts: '.5', sandslab: '.7' }[g.m]; if (m.tiles) D.TILES = m.tiles[0].toFixed(3);
    const z = tag === 'inst' ? 'ext' : g.z, out = z === 'ext' || z === 'site', pr = W.probes[out ? 'front' : z] || W.probes.front; if (out) D.TWOENV = '';
    return new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, defines: D, vertexShader: SH.common + SH.uberVert, fragmentShader: frag0, side: m.double || m.leaf ? THREE.DoubleSide : THREE.FrontSide, alphaToCoverage: !!m.leaf && q.msaa > 0, uniforms: { ...shared(G_), tC: { value: tc || white }, tN: { value: tn || white }, tR: { value: tr || white }, uCol: { value: lin(m.col) }, uPar: { value: new THREE.Vector4(m.rough, m.metal, m.nrm, m.leaf || m.trans || 0) }, uGlow: { value: m.glow ? lin(m.glow).multiplyScalar(1.5 * (m.glowk || 1)) : new THREE.Vector3() }, uSheen: { value: m.sheen ? lin(m.sheen).multiplyScalar(.9) : new THREE.Vector3() }, uCoat: { value: m.coat || 0 }, uGain: { value: out ? 1 : 2.3 }, tEnv: pr.env, tEnv2: W.probes.garden.env, uEPos: pr.epos, uELo: pr.lo, uEHi: pr.hi, uEBox: pr.box, uPLo: { value: new THREE.Vector3(...g.lo) }, uPEx: { value: new THREE.Vector3(...g.ex) }, uULo: { value: new THREE.Vector2(...g.ul) }, uUEx: { value: new THREE.Vector2(...g.ue) } } });
  }
  function depthMat(mat, leaf) { const d = {}; for (const k of ['VC', 'LM', 'INST', 'LEAF', 'WINDAMP', 'FLUTTER']) if (k in mat.defines) d[k] = mat.defines[k]; if (leaf) d.LEAF = ''; return new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, defines: d, vertexShader: SH.common + SH.uberVert, fragmentShader: 'precision highp float;' + SH.depthFrag, side: THREE.DoubleSide, uniforms: mat.uniforms }); }
  const add = (mesh, g) => { mesh.matrixAutoUpdate = false; mesh.userData.g = g; mesh.userData.main = mesh.material; mesh.userData.depth = depthMat(mesh.material, !!mats[g.m].leaf); W.meshes.push(mesh); W.casters.push(mesh); return mesh; };
  const protos = {};
  for (const g of man.groups) {
    const G = geometry(g, bin), m = mats[g.m];
    if (g.t === 'proto') { (protos[g.z] ||= []).push([g, G]); continue; }
    if (m.glass) {
      const mt = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, defines: { ...quality, ...(g.m === 'glass' ? { PANE: '' } : {}) }, vertexShader: SH.common + SH.uberVert, fragmentShader: SH.common + SH.sunLib + SH.glassFrag, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, uniforms: { ...shared(G_), ...shared(['tGEnv', 'uGPos', 'uGLo', 'uGHi', 'uGBox']), uTintA: { value: m.glass === 2 ? .55 : g.m === 'carglass' ? .22 : .06 }, uCol: { value: lin(m.col) }, uPLo: { value: new THREE.Vector3(...g.lo) }, uPEx: { value: new THREE.Vector3(...g.ex) }, uULo: { value: new THREE.Vector2() }, uUEx: { value: new THREE.Vector2(1, 1) } } });
      const me = new THREE.Mesh(G, mt); me.renderOrder = 5; me.matrixAutoUpdate = false; root.add(me); W.glass.push(me); continue;
    }
    const mesh = add(new THREE.Mesh(G, material(g, g.t)), g);
    if (g.n) { let nd = W.nodes[g.n]; if (!nd) { const d = man.nodes[g.n]; nd = W.nodes[g.n] = new THREE.Group(); nd.userData = { d, k: 0, to: 0 }; nd.position.copy(b2t(...d.p)); root.add(nd); } mesh.position.copy(nd.position).negate(); mesh.updateMatrix(); G.boundingSphere.radius += 1.2; nd.add(mesh); } else root.add(mesh);
  }
  // instanced vegetation. Grass tufts are scattered here, not stored.
  const inst = { ...man.inst }, near = [...(man.inst.dryleaf || []), ...man.inst.hosta, ...man.inst.ivy]; let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  if (q.grass > 0) { inst.tuft = []; for (const [x0, y0, x1, y1, z] of man.tufts) { const n = Math.min(26000, (x1 - x0) * (y1 - y0) * (y0 > 0 ? 30 : 34) * q.grass) | 0; for (let i = 0; i < n; i++) { const x = x0 + rnd() * (x1 - x0), y = y0 + rnd() * (y1 - y0), k = .55 + rnd() * .5, verge = y < 0; let bd = 1e9, bl = null; if (i % 24 === 0 || !tuftL) { for (const a of near) { const d = (a[0] - x) ** 2 + (a[1] - y) ** 2; if (d < bd) { bd = d; bl = a; } } var tuftL = bl; } const t = .82 + rnd() * .3; inst.tuft.push([x, y, z - .005, rnd() * 6.28, k * (verge ? .8 : .62), 0, 0, verge ? t * 1.05 : t * .9, t, verge ? t * .8 : t * .85, ...tuftL.slice(10)]); } } }
  const C = new THREE.Matrix4().set(1, 0, 0, 0, 0, 0, 1, 0, 0, -1, 0, 0, 0, 0, 0, 1), Ci = C.clone().invert(), M = new THREE.Matrix4(), R = new THREE.Matrix4(), T = new THREE.Matrix4();
  for (const k in inst) {
    if (!protos[k] || !inst[k].length) continue; const L = inst[k], n = L.length, tint = new Float32Array(n * 3), light = new THREE.InstancedBufferAttribute(new Float32Array(n * 3), 3), src = new Float32Array(n * 12), mat = new Float32Array(n * 16); let c = new THREE.Vector3();
    L.forEach((a, i) => { M.makeRotationZ(a[3]).multiply(R.makeRotationY(a[6])).multiply(T.makeRotationX(a[5])).scale(new THREE.Vector3(a[4], a[4], a[4])); M.setPosition(a[0], a[1], a[2]); M.premultiply(C).multiply(Ci); M.toArray(mat, i * 16); tint.set(a.slice(7, 10), i * 3); src.set(a.slice(10, 22), i * 12); });
    W.inst.push({ light, src, n, k });
    for (const [g, G] of protos[k]) { G.setAttribute('iTint', new THREE.InstancedBufferAttribute(tint, 3)); G.setAttribute('iLight', light); const me = new THREE.InstancedMesh(G, material(g, 'inst'), n); me.instanceMatrix = new THREE.InstancedBufferAttribute(mat, 16); me.frustumCulled = false; add(me, g); if (k === 'tuft' || k === 'dryleaf') { W.casters.pop(); me.userData.small = true; } root.add(me); }
  }
  return W;
}
