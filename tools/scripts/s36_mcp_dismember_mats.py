# Stage 36: materials for dismemberment.
#   M_FurCut_<species>  - copy of M_Fur_<species>, Masked: a body hides everything beyond up to five cut planes (gated by the
#       limb membership stored in the vertex colour override), a severed part ("gib" mode) keeps only its own segment.
#       Back faces (the inside of the hollow skin) are raw meat.
#   M_DvorBloodOverlay  - rebuilt with the same mask so stains do not hang in the air where a limb used to be.
#   M_DvorMeat          - the cut surface: bone core, muscle, fat rim (radial UV), wet.
# Parameters (mesh ref-pose space): CutA0..4 = xyz joint, w = gate channel (1 R left arm, 2 G right arm, 3 B legs, 4 A head, 0 off)
#                                   CutB0..4 = xyz plane normal (pointing to the part that goes), w = side sign for legs (x), else 0
#                                   GibA = xyz joint, w = 1 gib mode;  GibNA = normal;  GibB = xyz distal joint, w = 1 used;  GibNB
import unreal
EA = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
res = {'errors': [], 'made': []}
SPECIES = ['fox', 'hare', 'raccoon', 'hyena', 'cat_v1', 'cat_v2_fursuit', 'skunk', 'bear_v1', 'bear_v2_fursuit']

CUT = ''.join("""
if (A%d.w > 0.5)
{
    float m%d = A%d.w < 1.5 ? VC.r : (A%d.w < 2.5 ? VC.g : (A%d.w < 3.5 ? VC.b : VC.a));
    float s%d = abs(B%d.w) < 0.5 ? 1.0 : ((p.x * B%d.w) > 0.0 ? 1.0 : 0.0);
    if (m%d > 0.04 && s%d > 0.5 && dot(p - A%d.xyz, B%d.xyz) > 0.0) hide = 1.0;
}""" % ((i,) * 12) for i in range(5))
CODE = """
float3 p = P;
if (GA.w > 0.5)
{
    float keep = (VC.r > 0.04 && dot(p - GA.xyz, GNA.xyz) > 0.0) ? 1.0 : 0.0;
    if (GB.w > 0.5 && dot(p - GB.xyz, GNB.xyz) > 0.0) keep = 0.0;
    return keep;
}
float hide = 0.0;
""" + CUT + """
return 1.0 - hide;
"""


