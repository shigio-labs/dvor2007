# Stage 30: Russian courtyard (2000s) kit, procedural, one FBX per prop. Origins at ground level, +X = "front".
#   SM_S30_CarpetBeater   - carpet-beating frame (two pipes + bar) with a red patterned carpet slot (material Carpet)
#   SM_S30_TireSwan       - white-painted tire swan (half-buried tire body + neck + head, red beak)
#   SM_S30_TirePlanter    - row of 5 half-buried painted tires (flower bed edge)
#   SM_S30_Gribok         - sandbox with a mushroom shelter (fly-agaric roof)
#   SM_S30_Turnik         - pull-up bar
#   SM_S30_ClothesPoles   - two T-poles with 4 lines and a few hanging clothes
#   SM_S30_Rakushka       - "shell" garage (corrugated half-tube with a front door), rusty green
#   SM_S30_Kiosk          - small kiosk (ларёк) with a window grid and a sign panel
#   SM_S30_SpeedBump      - asphalt speed bump with yellow/black paint
#   SM_S30_Manhole        - cast-iron manhole cover with a ring
# blender -b -P s30_yardkit_blender.py -- outdir
import bpy, bmesh, math, sys, os, random
from mathutils import Vector, Matrix

outdir = sys.argv[sys.argv.index('--') + 1]
os.makedirs(outdir, exist_ok=True)
random.seed(30)
MATS = {}
def mat(name, col):
    if name not in MATS:
        m = bpy.data.materials.new(name); m.diffuse_color = (*col, 1); MATS[name] = m
    return MATS[name]
COLS = {'PaintBlue': (.16, .30, .45), 'PaintGreen': (.12, .26, .14), 'PaintWhite': (.82, .82, .78), 'PaintRed': (.55, .06, .04),
        'PaintYellow': (.75, .58, .08), 'Rust': (.30, .14, .07), 'Rubber': (.03, .03, .03), 'Wood': (.32, .22, .13), 'Sand': (.55, .47, .33),
        'Metal': (.45, .45, .43), 'Glass': (.05, .07, .08), 'Carpet': (.45, .06, .05), 'Cloth1': (.70, .66, .58), 'Cloth2': (.25, .32, .55),
        'Cloth3': (.62, .20, .22), 'Asphalt': (.10, .10, .10), 'Iron': (.07, .07, .07), 'KioskSign': (.70, .10, .08), 'Concrete': (.42, .41, .39)}

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); MATS.clear()

def assign(o, mname):
    o.data.materials.append(mat(mname, COLS[mname]))

parts = []
def box(x0, x1, y0, y1, z0, z1, m, bevel=0.004):
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    o = bpy.context.object; o.dimensions = (x1 - x0, y1 - y0, z1 - z0); bpy.ops.object.transform_apply(scale=True)
    assign(o, m)
    if bevel:
        md = o.modifiers.new('b', 'BEVEL'); md.width = bevel; md.segments = 2; bpy.ops.object.modifier_apply(modifier=md.name)
    parts.append(o); return o
def cyl(p0, p1, r, m, verts=12):
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=d.length, location=(p0 + p1) / 2)
    o = bpy.context.object; o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); bpy.ops.object.transform_apply(rotation=True)
    assign(o, m); parts.append(o); return o
def torus(loc, R, r, m, rot=(0, 0, 0), maj=28, mino=10):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=maj, minor_segments=mino, location=loc, rotation=rot)
    o = bpy.context.object; assign(o, m); parts.append(o); return o
def cone(loc, r1, r2, depth, m, verts=16):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=depth, location=loc)
    o = bpy.context.object; assign(o, m); parts.append(o); return o
def plane(p, sx, sy, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_plane_add(size=1, location=p, rotation=rot); o = bpy.context.object; o.scale = (sx, sy, 1)
    bpy.ops.object.transform_apply(scale=True, rotation=True); assign(o, m)
    md = o.modifiers.new('s', 'SOLIDIFY'); md.thickness = 0.004; bpy.ops.object.modifier_apply(modifier=md.name)
    parts.append(o); return o
def export(name):
    global parts
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); o = bpy.context.object; o.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    md = o.modifiers.new('wn', 'WEIGHTED_NORMAL'); bpy.ops.object.modifier_apply(modifier=md.name)
    for v in o.data.vertices: v.co.y *= -1   # same convention as the s29/s30 exporters (UE gets the authored Y)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(o.data); bm.free()
    p = os.path.join(outdir, name + '.fbx')
    bpy.ops.export_scene.fbx(filepath=p, use_selection=True, object_types={'MESH'}, bake_anim=False, axis_forward='-Y', axis_up='Z', global_scale=1, apply_unit_scale=True)
    print('YARDKIT', name, len(o.data.polygons)); parts = []

# ---- carpet beater: pipes 2.1 m, bar 2.4 m, carpet hanging over the bar
reset()
for y in (-1.2, 1.2):
    cyl((0, y, -0.3), (0, y, 2.05), 0.03, 'PaintBlue')
