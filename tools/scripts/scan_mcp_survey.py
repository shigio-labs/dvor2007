# Scan trial (read only): what the three trial spots are made of now, and what the master surface material does.
#   -> D:\dvor2007_work\auto\scan_survey.json
import json, sys, importlib
import unreal
sys.path.insert(0, r'D:\dvor2007_work\scripts')
import s37_lib
importlib.reload(s37_lib)
from s37_lib import *

MEL = unreal.MaterialEditingLibrary
out = {}


def mat_info(mi):
    if mi is None:
        return None
    d = {'name': mi.get_name(), 'path': mi.get_path_name().split('.')[0]}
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
            d['tex'][str(t.parameter_info.name)] = [v.get_path_name().split('.')[0], v.blueprint_get_size_x(), v.blueprint_get_size_y()] if v else None
        d['sc'] = {str(s.parameter_info.name): round(s.parameter_value, 4) for s in mi.scalar_parameter_values}
        d['vec'] = {str(v.parameter_info.name): [round(v.parameter_value.r, 3), round(v.parameter_value.g, 3), round(v.parameter_value.b, 3), round(v.parameter_value.a, 3)] for v in mi.vector_parameter_values}
    return d


MATS = {}


def mat_key(mi):
    if mi is None:
        return None
    k = mi.get_name()
    if k not in MATS:
        MATS[k] = mat_info(mi)
    return k


def comp_info(c):
    if c is None:
        return None
    d = {'cls': c.get_class().get_name()}
    try:
        m = c.get_editor_property('static_mesh')
        d['mesh'] = m.get_path_name().split('.')[0] if m else None
        if m:
            b = m.get_bounding_box()
            d['mesh_size'] = [round(b.max.x - b.min.x, 1), round(b.max.y - b.min.y, 1), round(b.max.z - b.min.z, 1)]
    except Exception:
        pass
    try:
        d['mats'] = [mat_key(c.get_material(i)) for i in range(c.get_num_materials())]
    except Exception:
        pass
    try:
        if isinstance(c, unreal.InstancedStaticMeshComponent):
            d['instances'] = c.get_instance_count()
    except Exception:
        pass
    return d