def E(m, cls, x, y, **props):
    e = MEL.create_material_expression(m, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


def link(a, ao, b, bi, tag=''):
    names = ao if isinstance(ao, (list, tuple)) else [ao]
    for n in names:
        if MEL.connect_material_expressions(a, n, b, bi):
            return True
    res['errors'].append('link %s %s.%s -> %s.%s' % (tag, a.get_class().get_name(), ao, b.get_class().get_name(), bi))
    return False


def add_cut_mask(m, x, y):
    """Creates the mask sub-graph, returns the Custom node (float1: 1 = visible)."""
    pre = E(m, unreal.MaterialExpressionPreSkinnedPosition, x, y)
    P = E(m, unreal.MaterialExpressionVertexInterpolator, x + 220, y)
    link(pre, '', P, '', 'pre')
    vc = E(m, unreal.MaterialExpressionVertexColor, x, y + 140)
    vc4 = E(m, unreal.MaterialExpressionAppendVector, x + 220, y + 140)
    link(vc, ['', 'RGB'], vc4, 'A', 'vc')
    link(vc, 'A', vc4, 'B', 'vca')
    cu = E(m, unreal.MaterialExpressionCustom, x + 900, y)
    cu.set_editor_property('code', CODE)
    cu.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    cu.set_editor_property('description', 'DvorCutMask')
    names = ['P', 'VC'] + ['A%d' % i for i in range(5)] + ['B%d' % i for i in range(5)] + ['GA', 'GNA', 'GB', 'GNB']
    ins = []
    for n in names:
        ci = unreal.CustomInput(); ci.set_editor_property('input_name', n); ins.append(ci)
    cu.set_editor_property('inputs', ins)
    link(P, '', cu, 'P', 'P')
    link(vc4, '', cu, 'VC', 'VC')
    params = [('A%d' % i, 'CutA%d' % i) for i in range(5)] + [('B%d' % i, 'CutB%d' % i) for i in range(5)] + \
             [('GA', 'GibA'), ('GNA', 'GibNA'), ('GB', 'GibB'), ('GNB', 'GibNB')]
    yy = y + 300
    for pin, pname in params:
        v = E(m, unreal.MaterialExpressionVectorParameter, x, yy, parameter_name=pname, default_value=unreal.LinearColor(0, 0, 0, 0))
        ap = E(m, unreal.MaterialExpressionAppendVector, x + 300, yy)
        link(v, 'RGB', ap, 'A', pname)
        link(v, 'A', ap, 'B', pname + 'a')
        link(ap, '', cu, pin, pin)
        yy += 130
    return cu


# ---------------------------------------------------------------- 1) blood overlay with the mask
ns = {}
exec(open(r'D:\dvor2007_work\scripts\s35_mcp_blood_overlay.py', encoding='utf-8').read(), ns)
res['errors'] += ['overlay: ' + e for e in ns['errors']]
ov = ns['m']
mask = add_cut_mask(ov, -2200, 1400)
mul = E(ov, unreal.MaterialExpressionMultiply, 1500, -100)
link(ns['alpha'], '', mul, 'A', 'ov_alpha')
link(mask, '', mul, 'B', 'ov_mask')
if not MEL.connect_material_property(mul, '', unreal.MaterialProperty.MP_OPACITY):
    res['errors'].append('overlay opacity')
MEL.recompile_material(ov)
EA.save_loaded_asset(ov, False)
res['overlay_vectors'] = len(MEL.get_vector_parameter_names(ov))

# ---------------------------------------------------------------- 2) meat
PATH = '/Game/Dvor2007/FX/Blood'
if EA.does_asset_exist(PATH + '/M_DvorMeat'):
    EA.delete_asset(PATH + '/M_DvorMeat')
mm = AT.create_asset('M_DvorMeat', PATH, unreal.Material, unreal.MaterialFactoryNew())
mm.set_editor_property('two_sided', True)
MEAT = """
// two octaves of value noise: marbled muscle with pale sinew, a ragged fat rim, an off-centre bone
float2 q = UV * 7.0;
float2 qi = floor(q), qf = frac(q);
qf = qf * qf * (3.0 - 2.0 * qf);
float h00 = frac(sin(dot(qi, float2(127.1, 311.7))) * 43758.5453);
float h10 = frac(sin(dot(qi + float2(1.0, 0.0), float2(127.1, 311.7))) * 43758.5453);
float h01 = frac(sin(dot(qi + float2(0.0, 1.0), float2(127.1, 311.7))) * 43758.5453);
float h11 = frac(sin(dot(qi + float2(1.0, 1.0), float2(127.1, 311.7))) * 43758.5453);
float n1 = lerp(lerp(h00, h10, qf.x), lerp(h01, h11, qf.x), qf.y);
float2 p = UV * 19.0 + 3.7;
float2 pi = floor(p), pf = frac(p);
pf = pf * pf * (3.0 - 2.0 * pf);
float g00 = frac(sin(dot(pi, float2(269.5, 183.3))) * 43758.5453);
float g10 = frac(sin(dot(pi + float2(1.0, 0.0), float2(269.5, 183.3))) * 43758.5453);
float g01 = frac(sin(dot(pi + float2(0.0, 1.0), float2(269.5, 183.3))) * 43758.5453);
float g11 = frac(sin(dot(pi + float2(1.0, 1.0), float2(269.5, 183.3))) * 43758.5453);
float n2 = lerp(lerp(g00, g10, pf.x), lerp(g01, g11, pf.x), pf.y);
float n = n1 * 0.6 + n2 * 0.4;
float2 c = UV - 0.5 - float2(0.05, -0.035);
float r = length(c) * 2.0;
float re = length(UV - 0.5) * 2.0;
float3 bone = float3(0.70, 0.64, 0.50);
float3 marrow = float3(0.16, 0.012, 0.012);
float3 muscle = lerp(float3(0.11, 0.003, 0.003), float3(0.36, 0.014, 0.011), n);
muscle = lerp(muscle, float3(0.50, 0.26, 0.20), smoothstep(0.045, 0.0, abs(n2 - 0.5)) * 0.42);
float3 fat = float3(0.66, 0.42, 0.31);
float3 col = lerp(muscle, fat, smoothstep(0.80, 0.95, re + (n1 - 0.5) * 0.16) * 0.7);
float br = BoneR * (0.85 + 0.3 * n1);
col = lerp(col, bone * (0.85 + 0.25 * n2), smoothstep(br + 0.03, br - 0.02, r));
col = lerp(col, marrow, smoothstep(br * 0.5 + 0.02, br * 0.5 - 0.02, r));
return lerp(col, Tint.rgb, Tint.a);
"""
uv = E(mm, unreal.MaterialExpressionTextureCoordinate, -900, 0)
br = E(mm, unreal.MaterialExpressionScalarParameter, -900, 150, parameter_name='BoneR', default_value=0.22)
tint = E(mm, unreal.MaterialExpressionVectorParameter, -900, 300, parameter_name='Tint', default_value=unreal.LinearColor(1.0, 0.45, 0.7, 0.0))
tint4 = E(mm, unreal.MaterialExpressionAppendVector, -650, 300)
link(tint, 'RGB', tint4, 'A', 'tint'); link(tint, 'A', tint4, 'B', 'tinta')
cm = E(mm, unreal.MaterialExpressionCustom, -350, 0)
cm.set_editor_property('code', MEAT)
cm.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT3)
cm.set_editor_property('description', 'DvorMeat')
ins = []
for n in ('UV', 'BoneR', 'Tint'):
    ci = unreal.CustomInput(); ci.set_editor_property('input_name', n); ins.append(ci)