cyl((0, -1.25, 1.98), (0, 1.25, 1.98), 0.025, 'PaintBlue')
cyl((0, -1.2, 0.0), (0, -1.2, 0.04), 0.06, 'Concrete'); cyl((0, 1.2, 0.0), (0, 1.2, 0.04), 0.06, 'Concrete')
for y in (-0.6, 0.0, 0.6): cyl((0, y, 1.98), (0, y, 1.98), 0.0, 'PaintBlue') if False else None
# carpet folded over the bar: two sheets (front 1.2 m drop, back 0.6 m)
plane((0.03, 0, 1.40), 1.15, 1.9, 'Carpet', rot=(0, math.pi / 2 - 0.06, 0))
plane((-0.03, 0, 1.68), 0.6, 1.9, 'Carpet', rot=(0, math.pi / 2 + 0.06, 0))
export('SM_S30_CarpetBeater')

# ---- tire swan: half-buried tire, neck and head
reset()
torus((0, 0, 0.05), 0.28, 0.09, 'PaintWhite', rot=(math.pi / 2, 0, 0))       # body (tire on edge, half in the ground)
# wings: two more half tires splayed
torus((-0.05, 0.16, 0.12), 0.22, 0.06, 'PaintWhite', rot=(math.pi / 2, 0.5, 0))
torus((-0.05, -0.16, 0.12), 0.22, 0.06, 'PaintWhite', rot=(math.pi / 2, -0.5, 0))
pts = [Vector((0.24, 0, 0.18)), Vector((0.36, 0, 0.42)), Vector((0.34, 0, 0.66)), Vector((0.40, 0, 0.78))]
for a, b in zip(pts, pts[1:]): cyl(a, b, 0.045, 'PaintWhite')
bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=8, radius=0.07, location=(0.42, 0, 0.79)); o = bpy.context.object; o.scale = (1.3, 0.85, 0.9); assign(o, 'PaintWhite'); parts.append(o)
cone((0.53, 0, 0.78), 0.03, 0.0, 0.09, 'PaintRed').rotation_euler = (0, math.pi / 2, 0)
bpy.ops.object.transform_apply(rotation=True)
export('SM_S30_TireSwan')

# ---- tire planter row
reset()
cols = ['PaintWhite', 'PaintBlue', 'PaintYellow', 'PaintWhite', 'PaintRed']
for i, c in enumerate(cols):
    torus((0, -1.0 + i * 0.5, 0.02), 0.27, 0.085, c, rot=(math.pi / 2, 0, math.pi / 2))
export('SM_S30_TirePlanter')

# ---- sandbox + mushroom shelter
reset()
for (x0, x1, y0, y1) in [(-0.9, 0.9, -0.9, -0.8), (-0.9, 0.9, 0.8, 0.9), (-0.9, -0.8, -0.8, 0.8), (0.8, 0.9, -0.8, 0.8)]:
    box(x0, x1, y0, y1, 0, 0.28, 'Wood', 0.008)
box(-0.8, 0.8, -0.8, 0.8, 0, 0.16, 'Sand', 0)
cyl((0, 0, 0), (0, 0, 1.75), 0.06, 'Wood')
cone((0, 0, 1.92), 0.95, 0.06, 0.42, 'PaintRed', verts=20)
for i in range(9):
    a = i * 2 * math.pi / 9 + 0.3; r = 0.45 + 0.25 * (i % 2)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=0.06, location=(math.cos(a) * r, math.sin(a) * r, 1.92 + 0.21 * (1 - r / 0.95) - 0.02)); o = bpy.context.object; o.scale = (1, 1, 0.35); assign(o, 'PaintWhite'); parts.append(o)
export('SM_S30_Gribok')

# ---- pull-up bar
reset()
for y in (-0.7, 0.7): cyl((0, y, -0.3), (0, y, 2.35), 0.035, 'PaintGreen')
cyl((0, -0.75, 2.25), (0, 0.75, 2.25), 0.017, 'Metal')
export('SM_S30_Turnik')

# ---- clothes poles with lines and laundry
reset()
for x in (-2.0, 2.0):
    cyl((x, 0, -0.3), (x, 0, 2.0), 0.035, 'Rust'); cyl((x, -0.55, 1.95), (x, 0.55, 1.95), 0.025, 'Rust')
for y in (-0.45, -0.15, 0.15, 0.45): cyl((-2.0, y, 1.94), (2.0, y, 1.9), 0.004, 'Cloth1', verts=6)
for i, (x, y, w, h, c) in enumerate([(-1.2, -0.45, 0.55, 0.45, 'Cloth1'), (-0.4, -0.45, 0.35, 0.6, 'Cloth2'), (0.6, -0.15, 0.8, 0.55, 'Cloth1'), (1.3, 0.15, 0.3, 0.5, 'Cloth3'), (-0.9, 0.45, 0.45, 0.35, 'Cloth2')]):
    plane((x, y, 1.92 - h / 2), w, h, c, rot=(math.pi / 2, 0, 0))
