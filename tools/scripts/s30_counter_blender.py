# Stage 30: small-shop counter + old cream cash register (reference: Sasha at an old register, 2007).
# Till-local layout (UE cm == Blender m*100, X same, Y same after the double flip used by the s29 exporter):
#   customer side -Y, cashier (Sasha) side +Y. Counter top at z=0.935 m.
# Materials: CounterPaint, CounterTop, Steel, RegisterBody, RegisterKey, RegisterKeyRed, RegisterKeyBlue, Display, Rubber
# blender -b -P s30_counter_blender.py -- out.fbx out.json
import bpy, bmesh, math, json, sys
from mathutils import Vector

args = sys.argv[sys.argv.index('--') + 1:]
out, meta = args[0], args[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
mats = {}
def M(name, col):
    m = bpy.data.materials.new(name); m.diffuse_color = (*col, 1); mats[name] = m; return m
for n, c in [('CounterPaint', (.10, .17, .12)), ('CounterTop', (.16, .10, .06)), ('Steel', (.55, .55, .53)), ('RegisterBody', (.80, .76, .64)),
             ('RegisterKey', (.86, .84, .78)), ('RegisterKeyRed', (.62, .08, .06)), ('RegisterKeyBlue', (.10, .18, .45)), ('Display', (.01, .03, .02)), ('Rubber', (.03, .03, .03))]:
    M(n, c)
parts = []
def box(name, x0, x1, y0, y1, z0, z1, mat, bevel=0.004):
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    o = bpy.context.object; o.name = name; o.dimensions = (x1 - x0, y1 - y0, z1 - z0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(mats[mat])
    if bevel:
        mod = o.modifiers.new('b', 'BEVEL'); mod.width = bevel; mod.segments = 2; bpy.ops.object.modifier_apply(modifier=mod.name)
    parts.append(o); return o
def wedge(name, x0, x1, y0, y1, z0, ztop_front, ztop_back, mat):
    # top slopes from ztop_back at y1 (cashier side) up to ztop_front at y0 (customer side)
    me = bpy.data.meshes.new(name); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    bm = bmesh.new()
    v = [bm.verts.new(p) for p in [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, ztop_front), (x1, y0, ztop_front), (x1, y1, ztop_back), (x0, y1, ztop_back)]]
    for f in [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]: bm.faces.new([v[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    o.data.materials.append(mats[mat]); parts.append(o); return o

TOP = 0.935
# ---- counter
box('body', -1.10, 1.10, -0.22, 0.45, 0.10, 0.90, 'CounterPaint', 0.006)
box('plinth', -1.08, 1.08, -0.17, 0.43, 0.0, 0.10, 'Rubber', 0.003)
box('top', -1.13, 1.13, -0.27, 0.47, 0.90, TOP, 'CounterTop', 0.006)
box('edge_front', -1.13, 1.13, -0.276, -0.266, 0.898, 0.937, 'Steel', 0.002)
box('edge_back', -1.13, 1.13, 0.466, 0.476, 0.898, 0.937, 'Steel', 0.002)
for x in (-1.10, -0.37, 0.37, 1.10):  # vertical panel strips on the customer face
    box('strip', x - 0.012, x + 0.012, -0.226, -0.216, 0.10, 0.90, 'Steel', 0.002)
box('kick', -1.10, 1.10, -0.226, -0.216, 0.10, 0.13, 'Steel', 0.002)
# ---- old cash register (on her right, keys toward her)
RX0, RX1, RY0, RY1 = 0.14, 0.48, 0.12, 0.46
box('reg_drawer', RX0, RX1, RY0, RY1, TOP, TOP + 0.095, 'RegisterBody', 0.01)
box('reg_seam', RX0 + 0.02, RX1 - 0.02, RY1 - 0.002, RY1 + 0.003, TOP + 0.04, TOP + 0.046, 'Rubber', 0.001)
box('reg_handle', RX0 + 0.13, RX1 - 0.13, RY1, RY1 + 0.012, TOP + 0.055, TOP + 0.07, 'Steel', 0.003)
KZ0 = TOP + 0.095
wedge('reg_keybed', RX0 + 0.01, RX1 - 0.01, RY0 + 0.02, RY1 - 0.01, KZ0, KZ0 + 0.085, KZ0 + 0.03, 'RegisterBody')
def keybed_z(y):  # top surface height of the sloped key bed
    y0, y1 = RY0 + 0.02, RY1 - 0.01
    return KZ0 + 0.03 + (0.085 - 0.03) * (y1 - y) / (y1 - y0)
keys = []
cols, rows = 7, 5
for j in range(rows):
    y = RY1 - 0.045 - j * 0.047
    for i in range(cols):
        x = RX0 + 0.045 + i * 0.042
        mat = 'RegisterKey' if i < 4 else ('RegisterKeyRed' if (i == 6 and j < 2) else 'RegisterKeyBlue' if i >= 5 else 'RegisterKey')
        z = keybed_z(y)
        box('key', x - 0.016, x + 0.016, y - 0.016, y + 0.016, z - 0.004, z + 0.012, mat, 0.003)
        keys.append([round(x * 100, 2), round(y * 100, 2), round((z + 0.012) * 100, 2), i, j])
# display tower toward the customer + small display toward her
box('reg_tower', 0.27, 0.40, RY0 + 0.005, RY0 + 0.06, KZ0 + 0.085, KZ0 + 0.175, 'RegisterBody', 0.008)
box('reg_disp_customer', 0.285, 0.385, RY0 + 0.002, RY0 + 0.006, KZ0 + 0.12, KZ0 + 0.16, 'Display', 0.001)
box('reg_disp_cashier', 0.285, 0.385, RY0 + 0.059, RY0 + 0.063, KZ0 + 0.12, KZ0 + 0.16, 'Display', 0.001)
box('reg_paper', RX0 + 0.015, RX0 + 0.10, RY0 + 0.02, RY0 + 0.09, KZ0 + 0.06, KZ0 + 0.11, 'RegisterBody', 0.006)
box('reg_slot', RX0 + 0.025, RX0 + 0.09, RY0 + 0.05, RY0 + 0.056, KZ0 + 0.109, KZ0 + 0.112, 'Rubber', 0.0005)

bpy.ops.object.select_all(action='DESELECT')
for o in parts: o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]
bpy.ops.object.join()
o = bpy.context.object; o.name = 'SM_S30_ShopCounter'
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
mod = o.modifiers.new('wn', 'WEIGHTED_NORMAL'); bpy.ops.object.modifier_apply(modifier=mod.name)
# the s29 exporter flipped Y before export so that UE gets the authored Y back; do the same
for v in o.data.vertices: v.co.y *= -1
bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(o.data); bm.free()
bpy.ops.export_scene.fbx(filepath=out, use_selection=True, object_types={'MESH'}, bake_anim=False, axis_forward='-Y', axis_up='Z', global_scale=1, apply_unit_scale=True)
json.dump({'top_cm': TOP * 100, 'keys_cm': keys, 'display_customer_cm': [33.5, RY0 * 100 + 0.2, (KZ0 + 0.14) * 100],
           'register_cm': [RX0 * 100, RX1 * 100, RY0 * 100, RY1 * 100]}, open(meta, 'w'), indent=1)
print('COUNTER exported', len(o.data.polygons), 'faces')