cm.set_editor_property('inputs', ins)
link(uv, '', cm, 'UV', 'uv'); link(br, '', cm, 'BoneR', 'br'); link(tint4, '', cm, 'Tint', 'tint4')
rough = E(mm, unreal.MaterialExpressionConstant, -350, 300, r=0.24)
spec = E(mm, unreal.MaterialExpressionConstant, -350, 400, r=0.7)
for e, prop in ((cm, unreal.MaterialProperty.MP_BASE_COLOR), (rough, unreal.MaterialProperty.MP_ROUGHNESS), (spec, unreal.MaterialProperty.MP_SPECULAR)):
    if not MEL.connect_material_property(e, '', prop):
        res['errors'].append('meat %s' % prop)
MEL.recompile_material(mm)
EA.save_loaded_asset(mm, False)

# ---------------------------------------------------------------- 3) fur with cuts, per species
DST = '/Game/Dvor2007/Materials/S36'
for n in SPECIES:
    src = '/Game/Dvor2007/Materials/S21/M_Fur_%s' % n
    dst = '%s/M_FurCut_%s' % (DST, n)
    if not EA.does_asset_exist(src):
        res['errors'].append('no ' + src); continue
    if EA.does_asset_exist(dst):
        EA.delete_asset(dst)
    m = EA.duplicate_asset(src, dst)
    if not m:
        res['errors'].append('dup ' + n); continue
    m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED)
    m.set_editor_property('two_sided', True)
    try: m.set_editor_property('opacity_mask_clip_value', 0.5)
    except Exception as e: res['errors'].append('clip %s' % e)
    mask = add_cut_mask(m, -2600, 1600)
    if not MEL.connect_material_property(mask, '', unreal.MaterialProperty.MP_OPACITY_MASK):
        res['errors'].append('mask ' + n)
    # the inside of the skin is meat
    bc = MEL.get_material_property_input_node(m, unreal.MaterialProperty.MP_BASE_COLOR)
    bco = MEL.get_material_property_input_node_output_name(m, unreal.MaterialProperty.MP_BASE_COLOR)
    if bc:
        ts = E(m, unreal.MaterialExpressionTwoSidedSign, -500, 1500)
        neg = E(m, unreal.MaterialExpressionMultiply, -300, 1500, const_b=-1.0); link(ts, '', neg, 'A', 'ts')
        sat = E(m, unreal.MaterialExpressionSaturate, -120, 1500); link(neg, '', sat, '', 'sat')
        meat = E(m, unreal.MaterialExpressionConstant3Vector, -300, 1650, constant=unreal.LinearColor(0.30, 0.012, 0.010, 1))
        lp = E(m, unreal.MaterialExpressionLinearInterpolate, 60, 1500)
        link(bc, [bco, '', 'RGB'], lp, 'A', 'bc'); link(meat, '', lp, 'B', 'meat'); link(sat, '', lp, 'Alpha', 'alpha')
        if not MEL.connect_material_property(lp, '', unreal.MaterialProperty.MP_BASE_COLOR):
            res['errors'].append('base ' + n)
    else:
        res['errors'].append('no base colour node ' + n)
    MEL.recompile_material(m)
    EA.save_loaded_asset(m, False)
    st = MEL.get_statistics(m)
    res['made'].append([n, st.num_pixel_shader_instructions, str(m.get_editor_property('blend_mode'))])

print('S36_DISMEMBER_MATS', res)
result = res