def probe(a, b):
    hit = unreal.SystemLibrary.line_trace_single(W(), V(*a), V(*b), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
    if not hit:
        return None
    t = hit.to_tuple()
    act, comp = t[9], t[10]
    d = {'p': [round(t[4].x, 1), round(t[4].y, 1), round(t[4].z, 1)], 'n': [round(t[7].x, 2), round(t[7].y, 2), round(t[7].z, 2)], 'dist': round(t[3], 1)}
    if act:
        s = act.get_actor_scale3d()
        o, e = act.get_actor_bounds(False)
        d.update({'actor': act.get_actor_label(), 'lvl': lvl_of(act), 'acls': act.get_class().get_name(),
                  'scale': [round(s.x, 3), round(s.y, 3), round(s.z, 3)],
                  'min': [round(o.x - e.x, 1), round(o.y - e.y, 1), round(o.z - e.z, 1)], 'max': [round(o.x + e.x, 1), round(o.y + e.y, 1), round(o.z + e.z, 1)],
                  'tags': [str(x) for x in act.tags][:6]})
    d['comp'] = comp_info(comp)
    return d


DIRS = {'down': (0, 0, -1), 'up': (0, 0, 1), 'east+x': (1, 0, 0), 'west-x': (-1, 0, 0), 'north+y': (0, 1, 0), 'south-y': (0, -1, 0)}
SPOTS = {
    'flat_bedroom_a':   (640, -4770, 905),
    'flat_bedroom_b':   (560, -4600, 905),
    'flat_low':         (640, -4770, 700),
    'stair_door':       (560, -5120, 800),
    'stair_door_hi':    (560, -5120, 900),
    'stair_edge':       (600, -5222, 800),
    'stair_lower':      (600, -5540, 660),
    'yard_door':        (520, -4400, 160),
    'yard_mid':         (300, -3900, 160),
    'yard_east':        (905, -4236, 160),
}
for name, p in SPOTS.items():
    rows = {}
    for dn, d in DIRS.items():
        far = 3000.0 if name.startswith('yard') and dn != 'down' else 900.0
        rows[dn] = probe(p, (p[0] + d[0] * far, p[1] + d[1] * far, p[2] + d[2] * far))
    out[name] = rows

# big things around each spot
AREAS = {'flat': ((380, -5000, 660), (1000, -4480, 960)), 'stairwell': ((380, -5700, 500), (820, -5000, 1000)), 'yard': ((-200, -4520, -50), (1200, -3500, 400))}
near = {}
for k, (lo, hi) in AREAS.items():
    rows = []
    for a in EAS.get_all_level_actors():
        o, e = a.get_actor_bounds(False)
        if max(e.x, e.y, e.z) < 60:
            continue
        if o.x + e.x < lo[0] or o.x - e.x > hi[0] or o.y + e.y < lo[1] or o.y - e.y > hi[1] or o.z + e.z < lo[2] or o.z - e.z > hi[2]:
            continue
        cs = a.get_components_by_class(unreal.StaticMeshComponent)
        if not cs:
            continue
        s = a.get_actor_scale3d()
        rows.append({'label': a.get_actor_label(), 'lvl': lvl_of(a), 'scale': [round(s.x, 2), round(s.y, 2), round(s.z, 2)],
                     'min': [round(o.x - e.x), round(o.y - e.y), round(o.z - e.z)], 'max': [round(o.x + e.x), round(o.y + e.y), round(o.z + e.z)],
                     'hidden': bool(a.get_editor_property('hidden')),
                     'comps': [comp_info(c) for c in cs[:3]]})
    near[k] = rows
out['near'] = near
out['materials'] = MATS

# the master material: parameters and what feeds each pin
base = unreal.load_asset('/Game/Dvor2007/Materials/Master/M_Dvor_Surface')
g = {'scalar': [str(x) for x in MEL.get_scalar_parameter_names(base)], 'vector': [str(x) for x in MEL.get_vector_parameter_names(base)],
     'texture': [str(x) for x in MEL.get_texture_parameter_names(base)], 'switch': [str(x) for x in MEL.get_static_switch_parameter_names(base)]}
for p in ('two_sided', 'blend_mode', 'shading_model', 'used_with_instanced_static_meshes', 'used_with_nanite'):
    try:
        g[p] = str(base.get_editor_property(p))
    except Exception as ex:
        g[p] = 'ERR ' + str(ex)[:80]
seen = {}


def node_desc(n):
    d = type(n).__name__.replace('MaterialExpression', '')
    for p in ('parameter_name', 'default_value', 'texture', 'sampler_type', 'code', 'description', 'const_a', 'const_b', 'const_alpha', 'r', 'constant', 'u_tiling', 'v_tiling', 'coordinate_index', 'collection', 'height_ratio', 'reference_plane', 'mask', 'input_name'):
        try:
            v = n.get_editor_property(p)
        except Exception:
            continue
        if v is None:
            continue
        sv = str(v)
        if 'Struct' in sv and '{' in sv:
            sv = sv[sv.index('{'):]
        if hasattr(v, 'get_name') and not isinstance(v, (str, unreal.Name)):
            try:
                sv = v.get_name()
            except Exception:
                pass
        d += ' %s=%s' % (p, sv[:900])
    return d


def walk(n, depth, lines):
    if n is None:
        return
    key = n.get_name()
    if key in seen:
        lines.append('  ' * depth + '^' + seen[key])
        return
    seen[key] = '%s#%d' % (type(n).__name__.replace('MaterialExpression', ''), len(seen))
    lines.append('  ' * depth + seen[key] + ' ' + node_desc(n))
    if depth > 16:
        return
    try:
        ins = MEL.get_inputs_for_material_expression(base, n)
    except Exception as ex:
        lines.append('  ' * depth + 'inputs ERR ' + str(ex)[:100])
        return
    try:
        names = [str(x) for x in MEL.get_material_expression_input_names(n)]
    except Exception:
        names = []
    for i, inp in enumerate(ins):
        if inp is None:
            continue
        lines.append('  ' * (depth + 1) + '[%s]' % (names[i] if i < len(names) else i))
        walk(inp, depth + 2, lines)


pins = {}
P = unreal.MaterialProperty
for nm, pr in (('BaseColor', P.MP_BASE_COLOR), ('Roughness', P.MP_ROUGHNESS), ('Normal', P.MP_NORMAL), ('Specular', P.MP_SPECULAR), ('Metallic', P.MP_METALLIC),
               ('AO', P.MP_AMBIENT_OCCLUSION), ('Emissive', P.MP_EMISSIVE_COLOR), ('Opacity', P.MP_OPACITY), ('OpacityMask', P.MP_OPACITY_MASK), ('WPO', P.MP_WORLD_POSITION_OFFSET)):
    lines = []
    try:
        walk(MEL.get_material_property_input_node(base, pr), 0, lines)
    except Exception as ex:
        lines.append('ERR ' + str(ex)[:200])
    pins[nm] = lines
g['pins'] = pins
out['master'] = g

# the rain / wetness collection the master reads
try:
    for path in ('/Game/Dvor2007/Materials/Master/MPC_Dvor', '/Game/Dvor2007/Materials/MPC_Dvor'):
        mpc = unreal.load_asset(path)
        if mpc:
            out['mpc'] = {'path': path,
                          'scalar': {str(x.parameter_name): x.default_value for x in mpc.scalar_parameters},
                          'vector': {str(x.parameter_name): str(x.default_value) for x in mpc.vector_parameters}}
            break
except Exception as ex:
    out['mpc'] = 'ERR ' + str(ex)[:200]

json.dump(out, open(r'D:\dvor2007_work\auto\scan_survey.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
result = {'spots': len(SPOTS), 'near': {k: len(v) for k, v in near.items()}, 'materials': len(MATS)}
print('SCAN_SURVEY', result)
