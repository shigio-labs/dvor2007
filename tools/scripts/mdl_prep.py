# Stage 43: brings downloaded models to the game's conventions before the engine import.
#   blender -b --python mdl_prep.py -- <spec.json> [key ...]
# For every item of the spec: import the file, take the wanted nodes (a pack is split into single things), join each thing
# into one mesh, apply transforms, bring it to real size (metres), stand it on the ground with the origin under its middle,
# thin out very heavy meshes, and write ONE glb per source with the things as separate objects (they share materials, so
# the engine does not get the same pictures several times).
# spec item: {"key", "src", "unit": 1.0 | 0.01, "exclude": [regex], "decimate": max triangles,
#             "pieces": [{"id", "nodes": [regex], "long_cm" | "height_cm" | "scale", "yaw": deg, "long_x": true}]}
# -> <out>/<key>/<key>.glb and <out>/<key>/<key>.json (sizes in cm, triangles, materials of every piece)
import bpy, bmesh, sys, os, json, re, math
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index('--') + 1:]
SPEC = json.load(open(argv[0], encoding='utf-8'))
ONLY = argv[1:]
OUT = SPEC['out']


def ancestors(o):
    r = []
    while o is not None:
        r.append(o.name)
        o = o.parent
    return r


def bounds_of(o):
    lo = Vector((1e18,) * 3)
    hi = Vector((-1e18,) * 3)
    mw = o.matrix_world
    for v in o.data.vertices:
        w = mw @ v.co
        lo = Vector((min(lo.x, w.x), min(lo.y, w.y), min(lo.z, w.z)))
        hi = Vector((max(hi.x, w.x), max(hi.y, w.y), max(hi.z, w.z)))
    return lo, hi


def tri_count(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def process(item):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    src = item['src']
    ext = os.path.splitext(src)[1].lower()
    if ext in ('.glb', '.gltf'):
        bpy.ops.import_scene.gltf(filepath=src)
    elif ext == '.fbx':
        bpy.ops.import_scene.fbx(filepath=src)
    else:
        raise RuntimeError('format ' + ext)
    scene = bpy.context.scene
    meshes = [o for o in scene.objects if o.type == 'MESH']
    ex = [re.compile(x, re.I) for x in item.get('exclude', [])]
    meshes = [o for o in meshes if not any(r.search(n) for r in ex for n in ancestors(o))]
    pieces = item.get('pieces') or [{'id': '', 'nodes': ['.*']}]
    made = []
    info = {'key': item['key'], 'src': src, 'pieces': []}
    for pc in pieces:
        rx = [re.compile(x, re.I) for x in pc.get('nodes', ['.*'])]
        group = [o for o in meshes if any(r.search(n) for r in rx for n in ancestors(o))]
        if not group:
            print('PREP no nodes for', item['key'], pc.get('id'))
            continue
        bpy.ops.object.select_all(action='DESELECT')
        dups = []
        for o in group:
            d = o.copy()
            d.data = o.data.copy()
            scene.collection.objects.link(d)
            # keep the world placement, drop the parent
            mw = o.matrix_world.copy()
            d.parent = None
            d.matrix_world = mw
            if d.data.uv_layers:
                d.data.uv_layers[0].name = 'UVMap'
            dups.append(d)
        for d in dups:
            d.select_set(True)
        bpy.context.view_layer.objects.active = dups[0]
        if len(dups) > 1:
            bpy.ops.object.join()
        ob = bpy.context.view_layer.objects.active
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        # size
        lo, hi = bounds_of(ob)
        size = hi - lo
        unit = float(item.get('unit', 1.0))
        k = unit
        if pc.get('long_cm'):
            k = (pc['long_cm'] / 100.0) / max(size.x, size.y, 1e-9)
        elif pc.get('height_cm'):
            k = (pc['height_cm'] / 100.0) / max(size.z, 1e-9)
        elif pc.get('scale'):
            k = float(pc['scale'])
        yaw = math.radians(float(pc.get('yaw', 0.0)))
        if pc.get('long_x') and size.y > size.x:
            yaw += math.radians(90.0)
        ob.matrix_world = Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Scale(k, 4)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        lo, hi = bounds_of(ob)
        c = (lo + hi) * 0.5
        ob.matrix_world = Matrix.Translation(Vector((-c.x, -c.y, -lo.z)))
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        t0 = tri_count(ob)
        lim = int(pc.get('decimate', item.get('decimate', 0)) or 0)
        if lim and t0 > lim:
            m = ob.modifiers.new('dec', 'DECIMATE')
            m.ratio = lim / float(t0)
            bpy.ops.object.modifier_apply(modifier=m.name)
        lo, hi = bounds_of(ob)
        size = hi - lo
        name = item['key'] + (('_' + pc['id']) if pc.get('id') else '')
        ob.name = name
        ob.data.name = name
        mats = []
        blend = False
        for s in ob.material_slots:
            if s.material:
                mats.append(s.material.name)
                if getattr(s.material, 'blend_method', 'OPAQUE') in ('BLEND', 'HASHED'):
                    blend = True
        info['pieces'].append({'name': name, 'size_cm': [round(size.x * 100, 1), round(size.y * 100, 1), round(size.z * 100, 1)], 'tris_src': t0, 'tris': tri_count(ob), 'materials': mats, 'blend': blend, 'scale_applied': round(k, 6)})
        made.append(ob)
    if not made:
        return None
    bpy.ops.object.select_all(action='DESELECT')
    for o in made:
        o.select_set(True)
    bpy.context.view_layer.objects.active = made[0]
    od = os.path.join(OUT, item['key'])
    os.makedirs(od, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(od, item['key'] + '.glb'), export_format='GLB', use_selection=True, export_apply=True, export_yup=True, export_image_format='AUTO',
                              export_animations=False, export_skins=False, export_morph=False)
    info['bytes'] = os.path.getsize(os.path.join(od, item['key'] + '.glb'))
    json.dump(info, open(os.path.join(od, item['key'] + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return info


for it in SPEC['items']:
    if ONLY and it['key'] not in ONLY:
        continue
    try:
        r = process(it)
        if r:
            print('PREP ok %s: %s' % (it['key'], '; '.join('%s %s cm %d tri' % (p['name'], p['size_cm'], p['tris']) for p in r['pieces'])))
        else:
            print('PREP EMPTY', it['key'])
    except Exception as e:
        print('PREP FAILED', it['key'], repr(e))
