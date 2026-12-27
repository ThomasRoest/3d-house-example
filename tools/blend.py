"""Scene -> Blender objects/materials, for preview renders and for the light bake."""
import bpy, os, math, numpy as np
from matlib import M
TEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'tex'); _mats = {}
lin = lambda c: [(v / 255) ** 2.2 for v in c]
def reset(): bpy.ops.wm.read_factory_settings(use_empty=True); _mats.clear()
def img(n, data=False):
    im = bpy.data.images.load(f'{TEX}/{n}.webp', check_existing=True)
    if data: im.colorspace_settings.name = 'Non-Color'
    return im
def material(name, bake=False):
    key = (name, bake)
    if key in _mats: return _mats[key]
    d = M[name]; m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = lambda t, **k: [(n := nt.nodes.new(t)), [setattr(n, a, b) for a, b in k.items()]][0]; L = nt.links.new
    out = N('ShaderNodeOutputMaterial'); at = N('ShaderNodeAttribute', attribute_name='tint'); mul = N('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); mul.inputs[0].default_value = 1; L(at.outputs['Color'], mul.inputs[6]); c = (*lin(d['col']), 1); src = None; tx = None
    if d['tex']:
        uv = N('ShaderNodeAttribute', attribute_name='UVMap'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / d['size'][0], 1 / d['size'][1], 1); L(uv.outputs['Vector'], mp.inputs[0])
        if d['tex'] != 'rawmetal': tx = N('ShaderNodeTexImage', image=img(d['tex'] + '_c')); L(mp.outputs[0], tx.inputs[0]); m2 = N('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); m2.inputs[0].default_value = 1; m2.inputs[7].default_value = c; L(tx.outputs[0], m2.inputs[6]); L(m2.outputs[2], mul.inputs[7])
    if tx is None: mul.inputs[7].default_value = c
    if d.get('glass'):
        t = N('ShaderNodeBsdfTransparent'); t.inputs[0].default_value = (.92, .93, .9, 1) if d['glass'] == 1 else (.5, .12, .04, 1); g = N('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value = .02; mx = N('ShaderNodeMixShader'); mx.inputs[0].default_value = 0 if bake else .10; L(t.outputs[0], mx.inputs[1]); L(g.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs[0])
    else:
        b = N('ShaderNodeBsdfPrincipled'); L(mul.outputs[2], b.inputs['Base Color']); b.inputs['Metallic'].default_value = 0 if bake else d['metal']; b.inputs['Roughness'].default_value = .8 if bake else max(.05, min(1, d['rough'] * (.5 if d['tex'] else 1))); last = b.outputs[0]
        if bake: b.inputs['Specular IOR Level'].default_value = 0
        if d['tex'] and not bake and os.path.exists(f"{TEX}/{d['tex']}_n.webp"): ni = N('ShaderNodeTexImage', image=img(d['tex'] + '_n', True)); L(mp.outputs[0], ni.inputs[0]); nm = N('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = d['nrm']; L(ni.outputs[0], nm.inputs['Color']); L(nm.outputs[0], b.inputs['Normal'])
        tr = d.get('trans') or d.get('leaf')
        if tr: tl = N('ShaderNodeBsdfTranslucent'); L(mul.outputs[2], tl.inputs[0]); mx = N('ShaderNodeMixShader'); mx.inputs[0].default_value = tr * .6; L(last, mx.inputs[1]); L(tl.outputs[0], mx.inputs[2]); last = mx.outputs[0]
        if d.get('glow') and not bake: e = N('ShaderNodeEmission'); e.inputs[0].default_value = (*lin(d['glow']), 1); e.inputs[1].default_value = 3 * d.get('glowk', 1); ad = N('ShaderNodeAddShader'); L(last, ad.inputs[0]); L(e.outputs[0], ad.inputs[1]); last = ad.outputs[0]
        if d.get('leaf') and tx: t = N('ShaderNodeBsdfTransparent'); mx = N('ShaderNodeMixShader'); gt = N('ShaderNodeMath', operation='GREATER_THAN'); gt.inputs[1].default_value = .5; L(tx.outputs[1], gt.inputs[0]); L(gt.outputs[0], mx.inputs[0]); L(t.outputs[0], mx.inputs[1]); L(last, mx.inputs[2]); last = mx.outputs[0]
        L(last, out.inputs[0])
    _mats[key] = m; return m
def mesh(name, parts_by_mat, bake=False, col=None):
    """parts_by_mat: [(mat, dict(v,f,n,uv,t))] -> single object"""
    V, F, Nn, U, T_, MI = [], [], [], [], [], []; b = 0; me = bpy.data.meshes.new(name); slots = {}
    for mt, p in parts_by_mat:
        if mt not in slots: slots[mt] = len(slots); me.materials.append(material(mt, bake))
        V.append(p['v']); F.append(p['f'] + b); Nn.append(p['n']); U.append(p['uv']); T_.append(p['t']); MI.append(np.full(len(p['f']), slots[mt])); b += len(p['v'])
    V, F, Nn, U, T_, MI = map(np.concatenate, (V, F, Nn, U, T_, MI)); nf = len(F); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(nf * 3); me.loops.foreach_set('vertex_index', F.astype(np.int32).ravel()); me.polygons.add(nf); me.polygons.foreach_set('loop_start', np.arange(0, nf * 3, 3, dtype=np.int32)); me.polygons.foreach_set('material_index', MI.astype(np.int32)); me.update(calc_edges=True)
    uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', U[F.ravel()].astype(np.float32).ravel()); a = me.color_attributes.new('tint', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[T_, np.ones(len(T_))].astype(np.float32).ravel())
    me.polygons.foreach_set('use_smooth', np.ones(nf, bool)); me.normals_split_custom_set_from_vertices(Nn.astype(np.float32)); ob = bpy.data.objects.new(name, me); (col or bpy.context.scene.collection).objects.link(ob); return ob
def world(strength=1.0, tint=(1, 1, 1)):
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']; e = nt.nodes.new('ShaderNodeTexEnvironment'); e.image = img('sky_c'); nt.links.new(e.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = strength
def sun(to, power, ang=.53, col=(1, .80, .58)):
    l = bpy.data.lights.new('sun', 'SUN'); l.energy = power; l.angle = math.radians(ang); l.color = col; o = bpy.data.objects.new('sun', l); from mathutils import Vector; o.rotation_euler = Vector(to).to_track_quat('Z', 'Y').to_euler(); bpy.context.scene.collection.objects.link(o); return o
def lamps(s, k=1.0):
    for i, d in enumerate(s.lamps): l = bpy.data.lights.new(f'lamp{i}', 'POINT'); l.energy = d['w'] * k; l.color = d['c']; l.shadow_soft_size = d['r']; o = bpy.data.objects.new(f'lamp{i}', l); o.location = d['p']; bpy.context.scene.collection.objects.link(o)
def camera(p, t, fov=50, res=(640, 800)):
    from mathutils import Vector; sc = bpy.context.scene; c = bpy.data.objects.get('cam') or bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    if c.name not in sc.collection.objects: sc.collection.objects.link(c)
    c.location = p; c.rotation_euler = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); c.data.sensor_fit = 'VERTICAL'; c.data.angle = math.radians(fov); sc.camera = c; sc.render.resolution_x, sc.render.resolution_y = res
def instances(s, protos):
    """protos: name -> object (hidden); s.inst: placements"""
    for k, L in s.inst.items():
        for q in L: o = bpy.data.objects.new(k, protos[k].data); o.location = q[:3]; o.rotation_euler = (q[5], q[6], q[3]); o.scale = (q[4],) * 3; bpy.context.scene.collection.objects.link(o)
