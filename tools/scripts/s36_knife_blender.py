# Stage 36: the hero's knife - a big Soviet kitchen knife: 19 cm blade with a deep heel and a wedge section, steel bolster,
# wooden scales on three brass rivets. Built in metres, +X = tip, +Z = spine, origin = middle of the handle (the grip).
# blender -b -P s36_knife_blender.py -- <out.fbx>
import bpy, bmesh, sys, math
from mathutils import Vector

out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
CM = 0.01
GRIP_X = -5.6          # handle centre in knife coordinates (cm); becomes the origin

me = bpy.data.meshes.new('SM_DvorKnife')
ob = bpy.data.objects.new('SM_DvorKnife', me)
bpy.context.scene.collection.objects.link(ob)
for n in ('Steel', 'Wood', 'Brass'):
    me.materials.append(bpy.data.materials.new(n))
bm = bmesh.new()


def V(x, y, z):
    return bm.verts.new(((x - GRIP_X) * CM, y * CM, z * CM))


def quad(a, b, c, d, mat):
    f = bm.faces.new((a, b, c, d)); f.material_index = mat; f.smooth = True


def tri(a, b, c, mat):
    f = bm.faces.new((a, b, c)); f.material_index = mat; f.smooth = True


def smooth(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- blade
X0, X1 = 1.5, 20.6


def spine(x):
    return 1.32 - 1.55 * smooth(11.5, X1, x) ** 1.6


def edge(x):
    # deep heel, long belly rising to the tip
    return -3.15 + 2.95 * ((x - X0) / (X1 - X0)) ** 2.3


N = 34
rows = []
for i in range(N):
    u = i / (N - 1)
    x = X0 + (X1 - X0) * (u ** 0.9)
    zt, zb = spine(x), edge(x)
    h = zt - zb
    taper = 1.0 - 0.72 * smooth(8.0, X1, x)          # the blade thins toward the tip
    ts = 0.125 * taper                               # half thickness at the spine
    zm = zb + h * 0.55                               # where the flat ends
    zv = zb + min(0.62, h * 0.42)                    # bevel line
    row = {
        'tl': V(x, +ts, zt), 'tr': V(x, -ts, zt),
        'ml': V(x, +ts * 0.80, zm), 'mr': V(x, -ts * 0.80, zm),
        'bl': V(x, +ts * 0.36, zv), 'br': V(x, -ts * 0.36, zv),
        'e': V(x, 0.0, zb)}
    rows.append(row)
for a, b in zip(rows[:-1], rows[1:]):
    quad(a['tl'], b['tl'], b['tr'], a['tr'], 0)      # spine
    quad(a['ml'], b['ml'], b['tl'], a['tl'], 0)      # left flat
    quad(a['bl'], b['bl'], b['ml'], a['ml'], 0)
    quad(a['e'], b['e'], b['bl'], a['bl'], 0)        # left bevel
    quad(a['tr'], b['tr'], b['mr'], a['mr'], 0)      # right flat
    quad(a['mr'], b['mr'], b['br'], a['br'], 0)
    quad(a['br'], b['br'], b['e'], a['e'], 0)        # right bevel
h0 = rows[0]
for a, b, c in ((h0['tl'], h0['tr'], h0['mr']), (h0['tl'], h0['mr'], h0['ml']), (h0['ml'], h0['mr'], h0['br']), (h0['ml'], h0['br'], h0['bl']), (h0['bl'], h0['br'], h0['e'])):
    tri(a, b, c, 0)                                  # heel
t = rows[-1]
tri(t['tl'], t['tr'], t['e'], 0)


# ---------------------------------------------------------------- handle / bolster: lofted rounded sections
def section(x, zc, hh, hw, power=3.2, n=18):
    vs = []
    for k in range(n):
        a = 2 * math.pi * k / n
        c, s = math.cos(a), math.sin(a)
        y = hw * (abs(c) ** (2 / power)) * (1 if c >= 0 else -1)
        z = hh * (abs(s) ** (2 / power)) * (1 if s >= 0 else -1)
        vs.append(V(x, y, zc + z))
    return vs


def loft(secs, mat, cap_start=True, cap_end=True):
    for a, b in zip(secs[:-1], secs[1:]):
        n = len(a)
        for k in range(n):
            quad(a[k], a[(k + 1) % n], b[(k + 1) % n], b[k], mat)
    if cap_start:
        f = bm.faces.new(list(reversed(secs[0]))); f.material_index = mat
    if cap_end:
        f = bm.faces.new(secs[-1]); f.material_index = mat


# bolster: steel collar between the blade and the wood
loft([section(0.45, -0.05, 1.30, 0.80), section(0.75, -0.08, 1.42, 0.86), section(1.45, -0.12, 1.46, 0.84), section(1.75, -0.1, 1.36, 0.5)], 0)
# wooden handle: a little belly for the palm, a drop at the butt
hs = []
for x, zc, hh, hw in ((-11.9, -0.30, 1.05, 0.62), (-11.5, -0.28, 1.28, 0.80), (-10.4, -0.20, 1.40, 0.90), (-8.6, -0.05, 1.34, 0.92), (-6.4, 0.02, 1.24, 0.90),
                      (-4.2, 0.02, 1.20, 0.88), (-2.2, -0.02, 1.24, 0.86), (-0.6, -0.04, 1.30, 0.84), (0.45, -0.05, 1.27, 0.80)):
    hs.append(section(x, zc, hh, hw))
loft(hs, 1)
# three brass rivets through the scales
for rx, rz in ((-9.4, -0.10), (-5.6, 0.02), (-1.8, -0.02)):
    n = 12
    for side in (1, -1):
        ring0, ring1 = [], []
        for k in range(n):
            a = 2 * math.pi * k / n
            ring0.append(V(rx + 0.34 * math.cos(a), side * 0.80, rz + 0.34 * math.sin(a)))
            ring1.append(V(rx + 0.30 * math.cos(a), side * 0.965, rz + 0.30 * math.sin(a)))
        for k in range(n):
            a, b, c, d = ring0[k], ring0[(k + 1) % n], ring1[(k + 1) % n], ring1[k]
            quad(*((a, b, c, d) if side > 0 else (d, c, b, a)), 2)
        f = bm.faces.new(ring1 if side > 0 else list(reversed(ring1))); f.material_index = 2; f.smooth = True

bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
uv = bm.loops.layers.uv.new('UVMap')
for f in bm.faces:
    for l in f.loops:
        co = l.vert.co
        l[uv].uv = (co.x * 4.0 + 0.5, (co.z if abs(f.normal.y) > 0.5 else co.y) * 4.0 + 0.5)
bm.to_mesh(me); bm.free()
bpy.context.view_layer.objects.active = ob
ob.select_set(True)
m = ob.modifiers.new('split', 'EDGE_SPLIT'); m.split_angle = math.radians(42)
bpy.ops.object.modifier_apply(modifier='split')
print('S36KNIFE verts', len(me.vertices), 'faces', len(me.polygons), 'size', [round(d * 100, 1) for d in ob.dimensions])
bpy.ops.export_scene.fbx(filepath=out, use_selection=True, object_types={'MESH'}, bake_anim=False, axis_forward='-Y', axis_up='Z',
                         global_scale=1.0, apply_unit_scale=True, mesh_smooth_type='FACE')
print('S36KNIFE exported', out)
