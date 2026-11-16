# Stage 43 (editor commandlet): after mdl_ue_import.py - the detail mode of every imported mesh is set by rule.
#   run_py.ps1 -Script mdl_ue_finish.py -Mark MDLF_
# The engine's glTF import switches Nanite on for everything. Nanite cannot draw see-through materials (car glass, bottles):
# a mesh that has one must be an ordinary mesh, or its glass comes out as the grey default material.
#   see-through slot                 -> Nanite off (the mesh is drawn whole; no distance copies yet - a later step)
#   opaque / cut-out, >= 2000 tris   -> Nanite on
#   small things                     -> Nanite off (hundreds of tins on a shelf are cheaper as plain meshes)
# -> D:\dvor2007_work\auto\mdl_ue_finish.json  (name, real triangles, Nanite, collision shapes, materials per slot)
import glob, io, json, os
import unreal

EA = unreal.EditorAssetLibrary
AR = unreal.AssetRegistryHelpers.get_asset_registry()
DST = '/Game/Dvor2007/Models43'
READY = r'D:\dvor2007_work\models\ready'
OUT = r'D:\dvor2007_work\auto\mdl_ue_finish.json'


def log(s):
    unreal.log('MDLF_ ' + s)


real = {}
for p in glob.glob(os.path.join(READY, '*', '*.json')):
    try:
        for pc in json.load(io.open(p, encoding='utf-8')).get('pieces', []):
            real[pc['name']] = pc.get('tris', 0)
    except Exception as e:
        log('bad prep json %s %s' % (p, e))

BM = unreal.BlendMode
flt = unreal.ARFilter(class_paths=[unreal.TopLevelAssetPath('/Script/Engine', 'StaticMesh')], package_paths=[DST], recursive_paths=True)
rows = []
changed = 0
for a in AR.get_assets(flt):
    sm = a.get_asset()
    name = sm.get_name()
    slots = []
    clear = False
    for s in sm.static_materials:
        mi = s.material_interface
        if mi is None:
            slots.append('none')
            continue
        try:
            bm = mi.get_blend_mode()
        except Exception:
            bm = None
        base = mi.get_base_material().get_name() if mi.get_base_material() else '?'
        kind = 'opaque' if bm == BM.BLEND_OPAQUE else 'masked' if bm == BM.BLEND_MASKED else 'clear'
        if base not in ('M_Dvor_Prop', 'M_Dvor_PropMasked') and kind != 'clear':
            kind = kind + '*'          # an engine glTF material that is not see-through (should not happen)
        if kind == 'clear':
            clear = True
        slots.append('%s:%s' % (mi.get_name(), kind))
    tris = real.get(name, -1)
    want = (not clear) and tris >= 2000
    ns = sm.get_editor_property('nanite_settings')
    was = bool(ns.enabled)
    if was != want:
        ns.enabled = want
        sm.set_editor_property('nanite_settings', ns)
        try:
            sm.post_edit_change()
        except Exception:
            pass
        EA.save_loaded_asset(sm, False)
        changed += 1
    bs = sm.get_editor_property('body_setup')
    agg = bs.get_editor_property('agg_geom') if bs else None
    bb = sm.get_bounding_box()
    rows.append({'name': name, 'path': sm.get_path_name(), 'tris': tris, 'nanite': want, 'was': was, 'clear': clear,
                 'convex': len(agg.get_editor_property('convex_elems')) if agg else -1, 'boxes': len(agg.get_editor_property('box_elems')) if agg else -1,
                 'size': [round(bb.max.x - bb.min.x, 1), round(bb.max.y - bb.min.y, 1), round(bb.max.z - bb.min.z, 1)],
                 'min': [round(bb.min.x, 1), round(bb.min.y, 1), round(bb.min.z, 1)], 'slots': slots})
