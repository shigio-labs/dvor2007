# Stage 30c: MetaHuman body -> first-person arms (shoulders to fingertips), skeleton and weights kept.
# blender -b -P s30_mh_arms_only_blender.py -- SKM_MH_Body.fbx out.fbx
import bpy, bmesh, sys
a = sys.argv[sys.argv.index('--') + 1:]
src, out = a[0], a[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=src, automatic_bone_orientation=False)
ARM = ('clavicle', 'upperarm', 'lowerarm', 'hand_', 'thumb', 'index', 'middle', 'ring', 'pinky', 'wrist', 'elbow', 'shoulder')
report = []
for o in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
    gi = {g.index: g.name.lower() for g in o.vertex_groups}
    w = [0.0] * len(o.data.vertices)
    for v in o.data.vertices:
        for g in v.groups:
            n = gi.get(g.group, '')
            if any(n.startswith(k) or ('_' + k) in n for k in ARM) and not n.startswith('spine') and not n.startswith('neck'):
                w[v.index] += g.weight
    bm = bmesh.new(); bm.from_mesh(o.data)
    drop = [f for f in bm.faces if sum(w[v.index] for v in f.verts) / len(f.verts) < 0.6]
    before = len(bm.faces)
    bmesh.ops.delete(bm, geom=drop, context='FACES')
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.to_mesh(o.data); bm.free()
    report.append((o.name, before, len(o.data.polygons)))
print('MH_ARMS', report)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.fbx(filepath=out, use_selection=True, object_types={'ARMATURE', 'MESH'}, add_leaf_bones=False, bake_anim=False,
                         armature_nodetype='NULL', primary_bone_axis='Y', secondary_bone_axis='X', apply_unit_scale=True, global_scale=1.0,
                         mesh_smooth_type='FACE')
print('MH_ARMS exported', out)
