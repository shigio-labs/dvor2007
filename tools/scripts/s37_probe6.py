# Stage 37: read-only - how the stage 29 residents are set up (mesh, animation), pedestrians, silhouette materials.
import unreal, json
exec(open('D:/dvor2007_work/scripts/s37_lib.py', encoding='utf-8').read())
res = {}
for lb in ('S29_Neighbour_Nina', 'S29_Mechanic_Wheel', 'S29_Mechanic_Friend', 'S29_WindowResident0', 'S29_WalkingNeighbour0', 'S29_WalkingNeighbour1'):
    a = one(lb)
    if not a: res[lb] = None; continue
    d = {'cls': a.get_class().get_name(), 'tags': [str(t) for t in a.tags]}
    c = a.get_component_by_class(unreal.SkeletalMeshComponent)
    if c:
        sk = c.get_skeletal_mesh_asset()
        d['mesh'] = sk.get_path_name() if sk else None
        d['skeleton'] = sk.skeleton.get_path_name() if sk and sk.skeleton else None
        d['anim_mode'] = str(c.get_editor_property('animation_mode'))
        try:
            ad = c.get_editor_property('animation_data')
            d['anim'] = ad.anim_to_play.get_path_name() if ad.anim_to_play else None
            d['pos'] = ad.saved_position; d['loop'] = ad.saved_looping; d['play'] = ad.saved_playing
        except Exception as ex:
            d['anim_err'] = repr(ex)[:100]
        d['anim_class'] = str(c.get_editor_property('anim_class'))
    if a.get_class().get_name() == 'DvorPedestrian':
        for k in ('walk_anim', 'idle_anim', 'body_mesh', 'patrol_points', 'walk_speed', 'anim_walk_speed', 'b_loop'):
            try: d[k] = str(a.get_editor_property(k))[:200]
            except Exception as ex: d[k] = 'err ' + repr(ex)[:60]
    res[lb] = d
ar = unreal.AssetRegistryHelpers.get_asset_registry()
res['prologue29_anims'] = sorted(str(x.package_name) for x in ar.get_assets_by_path('/Game/Dvor2007/Prologue29', recursive=True) if str(x.asset_class_path.asset_name) in ('AnimSequence', 'SkeletalMesh', 'Skeleton'))
res['sil_mat'] = {}
m = unreal.load_asset('/Game/Dvor2007/Materials/S13/MI_S13_Sil_Man')
if m:
    res['sil_mat']['parent'] = m.parent.get_path_name() if m.parent else None
    res['sil_mat']['tex'] = [str(p.parameter_info.name) + '=' + (p.parameter_value.get_path_name() if p.parameter_value else '-') for p in m.texture_parameter_values]
g = unreal.load_asset('/Game/Dvor2007/Materials/Instances/Stage16I/MI_S16I_WinTV')
if g:
    res['wintv'] = {'parent': g.parent.get_path_name() if g.parent else None,
                    'scalars': [str(p.parameter_info.name) + '=%.3f' % p.parameter_value for p in g.scalar_parameter_values],
                    'vectors': [str(p.parameter_info.name) + '=' + str(p.parameter_value) for p in g.vector_parameter_values]}
json.dump(res, open('D:/dvor2007_work/auto/s37_probe6.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('S37_PROBE6')
result = 'ok'
