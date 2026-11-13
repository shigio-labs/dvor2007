# Stage 30b: orange foam spiral from the reference clip (thick coil, ~3 turns, ~45 cm), root at origin, axis +X.
# blender -b -P s30_spiral_blender.py -- out.fbx
import bpy, bmesh, math, sys
out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
L, TURNS, R0, R1, TUBE = 0.46, 3.0, 0.035, 0.105, 0.032   # length, turns, coil radius at root/tip, tube radius
SEG, RING = 220, 14
me = bpy.data.meshes.new('SM_S30_Spiral'); ob = bpy.data.objects.new('SM_S30_Spiral', me)
bpy.context.scene.collection.objects.link(ob)
m = bpy.data.materials.new('SpiralFoam'); m.diffuse_color = (0.85, 0.30, 0.05, 1); ob.data.materials.append(m)
bm = bmesh.new()
def centre(t):
    a = 2 * math.pi * TURNS * t; r = R0 + (R1 - R0) * min(1.0, t * 1.6)
    return (L * t, math.cos(a) * r, math.sin(a) * r)
rings = []
for i in range(SEG + 1):
    t = i / SEG
    p = centre(t); q = centre(min(1, t + 1 / SEG)) if i < SEG else centre(t)
    pp = centre(max(0, t - 1 / SEG))
    tx, ty, tz = q[0] - pp[0], q[1] - pp[1], q[2] - pp[2]; n = math.sqrt(tx * tx + ty * ty + tz * tz) or 1
    tx, ty, tz = tx / n, ty / n, tz / n
    # a stable normal: radial direction of the coil
    rx, ry, rz = 0.0, p[1], p[2]; rn = math.sqrt(ry * ry + rz * rz) or 1; rx, ry, rz = 0.0, ry / rn, rz / rn
    bx, by, bz = ty * rz - tz * ry, tz * rx - tx * rz, tx * ry - ty * rx
    w = TUBE * (0.75 + 0.25 * math.sin(t * math.pi))     # thinner at both ends
    ring = []
    for j in range(RING):
        a = 2 * math.pi * j / RING; c, s = math.cos(a) * w, math.sin(a) * w
        ring.append(bm.verts.new((p[0] + rx * c + bx * s, p[1] + ry * c + by * s, p[2] + rz * c + bz * s)))
    rings.append(ring)
for i in range(SEG):
    for j in range(RING):
        bm.faces.new((rings[i][j], rings[i][(j + 1) % RING], rings[i + 1][(j + 1) % RING], rings[i + 1][j]))
for k, cap in ((0, rings[0]), (SEG, rings[-1])):
    c = bm.verts.new(centre(k / SEG))
    for j in range(RING):
        f = bm.faces.new((cap[j], cap[(j + 1) % RING], c) if k else (cap[(j + 1) % RING], cap[j], c))
# root plug: a short foam stub along +X at the origin (sits against the costume)
bm.normal_update(); bm.to_mesh(me); bm.free()
for p in me.polygons: p.use_smooth = True
for v in me.vertices: v.co.y *= -1   # same export convention as the other s30 props
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(me); bm.free()
bpy.context.view_layer.objects.active = ob; ob.select_set(True)
bpy.ops.export_scene.fbx(filepath=out, use_selection=True, object_types={'MESH'}, bake_anim=False, axis_forward='-Y', axis_up='Z', global_scale=1, apply_unit_scale=True)
print('SPIRAL exported', len(me.polygons))
