import bpy, sys
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=a[0], automatic_bone_orientation=False)
arm = next(o for o in bpy.context.scene.objects if o.type == 'ARMATURE')
me = next(o for o in bpy.context.scene.objects if o.type == 'MESH' and o.name.endswith('LOD0'))
used = {}
for v in me.data.vertices:
    for g in v.groups:
        if g.weight > 0.01:
            n = me.vertex_groups[g.group].name; used[n] = used.get(n, 0) + 1
B = arm.data.bones
def P(n): return arm.matrix_world @ B[n].head_local
main = {}
for f in ('index', 'middle', 'ring', 'pinky', 'thumb'):
    ch = ([f + '_metacarpal_r'] if f != 'thumb' else []) + [f + '_0%d_r' % i for i in (1, 2, 3)]
    main[f] = ch
for n in sorted(used):
    if not n.endswith('_r') or n not in B: continue
    if not any(k in n for k in ('arm', 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb', 'clav', 'wrist')) or 'toe' in n: continue
    b = B[n]; p = P(n)
    f = next((k for k in main if n.startswith(k)), None)
    near = ''
    if f:
        d = sorted(((p - P(m)).length, m) for m in main[f])
        near = '%s %.1fmm' % (d[0][1], d[0][0] * 1000)
    print('MHH2 %-26s parent=%-22s verts=%5d near=%s' % (n, b.parent.name if b.parent else None, used[n], near))
for n in ('lowerarm_r', 'lowerarm_twist_02_r', 'lowerarm_twist_01_r', 'hand_r', 'wrist_inner_r', 'wrist_outer_r', 'upperarm_r', 'upperarm_twist_01_r', 'upperarm_twist_02_r'):
    print('MHH2 pos', n, tuple(round(x, 3) for x in P(n)))
