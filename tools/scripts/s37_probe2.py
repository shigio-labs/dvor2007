# Stage 37: read-only probe - how the imported animals and an older Meshy car are built (Nanite, LODs, vertex colours).
import unreal, json
EA = unreal.EditorAssetLibrary
res = {}
paths = []
for n in ('cat_sit', 'doghouse'):
    for p in EA.list_assets('/Game/Dvor2007/Environment/S37/Animals/' + n, True, False) or []:
        if isinstance(EA.load_asset(p), unreal.StaticMesh): paths.append(p.split('.')[0])
for p in EA.list_assets('/Game/Dvor2007/ThirdParty/Meshy/Cars', True, False) or []:
    if 'gaz24' in p.lower() and isinstance(EA.load_asset(p), unreal.StaticMesh): paths.append(p.split('.')[0]); break
sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
for p in paths:
    m = unreal.load_asset(p)
    d = {'lods': m.get_num_lods(), 'tris0': m.get_num_triangles(0), 'verts0': sub.get_number_verts(m, 0)}
    try:
        ns = m.get_editor_property('nanite_settings')
        d['nanite'] = bool(ns.enabled); d['fallback_pct'] = ns.fallback_percent_triangles; d['fallback_err'] = ns.fallback_relative_error
    except Exception as ex:
        d['nanite_err'] = repr(ex)[:120]
    try: d['has_vc'] = sub.has_vertex_colors(m)
    except Exception as ex: d['vc_err'] = repr(ex)[:120]
    d['mat'] = [s.material_interface.get_path_name() if s.material_interface else None for s in m.static_materials]
    res[p.split('/')[-1]] = d
for cv in ('r.Nanite', 'r.Nanite.ProjectEnabled', 'r.Nanite.AllowTessellation', 'r.RayTracing', 'r.StaticMesh.MinLodQualityLevel', 'r.ForceLOD'):
    try: res[cv] = unreal.SystemLibrary.get_console_variable_string_value(cv)
    except Exception as ex: res[cv] = 'err'
print('S37_PROBE2', json.dumps(res))
result = res
