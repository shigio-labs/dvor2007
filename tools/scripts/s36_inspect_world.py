# Stage 36: read-only survey of the world for the yard horde (enemies, doors, nav, key places).
import unreal, json, re

OUT = r'D:\dvor2007_work\auto\s36_world.json'
res = {}
try:
    unreal.EditorLoadingAndSavingUtils.load_map('/Game/Dvor2007/Maps/L_Dvor2007_P')
    w = unreal.EditorLevelLibrary.get_editor_world()
    acts = unreal.EditorLevelLibrary.get_all_level_actors()
    res['total'] = len(acts)
    by_class = {}
    rows = []
    pat = re.compile(r'podyezd|door|shop|entrance|spawn|s24|s29|s30|six|start|nav|trigger|horde|kiosk|bench|garage|rakush|stair|lift|balcon|car_|matiz', re.I)
    for a in acts:
        cn = a.get_class().get_name()
        by_class[cn] = by_class.get(cn, 0) + 1
        lab = a.get_actor_label()
        lvl = a.get_outer().get_outer().get_name() if a.get_outer() and a.get_outer().get_outer() else '?'
        keep = cn.startswith('Dvor') and cn not in ('DvorKnockable', 'DvorCurtain') or cn in ('PlayerStart', 'NavMeshBoundsVolume', 'RecastNavMesh', 'TriggerBox')
        if not keep and not pat.search(lab):
            continue
        if cn in ('StaticMeshActor',) and not re.search(r'door|podyezd|shop|six|entrance|kiosk|garage|rakush|stair', lab, re.I):
            continue
        l = a.get_actor_location(); r = a.get_actor_rotation()
        o, e = a.get_actor_bounds(False)
        row = [lab, cn, lvl, round(l.x), round(l.y), round(l.z), round(r.yaw), round(e.x), round(e.y), round(e.z), [str(t) for t in a.tags][:6]]
        if cn == 'DvorEnemy':
            try:
                bm = a.get_editor_property('body_mesh')
                row.append({'mesh': bm.get_name() if bm else None, 'role': a.get_editor_property('enemy_role'), 'hp': a.get_editor_property('max_health'),
                            'hidden': a.is_hidden_ed()})
            except Exception as ex:
                row.append({'err': repr(ex)})
        rows.append(row)
    res['by_class'] = dict(sorted(by_class.items(), key=lambda kv: -kv[1])[:40])
    res['rows'] = rows
    levels = unreal.EditorLevelUtils.get_levels(w)
    res['levels'] = [lv.get_outer().get_name() for lv in levels]
except Exception as ex:
    import traceback
    res['fatal'] = traceback.format_exc()
with open(OUT, 'w', encoding='utf-8') as f:
    json.dump(res, f, ensure_ascii=False, indent=0)
unreal.log('S36_WORLD done rows=%d' % len(res.get('rows', [])))
