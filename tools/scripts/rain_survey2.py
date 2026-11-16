# Rain pass (read-only), part 2: how the puddles, the glass and the rain streak materials are built, and where they are used.
#   D:\dvor2007_work\scripts\run_py.ps1 -Script D:\dvor2007_work\scripts\rain_survey2.py -Mark RAINS_
import unreal

unreal.EditorLoadingAndSavingUtils.load_map('/Game/Dvor2007/Maps/L_Dvor2007_P')
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
MEL = unreal.MaterialEditingLibrary
MP = unreal.MaterialProperty


def log(s):
    unreal.log('RAINS_ ' + s)


def short(e):
    """One expression in a few words."""
    c = e.get_class().get_name().replace('MaterialExpression', '')
    extra = ''
    for k in ('parameter_name', 'default_value', 'r', 'constant', 'texture', 'collection', 'coordinate_index', 'u_tiling', 'v_tiling', 'speed_x', 'speed_y',
              'const_a', 'const_b', 'exponent', 'material_function', 'code', 'description', 'desc'):
        try:
            v = e.get_editor_property(k)
        except Exception:
            continue
        if v is None or v == '':
            continue
        if hasattr(v, 'get_name'):
            v = v.get_name()
        v = str(v).replace('\n', ' ')
        if len(v) > 90:
            v = v[:90] + '...'
        extra += ' %s=%s' % (k, v)
    return c + extra


def walk(m, e, depth, seen, budget):
    if e is None or budget[0] <= 0:
        return
    key = e.get_name()
    again = key in seen
    budget[0] -= 1
    log('%s%s%s' % ('  ' * depth, short(e), '  (see above)' if again else ''))
    if again:
        return
    seen.add(key)
    try:
        ins = MEL.get_inputs_for_material_expression(m, e)
    except Exception:
        ins = []
    for i in ins:
        walk(m, i, depth + 1, seen, budget)


def dump(path, budget=140):
    m = unreal.load_asset(path)
    if m is None:
        log('missing ' + path)
        return
    props = []
    for k in ('material_domain', 'blend_mode', 'shading_model', 'translucency_lighting_mode', 'two_sided', 'decal_blend_mode', 'used_with_instanced_static_meshes',
              'opacity_mask_clip_value', 'refraction_method'):
        try:
            props.append('%s=%s' % (k, str(m.get_editor_property(k)).split('.')[-1].split(':')[0].strip('<> ')))
        except Exception:
            pass
    log('=== %s %s' % (m.get_name(), ' '.join(props)))
    for kind, names in (('scalar', MEL.get_scalar_parameter_names(m)), ('vector', MEL.get_vector_parameter_names(m)), ('texture', MEL.get_texture_parameter_names(m))):
        vals = []
        for n in names:
            try:
                if kind == 'scalar':
                    vals.append('%s=%.3f' % (n, MEL.get_material_default_scalar_parameter_value(m, n)))
                elif kind == 'vector':
                    v = MEL.get_material_default_vector_parameter_value(m, n)
                    vals.append('%s=(%.2f,%.2f,%.2f,%.2f)' % (n, v.r, v.g, v.b, v.a))
                else:
                    t = MEL.get_material_default_texture_parameter_value(m, n)
                    vals.append('%s=%s' % (n, t.get_name() if t else 'None'))
            except Exception:
                vals.append(str(n))
        log('%s %s: %s' % (m.get_name(), kind, ', '.join(vals)))
    b = [budget]
    for name, prop in (('BaseColor', MP.MP_BASE_COLOR), ('Emissive', MP.MP_EMISSIVE_COLOR), ('Opacity', MP.MP_OPACITY), ('OpacityMask', MP.MP_OPACITY_MASK),
                       ('Roughness', MP.MP_ROUGHNESS), ('Specular', MP.MP_SPECULAR), ('Metallic', MP.MP_METALLIC), ('Normal', MP.MP_NORMAL),
                       ('Refraction', MP.MP_REFRACTION), ('WorldPositionOffset', MP.MP_WORLD_POSITION_OFFSET)):
        try:
            e = MEL.get_material_property_input_node(m, prop)
        except Exception:
            e = None
        if e is None:
            continue
        log('%s <- %s' % (name, ''))
        walk(m, e, 1, set(), b)


for p in ('/Game/Dvor2007/Materials/Master/M_Dvor_Puddle', '/Game/Dvor2007/Materials/Master/M_Dvor_RainStreak', '/Game/Dvor2007/Materials/Master/M_Dvor_RainSplash',
          '/Game/Dvor2007/Materials/Master/M_Dvor_Glass'):
    dump(p)

# where the puddles are and what they are
kinds, n = {}, 0
sample = []
for a in EAS.get_all_level_actors():
    comps = a.get_components_by_class(unreal.MeshComponent) + a.get_components_by_class(unreal.DecalComponent)
    for c in comps:
        mats = []
        try:
            if isinstance(c, unreal.DecalComponent):
                mm = c.get_decal_material()
                mats = [mm] if mm else []
            else:
                mats = [mm for mm in c.get_materials() if mm]
        except Exception:
            pass
        for mm in mats:
            base = mm.get_base_material() if hasattr(mm, 'get_base_material') else mm
            if base and base.get_name() == 'M_Dvor_Puddle':
                n += 1
                k = '%s/%s' % (a.get_class().get_name(), c.get_class().get_name())
                kinds[k] = kinds.get(k, 0) + 1
                if len(sample) < 6:
                    l = a.get_actor_location()
                    s = a.get_actor_scale3d()
                    sample.append('%s %s at %.0f,%.0f,%.0f scale %.1f,%.1f,%.1f mat=%s' % (a.get_actor_label(), c.get_class().get_name(), l.x, l.y, l.z, s.x, s.y, s.z, mm.get_name()))
log('puddle users: %d %s' % (n, kinds))
for s in sample:
    log('puddle ' + s)

# glass of the hero's flat and of the cars
seen = {}
for a in EAS.get_all_level_actors():
    for c in a.get_components_by_class(unreal.MeshComponent):
        try:
            mats = [mm for mm in c.get_materials() if mm]
        except Exception:
            continue
        for mm in mats:
            nm = mm.get_name()
            low = nm.lower()
            if 'glass' in low or 'window' in low:
                l = a.get_actor_location()
                key = nm
                d = seen.setdefault(key, [0, ''])
                d[0] += 1
                if 300 < l.x < 1300 and -5300 < l.y < -4400 and 600 < l.z < 1000 and len(d[1]) < 200:
                    d[1] += ' %s(%.0f,%.0f,%.0f)' % (a.get_actor_label(), l.x, l.y, l.z)
for k, (cnt, where) in sorted(seen.items(), key=lambda kv: -kv[1][0]):
    base = ''
    log('glass-like material %s x%d flat:%s' % (k, cnt, where or ' -'))

mpc = unreal.load_asset('/Game/Dvor2007/Materials/Master/MPC_Dvor_Weather')
if mpc:
    log('MPC scalars: ' + ', '.join('%s=%.3f' % (p.get_editor_property('parameter_name'), p.get_editor_property('default_value')) for p in mpc.get_editor_property('scalar_parameters')))
    log('MPC vectors: ' + ', '.join(str(p.get_editor_property('parameter_name')) for p in mpc.get_editor_property('vector_parameters')))
