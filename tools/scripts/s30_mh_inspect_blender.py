# Inspect a MetaHuman body FBX: meshes, verts/faces, key bone head positions (metres, Blender space).
import bpy, sys
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=a[0], automatic_bone_orientation=False)
for o in bpy.context.scene.objects:
    if o.type == 'MESH':
        zs = [ (o.matrix_world @ v.co).z for v in o.data.vertices ]
        print('MHI mesh', o.name, len(o.data.vertices), len(o.data.polygons), 'z %.3f..%.3f' % (min(zs), max(zs)), 'mats', [m.name for m in o.data.materials])
    if o.type == 'ARMATURE':
        print('MHI arm', o.name, len(o.data.bones))
        for n in ('pelvis', 'spine_05', 'neck_01', 'clavicle_r', 'upperarm_r', 'lowerarm_r', 'hand_r', 'middle_01_r', 'middle_03_r', 'index_01_r', 'thumb_01_r', 'pinky_01_r'):
            b = o.data.bones.get(n)
            if b:
                h = o.matrix_world @ b.head_local; t = o.matrix_world @ b.tail_local
                print('MHI bone %-12s head (%.3f,%.3f,%.3f) len %.3f' % (n, h.x, h.y, h.z, (t - h).length))
