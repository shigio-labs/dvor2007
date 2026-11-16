# Offline preview of a model file (2026-11-16): the same camera, light and ground for every model, so that a candidate and
# the model the game has now can be compared fairly. Nothing here touches the game project.
#   blender.exe -b --python mdl_render.py -- <model.glb|gltf|fbx|obj> <out_prefix> [json options]
# options: {"az": [35, 215], "el": 16, "clay": true, "res": [1280, 960], "samples": 96, "up": "Z", "scale": 1.0, "light": "courtyard"}
# -> <out_prefix>_a.png, _b.png (views), <out_prefix>_clay.png (grey, the shape alone), <out_prefix>.json (triangles, pictures)
import bpy, sys, os, json, math
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = argv[0], argv[1]
O = {'az': [35, 215], 'el': 16, 'clay': True, 'res': [1280, 960], 'samples': 96, 'light': 'courtyard', 'strength': 1.0, 'rot': 0.0}
if len(argv) > 2:
    O.update(json.loads(argv[2]))

bpy.ops.wm.read_factory_settings(use_empty=True)
ext = os.path.splitext(SRC)[1].lower()
if ext in ('.glb', '.gltf'):
    bpy.ops.import_scene.gltf(filepath=SRC)
elif ext == '.fbx':
    bpy.ops.import_scene.fbx(filepath=SRC)
elif ext == '.obj':
    bpy.ops.wm.obj_import(filepath=SRC)
elif ext == '.blend':
    with bpy.data.libraries.load(SRC, link=False) as (src, dst):
        dst.objects = list(src.objects)
    for ob in dst.objects:
        if ob is not None:
            bpy.context.scene.collection.objects.link(ob)
else:
    raise SystemExit('unknown format ' + ext)

scene = bpy.context.scene
meshes = [o for o in scene.objects if o.type == 'MESH' and not o.hide_render]
if O.get('hide'):
    for o in meshes:
        if any(h.lower() in o.name.lower() for h in O['hide']):
            o.hide_render = True
    meshes = [o for o in meshes if not o.hide_render]
if O.get('only'):
    keep = [o for o in meshes if any(h.lower() in o.name.lower() for h in O['only'])]
    for o in meshes:
        if o not in keep:
            o.hide_render = True
    meshes = keep
if not meshes:
    raise SystemExit('no meshes in ' + SRC)

# numbers: triangles, materials, pictures
dg = bpy.context.evaluated_depsgraph_get()
tris = 0
lo = Vector((1e18, 1e18, 1e18))
hi = Vector((-1e18, -1e18, -1e18))
for o in meshes:
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    tris += len(me.loop_triangles)
    for v in me.vertices:
        w = ev.matrix_world @ v.co
        lo = Vector((min(lo.x, w.x), min(lo.y, w.y), min(lo.z, w.z)))
        hi = Vector((max(hi.x, w.x), max(hi.y, w.y), max(hi.z, w.z)))
    ev.to_mesh_clear()
size = hi - lo
centre = (hi + lo) * 0.5
radius = max(size.length * 0.5, 1e-4)
imgs = []
for im in bpy.data.images:
    if im.size[0] > 0 and im.name not in ('Render Result', 'Viewer Node'):
        imgs.append([im.name, im.size[0], im.size[1]])
mats = set()
has_n = has_r = False
for o in meshes:
    for s in o.material_slots:
        if s.material:
            mats.add(s.material.name)
            if s.material.use_nodes:
                for n in s.material.node_tree.nodes:
                    if n.type == 'NORMAL_MAP':
                        has_n = True
                    if n.type == 'BSDF_PRINCIPLED' and n.inputs['Roughness'].is_linked:
                        has_r = True
stats = {'src': SRC, 'tris': tris, 'objects': len(meshes), 'materials': len(mats), 'size': [round(size.x, 4), round(size.y, 4), round(size.z, 4)],
         'images': sorted(imgs, key=lambda x: -x[1])[:16], 'max_px': max([i[1] for i in imgs] + [0]), 'normal_map': has_n, 'rough_map': has_r}
