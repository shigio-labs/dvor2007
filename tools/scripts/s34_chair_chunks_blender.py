# Stage 34: break the procedural wooden chair into physics chunks for the captivity breakout.
# blender -b -P s34_chair_chunks_blender.py -- chair_wooden_breakable.fbx out_dir
# Chunks keep the chair origin as their pivot, so spawning every chunk with the intact chair's transform reassembles it.
#   Back  = both back posts above the seat (cut at 0.45 m, capped) + 2 slats
#   Seat  = seat + 4 apron rails
#   LegBL / LegBR = lower back posts + side stretchers,  LegFR = front-right leg + front stretcher,  Rail = back stretcher
# The front-left leg stays the separate weapon mesh (chair_leg_FL / SM_weapon_chair_leg).
import bpy, bmesh, sys, os
a = sys.argv[sys.argv.index('--') + 1:]
src, out = a[0], a[1]
os.makedirs(out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=src)
body = bpy.data.objects['chair_body']
for o in list(bpy.context.scene.objects):
    if o is not body: bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.object.select_all(action='DESELECT'); body.select_set(True); bpy.context.view_layer.objects.active = body
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.separate(type='LOOSE'); bpy.ops.object.mode_set(mode='OBJECT')
parts = [o for o in bpy.context.scene.objects if o.type == 'MESH']
def bounds(o):
    ws = [o.matrix_world @ v.co for v in o.data.vertices]
    return [min(w[i] for w in ws) for i in range(3)], [max(w[i] for w in ws) for i in range(3)]
CUT = 0.45
def cut(o, keep_below):
    """Copy of o cut at z=CUT, keeping one side, the opening capped."""
    c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c)
    bm = bmesh.new(); bm.from_mesh(c.data)
    mw = c.matrix_world; inv = mw.inverted()
    co = inv @ __import__('mathutils').Vector((0, 0, CUT))
    no = (inv.to_3x3() @ __import__('mathutils').Vector((0, 0, 1))).normalized()
    r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=co, plane_no=no,
                               clear_outer=keep_below, clear_inner=not keep_below)
    edges = [e for e in r['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
    if edges: bmesh.ops.holes_fill(bm, edges=edges, sides=0)
    bm.to_mesh(c.data); bm.free(); return c
groups = {k: [] for k in ('Back', 'Seat', 'LegBL', 'LegBR', 'LegFR', 'Rail')}
for o in parts:
    mn, mx = bounds(o); h = mx[2] - mn[2]; cx = (mn[0] + mx[0]) / 2; cy = (mn[1] + mx[1]) / 2; cz = (mn[2] + mx[2]) / 2
    if h > 0.8:   # back post with the back leg
        groups['Back'].append(cut(o, False)); groups['LegBL' if cx < 0 else 'LegBR'].append(cut(o, True)); bpy.data.objects.remove(o, do_unlink=True)
    elif mn[2] > 0.6: groups['Back'].append(o)                                   # slats
    elif mn[2] > 0.41: groups['Seat'].append(o)                                  # seat
    elif mn[2] > 0.3: groups['Seat'].append(o)                                   # apron rails under the seat
    elif mn[2] < 0.01: groups['LegFR'].append(o)                                 # front-right leg
    else:                                                                        # low stretchers
        if abs(cx) > 0.15: groups['LegBL' if cx < 0 else 'LegBR'].append(o)
        elif cy < 0: groups['LegFR'].append(o)
        else: groups['Rail'].append(o)
report = {}
for name, objs in groups.items():
    if not objs: continue
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    j = bpy.context.view_layer.objects.active; j.name = 'SM_ChairChunk_' + name
    # pivot = the chair origin (world 0,0,0), like the intact chair
    bpy.context.scene.cursor.location = (0, 0, 0); bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    mn, mx = bounds(j); report[name] = (len(j.data.polygons), [round(x, 3) for x in mn], [round(x, 3) for x in mx])
    bpy.ops.object.select_all(action='DESELECT'); j.select_set(True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(out, j.name + '.fbx'), use_selection=True, apply_unit_scale=True,
                             axis_forward='-Z', axis_up='Y', mesh_smooth_type='FACE', object_types={'MESH'})
print('CHUNKS', report)
