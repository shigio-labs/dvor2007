# Rain pass (read-only): what the game's rain and wet ground are made of now.
#   D:\dvor2007_work\scripts\run_py.ps1 -Script D:\dvor2007_work\scripts\rain_survey.py -Mark RAINS_
# Prints: the rain actor and its two materials; the parameters of the surface master materials that mention rain /
# puddles / wetness; every asset whose name mentions rain, ripples, drops or puddles; the glass materials of the flat.
import unreal

unreal.EditorLoadingAndSavingUtils.load_map('/Game/Dvor2007/Maps/L_Dvor2007_P')
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
MEL = unreal.MaterialEditingLibrary
AR = unreal.AssetRegistryHelpers.get_asset_registry()


def log(s):
    unreal.log('RAINS_ ' + s)


def mat_info(m):
    if m is None:
        return 'None'
    base = m.get_base_material() if hasattr(m, 'get_base_material') else m
    out = [m.get_path_name().split('.')[0]]
    if base is not None and base != m:
        out.append('base=' + base.get_name())
    for k in ('blend_mode', 'shading_model', 'translucency_lighting_mode', 'two_sided', 'used_with_instanced_static_meshes'):
        try:
            out.append('%s=%s' % (k, str((base or m).get_editor_property(k)).split('.')[-1].split(':')[0].strip('<> ')))
        except Exception:
            pass
    return ' '.join(out)


def params(m, tag):
    try:
        sc = [str(n) for n in MEL.get_scalar_parameter_names(m)]
        ve = [str(n) for n in MEL.get_vector_parameter_names(m)]
        te = [str(n) for n in MEL.get_texture_parameter_names(m)]
        sw = [str(n) for n in MEL.get_static_switch_parameter_names(m)]
    except Exception as e:
        log('%s params failed %s' % (tag, e))
        return
    log('%s scalars(%d): %s' % (tag, len(sc), ', '.join(sc)))
    log('%s vectors(%d): %s' % (tag, len(ve), ', '.join(ve)))
    log('%s textures(%d): %s' % (tag, len(te), ', '.join(te)))
    log('%s switches(%d): %s' % (tag, len(sw), ', '.join(sw)))


for a in EAS.get_all_level_actors():
    if a.get_class().get_name() == 'DvorRain':
        l = a.get_actor_location()
        log('actor %s at %.0f,%.0f,%.0f drops=%s radius=%s height=%s fall=%s wind=%s scale=%s splashes=%s splash_r=%s life=%s' % (
            a.get_actor_label(), l.x, l.y, l.z, a.get_editor_property('num_drops'), a.get_editor_property('radius'), a.get_editor_property('height'),
            a.get_editor_property('fall_speed'), a.get_editor_property('wind'), a.get_editor_property('drop_scale'), a.get_editor_property('num_splashes'),
            a.get_editor_property('splash_radius'), a.get_editor_property('splash_life')))
        for k in ('drop_material', 'splash_material'):
            m = a.get_editor_property(k)
            log('%s: %s' % (k, mat_info(m)))
            if m is not None:
                params(m, k)

for path in ('/Game/Dvor2007/Materials/Master/M_Dvor_Surface', '/Game/Dvor2007/Scans/M_Dvor_Scan'):
    m = unreal.load_asset(path)
    if m is None:
        log('missing ' + path)
        continue
    log('master %s' % mat_info(m))
    params(m, m.get_name())
    try:
        log('%s expressions=%d' % (m.get_name(), MEL.get_num_material_expressions(m)))
    except Exception:
        pass

# every asset with a telling name
seen = 0
for root in ('/Game', '/Engine'):
    for d in AR.get_assets_by_path(root, recursive=True):
        n = str(d.asset_name)
        low = n.lower()
        if any(k in low for k in ('rain', 'ripple', 'puddle', 'droplet', 'drip', 'wetness', 'splash', 'glass', 'window')) and str(d.asset_class_path.asset_name) in (
                'Material', 'MaterialInstanceConstant', 'Texture2D', 'MaterialFunction', 'NiagaraSystem', 'MaterialParameterCollection', 'SoundWave'):
            if root == '/Engine' and not any(k in low for k in ('rain', 'ripple', 'puddle', 'droplet', 'drip', 'splash')):
                continue
            log('asset %s %s' % (str(d.asset_class_path.asset_name), str(d.package_name)))
            seen += 1
            if seen > 140:
                break
log('assets listed %d' % seen)

# what the big ground pieces of the yard wear, and the glass of the flat's windows
count = {}
for a in EAS.get_all_level_actors():
    if a.get_class().get_name() != 'StaticMeshActor':
        continue
    lab = a.get_actor_label()
    comp = a.static_mesh_component
    if comp is None:
        continue
    low = lab.lower()
    if any(k in low for k in ('glass', 'window', 'win_', 'pane')):
        l = a.get_actor_location()
        if -5200 < l.y < -4400 and 300 < l.x < 1300 and 600 < l.z < 1000:
            mats = [mm.get_name() if mm else 'None' for mm in comp.get_materials()]
            log('flat window %s at %.0f,%.0f,%.0f mats=%s' % (lab, l.x, l.y, l.z, ','.join(mats)))
    b = comp.bounds
    ext = b.box_extent
    if ext.z < 40 and ext.x * ext.y > 400 * 400 and abs(b.origin.z) < 60:
        for mm in comp.get_materials():
            if mm:
                count[mm.get_name()] = count.get(mm.get_name(), 0) + 1
log('ground materials: ' + ', '.join('%s x%d' % (k, v) for k, v in sorted(count.items(), key=lambda kv: -kv[1])[:24]))