json.dump(stats, open(OUT + '.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# render set-up
scene.render.engine = 'CYCLES'
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for t in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
        try:
            prefs.compute_device_type = t
            prefs.get_devices()
        except Exception:
            continue
        devs = [d for d in prefs.devices if d.type == t]
        if devs:
            for d in prefs.devices:
                d.use = (d.type == t)
            scene.cycles.device = 'GPU'
            break
except Exception:
    pass
scene.cycles.samples = int(O['samples'])
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = O['res']
scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
try:
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
except Exception:
    pass

# light: one of the pictures of the sky that come with Blender
world = bpy.data.worlds.new('W')
scene.world = world
world.use_nodes = True
nt = world.node_tree
nt.nodes.clear()
out = nt.nodes.new('ShaderNodeOutputWorld')
bg = nt.nodes.new('ShaderNodeBackground')
env = nt.nodes.new('ShaderNodeTexEnvironment')
mp = nt.nodes.new('ShaderNodeMapping')
tc = nt.nodes.new('ShaderNodeTexCoord')
sl = os.path.join(os.path.dirname(bpy.app.binary_path), '%d.%d' % bpy.app.version[:2], 'datafiles', 'studiolights', 'world', O['light'] + '.exr')
env.image = bpy.data.images.load(sl)
mp.inputs['Rotation'].default_value = (0, 0, math.radians(O['rot']))
bg.inputs['Strength'].default_value = O['strength']
nt.links.new(tc.outputs['Generated'], mp.inputs['Vector'])
nt.links.new(mp.outputs['Vector'], env.inputs['Vector'])
nt.links.new(env.outputs['Color'], bg.inputs['Color'])
nt.links.new(bg.outputs['Background'], out.inputs['Surface'])

# ground that only takes the shadow
bpy.ops.mesh.primitive_plane_add(size=radius * 60, location=(centre.x, centre.y, lo.z))
ground = bpy.context.active_object
ground.is_shadow_catcher = True

cam_d = bpy.data.cameras.new('C')
cam = bpy.data.objects.new('C', cam_d)
scene.collection.objects.link(cam)
scene.camera = cam
cam_d.lens = 50
cam_d.sensor_width = 36
fov = 2 * math.atan(18.0 / 50.0)
aspect = O['res'][0] / O['res'][1]
vfov = 2 * math.atan(math.tan(fov / 2) / aspect)
dist = radius / math.sin(min(fov, vfov) / 2) * 1.04
cam_d.clip_start = dist / 200
cam_d.clip_end = dist * 50


CORNERS = [Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
TH, TV = math.tan(fov / 2), math.tan(vfov / 2)
if aspect < 1:
    TH, TV = math.tan(vfov / 2) * aspect, math.tan(vfov / 2)


def shoot(az, el, path):
    a, e = math.radians(az), math.radians(el)
    back = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    fwd = -back
    right = fwd.cross(Vector((0, 0, 1))).normalized()
    up = right.cross(fwd).normalized()
    # the nearest distance at which all eight corners of the box are inside the frame
    need = 0.0
    for c in CORNERS:
        o = c - centre
        x, y, z = o.dot(right), o.dot(up), o.dot(fwd)
        need = max(need, abs(x) / TH - z, abs(y) / TV - z)
    d_fit = need * float(O.get('margin', 1.1))
    pos = centre + back * d_fit
    cam.location = pos
    cam_d.clip_start = d_fit / 200
    cam_d.clip_end = d_fit * 50
    d = centre - pos
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


names = 'abcdef'
for i, az in enumerate(O['az']):
    shoot(az, O['el'], OUT + '_' + names[i] + '.png')

if O['clay']:
    clay = bpy.data.materials.new('Clay')
    clay.use_nodes = True
    b = clay.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (0.55, 0.55, 0.55, 1)
    b.inputs['Roughness'].default_value = 0.55
    for o in meshes:
        if not o.data.materials:
            o.data.materials.append(clay)
        for i in range(len(o.material_slots)):
            o.material_slots[i].material = clay
    shoot(O['az'][0], O['el'], OUT + '_clay.png')
print('MDLR ok', tris, stats['max_px'], OUT)