# ---------------------------------------------------------------- pictures no larger than the thing needs
# A tin 10 cm across does not need 4096 x 4096 pictures (three of them, 16 MB each in video memory). The limit follows the
# largest thing that uses the picture: under 45 cm -> 1024, under 130 cm -> 2048, larger -> as downloaded.
need = {}
for a in AR.get_assets(flt):
    sm = a.get_asset()
    bb = sm.get_bounding_box()
    big = max(bb.max.x - bb.min.x, bb.max.y - bb.min.y, bb.max.z - bb.min.z)
    lim = 1024 if big < 45 else 2048 if big < 130 else 0
    for s in sm.static_materials:
        mi = s.material_interface
        if mi is None or not isinstance(mi, unreal.MaterialInstanceConstant):
            continue
        for t in mi.texture_parameter_values:
            tex = t.parameter_value
            if tex is None or not tex.get_path_name().startswith(DST):
                continue
            k = tex.get_path_name()
            prev = need.get(k, (tex, 1))[1]
            need[k] = (tex, 0 if (lim == 0 or prev == 0) else max(lim, prev if prev > 1 else lim))
cut = 0
for k, (tex, lim) in need.items():
    if lim <= 0:
        continue
    try:
        if int(tex.get_editor_property('max_texture_size')) != lim:
            tex.set_editor_property('max_texture_size', lim)
            EA.save_loaded_asset(tex, False)
            cut += 1
    except Exception as e:
        log('texture %s %s' % (k, e))
log('pictures limited: %d of %d' % (cut, len(need)))
# ---------------------------------------------------------------- collision corrections
# The import gives every mesh one convex hull. For a shelving section that hull fills the shelves: the look of the hero
# cannot reach the goods through it. A section is two boxes: the back panel and the foot.
def boxes_for(path, boxes):
    if not EA.does_asset_exist(path):
        log('no mesh %s' % path)
        return
    sm = EA.load_asset(path)
    bs = sm.get_editor_property('body_setup')
    agg = bs.get_editor_property('agg_geom')
    out = []
    for cx, cy, cz, sx, sy, sz in boxes:
        be = unreal.KBoxElem()
        be.set_editor_property('center', unreal.Vector(cx, cy, cz))
        be.set_editor_property('x', sx); be.set_editor_property('y', sy); be.set_editor_property('z', sz)
        out.append(be)
    agg.set_editor_property('convex_elems', [])
    agg.set_editor_property('box_elems', out)
    bs.set_editor_property('agg_geom', agg)
    try:
        sm.post_edit_change()
    except Exception:
        pass
    EA.save_loaded_asset(sm, False)
    log('collision of %s: %d boxes' % (path.split('/')[-1], len(out)))


G = DST + '/shop_gondola/StaticMeshes/'
boxes_for(G + 'shop_gondola_base', [(22.3, 0.0, 82.9, 5.6, 100.5, 165.8), (0.0, 0.0, 9.0, 50.2, 100.5, 18.0)])
boxes_for(G + 'shop_gondola_short', [(22.3, 0.0, 58.0, 5.6, 100.5, 116.0), (0.0, 0.0, 9.0, 50.2, 100.5, 18.0)])

# ---------------------------------------------------------------- material corrections found in the game
# the shop shelving is painted steel: as bare metal it mirrors the dim room and looks dark
MEL = unreal.MaterialEditingLibrary
for path, vals in ((DST + '/shop_gondola/MI_modshelf', {'MetalScale': 0.0, 'Brightness': 1.25, 'RoughAdd': 0.12}),):
    if EA.does_asset_exist(path):
        mi = EA.load_asset(path)
        for k, v in vals.items():
            MEL.set_material_instance_scalar_parameter_value(mi, k, v)
        MEL.update_material_instance(mi)
        EA.save_loaded_asset(mi, False)
        log('tuned %s %s' % (path.split('/')[-1], vals))
    else:
        log('no material %s' % path)
json.dump(rows, io.open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
log('done: meshes %d, changed %d, nanite on %d, with glass %d, no collision %d' % (len(rows), changed, sum(1 for r in rows if r['nanite']), sum(1 for r in rows if r['clear']),
                                                                              sum(1 for r in rows if r['convex'] + r['boxes'] <= 0)))