export('SM_S30_ClothesPoles')

# ---- shell garage (rakushka): half-tube shell 3.0 x 4.6 m, corrugated, front door panel
reset()
me = bpy.data.meshes.new('shell'); o = bpy.data.objects.new('shell', me); bpy.context.scene.collection.objects.link(o)
bm = bmesh.new(); R, L, N = 1.5, 4.6, 48
rings = []
for k in range(0, 24):
    x = -L / 2 + L * k / 23
    ring = []
    for j in range(N + 1):
        a = math.pi * j / N
        rr = R + 0.025 * math.sin(j * 1.0 * math.pi * 2 / 2.0)  # corrugation ripples along the arc
        ring.append(bm.verts.new((x, math.cos(a) * rr, math.sin(a) * rr * 0.92)))
    rings.append(ring)
for k in range(len(rings) - 1):
    for j in range(N):
        bm.faces.new((rings[k][j], rings[k + 1][j], rings[k + 1][j + 1], rings[k][j + 1]))
bm.to_mesh(me); bm.free(); assign(o, 'PaintGreen'); parts.append(o)
md = o.modifiers.new('s', 'SOLIDIFY'); md.thickness = 0.01; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier=md.name)
# back wall (flat half disc) and front with a door
for x, m in ((-L / 2, 'PaintGreen'), (L / 2, 'PaintGreen')):
    bpy.ops.mesh.primitive_circle_add(vertices=N * 2, radius=R, fill_type='NGON', location=(x, 0, 0), rotation=(0, math.pi / 2, 0))
    c = bpy.context.object; bpy.ops.object.transform_apply(rotation=True)
    bpy.ops.object.mode_set(mode='EDIT'); bm2 = bmesh.from_edit_mesh(c.data)
    for v in bm2.verts:
        if v.co.z < 0: v.co.z = 0
        v.co.z *= 0.92
    bmesh.update_edit_mesh(c.data); bpy.ops.object.mode_set(mode='OBJECT'); assign(c, m); parts.append(c)
box(L / 2 - 0.01, L / 2 + 0.02, -0.75, 0.75, 0.02, 1.25, 'Rust', 0.004)      # door
box(L / 2 + 0.02, L / 2 + 0.05, 0.55, 0.6, 0.55, 0.75, 'Metal', 0.002)        # handle/lock
box(L / 2 + 0.02, L / 2 + 0.04, -0.02, 0.02, 0.05, 1.22, 'Iron', 0.001)       # door split
for k in range(5): box(-L / 2 + 0.6 + k * 0.85, -L / 2 + 0.9 + k * 0.85, -R * 0.97, -R * 0.9, 0.02, 0.4 + random.random() * 0.4, 'Rust', 0)  # rust streaks low on the side
export('SM_S30_Rakushka')

# ---- kiosk
reset()
box(-1.1, 1.1, -0.9, 0.9, 0, 0.25, 'Concrete', 0.01)
box(-1.05, 1.05, -0.85, 0.85, 0.25, 2.35, 'PaintWhite', 0.01)
box(-1.15, 1.15, -0.95, 0.95, 2.35, 2.45, 'Metal', 0.01)
box(1.05, 1.07, -0.75, 0.75, 1.0, 1.85, 'Glass', 0.002)                       # front window
for k in range(6): box(1.07, 1.085, -0.75 + k * 0.3, -0.73 + k * 0.3, 1.0, 1.85, 'Iron', 0)  # bars
box(1.07, 1.09, -0.2, 0.2, 1.0, 1.15, 'Iron', 0.003)                            # money hatch
box(1.10, 1.30, -0.8, 0.8, 0.95, 1.0, 'Metal', 0.004)                           # shelf
box(1.07, 1.10, -1.0, 1.0, 1.95, 2.3, 'KioskSign', 0.004)                       # sign panel (text added in UE)
box(-1.07, -1.05, -0.4, 0.4, 0.25, 2.1, 'Rust', 0.003)                          # back door
export('SM_S30_Kiosk')

# ---- speed bump
reset()
for i in range(6):
    box(-0.06, 0.06, -2.0 + i * 0.68, -2.0 + (i + 1) * 0.68 - 0.02, 0, 0.06, 'PaintYellow' if i % 2 == 0 else 'Asphalt', 0.02)
export('SM_S30_SpeedBump')

# ---- manhole
reset()
cyl((0, 0, 0), (0, 0, 0.02), 0.36, 'Concrete', verts=32)
cyl((0, 0, 0.02), (0, 0, 0.035), 0.31, 'Iron', verts=32)
for k in range(7): box(-0.24 + k * 0.08, -0.22 + k * 0.08, -0.25, 0.25, 0.035, 0.042, 'Iron', 0)
export('SM_S30_Manhole')
print('YARDKIT done')
