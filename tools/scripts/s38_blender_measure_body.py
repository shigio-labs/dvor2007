# Stage 38 (Blender, background): sizes of the hero's body (Meshy rig) where the ropes go - trunk slices, thighs, shins, ankles.
# blender -b -P s38_blender_measure_body.py -- <rigged.fbx>
import bpy, sys, math
from mathutils import Vector
src = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=src)
arm = [o for o in bpy.context.scene.objects if o.type == 'ARMATURE'][0]
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
print('S38B armature', arm.name, 'scale', [round(v, 4) for v in arm.scale], 'rot', [round(v, 3) for v in arm.rotation_euler], 'meshes', [(m.name, len(m.data.vertices)) for m in meshes])
def head(b): return arm.matrix_world @ arm.data.bones[b].head_local
verts = []
for m in meshes:
    mw = m.matrix_world
    verts += [mw @ v.co for v in m.data.vertices]
mn = [min(p[i] for p in verts) for i in range(3)]; mx = [max(p[i] for p in verts) for i in range(3)]
print('S38B bounds_cm min', [round(v * 100, 1) for v in mn], 'max', [round(v * 100, 1) for v in mx])
for b in ('Hips', 'Spine', 'Spine01', 'Spine02', 'neck', 'Head', 'head_end', 'LeftShoulder', 'LeftArm', 'LeftForeArm', 'LeftHand', 'LeftUpLeg', 'LeftLeg', 'LeftFoot', 'LeftToeBase', 'RightUpLeg'):
    if b in arm.data.bones: print('S38B bone', b, [round(v * 100, 1) for v in head(b)])
    else: print('S38B bone', b, 'MISSING')
# which axes: up = the long one, side = Hips -> LeftUpLeg
up = max(range(3), key=lambda i: mx[i] - mn[i])
hl, hr = head('LeftUpLeg'), head('RightUpLeg')
side = max(range(3), key=lambda i: abs(hl[i] - hr[i]))
fwd = [i for i in range(3) if i not in (up, side)][0]
print('S38B axes up', up, 'side', side, 'fwd', fwd, 'left_sign', 1 if hl[side] > hr[side] else -1)
floor = mn[up]
hips = head('Hips')
# trunk slices: for every height the extent across (only what is closer to the middle than the arms) and front / back
for hcm in range(int((hips[up] - floor) * 100) - 4, int((head('neck')[up] - floor) * 100) + 1, 4):
    z = floor + hcm * 0.01
    sl = [p for p in verts if abs(p[up] - z) < 0.012]
    for lim in (0.20, 0.30):
        s2 = [p for p in sl if abs(p[side] - hips[side]) < lim]
        if not s2: continue
        print('S38B trunk h_cm', hcm, 'lim', int(lim * 100), 'n', len(s2), 'side', round((min(p[side] for p in s2) - hips[side]) * 100, 1), round((max(p[side] for p in s2) - hips[side]) * 100, 1),
              'fwd', round((min(p[fwd] for p in s2) - hips[fwd]) * 100, 1), round((max(p[fwd] for p in s2) - hips[fwd]) * 100, 1))
def limb(name, a, b, fracs):
    A, B = head(a), head(b); ax = (B - A).normalized(); L = (B - A).length
    for f in fracs:
        c = A + ax * (L * f)
        sl = [p - c for p in verts if abs((p - c).dot(ax)) < 0.012 and (p - c).length < 0.16]
        sl = [p - ax * p.dot(ax) for p in sl]
        if len(sl) < 6: print('S38B', name, f, 'too few'); continue
        e = []
        for i in (side, fwd, up):
            u = Vector((0, 0, 0)); u[i] = 1.0; u = (u - ax * u.dot(ax))
            if u.length < 0.2: continue
            u.normalize()
            e.append((('side', 'fwd', 'up')[(side, fwd, up).index(i)], round(min(p.dot(u) for p in sl) * 100, 1), round(max(p.dot(u) for p in sl) * 100, 1)))
        print('S38B', name, 'frac', f, 'len_cm', round(L * 100, 1), 'n', len(sl), e)
limb('thigh', 'LeftUpLeg', 'LeftLeg', (0.25, 0.5, 0.75, 0.95))
limb('shin', 'LeftLeg', 'LeftFoot', (0.1, 0.3, 0.6, 0.8, 0.9, 1.0))
# the foot: extents below the ankle
an = head('LeftFoot')
ft = [p for p in verts if p[up] < an[up] + 0.02 and abs(p[side] - an[side]) < 0.12]
if ft: print('S38B foot side', round((min(p[side] for p in ft) - an[side]) * 100, 1), round((max(p[side] for p in ft) - an[side]) * 100, 1), 'fwd', round((min(p[fwd] for p in ft) - an[fwd]) * 100, 1), round((max(p[fwd] for p in ft) - an[fwd]) * 100, 1), 'ankle_h', round((an[up] - floor) * 100, 1))
