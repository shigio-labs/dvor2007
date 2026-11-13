# s17b_fridge.py — clean Soviet single-door fridge (ZIL/Saratov/Minsk)
# Body + separate door, door origin at LEFT hinge, shelves on the inner door,
# chrome handle on the right. Units: centimeters. Export FBX for UE5.
import bpy, math, os, bmesh
from mathutils import Vector

OUT = r"D:\dvor2007_work\assets\fridge_s17b"
os.makedirs(OUT, exist_ok=True)

# --- reset ---
bpy.ops.wm.read_factory_settings(use_empty=True)
# centimetres
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 0.01
scene.unit_settings.length_unit = "CENTIMETERS"

# Dimensions (cm) — classic 1960-80s Saratov/ZIL single-door
W, D, H = 60.0, 58.0, 145.0
WALL = 4.0          # cabinet wall thickness
DOOR_T = 5.0        # door thickness
FEET_H = 8.0
FEET_W = 6.0
FEET_D = 6.0
RADIUS = 0.8        # slight edge softness via bevel later
HANDLE_LEN = 22.0
HANDLE_Z = 78.0     # mid-high, typical chrome bar
GASKET = 0.6

# Coordinate convention for UE (we'll export with X forward? FBX: -Z forward, Y up is Blender default for UE)
# Model in Blender Z-up:
#   body: X = width (left -X, right +X), Y = depth (back -Y, front +Y), Z = height
#   door origin: left edge (X=-W/2), bottom Z=0, Y at front face of cabinet (Y = D/2)
# After UE import with official settings (forward -Z, up Y, scale 1):
#   We'll also write a second FBX with apply_scale and let the UE script sit/rotate it.

