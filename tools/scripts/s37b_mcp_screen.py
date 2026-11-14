# Stage 37b (editor, through MCP, read-only): what the monitor shows now and what the screen materials can do.
# Exports the desktop texture(s) to D:\dvor2007_work\auto\s37b_screen\ for a look.
import json, os
import unreal
EA = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
out = 'D:/dvor2007_work/auto/s37b_screen'
os.makedirs(out, exist_ok=True)
res = {}
for path in ('/Game/Dvor2007/Materials/S21/M_DesktopXP', '/Game/Dvor2007/FX/Screen/M_DvorScreen'):
    m = unreal.load_asset(path)
    if not m:
        res[path] = None; continue
    d = {'class': m.get_class().get_name()}
    try:
        d['scalars'] = [str(n) for n in MEL.get_scalar_parameter_names(m)]
        d['vectors'] = [str(n) for n in MEL.get_vector_parameter_names(m)]
        d['textures'] = [str(n) for n in MEL.get_texture_parameter_names(m)]
    except Exception as e:
        d['err'] = str(e)
    try:
        d['used_textures'] = [t.get_path_name() for t in MEL.get_used_textures(m)]
    except Exception as e:
        d['err2'] = str(e)
    for prop in ('blend_mode', 'shading_model', 'two_sided'):
        try: d[prop] = str(m.get_editor_property(prop))
        except Exception: pass
    res[path] = d
    for tp in d.get('used_textures', []):
        t = unreal.load_asset(tp.split('.')[0])
        if isinstance(t, unreal.Texture2D):
            task = unreal.AssetExportTask()
            task.object = t; task.filename = out + '/' + t.get_name() + '.png'; task.automated = True; task.replace_identical = True; task.prompt = False
            ok = unreal.Exporter.run_asset_export_task(task)
            d.setdefault('exported', []).append([t.get_name(), ok, t.blueprint_get_size_x(), t.blueprint_get_size_y()])
# the screen mesh: UV range of the lcd_screen mesh
a = None
for x in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    if x.get_actor_label() == 'CRT_Monitor': a = x
if a:
    c = a.get_component_by_class(unreal.StaticMeshComponent)
    sm = c.get_editor_property('static_mesh')
    res['screen_mesh'] = {'path': sm.get_path_name(), 'bounds': [sm.get_bounding_box().min.x, sm.get_bounding_box().min.y, sm.get_bounding_box().min.z, sm.get_bounding_box().max.x, sm.get_bounding_box().max.y, sm.get_bounding_box().max.z],
                          'tris': sm.get_num_triangles(0), 'verts': sm.get_num_vertices(0)}
# fonts in the project
ar = unreal.AssetRegistryHelpers.get_asset_registry()
fonts = ar.get_assets_by_class(unreal.TopLevelAssetPath('/Script/Engine', 'Font'), True)
res['fonts'] = [str(f.package_name) for f in fonts if str(f.package_name).startswith('/Game')]
json.dump(res, open('D:/dvor2007_work/auto/s37b_screen.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
result = res
print('S37B_SCREEN', json.dumps(res)[:3000])
