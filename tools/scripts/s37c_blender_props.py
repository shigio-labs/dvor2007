# Stage 37c (Blender 4.2, background): two small own models for the flat.
#   SM_S37C_TvScreen  - the picture of the television set: a slightly bulging 4:3 sheet (the tube's glass), +X is the
#                       side the viewer is on, UV 0..1 with (0,0) at the viewer's top left. Size in cm: 30.4 x 22.8.
#   SM_S37C_MousePad  - a cloth mouse pad with round corners, 22 x 18 x 0.3 cm, the pivot on the desk under its middle.
# Usage: blender -b -P s37c_blender_props.py -- <out_dir>
import bpy, bmesh, sys, math, os
argv = sys.argv[sys.argv.index('--') + 1:]
OUT = argv[0]
os.makedirs(OUT, exist_ok=True)
CM = 0.01

def new_obj(name, bm, mats):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    for m in mats:
        mat = bpy.data.materials.get(m) or bpy.data.materials.new(m)
        me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    for p in me.polygons: p.use_smooth = True
    return ob

def export(ob):
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    p = '%s/%s.fbx' % (OUT, ob.name)
    bpy.ops.export_scene.fbx(filepath=p, use_selection=True, object_types={'MESH'}, mesh_smooth_type='FACE', axis_forward='-Y', axis_up='Z',
                             apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL', bake_anim=False)
    print('S37C_PROP', p, os.path.getsize(p))

bpy.ops.wm.read_factory_settings(use_empty=True)

# ---- the television picture
W, H, D = 30.4 * CM, 22.8 * CM, 0.8 * CM
NX, NZ = 16, 12
bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
grid = {}
for i in range(NX + 1):
    for j in range(NZ + 1):
        a = i / NX * 2 - 1; b = j / NZ * 2 - 1           # -1..1 across and up
        y = a * W / 2                                    # the viewer's left is +Y in the engine; its importer mirrors Y, so it is -Y here
        z = b * H / 2
        x = D * (1.0 - 0.5 * (a * a + b * b))            # 0 at the corners, D in the middle
        grid[(i, j)] = (bm.verts.new((x, y, z)), (i / NX, j / NZ))      # Blender's v runs upward; the engine turns it over on import
for i in range(NX):
    for j in range(NZ):
        quad = [grid[(i, j)], grid[(i + 1, j)], grid[(i + 1, j + 1)], grid[(i, j + 1)]]
        f = bm.faces.new([q[0] for q in quad])
        for loop, q in zip(f.loops, quad): loop[uvl].uv = q[1]
bm.normal_update()
# the faces must look at +X
if sum(f.normal.x for f in bm.faces) < 0:
    for f in bm.faces: f.normal_flip()
tv = new_obj('SM_S37C_TvScreen', bm, ['tv_screen'])
export(tv)

# ---- the mouse pad
PW, PD, PT, R = 22.0 * CM, 18.0 * CM, 0.3 * CM, 1.6 * CM
bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
ring = []
SEG = 8
for cx, cy, a0 in ((PW / 2 - R, PD / 2 - R, 0), (-PW / 2 + R, PD / 2 - R, 90), (-PW / 2 + R, -PD / 2 + R, 180), (PW / 2 - R, -PD / 2 + R, 270)):
    for k in range(SEG + 1):
        a = math.radians(a0 + 90.0 * k / SEG)
        ring.append((cx + R * math.cos(a), cy + R * math.sin(a)))
def uv_of(x, y): return (x / PW + 0.5, y / PD + 0.5)
EDGE = 0.07 * CM     # the stitched edge is a little lower than the cloth
top = [bm.verts.new((x * 0.985, y * 0.985, PT)) for x, y in ring]
rim = [bm.verts.new((x, y, PT - EDGE)) for x, y in ring]
bot = [bm.verts.new((x, y, 0.0)) for x, y in ring]
f = bm.faces.new(top)
for loop, (x, y) in zip(f.loops, ring): loop[uvl].uv = uv_of(x * 0.985, y * 0.985)
n = len(ring)
for a, b in ((top, rim), (rim, bot)):
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new([a[i], b[i], b[j], a[j]])
        for loop, v in zip(f.loops, (a[i], b[i], b[j], a[j])): loop[uvl].uv = uv_of(v.co.x, v.co.y)
f = bm.faces.new(list(reversed(bot)))
for loop in f.loops: loop[uvl].uv = uv_of(loop.vert.co.x, loop.vert.co.y)
bm.normal_update()
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
pad = new_obj('SM_S37C_MousePad', bm, ['mouse_pad'])
for p in pad.data.polygons: p.use_smooth = False
export(pad)
print('S37C_PROPS done')
