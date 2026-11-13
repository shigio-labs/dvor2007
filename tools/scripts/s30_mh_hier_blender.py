import bpy, sys
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=a[0], automatic_bone_orientation=False)
arm = next(o for o in bpy.context.scene.objects if o.type == 'ARMATURE')
for n in ('clavicle_r', 'upperarm_r', 'lowerarm_r', 'hand_r', 'index_metacarpal_r', 'index_01_r', 'index_02_r', 'index_03_r', 'thumb_01_r', 'thumb_02_r', 'thumb_03_r', 'pinky_metacarpal_r'):
    b = arm.data.bones.get(n)
    print('MHH', n, '->', [c.name for c in b.children] if b else None)
me = next(o for o in bpy.context.scene.objects if o.type == 'MESH' and o.name.endswith('LOD0'))
used = set()
for v in me.data.vertices:
    for g in v.groups:
        if g.weight > 0.01: used.add(me.vertex_groups[g.group].name)
print('MHH used_groups', len(used), sorted(n for n in used if n.endswith('_r') and any(k in n for k in ('arm', 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb', 'clav'))))
print('MHH uv', [u.name for u in me.data.uv_layers], 'colors', [c.name for c in me.data.color_attributes])
