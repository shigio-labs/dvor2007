# Вторая волна сканов (только чтение): из чего сделаны большие поверхности всех уровней.
#   D:\dvor2007_work\scripts\run_py.ps1 -Script D:\dvor2007_work\scripts\scan2_survey.py -Mark SCAN2_
#   -> D:\dvor2007_work\auto\scan2_survey.json : по каждому материалу - сколько площади он закрывает, на каких акторах,
#      какие в нём картинки (размер) и цвета. По этому списку выбираются места для сканов.
import json
import unreal

unreal.EditorLoadingAndSavingUtils.load_map('/Game/Dvor2007/Maps/L_Dvor2007_P')
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def lvl_of(a):
    try:
        return a.get_outer().get_outer().get_name()
    except Exception:
        return '?'


def mat_info(mi):
    d = {'path': mi.get_path_name().split('.')[0], 'cls': mi.get_class().get_name()}
    chain = []
    b = mi
    while isinstance(b, unreal.MaterialInstance):
        b = b.parent
        chain.append(b.get_name() if b else None)
    d['parents'] = chain
    if isinstance(mi, unreal.MaterialInstanceConstant):
        d['tex'] = {}
        for t in mi.texture_parameter_values:
            v = t.parameter_value
            d['tex'][str(t.parameter_info.name)] = [v.get_name(), v.blueprint_get_size_x(), v.blueprint_get_size_y()] if v else None
        d['sc'] = {str(s.parameter_info.name): round(s.parameter_value, 3) for s in mi.scalar_parameter_values}
        d['vec'] = {str(v.parameter_info.name): [round(v.parameter_value.r, 3), round(v.parameter_value.g, 3), round(v.parameter_value.b, 3)] for v in mi.vector_parameter_values}
    return d


mats = {}
rows = []
for a in EAS.get_all_level_actors():
    lv = lvl_of(a)
    try:
        if a.get_editor_property('hidden'):
            continue
    except Exception:
        pass
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        try:
            if not c.get_editor_property('visible'):
                continue
            m = c.get_editor_property('static_mesh')
        except Exception:
            continue
        if m is None:
            continue
        # свои границы компонента: у составных акторов (дома) границы актора завышают площадь
        o, e, _r = unreal.SystemLibrary.get_component_bounds(c)
        sx, sy, sz = e.x * 2, e.y * 2, e.z * 2
        # площадь, которую видно: две самые большие грани коробки (пол - одна, стена - одна, но порядок величины тот же)
        faces = sorted([sx * sy, sx * sz, sy * sz], reverse=True)
        area = faces[0] / 10000.0
        if area < 0.6:
            continue
        thin = min(sx, sy, sz)
        kind = 'floor' if sz == thin else 'wall'
        for i in range(c.get_num_materials()):
            mi = c.get_material(i)
            if mi is None:
                continue
            k = mi.get_name()
            if k not in mats:
                mats[k] = mat_info(mi)
                mats[k].update({'area': 0.0, 'n': 0, 'levels': {}, 'kinds': {}, 'top': []})
            d = mats[k]
            d['area'] += area
            d['n'] += 1
            d['levels'][lv] = round(d['levels'].get(lv, 0.0) + area, 1)
            d['kinds'][kind] = round(d['kinds'].get(kind, 0.0) + area, 1)
            d['top'].append([round(area, 1), lv, a.get_actor_label(), m.get_name(), [round(o.x), round(o.y), round(o.z)], [round(sx), round(sy), round(sz)]])
for k, d in mats.items():
    d['area'] = round(d['area'], 1)
    d['top'] = sorted(d['top'], reverse=True)[:14]
json.dump(mats, open(r'D:\dvor2007_work\auto\scan2_survey.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
unreal.log('SCAN2_ materials=%d' % len(mats))
for k, d in sorted(mats.items(), key=lambda kv: -kv[1]['area'])[:12]:
    unreal.log('SCAN2_ %-44s %8.1f m2 n=%d %s' % (k, d['area'], d['n'], d['levels']))
