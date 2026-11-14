# Stage 38 (Blender, background): sizes of the first-person arms around the wrists (for the rope lashing).
# blender -b -P s38_blender_measure_arms.py -- <SKM_MH_ArmsFP.fbx>
import bpy, sys
from mathutils import Vector
src = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=src)
arm = [o for o in bpy.context.scene.objects if o.type == 'ARMATURE'][0]
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
print('S38A armature', arm.name, 'scale', [round(v, 4) for v in arm.scale], 'meshes', [(m.name, len(m.data.vertices)) for m in meshes])
def head(b): return arm.matrix_world @ arm.data.bones[b].head_local
names = [b.name for b in arm.data.bones]
print('S38A bones', len(names), [n for n in names if any(k in n for k in ('hand', 'lowerarm', 'upperarm', 'clav'))])
verts = []
for m in meshes:
    mw = m.matrix_world
    verts += [mw @ v.co for v in m.data.vertices]
for side in ('r', 'l'):
    w, e, s = head('hand_' + side), head('lowerarm_' + side), head('upperarm_' + side)
    ax = (w - e).normalized()
    print('S38A', side, 'wrist', [round(v * 100, 2) for v in w], 'elbow', [round(v * 100, 2) for v in e], 'shoulder', [round(v * 100, 2) for v in s],
          'forearm_cm', round((w - e).length * 100, 2), 'upper_cm', round((e - s).length * 100, 2))
    # a frame across the forearm: u = the widest direction of the slice at the wrist, v = the other one
    for back in (-3.0, 0.0, 3.0, 6.0, 9.0, 12.0):     # cm up the forearm from the wrist joint (negative = into the hand)
        c = w - ax * (back * 0.01)
        sl = [p - c for p in verts if abs((p - c).dot(ax)) < 0.008 and (p - c).length < 0.09]
        if len(sl) < 6: print('S38A', side, 'slice', back, 'too few', len(sl)); continue
        sl = [p - ax * p.dot(ax) for p in sl]
        # principal directions by brute force
        best = None
        ref = ax.orthogonal().normalized()
        import math
        for k in range(36):
            a = math.pi * k / 36
            u = (ref * math.cos(a) + ax.cross(ref) * math.sin(a)).normalized()
            ext = max(p.dot(u) for p in sl) - min(p.dot(u) for p in sl)
            if best is None or ext > best[0]: best = (ext, u)
        u = best[1]; v = ax.cross(u).normalized()
        ev = max(p.dot(v) for p in sl) - min(p.dot(v) for p in sl)
        cu = (max(p.dot(u) for p in sl) + min(p.dot(u) for p in sl)) / 2; cv = (max(p.dot(v) for p in sl) + min(p.dot(v) for p in sl)) / 2
        print('S38A', side, 'slice_cm_up', back, 'n', len(sl), 'wide', round(best[0] * 100, 2), 'thin', round(ev * 100, 2), 'centre_off', round(cu * 100, 2), round(cv * 100, 2),
              'wide_dir', [round(x, 2) for x in u])
