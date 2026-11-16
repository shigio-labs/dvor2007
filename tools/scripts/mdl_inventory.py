# Model audit (2026-11-16, read-only): what every model of the game is made of.
#   D:\dvor2007_work\scripts\run_py.ps1 -Script D:\dvor2007_work\scripts\mdl_inventory.py -Mark MDL_
#   -> D:\dvor2007_work\auto\mdl_inventory.json
# For every static mesh that stands in the levels: triangles, size, how many pieces, in which level, and what its materials
# carry (the biggest colour picture, whether there is a normal map and a roughness / mask picture). The same for skeletal
# meshes. Meshes that only the code spawns are listed by path from the asset registry (in_level = 0).
import json
import unreal

unreal.EditorLoadingAndSavingUtils.load_map('/Game/Dvor2007/Maps/L_Dvor2007_P')
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
AR = unreal.AssetRegistryHelpers.get_asset_registry()
ESL = unreal.EditorSkeletalMeshLibrary


def log(s):
    unreal.log('MDL_ ' + s)


def lvl_of(a):
    try:
        return a.get_outer().get_outer().get_name()
    except Exception:
        return '?'


TEX = {}


def tex_info(t):
    p = t.get_path_name().split('.')[0]
    if p in TEX:
        return TEX[p]
    try:
        w, h = t.blueprint_get_size_x(), t.blueprint_get_size_y()
    except Exception:
        w = h = 0
    comp = ''
    srgb = None
    try:
        comp = str(t.get_editor_property('compression_settings')).split('.')[-1].split(':')[0]
        srgb = bool(t.get_editor_property('srgb'))
    except Exception:
        pass
    TEX[p] = {'path': p, 'w': w, 'h': h, 'comp': comp, 'srgb': srgb}
    return TEX[p]


MAT = {}


def mat_info(mi):
    if mi is None:
        return None
    p = mi.get_path_name().split('.')[0]
    if p in MAT:
        return MAT[p]
    d = {'path': p, 'cls': mi.get_class().get_name(), 'parents': [], 'tex': []}
    b = mi
    while isinstance(b, unreal.MaterialInstance):
        b = b.parent
        d['parents'].append(b.get_name() if b else None)
    texs = []
    try:
        texs = list(unreal.MaterialEditingLibrary.get_used_textures(mi))
    except Exception:
        texs = []
    if not texs and isinstance(mi, unreal.MaterialInstanceConstant):
        texs = [t.parameter_value for t in mi.texture_parameter_values if t.parameter_value]
    best_col = 0
    has_n = False
    has_m = False
    for t in texs:
        if t is None or not isinstance(t, unreal.Texture):
            continue
        ti = tex_info(t)
        d['tex'].append(ti['path'])
        name = ti['path'].rsplit('/', 1)[-1].lower()
        if 'NORMAL' in ti['comp'].upper():
            has_n = True
        elif ti['srgb'] is False or 'MASK' in ti['comp'].upper() or 'GRAY' in ti['comp'].upper() or 'ALPHA' in ti['comp'].upper():
            has_m = True
        else:
            best_col = max(best_col, max(ti['w'], ti['h']))
    d['col_px'] = best_col
    d['normal'] = has_n
    d['masks'] = has_m
    MAT[p] = d
    return d


