# Stage 37b (Blender 4.2, background): turn an animal model so that its body runs along Y with the head at -Y,
# centre it over the origin (min z = 0) and save it as <out>.blend for the rigging step.
# Usage: blender -b -P s37b_blender_align.py -- <model.glb> <out.blend> [extra_yaw_deg]
import bpy, sys, math
import numpy as np
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index('--') + 1:]
src, out = argv[0], argv[1]
extra = float(argv[2]) if len(argv) > 2 else 0.0
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
bpy.ops.object.select_all(action='DESELECT')
for o in meshes: o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1: bpy.ops.object.join()
obj = bpy.context.view_layer.objects.active
bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for o in list(bpy.context.scene.objects):
    if o is not obj: bpy.data.objects.remove(o, do_unlink=True)
me = obj.data
co = np.array([v.co[:] for v in me.vertices])
xy = co[:, :2] - co[:, :2].mean(axis=0)
w, v = np.linalg.eigh(np.cov(xy.T))
axis = v[:, np.argmax(w)]                          # the long axis of the body on the ground plane
ang = math.atan2(axis[0], -axis[1])                # angle of the axis from -Y towards +X
rot = Matrix.Rotation(-ang + math.radians(extra), 4, 'Z')  # turn the axis onto -Y
for vert in me.vertices: vert.co = rot @ vert.co
co = np.array([v.co[:] for v in me.vertices])
top = co[co[:, 2] > co[:, 2].max() * 0.82]         # the head is the highest part
if top[:, 1].mean() > co[:, 1].mean():             # head must be at -Y
    flip = Matrix.Rotation(math.pi, 4, 'Z')
    for vert in me.vertices: vert.co = flip @ vert.co
    co = np.array([v.co[:] for v in me.vertices])
lo, hi = co.min(axis=0), co.max(axis=0)
for vert in me.vertices:
    vert.co = Vector((vert.co.x - (lo[0] + hi[0]) * 0.5, vert.co.y - (lo[1] + hi[1]) * 0.5, vert.co.z - lo[2]))
me.update()
co = np.array([v.co[:] for v in me.vertices])
print('S37B_ALIGN yaw=%.1f bounds lo=%s hi=%s' % (math.degrees(ang) + extra, np.round(co.min(axis=0), 3), np.round(co.max(axis=0), 3)))
bpy.ops.wm.save_as_mainfile(filepath=out)
bpy.ops.export_scene.gltf(filepath=out.replace('.blend', '.glb'), export_format='GLB')
