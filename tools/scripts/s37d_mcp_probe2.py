# Stage 37d (editor, through MCP, read-only): the cigarette model - texture coordinates at both ends of its Z axis and
# the texture itself as a file, to see which end carries the filter.
import json, os
import unreal
EA = unreal.EditorAssetLibrary
res = {}
cig = EA.load_asset('/Game/Dvor2007/Weapons/SM_Cigarette')
d = cig.get_static_mesh_description(0)
ends = {'top': [], 'bottom': [], 'mid': []}
n = d.get_vertex_count()
for i in range(n):
    vid = unreal.VertexID(i)
    if not d.is_vertex_valid(vid): continue
    p = d.get_vertex_position(vid)
    key = 'top' if p.z > 2.6 else ('bottom' if p.z < -4.1 else ('mid' if abs(p.z + 0.77) < 0.6 else None))
    if not key: continue
    for inst in d.get_vertex_vertex_instances(vid):
        uv = d.get_vertex_instance_uv(inst, 0)
        ends[key].append([round(p.z, 2), round(uv.x, 4), round(uv.y, 4)])
res['uv'] = {k: v[:40] for k, v in ends.items()}
res['counts'] = {k: len(v) for k, v in ends.items()}
tex = EA.load_asset('/Game/Dvor2007/Weapons/T_M_Cigarette')
out = 'D:/dvor2007_work/tmp/T_M_Cigarette.png'
try:
    t = unreal.AssetExportTask()
    t.object = tex; t.filename = out; t.automated = True; t.prompt = False; t.replace_identical = True
    t.exporter = unreal.TextureExporterPNG()
    res['export'] = bool(unreal.Exporter.run_asset_export_task(t))
except Exception as ex:
    res['export_err'] = repr(ex)[:300]
res['tex_size'] = [tex.blueprint_get_size_x(), tex.blueprint_get_size_y()]
json.dump(res, open(r'D:\dvor2007_work\auto\s37d_probe2.json', 'w', encoding='utf-8'), indent=1)
result = {'counts': res['counts'], 'export': res.get('export'), 'err': res.get('export_err'), 'size': res['tex_size']}
print('S37D_PROBE2', json.dumps(result))