meshes = {}
skel = {}
n_actors = 0
for a in EAS.get_all_level_actors():
    n_actors += 1
    lv = lvl_of(a)
    try:
        if a.get_editor_property('hidden'):
            continue
    except Exception:
        pass
    label = a.get_actor_label()
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        try:
            if not c.get_editor_property('visible'):
                continue
            m = c.get_editor_property('static_mesh')
        except Exception:
            continue
        if m is None:
            continue
        p = m.get_path_name().split('.')[0]
        o, e, _r = unreal.SystemLibrary.get_component_bounds(c)
        size = [round(e.x * 2), round(e.y * 2), round(e.z * 2)]
        inst = 1
        if isinstance(c, unreal.InstancedStaticMeshComponent):
            try:
                inst = max(1, c.get_instance_count())
            except Exception:
                inst = 1
        if p not in meshes:
            try:
                tris = m.get_num_triangles(0)
                verts = m.get_num_vertices(0)
                lods = m.get_num_lods()
            except Exception:
                tris = verts = lods = -1
            bb = m.get_bounding_box()
            bs = bb.max - bb.min
            nan = False
            try:
                nan = bool(m.get_editor_property('nanite_settings').enabled)
            except Exception:
                pass
            meshes[p] = {'path': p, 'tris': tris, 'verts': verts, 'lods': lods, 'nanite': nan, 'bbox': [round(bs.x, 1), round(bs.y, 1), round(bs.z, 1)],
                         'n': 0, 'levels': {}, 'mats': {}, 'uses': []}
        d = meshes[p]
        d['n'] += inst
        d['levels'][lv] = d['levels'].get(lv, 0) + inst
        mats = []
        for i in range(c.get_num_materials()):
            mi = c.get_material(i)
            info = mat_info(mi)
            if info:
                mats.append(info['path'])
                d['mats'][info['path']] = d['mats'].get(info['path'], 0) + 1
        if len(d['uses']) < 400:
            d['uses'].append([lv, label, [round(o.x), round(o.y), round(o.z)], size, mats[:4]])
    for c in a.get_components_by_class(unreal.SkeletalMeshComponent):
        try:
            sk = c.get_skeletal_mesh_asset()
        except Exception:
            sk = None
        if sk is None:
            continue
        p = sk.get_path_name().split('.')[0]
        skel.setdefault(p, {'path': p, 'n': 0, 'levels': {}, 'uses': []})
        skel[p]['n'] += 1
        skel[p]['levels'][lv] = skel[p]['levels'].get(lv, 0) + 1
        l = a.get_actor_location()
        if len(skel[p]['uses']) < 12:
            skel[p]['uses'].append([lv, label, [round(l.x), round(l.y), round(l.z)], a.get_class().get_name()])

# every static and skeletal mesh of the project (the code spawns many by path)
all_static = {}
all_skel = {}
for ad in AR.get_assets_by_path('/Game', recursive=True):
    cls = str(ad.asset_class_path.asset_name)
    pkg = str(ad.package_name)
    if cls == 'StaticMesh':
        all_static[pkg] = 1
    elif cls == 'SkeletalMesh':
        all_skel[pkg] = 1

extra = 0
for pkg in all_static:
    if pkg in meshes:
        continue
    if not pkg.startswith('/Game/Dvor2007/'):
        continue
    m = unreal.load_asset(pkg)
    if not isinstance(m, unreal.StaticMesh):
        continue
    extra += 1
    try:
        tris = m.get_num_triangles(0)
        verts = m.get_num_vertices(0)
        lods = m.get_num_lods()
    except Exception:
        tris = verts = lods = -1
    bb = m.get_bounding_box()
    bs = bb.max - bb.min
    d = {'path': pkg, 'tris': tris, 'verts': verts, 'lods': lods, 'nanite': False, 'bbox': [round(bs.x, 1), round(bs.y, 1), round(bs.z, 1)], 'n': 0, 'levels': {},
         'mats': {}, 'uses': []}
    try:
        d['nanite'] = bool(m.get_editor_property('nanite_settings').enabled)
    except Exception:
        pass
    for s in m.static_materials:
        info = mat_info(s.material_interface)
        if info:
            d['mats'][info['path']] = 1
    meshes[pkg] = d

for pkg in all_skel:
    if not (pkg.startswith('/Game/Dvor2007/') or pkg in skel):
        continue
    sk = unreal.load_asset(pkg)
    if not isinstance(sk, unreal.SkeletalMesh):
        continue
    d = skel.setdefault(pkg, {'path': pkg, 'n': 0, 'levels': {}, 'uses': []})
    try:
        d['verts'] = ESL.get_num_verts(sk, 0)
        d['lods'] = ESL.get_lod_count(sk)
    except Exception:
        d['verts'] = -1
    try:
        b = sk.get_bounds()
        d['bbox'] = [round(b.box_extent.x * 2, 1), round(b.box_extent.y * 2, 1), round(b.box_extent.z * 2, 1)]
    except Exception:
        pass
    d['mats'] = {}
    try:
        for s in sk.materials:
            info = mat_info(s.material_interface)
            if info:
                d['mats'][info['path']] = 1
    except Exception:
        pass
    try:
        d['bones'] = len(sk.skeleton.get_reference_pose().get_bone_names()) if sk.skeleton else 0
    except Exception:
        d['bones'] = -1

out = {'meshes': meshes, 'skeletal': skel, 'materials': MAT, 'textures': TEX, 'actors': n_actors}
with open(r'D:\dvor2007_work\auto\mdl_inventory.json', 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False)
log('actors %d, static meshes in levels %d (+%d by path), skeletal %d, materials %d, textures %d' % (
    n_actors, len(meshes) - extra, extra, len(skel), len(MAT), len(TEX)))
