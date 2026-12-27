// meshopt-compress the raw vertex/index streams: node pack.mjs in/ assets/
import fs from 'fs'; const { MeshoptEncoder: E } = await import(process.env.MESHOPT || 'meshoptimizer'); await E.ready   // MESHOPT=/path/to/meshoptimizer/index.js if it is not installed next to tools/
const [, , D, O] = process.argv, man = JSON.parse(fs.readFileSync(D + '/man.json')), raw = fs.readFileSync(D + '/raw.bin'), out = []; let at = 0
const put = b => { const a = at; out.push(b); at += b.length; const p = (4 - at % 4) % 4; if (p) { out.push(new Uint8Array(p)); at += p } return [a, b.length] }
for (const g of man.groups) {
  const V = new Uint8Array(raw.buffer.slice(raw.byteOffset + g.at, raw.byteOffset + g.at + g.nv * 32)), I = new Uint32Array(raw.buffer.slice(raw.byteOffset + g.at + g.nv * 32, raw.byteOffset + g.at + g.nv * 32 + g.ni * 4))
  const [rm, n] = E.reorderMesh(I, true, true), W = new Uint8Array(n * 32); for (let i = 0; i < g.nv; i++) if (rm[i] !== 0xffffffff) W.set(V.subarray(i * 32, i * 32 + 32), rm[i] * 32)
  g.nv = n; g.v = put(E.encodeVertexBuffer(W, n, 32)); g.i = put(E.encodeIndexBuffer(new Uint8Array(I.buffer), g.ni, 4)); delete g.at
}
fs.writeFileSync(O + '/house.bin', Buffer.concat(out.map(b => Buffer.from(b.buffer, b.byteOffset, b.length)))); fs.writeFileSync(O + '/house.json', JSON.stringify(man)); console.log('house.bin', (at / 1e6).toFixed(1), 'MB')
