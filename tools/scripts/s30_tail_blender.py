# Stage 30: big fluffy costume tail for the podyezd encounter (reference video: red/black/white fursuit tail).
# Root at the origin, tail along +X (~1 m), gentle S-curve upward. Core tube + several hundred fur clumps for a fluffy silhouette.
# 3 material slots: TailRed, TailBlack, TailWhite. Export FBX (cm in UE).
# blender -b -P s30_tail_blender.py -- out.fbx
import bpy, bmesh, math, random, sys
from mathutils import Vector, Matrix, Quaternion

out = sys.argv[sys.argv.index('--') + 1]
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)

L = 1.0
def center(t):
    # gentle S: up then slightly down at the tip
    return Vector((t * L, 0.0, 0.10 * math.sin(t * math.pi * 0.9) + 0.05 * t))
def radius(t):
    # root 7 cm -> bushy 17 cm -> narrowing to a soft tip
    if t < 0.42: return 0.07 + (0.17 - 0.07) * math.sin(t / 0.42 * math.pi / 2)
    return 0.02 + (0.17 - 0.02) * max(0.0, math.cos(min(1.0, (t - 0.42) / 0.58) * math.pi / 2)) ** 0.8
def color_of(t, ang):
    if t > 0.84: return 2                      # white tip
    if 0.56 < t < 0.70: return 1               # black band
    if math.sin(ang) < -0.55 and t > 0.15: return 2  # white underside streak
    return 0

def frame(t):
    d = (center(min(1, t + 0.01)) - center(max(0, t - 0.01))).normalized()
    up = Vector((0, 0, 1)); side = d.cross(up).normalized(); up2 = side.cross(d).normalized()
    return d, side, up2

mesh = bpy.data.meshes.new('SM_S30_FluffyTail')
obj = bpy.data.objects.new('SM_S30_FluffyTail', mesh)
bpy.context.scene.collection.objects.link(obj)
for n, col in (('TailRed', (0.62, 0.05, 0.035, 1)), ('TailBlack', (0.025, 0.022, 0.022, 1)), ('TailWhite', (0.86, 0.84, 0.80, 1))):
    m = bpy.data.materials.new(n); m.diffuse_color = col; obj.data.materials.append(m)

bm = bmesh.new()
# ---- core tube
SEG, RING = 40, 14
rings = []
for i in range(SEG + 1):
    t = i / SEG; c = center(t); d, s, u = frame(t); r = radius(t) * 0.78
    ring = []
    for j in range(RING):
        a = 2 * math.pi * j / RING
        ring.append(bm.verts.new(c + (s * math.cos(a) + u * math.sin(a)) * r))
    rings.append(ring)
tip = bm.verts.new(center(1.0) + frame(1.0)[0] * 0.03)
for i in range(SEG):
    for j in range(RING):
        a, b = rings[i][j], rings[i][(j + 1) % RING]
        c2, d2 = rings[i + 1][(j + 1) % RING], rings[i + 1][j]
        f = bm.faces.new((a, b, c2, d2)); f.material_index = color_of((i + 0.5) / SEG, 2 * math.pi * (j + 0.5) / RING)
for j in range(RING):
    f = bm.faces.new((rings[SEG][j], rings[SEG][(j + 1) % RING], tip)); f.material_index = 2
root = bm.verts.new(center(0.0) - frame(0.0)[0] * 0.01)
for j in range(RING):
    f = bm.faces.new((rings[0][(j + 1) % RING], rings[0][j], root)); f.material_index = 0

# ---- fur clumps: 4-sided cones leaning back along the tail and outwards
N = 900
for k in range(N):
    t = random.random() ** 0.85 * 0.98 + 0.01
    a = random.uniform(0, 2 * math.pi)
    c = center(t); d, s, u = frame(t)
    nrm = (s * math.cos(a) + u * math.sin(a)).normalized()
    base = c + nrm * radius(t) * random.uniform(0.62, 0.8)
    ln = radius(t) * random.uniform(0.55, 1.05) + 0.03
    lean = random.uniform(0.45, 0.85)
    dirv = (nrm * (1 - lean) + d * lean + Vector((random.uniform(-.15, .15), random.uniform(-.15, .15), random.uniform(-.1, .2)))).normalized()
    w = ln * random.uniform(0.22, 0.34)
    side = dirv.cross(nrm)
    if side.length < 1e-4: side = s
    side.normalize(); up = side.cross(dirv).normalized()
    vs = [bm.verts.new(base + side * w), bm.verts.new(base + up * w), bm.verts.new(base - side * w), bm.verts.new(base - up * w)]
    tipv = bm.verts.new(base + dirv * ln)
    mi = color_of(min(1, t + 0.04), a)
    for q in range(4):
        f = bm.faces.new((vs[q], vs[(q + 1) % 4], tipv)); f.material_index = mi
bm.normal_update()
bm.to_mesh(mesh); bm.free()
for p in mesh.polygons: p.use_smooth = True
bpy.context.view_layer.objects.active = obj; obj.select_set(True)
mod = obj.modifiers.new('wn', 'WEIGHTED_NORMAL'); bpy.ops.object.modifier_apply(modifier=mod.name)
print('TAIL verts', len(mesh.vertices), 'faces', len(mesh.polygons))
bpy.ops.export_scene.fbx(filepath=out, use_selection=True, object_types={'MESH'}, bake_anim=False,
                         axis_forward='-Y', axis_up='Z', global_scale=1.0, apply_unit_scale=True, mesh_smooth_type='FACE')
print('TAIL exported', out)
