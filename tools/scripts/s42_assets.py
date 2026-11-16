# Stage 42 (the yard outbreak), editor python (commandlet): the new assets.
#   D:\dvor2007_work\scripts\run_py.ps1 -Script D:\dvor2007_work\scripts\s42_assets.py -Mark S42A_
#   /Game/Dvor2007/Materials/Master/M_Dvor_Flame   a sheet of flame painted in the shader (no texture): additive, climbs,
#                                                  per instance: height, seed and the middle of the sheet (custom data 0..4)
#   /Game/Dvor2007/Materials/Master/M_Dvor_Smoke   a soft ball of smoke: lit by the lamps and the fire, per instance: how
#                                                  solid and its colour (custom data 0..3); "Glow" makes it shine (the pink
#                                                  cloud of a "vaccination")
#   /Game/Dvor2007/Audio/S42/S42_*                 the sounds of s42_gen_audio.py (loops flagged)
# Idempotent; nothing is deleted.
import json, os
import unreal

EA = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
P = unreal.MaterialProperty
CM = unreal.CustomMaterialOutputType
MASTER = '/Game/Dvor2007/Materials/Master'
res = {'errors': [], 'done': []}


def E(m, cls, x, y, **props):
    e = MEL.create_material_expression(m, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


def link(a, ao, b, bi):
    if not MEL.connect_material_expressions(a, ao, b, bi):
        res['errors'].append('link %s.%s -> %s.%s' % (a.get_name(), ao, b.get_name(), bi))


def prop(e, out, p):
    if not MEL.connect_material_property(e, out, p):
        res['errors'].append('property %s <- %s.%s' % (p, e.get_name(), out))


def material(name):
    p = MASTER + '/' + name
    m = EA.load_asset(p) if EA.does_asset_exist(p) else AT.create_asset(name, MASTER, unreal.Material, unreal.MaterialFactoryNew())
    m.modify()
    MEL.delete_all_material_expressions(m)
    return m


def finish(m, tag):
    MEL.recompile_material(m)
    res['done'].append('%s saved=%s expr=%d' % (tag, EA.save_loaded_asset(m, False), MEL.get_num_material_expressions(m)))


def noise(name, expr):
    return r"""
float2 %(n)s_g = %(e)s;
float2 %(n)s_i = floor(%(n)s_g);
float2 %(n)s_f = %(n)s_g - %(n)s_i;
%(n)s_f = %(n)s_f * %(n)s_f * (3.0 - 2.0 * %(n)s_f);
float %(n)s_a = frac(sin(dot(%(n)s_i, float2(127.1, 311.7))) * 43758.5453);
float %(n)s_b = frac(sin(dot(%(n)s_i + float2(1.0, 0.0), float2(127.1, 311.7))) * 43758.5453);
float %(n)s_c = frac(sin(dot(%(n)s_i + float2(0.0, 1.0), float2(127.1, 311.7))) * 43758.5453);
float %(n)s_d = frac(sin(dot(%(n)s_i + float2(1.0, 1.0), float2(127.1, 311.7))) * 43758.5453);
float %(n)s = lerp(lerp(%(n)s_a, %(n)s_b, %(n)s_f.x), lerp(%(n)s_c, %(n)s_d, %(n)s_f.x), %(n)s_f.y);
""" % {'n': name, 'e': expr}


def pic(m, idx, x, y, default=0.0):
    e = E(m, unreal.MaterialExpressionPerInstanceCustomData, x, y)
    e.set_editor_property('data_index', idx)
    e.set_editor_property('const_default_value', default)
    return e


# --------------------------------------------------------------------------------------------------------------- flame
m = material('M_Dvor_Flame')
m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_ADDITIVE)
m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
m.set_editor_property('two_sided', True)
m.set_editor_property('used_with_instanced_static_meshes', True)
CODE = r"""
// a sheet of flame: the fire climbs through three sizes of soft noise (the finer ones are carried by the coarse one, so
// tongues lick sideways), thins toward the top and the sides and is gone before the edge of its sheet
float H = HS.x;
float Seed = HS.y;
float3 rel = WP - Ctr;
float v = saturate(rel.z / max(H, 1.0) + 0.5);
float u = length(rel.xy) / max(H * 0.34, 1.0);
float2 p = float2((rel.x * 0.8 + rel.y * 0.6) / 31.0, (rel.z - T * 150.0) / 46.0) + Seed * 3.1;
""" + noise('n1', 'p') + r"""
float2 q = p * 2.1 + float2(n1 * 0.9 + 5.2, -T * 0.9);
""" + noise('n2', 'q') + noise('n3', 'q * 2.3 + float2(3.7, -T * 1.7)') + r"""
float n = n1 * 0.50 + n2 * 0.33 + n3 * 0.17;
float f = saturate((n * 1.55 - v * 1.2 - u * u * 0.9 + 0.40) * 1.8);
f *= smoothstep(0.0, 0.08, v) * (1.0 - smoothstep(0.72, 0.97, v)) * (1.0 - smoothstep(0.62, 0.88, u));
f = f * f * (3.0 - 2.0 * f);
// by heat: deep red where the flame is thin, orange, a yellow heart
float3 col = lerp(float3(0.85, 0.09, 0.01), float3(1.0, 0.42, 0.05), saturate(f * 2.0));
col = lerp(col, float3(1.0, 0.80, 0.38), saturate(f * 2.2 - 1.1));
return col * f * Bright;
"""
cu = E(m, unreal.MaterialExpressionCustom, -300, 0)
cu.set_editor_property('code', CODE)
cu.set_editor_property('description', 'DvorFlame')
cu.set_editor_property('output_type', CM.CMOT_FLOAT3)
names = ['WP', 'T', 'HS', 'Ctr', 'Bright']
ins = []
for n in names:
    ci = unreal.CustomInput()
    ci.set_editor_property('input_name', n)
    ins.append(ci)
