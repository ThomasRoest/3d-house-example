"""Blender cloth sims (mohair throw, duvet, towels) cached as grids -> tools/cache/*.npy"""
import bpy, numpy as np, sys, math, os
C = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cache')
def sim(name, nx, ny, w, d, init, colliders, frames=70, mass=.25, bend=.6, stiff=15, q=6, shrink=0, pin=None, noise=.01, damp=5):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; r = np.random.default_rng(3); u, v = np.meshgrid(np.linspace(0, 1, nx), np.linspace(0, 1, ny), indexing='ij'); P = init(u, v) + r.normal(0, noise, (nx, ny, 3)) * [.2, .2, 1]
    me = bpy.data.meshes.new('c'); id_ = np.arange(nx * ny).reshape(nx, ny); F = np.stack([id_[:-1, :-1], id_[1:, :-1], id_[1:, 1:], id_[:-1, 1:]], -1).reshape(-1, 4); me.from_pydata(P.reshape(-1, 3).tolist(), [], F.tolist()); ob = bpy.data.objects.new('c', me); sc.collection.objects.link(ob)
    for (a, b, bev) in colliders:
        bpy.ops.mesh.primitive_cube_add(size=1, location=[(p + q_) / 2 for p, q_ in zip(a, b)]); k = bpy.context.object; k.scale = [q_ - p for p, q_ in zip(a, b)]; bpy.ops.object.transform_apply(scale=True); m = k.modifiers.new('b', 'BEVEL'); m.width = bev; m.segments = 4; k.modifiers.new('s', 'SUBSURF').levels = 1; bpy.ops.object.convert(target='MESH'); k.modifiers.new('c', 'COLLISION'); k.collision.thickness_outer = .012; k.collision.cloth_friction = 25; k.collision.damping = .6
    m = ob.modifiers.new('cl', 'CLOTH'); s = m.settings; s.quality = q; s.mass = mass; s.tension_stiffness = s.compression_stiffness = stiff; s.shear_stiffness = stiff * .5; s.bending_stiffness = bend; s.air_damping = 2; s.tension_damping = s.compression_damping = damp; s.shrink_min = shrink; c = m.collision_settings; c.use_collision = True; c.collision_quality = 3; c.distance_min = .008; c.use_self_collision = True; c.self_distance_min = .008
    if pin is not None: g = ob.vertex_groups.new(name='p'); g.add([int(i) for i in id_[pin(u, v)]], 1, 'ADD'); s.vertex_group_mass = 'p'
    m.point_cache.frame_end = frames; sc.frame_end = frames
    for f in range(1, frames + 1): sc.frame_set(f)
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); a = np.empty(nx * ny * 3, np.float32); ev.data.vertices.foreach_get('co', a); a = a.reshape(nx, ny, 3); np.save(f'{C}/{name}.npy', a); print('cloth', name, a.min((0, 1)).round(2), a.max((0, 1)).round(2), flush=True)
def throw():   # bed 1.7 x 2.05, mattress top .52, foot at y=0 ; throw drapes over foot and one side, with rucked folds
    def f(u, v): x = -.62 + 2.05 * u; y = -.70 + 1.62 * v; a = .22; on = np.clip((v - .30) / .25, 0, 1) * np.clip((u - .30) / .12, 0, 1); ruck = on * (.030 + .045 * np.maximum(0, np.sin(u * 17 + 1.6 * np.sin(v * 4) + 2 * v)) ** 1.5); return np.stack([x * math.cos(a) - y * math.sin(a) + .02, x * math.sin(a) + y * math.cos(a) - .12, .565 + ruck], -1)
    sim('throw', 84, 68, 0, 0, f, [((0, 0, .12), (1.7, 2.05, .545), .06), ((-3, -3, -.1), (4, 4, .0), .02)], 75, .35, 1.2, 18, pin=lambda u, v: (u > .42) & (v > .50) & (u < .97) & (v < .95), noise=.003)
def duvet():
    def f(u, v): x = -.42 + 2.54 * u; y = .02 + 1.62 * v; return np.stack([x, y, .66 + .025 * np.sin(u * 23 + 3 * np.sin(v * 7)) * np.sin(v * 17 + u * 4)], -1)
    sim('duvet', 90, 60, 0, 0, f, [((0, -.02, .12), (1.7, 2.05, .515), .06), ((-3, -3, -.1), (4, 4, .0), .02)], 55, .45, 4.5, 25, shrink=-.05)
def towel():   # hanging over a counter edge at y=0,z=.9 (front is -y)
    def f(u, v): x = .26 * (u - .5); y = -.22 + .30 * v; return np.stack([x * (1 + .1 * v), y, .915 + 0 * u + .01 * np.sin(u * 17)], -1)
    sim('towel', 30, 46, 0, 0, f, [((-1, 0, 0), (1, .6, .90), .012), ((-1, -.045, .1), (1, .1, .86), .01)], 60, .2, .3, 12, pin=lambda u, v: v > .93)
def pooltowel():
    def f(u, v): return np.stack([.62 * (u - .5), -.30 + .62 * v, .12 + .012 * np.sin(u * 14) * np.sin(v * 9)], -1)
    sim('pooltowel', 40, 40, 0, 0, f, [((-2, -1.2, -.5), (2, 0.06, .05), .02)], 60, .3, 1.5, 14)
if __name__ == '__main__': [f() for f in (throw, duvet, towel, pooltowel) if f.__name__ in sys.argv[1:]]