def new_mat(name, color, metal=0.0, rough=0.5, spec=0.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    # Blender 4 + 5 compatibility
    for key, val in (("Metallic", metal), ("Roughness", rough), ("Specular IOR Level", spec), ("Specular", spec)):
        if key in bsdf.inputs:
            try:
                bsdf.inputs[key].default_value = val
            except Exception:
                pass
    return m

MAT_ENAMEL = new_mat("M_FridgeEnamel", (0.86, 0.87, 0.84), metal=0.08, rough=0.38)
MAT_INTERIOR = new_mat("M_FridgeInterior", (0.92, 0.93, 0.91), metal=0.0, rough=0.55)
MAT_CHROME = new_mat("M_FridgeChrome", (0.78, 0.79, 0.80), metal=1.0, rough=0.12)
MAT_RUBBER = new_mat("M_FridgeRubber", (0.07, 0.07, 0.07), metal=0.0, rough=0.75)
MAT_WIRE = new_mat("M_FridgeWire", (0.55, 0.56, 0.58), metal=0.85, rough=0.35)
MAT_PLASTIC = new_mat("M_FridgePlastic", (0.82, 0.83, 0.80), metal=0.0, rough=0.55)
MAT_DIRT = new_mat("M_FridgeFeet", (0.12, 0.12, 0.12), metal=0.3, rough=0.7)

def add_cube(name, size, loc, mat, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = (size[0], size[1], size[2])
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if mat:
        ob.data.materials.append(mat)
    if parent:
        ob.parent = parent
    return ob

def join_objects(name, objects, mat=None):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    ob = bpy.context.active_object
    ob.name = name
    if mat and not ob.data.materials:
        ob.data.materials.append(mat)
    return ob

def set_origin(ob, world_co):
    # set origin to a world-space point without moving the mesh visually
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    saved = bpy.context.scene.cursor.location.copy()
    bpy.context.scene.cursor.location = Vector(world_co)
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
    bpy.context.scene.cursor.location = saved

# ---------------- BODY ----------------
# Cabinet outer: from Z=FEET_H to H, Y=-D/2..+D/2-DOOR_T? Front face of cabinet at Y = D/2 - DOOR_T
# Simpler: cabinet occupies Y=-D/2 .. +D/2 - DOOR_T, door sits in front covering the opening.
FRONT_CAB = D/2.0 - DOOR_T   # front face of carcass
BACK = -D/2.0
INNER_W = W - 2*WALL
INNER_D = (FRONT_CAB - BACK) - WALL   # inner depth from back wall
INNER_BACK = BACK + WALL
INNER_FRONT = FRONT_CAB
INNER_H0 = FEET_H + WALL
INNER_H1 = H - WALL

# Outer shell as a hollow box: 6 panels
panels = []
# back
panels.append(add_cube("back", (W, WALL, H-FEET_H), (0, BACK+WALL/2, FEET_H + (H-FEET_H)/2), MAT_ENAMEL))
# left / right sides
panels.append(add_cube("sideL", (WALL, FRONT_CAB-BACK, H-FEET_H), (-W/2+WALL/2, (FRONT_CAB+BACK)/2, FEET_H+(H-FEET_H)/2), MAT_ENAMEL))
panels.append(add_cube("sideR", (WALL, FRONT_CAB-BACK, H-FEET_H), ( W/2-WALL/2, (FRONT_CAB+BACK)/2, FEET_H+(H-FEET_H)/2), MAT_ENAMEL))
# top
top_d = FRONT_CAB-BACK
panels.append(add_cube("top", (W, top_d, WALL), (0, (FRONT_CAB+BACK)/2, H-WALL/2), MAT_ENAMEL))
# bottom (above feet)
panels.append(add_cube("bottom", (W, top_d, WALL), (0, (FRONT_CAB+BACK)/2, FEET_H+WALL/2), MAT_ENAMEL))
# slightly recessed kick plate at front bottom
panels.append(add_cube("kick", (W-2, 2.0, FEET_H-1.0), (0, FRONT_CAB-1.0, (FEET_H-1.0)/2 + 0.2), MAT_ENAMEL))

# feet
for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
    fx = sx * (W/2 - FEET_W/2 - 1.0)
    fy = sy * ((FRONT_CAB-BACK)/2 - FEET_D/2 - 1.0) + (FRONT_CAB+BACK)/2
    panels.append(add_cube("foot", (FEET_W, FEET_D, FEET_H), (fx, fy, FEET_H/2), MAT_DIRT))

# interior liner (thin inward offset)
liner_parts = []
liner_parts.append(add_cube("liner_back", (INNER_W-0.4, 0.4, INNER_H1-INNER_H0-0.4),
                            (0, INNER_BACK+0.2, (INNER_H0+INNER_H1)/2), MAT_INTERIOR))
liner_parts.append(add_cube("liner_L", (0.4, INNER_FRONT-INNER_BACK-0.4, INNER_H1-INNER_H0-0.4),
                            (-INNER_W/2+0.2, (INNER_FRONT+INNER_BACK)/2, (INNER_H0+INNER_H1)/2), MAT_INTERIOR))
liner_parts.append(add_cube("liner_R", (0.4, INNER_FRONT-INNER_BACK-0.4, INNER_H1-INNER_H0-0.4),
                            ( INNER_W/2-0.2, (INNER_FRONT+INNER_BACK)/2, (INNER_H0+INNER_H1)/2), MAT_INTERIOR))
liner_parts.append(add_cube("liner_top", (INNER_W-0.4, INNER_FRONT-INNER_BACK-0.4, 0.4),
                            (0, (INNER_FRONT+INNER_BACK)/2, INNER_H1-0.2), MAT_INTERIOR))
liner_parts.append(add_cube("liner_bot", (INNER_W-0.4, INNER_FRONT-INNER_BACK-0.4, 0.4),
                            (0, (INNER_FRONT+INNER_BACK)/2, INNER_H0+0.2), MAT_INTERIOR))

# freezer compartment (upper third, classic metal box)
FZ_BOT = H - 38.0
freezer = []
freezer.append(add_cube("fz_box", (INNER_W-1.0, INNER_FRONT-INNER_BACK-2.0, 0.5),
                        (0, (INNER_FRONT+INNER_BACK)/2 - 0.5, FZ_BOT), MAT_WIRE))
# freezer flap (hinged inside, static)
freezer.append(add_cube("fz_flap", (INNER_W-2.0, 0.4, 18.0),
                        (0, INNER_FRONT-1.5, FZ_BOT + 9.0), MAT_WIRE))
# two wire shelves + crisper
SH1 = FEET_H + 28.0
SH2 = FEET_H + 55.0
for i, z in enumerate((SH1, SH2)):
    freezer.append(add_cube("shelf%d"%i, (INNER_W-2.0, INNER_FRONT-INNER_BACK-3.0, 0.4),
                            (0, (INNER_FRONT+INNER_BACK)/2 - 0.4, z), MAT_WIRE))
# crisper drawer
freezer.append(add_cube("crisper", (INNER_W-3.0, INNER_FRONT-INNER_BACK-6.0, 12.0),
                        (0, (INNER_FRONT+INNER_BACK)/2 - 1.0, FEET_H + WALL + 8.0), MAT_PLASTIC))

# badge on front-top of carcass (small chrome rectangle, slightly proud — actually on door later)
# rear compressor bump (subtle, realistic)
panels.append(add_cube("compressor", (28.0, 8.0, 18.0), (0, BACK-4.0, FEET_H+10.0), MAT_DIRT))

body_objs = panels + liner_parts + freezer
# apply scale already done; join keeping materials (Blender join keeps slots)
bpy.ops.object.select_all(action="DESELECT")
for o in body_objs:
    o.select_set(True)
bpy.context.view_layer.objects.active = body_objs[0]
bpy.ops.object.join()
body = bpy.context.active_object
body.name = "SM_Fridge_Body"
# origin at bottom center, on the floor (0,0,0)
set_origin(body, (0.0, 0.0, 0.0))
body.location = (0,0,0)

# ---------------- DOOR ----------------
# Built in world space so that:
#   closed door occupies X=-W/2..+W/2, Y=FRONT_CAB .. FRONT_CAB+DOOR_T, Z=FEET_H .. H
#   then origin is moved to the LEFT hinge: (-W/2, FRONT_CAB, FEET_H)
door_parts = []
# main enamel slab
door_parts.append(add_cube("door_slab", (W, DOOR_T, H-FEET_H),
                           (0, FRONT_CAB + DOOR_T/2, FEET_H + (H-FEET_H)/2), MAT_ENAMEL))
# slight raised mid panel (classic pressed door)
door_parts.append(add_cube("door_press", (W-8.0, 0.4, H-FEET_H-16.0),
                           (0, FRONT_CAB + DOOR_T + 0.15, FEET_H + (H-FEET_H)/2), MAT_ENAMEL))
# rubber gasket on the inner perimeter
g_z0, g_z1 = FEET_H + 1.0, H - 1.0
g_x0, g_x1 = -W/2 + 1.0, W/2 - 1.0
inner_y = FRONT_CAB - 0.15
door_parts.append(add_cube("gasket_T", (W-2.0, GASKET, GASKET), (0, inner_y, g_z1), MAT_RUBBER))
door_parts.append(add_cube("gasket_B", (W-2.0, GASKET, GASKET), (0, inner_y, g_z0), MAT_RUBBER))
door_parts.append(add_cube("gasket_L", (GASKET, GASKET, H-FEET_H-2.0), (g_x0, inner_y, (g_z0+g_z1)/2), MAT_RUBBER))
door_parts.append(add_cube("gasket_R", (GASKET, GASKET, H-FEET_H-2.0), (g_x1, inner_y, (g_z0+g_z1)/2), MAT_RUBBER))

# inner door liner
door_parts.append(add_cube("door_liner", (W-4.0, 0.5, H-FEET_H-6.0),
                           (0, FRONT_CAB - 0.6, FEET_H + (H-FEET_H)/2), MAT_INTERIOR))

# door shelves (3) + lips, on the INSIDE (toward -Y from door front)
shelf_zs = [FEET_H + 22.0, FEET_H + 55.0, FEET_H + 88.0]
for i, z in enumerate(shelf_zs):
    # shelf floor
    door_parts.append(add_cube("dsh_%d"%i, (W-8.0, 7.0, 0.6),
                               (0, FRONT_CAB - 3.8, z), MAT_PLASTIC))
    # front lip
    door_parts.append(add_cube("dshlip_%d"%i, (W-8.0, 0.5, 6.0),
                               (0, FRONT_CAB - 7.3, z + 3.0), MAT_PLASTIC))
    # side lips
    door_parts.append(add_cube("dshL_%d"%i, (0.5, 7.0, 6.0),
                               (-(W-8.0)/2, FRONT_CAB - 3.8, z + 3.0), MAT_PLASTIC))
    door_parts.append(add_cube("dshR_%d"%i, (0.5, 7.0, 6.0),
                               ( (W-8.0)/2, FRONT_CAB - 3.8, z + 3.0), MAT_PLASTIC))
# egg rack on upper door shelf (simple cylinders as a strip)
# skip eggs to keep the mesh clean — a shallow egg tray box
door_parts.append(add_cube("eggtray", (W-12.0, 5.5, 2.0),
                           (0, FRONT_CAB - 3.5, shelf_zs[2] + 1.4), MAT_PLASTIC))

# chrome handle on the RIGHT outer side (positive X)
# vertical bar handle, typical Soviet
hx = W/2 - 4.0
hy = FRONT_CAB + DOOR_T + 1.6
hz = HANDLE_Z
# standoffs
door_parts.append(add_cube("h_standoff_t", (1.2, 2.4, 1.2), (hx, hy - 0.2, hz + HANDLE_LEN/2), MAT_CHROME))
door_parts.append(add_cube("h_standoff_b", (1.2, 2.4, 1.2), (hx, hy - 0.2, hz - HANDLE_LEN/2), MAT_CHROME))
# bar
door_parts.append(add_cube("h_bar", (1.0, 1.0, HANDLE_LEN + 2.0), (hx, hy + 1.0, hz), MAT_CHROME))

# small brand badge (chrome rectangle) upper-left of door face? usually upper center or top
door_parts.append(add_cube("badge", (8.0, 0.3, 2.2), (0, FRONT_CAB + DOOR_T + 0.35, H - 8.0), MAT_CHROME))

bpy.ops.object.select_all(action="DESELECT")
for o in door_parts:
    o.select_set(True)
bpy.context.view_layer.objects.active = door_parts[0]
bpy.ops.object.join()
door = bpy.context.active_object
door.name = "SM_Fridge_Door"

# Origin at LEFT hinge, bottom of door, on the cabinet front plane (Y=FRONT_CAB)
# Left = -X, so the door swings around this edge toward +Y (outward).
hinge_world = (-W/2.0, FRONT_CAB, FEET_H)
set_origin(door, hinge_world)
# Keep door in closed world position (object location = hinge point)
door.location = Vector(hinge_world)

# Shade auto smooth
for ob in (body, door):
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    try:
        bpy.ops.object.shade_auto_smooth(angle=math.radians(40))
    except Exception:
        try:
            bpy.ops.object.shade_smooth()
        except Exception:
            pass

# UV unwrap quick (smart project)
for ob in (body, door):
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")

# Save .blend and FBX
blend_path = os.path.join(OUT, "fridge_s17b.blend")
fbx_path = os.path.join(OUT, "fridge_s17b.fbx")
bpy.ops.wm.save_as_mainfile(filepath=blend_path)

# UE FBX: Blender -Z forward, Y up; apply unit scale. We modeled in cm with scale_length=0.01,
# so 1 Blender unit = 1 cm? In Blender, coordinates are still in meters internally if scale_length=0.01
# WAIT: with scale_length=0.01, entering 60 means 60 * 0.01 m = 0.6 m = 60 cm if the UI shows cm,
# but Python location (60,0,0) is 60 BU = 60 meters if we didn't account for it!
# bpy.ops.mesh.primitive_cube_add location is in Blender units (meters by default), NOT affected by scale_length display.
# This is a critical bug. Our "60 cm" fridge is actually 60 METERS.
# Fix: scale both objects by 0.01 before export, or rebuild with metre values.
for ob in (body, door):
    ob.scale = (0.01, 0.01, 0.01)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
# door.location was in "cm-as-units"; scale apply does not change location. Fix location too.
door.location = Vector((hinge_world[0]*0.01, hinge_world[1]*0.01, hinge_world[2]*0.01))

bpy.ops.object.select_all(action="DESELECT")
body.select_set(True)
door.select_set(True)
bpy.context.view_layer.objects.active = body

# Export in meters; UE FBX import with uniform scale 100 → centimetres.
bpy.ops.export_scene.fbx(
    filepath=fbx_path,
    use_selection=True,
    object_types={"MESH"},
    apply_unit_scale=True,
    apply_scale_options="FBX_SCALE_NONE",
    bake_space_transform=True,
    axis_forward="-Z",
    axis_up="Y",
    mesh_smooth_type="FACE",
    use_tspace=True,
    add_leaf_bones=False,
    path_mode="COPY",
    embed_textures=False,
)
# also write a sidecar note
with open(os.path.join(OUT, "readme.txt"), "w", encoding="utf-8") as f:
    f.write("SM_Fridge_Body origin: floor center (0,0,0), X=width, Y=depth (front +Y), Z=up\n")
    f.write("SM_Fridge_Door origin: LEFT hinge at cabinet front, bottom of door (after feet)\n")
    f.write("Modeled size cm: W=%.1f D=%.1f H=%.1f door_t=%.1f feet=%.1f\n" % (W,D,H,DOOR_T,FEET_H))
    f.write("FBX is in meters (UE import scale should be 100).\n")
    f.write("Door closed occupies front of body; handle is on +X (right when facing the door).\n")
print("WROTE", fbx_path, "blend", blend_path)
print("body loc", tuple(body.location), "door loc", tuple(door.location))
# bounds
import mathutils
for ob in (body, door):
    bb = [ob.matrix_world @ mathutils.Vector(c) for c in ob.bound_box]
    xs=[v.x for v in bb]; ys=[v.y for v in bb]; zs=[v.z for v in bb]
    print(ob.name, "world_bounds_m", (min(xs),max(xs)), (min(ys),max(ys)), (min(zs),max(zs)))
