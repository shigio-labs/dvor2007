# Stage 37: read-only survey of the flat and the yard (every actor: label, class, level, place, size, tags, mesh).
import unreal, json, traceback

OUT = r'D:\dvor2007_work\auto\s37_world.json'
res = {}
try:
    w = unreal.EditorLevelLibrary.get_editor_world()
    res['world'] = w.get_path_name()
    acts = unreal.EditorLevelLibrary.get_all_level_actors()
    res['total'] = len(acts)
    rows = []
    by_level = {}
    for a in acts:
        try:
            cn = a.get_class().get_name()
            lab = a.get_actor_label()
            lvl = a.get_outer().get_outer().get_name() if a.get_outer() and a.get_outer().get_outer() else '?'
            by_level[lvl] = by_level.get(lvl, 0) + 1
            l = a.get_actor_location(); r = a.get_actor_rotation(); s = a.get_actor_scale3d()
            o, e = a.get_actor_bounds(False)
            mesh = None; mats = None
            c = a.get_component_by_class(unreal.StaticMeshComponent)
            if c:
                sm = c.get_editor_property('static_mesh')
                mesh = sm.get_path_name() if sm else None
            else:
                c = a.get_component_by_class(unreal.SkeletalMeshComponent)
                if c:
                    sk = c.get_skeletal_mesh_asset()
                    mesh = sk.get_path_name() if sk else None
            extra = {}
            if cn in ('PointLight', 'SpotLight', 'RectLight'):
                lc = a.get_component_by_class(unreal.LightComponent)
                if lc:
                    col = lc.get_editor_property('light_color')
                    extra = {'i': round(lc.get_editor_property('intensity'), 2), 'col': [col.r, col.g, col.b], 'vis': lc.get_editor_property('visible')}
            rows.append({'l': lab, 'c': cn, 'lv': lvl, 'p': [round(l.x), round(l.y), round(l.z)], 'r': [round(r.pitch), round(r.yaw), round(r.roll)],
                         's': [round(s.x, 2), round(s.y, 2), round(s.z, 2)], 'o': [round(o.x), round(o.y), round(o.z)], 'e': [round(e.x), round(e.y), round(e.z)],
                         't': [str(t) for t in a.tags], 'm': mesh, 'h': a.is_hidden_ed(), 'x': extra})
        except Exception as ex:
            rows.append({'err': repr(ex)})
    res['rows'] = rows
    res['by_level'] = by_level
    # the hero's body
    hero = {}
    sk = unreal.load_asset('/Game/Dvor2007/Characters/Player/SK_Player')
    if sk:
        b = sk.get_bounds()
        hero['bounds'] = [round(b.box_extent.x, 1), round(b.box_extent.y, 1), round(b.box_extent.z, 1), round(b.origin.x, 1), round(b.origin.y, 1), round(b.origin.z, 1)]
        hero['materials'] = [m.material_interface.get_path_name() if m.material_interface else None for m in sk.materials]
        skel = sk.skeleton
        hero['skeleton'] = skel.get_path_name() if skel else None
        try:
            names = []
            n = sk.get_editor_property('skeleton').get_reference_pose().get_num_bones() if False else 0
        except Exception:
            pass
        try:
            rs = unreal.SkeletalMeshEditorSubsystem
        except Exception:
            pass
    res['hero'] = hero
    ar = unreal.AssetRegistryHelpers.get_asset_registry()
    res['player_assets'] = sorted(str(d.package_name) + ' : ' + str(d.asset_class_path.asset_name) for d in ar.get_assets_by_path('/Game/Dvor2007/Characters/Player', recursive=True))
    res['fp_assets'] = sorted(str(d.package_name) + ' : ' + str(d.asset_class_path.asset_name) for d in ar.get_assets_by_path('/Game/Dvor2007/Characters/FirstPerson', recursive=True))
except Exception:
    res['fatal'] = traceback.format_exc()
with open(OUT, 'w', encoding='utf-8') as f:
    json.dump(res, f, ensure_ascii=False)
result = {'total': res.get('total'), 'by_level': res.get('by_level'), 'fatal': res.get('fatal'), 'world': res.get('world'), 'hero': res.get('hero')}
print('S37_WORLD rows=%d' % len(res.get('rows', [])))
