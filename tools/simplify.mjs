// node simplify.mjs in.bin out.bin : [u32 nv, u32 ni, f32 err, f32 ratio, f32 pos*3, f32 nrm*3, u32 idx] -> [u32 ni, u32 idx]
import fs from 'fs'; const { MeshoptSimplifier: S } = await import(process.env.MESHOPT || 'meshoptimizer'); await S.ready
const [, , list] = process.argv
for (const f of fs.readFileSync(list, 'utf8').trim().split('\n')) {
  const b = fs.readFileSync(f), ab = b.buffer.slice(b.byteOffset, b.byteOffset + b.length), h = new Uint32Array(ab, 0, 2), k = new Float32Array(ab, 8, 2), nv = h[0], ni = h[1], pos = new Float32Array(ab, 16, nv * 3), nr = new Float32Array(ab, 16 + nv * 12, nv * 3), idx = new Uint32Array(ab, 16 + nv * 24, ni)
  const [o] = S.simplifyWithAttributes(idx, pos, 3, nr, 3, [.012, .012, .012], null, Math.floor(ni * k[1] / 3) * 3, k[0], ['ErrorAbsolute']); fs.writeFileSync(f + '.out', Buffer.from(o.buffer, o.byteOffset, o.byteLength))
}
