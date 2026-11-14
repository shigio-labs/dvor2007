# Stage 37b (Blender 4.2, background): orthographic pictures of a model with a 10 cm grid, to place a skeleton by eye.
# Usage: blender -b -P s37b_blender_views.py -- <model.glb> <out_prefix>
# Writes <out_prefix>_side.png (looking along -X: Y to the left... see labels), _front.png, _top.png and prints the bounds.
import bpy, sys, math
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
src, out = argv[0], argv[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
if src.lower().endswith('.fbx'):
    bpy.ops.import_scene.fbx(filepath=src)
else:
    bpy.ops.import_scene.gltf(filepath=src)
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
lo = Vector((1e9, 1e9, 1e9)); hi = Vector((-1e9, -1e9, -1e9))
for o in meshes:
    for v in o.data.vertices:
        w = o.matrix_world @ v.co
        lo = Vector((min(lo.x, w.x), min(lo.y, w.y), min(lo.z, w.z))); hi = Vector((max(hi.x, w.x), max(hi.y, w.y), max(hi.z, w.z)))
print('S37B_BOUNDS lo=(%.3f %.3f %.3f) hi=(%.3f %.3f %.3f) verts=%d' % (lo.x, lo.y, lo.z, hi.x, hi.y, hi.z, sum(len(o.data.vertices) for o in meshes)))
cen = (lo + hi) * 0.5
size = max(hi.x - lo.x, hi.y - lo.y, hi.z - lo.z)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sc.display.shading.light = 'STUDIO'
sc.display.shading.color_type = 'VERTEX'
sc.display.shading.show_cavity = True
sc.render.resolution_x = 1100; sc.render.resolution_y = 1100
sc.render.film_transparent = False
sc.world = bpy.data.worlds.new('w'); sc.world.color = (0.25, 0.25, 0.27)
# a 10 cm grid of thin lines in each view plane (drawn as mesh edges turned into curves would not render in workbench: use thin boxes)
def bar(a, b, t=0.0012):
    mid = (Vector(a) + Vector(b)) * 0.5
    d = Vector(b) - Vector(a)
    bpy.ops.mesh.primitive_cube_add(size=1, location=mid)
    o = bpy.context.active_object
    o.scale = (max(abs(d.x), t), max(abs(d.y), t), max(abs(d.z), t))
    o.color = (1, 1, 1, 1)
    return o
ext = math.ceil(size * 10 + 2) / 10.0
steps = int(round(ext / 0.1))
grid = []
def view(name, loc, rot, plane):
    for g in grid: bpy.data.objects.remove(g, do_unlink=True)
    grid.clear()
    for i in range(-steps, steps + 1):
        v = i * 0.1
        thick = 0.003 if i % 5 == 0 else 0.0012
        if plane == 'yz':      # side: lines of constant y and constant z, behind the model at min x
            grid.append(bar((lo.x - 0.02, cen.y + v, lo.z - 0.1), (lo.x - 0.02, cen.y + v, lo.z + ext), thick))
            if i >= 0: grid.append(bar((lo.x - 0.02, cen.y - ext, lo.z + v), (lo.x - 0.02, cen.y + ext, lo.z + v), thick))
        elif plane == 'xz':    # front
            grid.append(bar((cen.x + v, hi.y + 0.02, lo.z - 0.1), (cen.x + v, hi.y + 0.02, lo.z + ext), thick))
            if i >= 0: grid.append(bar((cen.x - ext, hi.y + 0.02, lo.z + v), (cen.x + ext, hi.y + 0.02, lo.z + v), thick))
        else:                  # top
            grid.append(bar((cen.x + v, cen.y - ext, lo.z - 0.02), (cen.x + v, cen.y + ext, lo.z - 0.02), thick))
            grid.append(bar((cen.x - ext, cen.y + v, lo.z - 0.02), (cen.x + ext, cen.y + v, lo.z - 0.02), thick))
    cam_data = bpy.data.cameras.new('c'); cam_data.type = 'ORTHO'; cam_data.ortho_scale = size * 1.25
    cam = bpy.data.objects.new('c', cam_data); sc.collection.objects.link(cam)
    cam.location = loc; cam.rotation_euler = rot
    sc.camera = cam
    sc.render.filepath = out + '_' + name + '.png'
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam, do_unlink=True)
mid_z = (lo.z + hi.z) * 0.5
view('side', (cen.x + 5, cen.y, mid_z), (math.radians(90), 0, math.radians(90)), 'yz')        # camera on +X looking at -X: +Y is to the right
view('front', (cen.x, cen.y - 5, mid_z), (math.radians(90), 0, 0), 'xz')                       # camera on -Y looking at +Y: +X is to the right
view('top', (cen.x, cen.y, hi.z + 5), (0, 0, 0), 'xy')                                         # from above: +X right, +Y up
print('S37B_VIEWS cen=(%.3f %.3f %.3f) size=%.3f grid=10cm heavy=50cm (grid lines pass through the bounds centre in x/y and through min z)' % (cen.x, cen.y, cen.z, size))
