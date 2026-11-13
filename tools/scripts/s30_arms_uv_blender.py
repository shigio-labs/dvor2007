# Stage 30b: give the first-person forearms + hands their own UV space (full 0..1), keep skeleton and skin weights.
# Outputs: SKM_MH_Male_FP.fbx (skeletal, for UE, UV0 = new layout) and arms_only.glb (forearms+hands, for the Meshy retexture).
# blender -b -P s30_arms_uv_blender.py -- in.fbx out_dir
import bpy, bmesh, sys, os, math
a = sys.argv[sys.argv.index('--') + 1:]
src, outdir = a[0], a[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=src, automatic_bone_orientation=False)
arm = next(o for o in bpy.context.scene.objects if o.type == 'ARMATURE')
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
ARM_BONES = ('lowerarm', 'hand_', 'thumb', 'index', 'middle', 'ring', 'pinky')
report = []
arm_faces_total = 0
for o in meshes:
    mats = [m.name.lower() if m else '' for m in o.data.materials]
    gi = {g.index: g.name.lower() for g in o.vertex_groups}
    me = o.data
    # per-vertex: weight on arm bones
    vw = [0.0] * len(me.vertices)
    for v in me.vertices:
        for g in v.groups:
            n = gi.get(g.group, '')
            if any(n.startswith(b) for b in ARM_BONES):
                vw[v.index] += g.weight
    bm = bmesh.new(); bm.from_mesh(me)
    uv_old = bm.loops.layers.uv.active
    uv_new = bm.loops.layers.uv.new('UV_FP')
    arm_faces = []
    for f in bm.faces:
        skin = 'casualsuit' not in (mats[f.material_index] if f.material_index < len(mats) else '')
        if skin and sum(vw[v.index] for v in f.verts) / len(f.verts) > 0.45:
            arm_faces.append(f)
    # others collapse into a tiny corner (never seen in first person)
    for f in bm.faces:
        suit = any(k in (mats[f.material_index] if f.material_index < len(mats) else '') for k in ('casualsuit','sweater'))
        for l in f.loops:
            if suit:
                l[uv_new].uv = l[uv_old].uv          # the sweater keeps its own texture layout
            else:
                l[uv_new].uv = (0.996 + l[uv_old].uv.x * 0.003, 0.996 + l[uv_old].uv.y * 0.003)
    arm_idx = [f.index for f in arm_faces]
    bm.to_mesh(me); bm.free()
    arm_faces_total += len(arm_idx)
    report.append((o.name, len(arm_idx), len(me.polygons)))
    if not arm_idx:
        continue
    # unwrap the arm faces into the new layer with Smart UV Project (edit mode on this object only)
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    me.uv_layers.active = me.uv_layers['UV_FP']
    bpy.ops.object.mode_set(mode='EDIT'); bm2 = bmesh.from_edit_mesh(me)
    sel = set(arm_idx)
    for f in bm2.faces: f.select = f.index in sel
    bmesh.update_edit_mesh(me)
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.004, area_weight=0.0, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode='OBJECT')
# make UV_FP the first (render) layer: copy into the first layer, drop the rest
for o in meshes:
    me = o.data
    if 'UV_FP' not in me.uv_layers or len(me.uv_layers) < 2: continue
    src_l = me.uv_layers['UV_FP']; dst = me.uv_layers[0]
    for i, d in enumerate(src_l.data): dst.data[i].uv = d.uv
    me.uv_layers.remove(src_l)
print('ARMS_UV', report, 'arm_faces', arm_faces_total)
# 1) skeletal FBX for UE
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.fbx(filepath=os.path.join(outdir, 'SKM_MH_Male_FP.fbx'), use_selection=True, object_types={'ARMATURE', 'MESH'},
                         add_leaf_bones=False, bake_anim=False, armature_nodetype='NULL', primary_bone_axis='Y', secondary_bone_axis='X',
                         apply_unit_scale=True, global_scale=1.0, mesh_smooth_type='FACE')
# 2) arms-only static GLB for Meshy (posed exactly as the bind pose)
for o in meshes:
    bpy.ops.object.select_all(action='DESELECT')
    c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c)
    for md in list(c.modifiers): c.modifiers.remove(md)
    c.parent = None; c.matrix_world = o.matrix_world.copy()
    bm = bmesh.new(); bm.from_mesh(c.data)
    mats2 = [m.name.lower() if m else '' for m in c.data.materials]
    corner = [f for f in bm.faces if all(l[bm.loops.layers.uv.active].uv.x > 0.99 and l[bm.loops.layers.uv.active].uv.y > 0.99 for l in f.loops)
              or any(k in (mats2[f.material_index] if f.material_index < len(mats2) else '') for k in ('casualsuit','sweater'))]
    bmesh.ops.delete(bm, geom=corner, context='FACES'); bm.to_mesh(c.data); bm.free()
    c.name = o.name + '_ArmsOnly'
for o in list(bpy.context.scene.objects):
    if not o.name.endswith('_ArmsOnly'): bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=os.path.join(outdir, 'arms_only.glb'), export_format='GLB', use_selection=True, export_texcoords=True,
                          export_normals=True, export_materials='PLACEHOLDER', export_skins=False, export_animations=False)
print('ARMS_UV exported', outdir)