cu.set_editor_property('inputs', ins)
link(E(m, unreal.MaterialExpressionWorldPosition, -900, -200), '', cu, 'WP')
link(E(m, unreal.MaterialExpressionTime, -900, -100), '', cu, 'T')
# per-instance custom data can be read in the vertex shader only: packed into a float2 and a float3, each goes through a
# vertex interpolator to the pixel shader
ps = [pic(m, i, -1500, 20 + i * 90, 150.0 if i == 0 else 0.0) for i in range(5)]
hs = E(m, unreal.MaterialExpressionAppendVector, -1250, 40)
link(ps[0], '', hs, 'A'); link(ps[1], '', hs, 'B')
c2 = E(m, unreal.MaterialExpressionAppendVector, -1250, 240)
link(ps[2], '', c2, 'A'); link(ps[3], '', c2, 'B')
c3 = E(m, unreal.MaterialExpressionAppendVector, -1100, 300)
link(c2, '', c3, 'A'); link(ps[4], '', c3, 'B')
vi_hs = E(m, unreal.MaterialExpressionVertexInterpolator, -950, 40)
vi_c = E(m, unreal.MaterialExpressionVertexInterpolator, -950, 300)
link(hs, '', vi_hs, ''); link(c3, '', vi_c, '')
link(vi_hs, '', cu, 'HS'); link(vi_c, '', cu, 'Ctr')
link(E(m, unreal.MaterialExpressionScalarParameter, -900, 520, parameter_name='Brightness', default_value=4.0), '', cu, 'Bright')
prop(cu, '', P.MP_EMISSIVE_COLOR)
finish(m, 'M_Dvor_Flame')

# --------------------------------------------------------------------------------------------------------------- smoke
m = material('M_Dvor_Smoke')
m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)
m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
m.set_editor_property('translucency_lighting_mode', unreal.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL)
m.set_editor_property('two_sided', False)
m.set_editor_property('used_with_instanced_static_meshes', True)
vn = E(m, unreal.MaterialExpressionVertexNormalWS, -1000, -200)
cv = E(m, unreal.MaterialExpressionCameraVectorWS, -1000, -100)
dot = E(m, unreal.MaterialExpressionDotProduct, -780, -150)
link(vn, '', dot, 'A'); link(cv, '', dot, 'B')
sat = E(m, unreal.MaterialExpressionSaturate, -620, -150)
link(dot, '', sat, '')
pw = E(m, unreal.MaterialExpressionPower, -460, -150, const_exponent=1.7)
link(sat, '', pw, 'Base')
# per-instance custom data lives in the vertex shader: (r, g, b, how solid) goes to the pixel shader through one interpolator
a0 = pic(m, 0, -1500, 20, 0.5)
r, g, b = pic(m, 1, -1500, 150, 0.04), pic(m, 2, -1500, 240, 0.04), pic(m, 3, -1500, 330, 0.04)
rg = E(m, unreal.MaterialExpressionAppendVector, -1300, 180)
link(r, '', rg, 'A'); link(g, '', rg, 'B')
rgb = E(m, unreal.MaterialExpressionAppendVector, -1150, 220)
link(rg, '', rgb, 'A'); link(b, '', rgb, 'B')
rgba = E(m, unreal.MaterialExpressionAppendVector, -1000, 220)
link(rgb, '', rgba, 'A'); link(a0, '', rgba, 'B')
vi = E(m, unreal.MaterialExpressionVertexInterpolator, -850, 220)
link(rgba, '', vi, '')
col3 = E(m, unreal.MaterialExpressionComponentMask, -680, 180, r=True, g=True, b=True, a=False)
alpha = E(m, unreal.MaterialExpressionComponentMask, -680, 300, r=False, g=False, b=False, a=True)
link(vi, '', col3, ''); link(vi, '', alpha, '')
op = E(m, unreal.MaterialExpressionMultiply, -300, -80)
link(pw, '', op, 'A'); link(alpha, '', op, 'B')
glow = E(m, unreal.MaterialExpressionScalarParameter, -620, 420, parameter_name='Glow', default_value=0.0)
em = E(m, unreal.MaterialExpressionMultiply, -300, 320)
link(col3, '', em, 'A'); link(glow, '', em, 'B')
rough = E(m, unreal.MaterialExpressionConstant, -300, 480, r=1.0)
prop(col3, '', P.MP_BASE_COLOR); prop(op, '', P.MP_OPACITY); prop(em, '', P.MP_EMISSIVE_COLOR); prop(rough, '', P.MP_ROUGHNESS)
finish(m, 'M_Dvor_Smoke')

