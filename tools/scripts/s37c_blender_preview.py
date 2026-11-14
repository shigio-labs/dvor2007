# Stage 37c (Blender 4.2, background): quick look at a model - three views in one row, textured or vertex-coloured.
# Usage: blender -b -P s37c_blender_preview.py -- <model.glb|fbx> <out.png> [vertex|texture] [smooth]
import bpy, sys, math
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
src, out = argv[0], argv[1]
mode = argv[2] if len(argv) > 2 else 'texture'
smooth = len(argv) > 3 and argv[3] == 'smooth'
bpy.ops.wm.read_factory_settings(use_empty=True)
if src.lower().endswith('.fbx'): bpy.ops.import_scene.fbx(filepath=src)
else: bpy.ops.import_scene.gltf(filepath=src)
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
nv = 0; nf = 0
for o in meshes:
    nv += len(o.data.vertices); nf += len(o.data.polygons)
    for v in o.data.vertices:
        w = o.matrix_world @ v.co
        lo = Vector((min(lo.x, w.x), min(lo.y, w.y), min(lo.z, w.z))); hi = Vector((max(hi.x, w.x), max(hi.y, w.y), max(hi.z, w.z)))
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
print('S37C_PREVIEW verts=%d faces=%d lo=(%.3f %.3f %.3f) hi=(%.3f %.3f %.3f) uv=%s vc=%s mats=%s' % (nv, nf, lo.x, lo.y, lo.z, hi.x, hi.y, hi.z,
      [len(o.data.uv_layers) for o in meshes], [len(o.data.color_attributes) for o in meshes], [[m.name for m in o.data.materials] for o in meshes]))
cen = (lo + hi) * 0.5; size = max(hi.x - lo.x, hi.y - lo.y, hi.z - lo.z)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sc.display.shading.light = 'STUDIO'
sc.display.shading.color_type = 'VERTEX' if mode == 'vertex' else 'TEXTURE'
sc.display.shading.show_cavity = False
sc.display.shading.show_specular_highlight = False
sc.render.resolution_x = 700; sc.render.resolution_y = 700
sc.world = bpy.data.worlds.new('w'); sc.world.color = (0.2, 0.2, 0.22)
cam_data = bpy.data.cameras.new('c'); cam_data.lens = 70
cam = bpy.data.objects.new('c', cam_data); sc.collection.objects.link(cam); sc.camera = cam
shots = []
for i, (az, el) in enumerate(((35, 15), (120, 10), (-60, 40))):
    a = math.radians(az); e = math.radians(el); d = size * 3.2
    cam.location = cen + Vector((math.cos(a) * math.cos(e) * d, math.sin(a) * math.cos(e) * d, math.sin(e) * d))
    direction = cen - cam.location
    cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    p = out.replace('.png', '_%d.png' % i)
    sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    shots.append(p)
print('S37C_PREVIEW_DONE', shots)
