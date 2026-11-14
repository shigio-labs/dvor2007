# Stage 38 (Blender, background): measure the breakable chair - which way it faces and how big its parts are.
# blender -b -P s38_blender_measure_chair.py -- <chair_wooden_breakable.fbx>
import bpy, sys
from mathutils import Vector
src = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=src)
for o in bpy.context.scene.objects:
    print('S38M object', o.name, o.type, 'loc', [round(v, 4) for v in o.location], 'rot', [round(v, 3) for v in o.rotation_euler], 'scale', [round(v, 4) for v in o.scale])
def bounds(o, verts=None):
    ws = [o.matrix_world @ v.co for v in (verts if verts is not None else o.data.vertices)]
    return [round(min(w[i] for w in ws), 4) for i in range(3)], [round(max(w[i] for w in ws), 4) for i in range(3)]
for o in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
    mn, mx = bounds(o)
    print('S38M mesh', o.name, 'verts', len(o.data.vertices), 'min', mn, 'max', mx)
body = bpy.data.objects.get('chair_body')
if body:
    bpy.ops.object.select_all(action='DESELECT'); body.select_set(True); bpy.context.view_layer.objects.active = body
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.separate(type='LOOSE'); bpy.ops.object.mode_set(mode='OBJECT')
    parts = [o for o in bpy.context.scene.objects if o.type == 'MESH' and o.name.startswith('chair_body')]
    for o in sorted(parts, key=lambda p: bounds(p)[0][2]):
        mn, mx = bounds(o)
        print('S38M part', o.name, 'min', mn, 'max', mx, 'size', [round(mx[i] - mn[i], 4) for i in range(3)])