# ------------------------------------------------------------------------------------------------------------- barrier
# the rails and posts of the «Гармония» cordon: diagonal stripes of two paints, worn and dirty toward the bottom. The
# stripes are laid in the world (along Y and up), which is how the barrier stands: across the road.
m = material('M_Dvor_Barrier')
m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_OPAQUE)
m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
BCODE = r"""
float s = frac((WP.y + WP.z) / max(Width, 1.0));
float stripe = smoothstep(0.47, 0.5, s) - smoothstep(0.97, 1.0, s);
float3 paint = lerp(ColA, ColB, stripe);
""" + noise('g1', 'WP.yz / 19.0') + noise('g2', 'WP.yz / 4.5 + 7.3') + r"""
// worn paint: blotches of grime, chipped spots down to grey board
float grime = saturate(g1 * 0.7 + g2 * 0.3);
float chip = smoothstep(0.80, 0.86, g2 * 0.6 + g1 * 0.5);
paint = lerp(paint, paint * 0.55, grime * 0.6);
paint = lerp(paint, float3(0.16, 0.15, 0.14), chip * 0.85);
Rough = lerp(0.42, 0.8, saturate(grime + chip));
return paint;
"""
cu = E(m, unreal.MaterialExpressionCustom, -300, 0)
cu.set_editor_property('code', BCODE)
cu.set_editor_property('description', 'DvorBarrier')
cu.set_editor_property('output_type', CM.CMOT_FLOAT3)
ins = []
for n in ('WP', 'ColA', 'ColB', 'Width'):
    ci = unreal.CustomInput()
    ci.set_editor_property('input_name', n)
    ins.append(ci)
cu.set_editor_property('inputs', ins)
co = unreal.CustomOutput()
co.set_editor_property('output_name', 'Rough')
co.set_editor_property('output_type', CM.CMOT_FLOAT1)
cu.set_editor_property('additional_outputs', [co])
link(E(m, unreal.MaterialExpressionWorldPosition, -900, -200), '', cu, 'WP')
link(E(m, unreal.MaterialExpressionVectorParameter, -900, -60, parameter_name='ColorA', default_value=unreal.LinearColor(0.86, 0.10, 0.36, 1.0)), '', cu, 'ColA')
link(E(m, unreal.MaterialExpressionVectorParameter, -900, 160, parameter_name='ColorB', default_value=unreal.LinearColor(0.82, 0.80, 0.76, 1.0)), '', cu, 'ColB')
link(E(m, unreal.MaterialExpressionScalarParameter, -900, 380, parameter_name='StripeWidth', default_value=26.0), '', cu, 'Width')
prop(cu, '', P.MP_BASE_COLOR)
prop(cu, 'Rough', P.MP_ROUGHNESS)
finish(m, 'M_Dvor_Barrier')

# -------------------------------------------------------------------------------------------------------------- sounds
SRC = 'D:/dvor2007_work/gen/s42_audio/out'
loops = set()
rep = SRC + '/_report.json'
if os.path.exists(rep):
    for name, v in (json.load(open(rep, encoding='utf-8')).get('sounds') or {}).items():
        if v.get('loop'):
            loops.add(name)
dest = '/Game/Dvor2007/Audio/S42'
for fn in sorted(os.listdir(SRC)) if os.path.isdir(SRC) else []:
    if not fn.endswith('.wav'):
        continue
    name = fn[:-4]
    if EA.does_asset_exist(dest + '/' + name):
        res['done'].append('sound %s exists' % name)      # an unattended editor cannot replace an asset
        continue
    t = unreal.AssetImportTask()
    t.filename = SRC + '/' + fn
    t.destination_path = dest
    t.destination_name = name
    t.automated = True
    t.replace_existing = False
    t.save = True
    AT.import_asset_tasks([t])
    a = EA.load_asset(dest + '/' + name)
    if not a:
        res['errors'].append('import ' + name)
        continue
    a.set_editor_property('looping', name in loops)
    res['done'].append('sound %s loop=%s saved=%s' % (name, name in loops, EA.save_loaded_asset(a, False)))

unreal.log('S42A_ ' + json.dumps(res, ensure_ascii=False))
