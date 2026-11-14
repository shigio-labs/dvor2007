# Stage 37d: what the cigarette model and the ember material really are (read only).
import unreal as U, json
out = {}
m = U.load_asset('/Game/Dvor2007/Weapons/SM_Cigarette')
b = m.get_bounding_box()
out['cig_min'] = [round(b.min.x, 3), round(b.min.y, 3), round(b.min.z, 3)]
out['cig_max'] = [round(b.max.x, 3), round(b.max.y, 3), round(b.max.z, 3)]
out['cig_mats'] = []
for i, sm in enumerate(m.static_materials):
    mi = sm.material_interface
    out['cig_mats'].append([str(sm.material_slot_name), mi.get_path_name() if mi else None])
MEL = U.MaterialEditingLibrary
mi = U.load_asset('/Game/Dvor2007/Materials/Instances/MI_Col_CigPaper')
out['paper_parent'] = mi.parent.get_path_name()
for n in ('EmissiveMask', 'EmissiveStrength', 'RoughMin', 'RoughMax'):
    try: out['paper_' + n] = MEL.get_material_instance_scalar_parameter_value(mi, n)
    except Exception as e: out['paper_' + n] = 'ERR ' + str(e)
for n in ('Tint', 'EmissiveColor'):
    try:
        v = MEL.get_material_instance_vector_parameter_value(mi, n); out['paper_' + n] = [round(v.r, 3), round(v.g, 3), round(v.b, 3)]
    except Exception as e: out['paper_' + n] = 'ERR ' + str(e)
base = mi.parent
while isinstance(base, U.MaterialInstance): base = base.parent
out['base'] = base.get_path_name()
out['scalar_params'] = [str(x) for x in MEL.get_scalar_parameter_names(base)]
out['vector_params'] = [str(x) for x in MEL.get_vector_parameter_names(base)]
out['texture_params'] = [str(x) for x in MEL.get_texture_parameter_names(base)]
try:
    n = MEL.get_material_property_input_node(base, U.MaterialProperty.MP_EMISSIVE_COLOR)
    chain = []
    def walk(node, depth):
        if not node or depth > 6: return
        d = type(node).__name__
        for p in ('parameter_name', 'code', 'description', 'const_a', 'const_b', 'r', 'default_value'):
            try:
                v = node.get_editor_property(p); d += ' %s=%s' % (p, str(v)[:300])
            except Exception: pass
        chain.append('  ' * depth + d)
        try:
            for inp in MEL.get_inputs_for_material_expression(base, node): walk(inp, depth + 1)
        except Exception as e: chain.append('  ' * depth + 'inputs ERR ' + str(e))
    walk(n, 0)
    out['emissive_chain'] = chain
except Exception as e:
    out['emissive_chain'] = 'ERR ' + str(e)
open(r'D:\dvor2007_work\auto\s37d_cig.json', 'w', encoding='utf-8').write(json.dumps(out, indent=1, ensure_ascii=False))
print('ok')
