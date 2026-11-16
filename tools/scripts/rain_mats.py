# Rain pass (2026-11-16), editor python (commandlet): the materials that make the rain touch the world.
#   D:\dvor2007_work\scripts\run_py.ps1 -Script D:\dvor2007_work\scripts\rain_mats.py -Mark RAINM_
# What it does (idempotent, nothing is deleted; existing parameter names are kept so the instances stay valid):
#   MPC_Dvor_Weather      + vector FogMirror (black by default): what a wet surface mirrors of the fog at a low angle; set at
#                           run time by the look (FDvorLook), because Lumen reflections do not see the fog
#   M_Dvor_Puddle         rings of rain on the water (world-space, no texture), a ragged shore instead of the round blobs of
#                           the mask, the fog in the mirror at a low angle
#   M_Dvor_RainStreak     lit by the lamps and the sky (was: one flat brightness everywhere), a little own glow kept
#   M_Dvor_RainSplash     the same
#   M_PP_LensRain (new)   drops on the lens: small lenses that bend the picture, born and dried by "Amount" (set by the game
#                           while the face is turned up into the rain)
#   M_Dvor_Glass          drops on a pane where the instance says so (RainDrops): the balcony door of the flat, the shop front
# Set DVOR_RAIN_ONLY=puddle,streak,splash,lens,glass,mpc to rebuild a part.
import json, os
import unreal

EA = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
P = unreal.MaterialProperty
CM = unreal.CustomMaterialOutputType
MASTER = '/Game/Dvor2007/Materials/Master'
res = {'errors': [], 'done': []}
only = [s for s in os.environ.get('DVOR_RAIN_ONLY', '').split(',') if s]


def want(k):
    return not only or k in only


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


def custom(m, code, out_type, inputs, outputs, x, y, desc):
    cu = E(m, unreal.MaterialExpressionCustom, x, y)
    cu.set_editor_property('code', code)
    cu.set_editor_property('description', desc)
    cu.set_editor_property('output_type', out_type)
    arr = []
    for n in inputs:
        ci = unreal.CustomInput()
        ci.set_editor_property('input_name', n)
        arr.append(ci)
    cu.set_editor_property('inputs', arr)
    outs = []
    for n, t in outputs:
        co = unreal.CustomOutput()
        co.set_editor_property('output_name', n)
        co.set_editor_property('output_type', t)
        outs.append(co)
    cu.set_editor_property('additional_outputs', outs)
    return cu


def coll(m, mpc, name, x, y):
    e = E(m, unreal.MaterialExpressionCollectionParameter, x, y)
    e.set_editor_property('collection', mpc)
    e.set_editor_property('parameter_name', name)
    return e


def finish(m, tag):
    MEL.recompile_material(m)
    ok = EA.save_loaded_asset(m, False)
    st = MEL.get_statistics(m)
    res['done'].append('%s saved=%s ps_instr=%d samplers=%d expr=%d' % (tag, ok, st.num_pixel_shader_instructions, st.num_samplers, MEL.get_num_material_expressions(m)))


# ---------------------------------------------------------------------------------------------------------------------
# rings of rain on water, shared text: expects float2 P (cm on the ground), float T (seconds), float Rain (0..1);
# leaves float2 acc = the slope the rings give the surface
def ripples(layers):
    return r"""
float2 acc = float2(0.0, 0.0);
for (int L = 0; L < %d; L++)
{
    float cell = (L == 0) ? 19.0 : 31.0;
    float life = (L == 0) ? 0.75 : 1.1;
    float2 q = P / cell + ((L == 0) ? float2(0.0, 0.0) : float2(13.7, 5.3));
    float2 id = floor(q);
    float2 f = q - id;
    for (int j = -1; j <= 1; j++)
    {
        for (int i = -1; i <= 1; i++)
        {
            float2 c = id + float2(i, j);
            float h0 = frac(sin(dot(c, float2(419.2, 371.9))) * 43758.5453);
            float t = T / life + h0;
            float n = floor(t);
            float a = t - n;
            float3 h = frac(sin(float3(dot(c + n * 0.37, float2(127.1, 311.7)), dot(c - n * 0.71, float2(269.5, 183.3)), dot(c + n * 1.13, float2(93.989, 67.345)))) * 24634.6345);
            float on = step(h.z, Rain * 1.9);
            float2 d = (f - (float2(i, j) + 0.15 + 0.7 * h.xy)) * cell;
            float r = length(d);
            float R = 1.5 + ((L == 0) ? 11.0 : 17.0) * a;
            float w = 1.0 + 1.6 * a;
            float x = (r - R) / w;
            float x2 = (r - R * 0.5) / w;
            float wave = -x * exp(-x * x) * 2.33 - x2 * exp(-x2 * x2) * 1.1 * step(0.2, a);
            acc += (d / max(r, 0.01)) * wave * (1.0 - a) * (1.0 - a) * on;
        }
    }
}
""" % layers


def noise(name, expr):
    """Soft value noise 0..1 at float2 `expr`, written out in full (no helper functions inside a custom node)."""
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


mpc = unreal.load_asset(MASTER + '/MPC_Dvor_Weather')
if mpc is None:
    res['errors'].append('MPC_Dvor_Weather not found')

# ---------------------------------------------------------------------------------------------------------------------
if mpc is not None and want('mpc'):
    vecs = list(mpc.get_editor_property('vector_parameters'))
    names = [str(v.get_editor_property('parameter_name')) for v in vecs]
    if 'FogMirror' not in names:
        v = unreal.CollectionVectorParameter()
        v.set_editor_property('parameter_name', 'FogMirror')
        v.set_editor_property('default_value', unreal.LinearColor(0.0, 0.0, 0.0, 0.0))
        vecs.append(v)
        mpc.modify()
        mpc.set_editor_property('vector_parameters', vecs)
        res['done'].append('MPC +FogMirror saved=%s' % EA.save_loaded_asset(mpc, False))
    else:
        res['done'].append('MPC has FogMirror')

# ---------------------------------------------------------------------------------------------------------------------
if mpc is not None and want('puddle'):
    m = unreal.load_asset(MASTER + '/M_Dvor_Puddle')
    if m is None:
        res['errors'].append('M_Dvor_Puddle not found')
    else:
        old_mask = None
        try:
            old_mask = MEL.get_material_default_texture_parameter_value(m, 'PuddleMask')
        except Exception:
            pass
        m.modify()
        MEL.delete_all_material_expressions(m)
        m.set_editor_property('tangent_space_normal', False)   # the normal goes out in world space: puddles lie flat, however the plane is turned
        CODE = r"""
float2 P = WP.xy;
// a ragged shore: two sizes of soft noise move the edge of the round blobs of the mask
""" + noise('n1', 'P / 55.0') + noise('n2', 'P / 13.0 + 7.3') + noise('n3', 'P / 47.0 + 31.7') + noise('n4', 'P / 11.0 + 3.1') + r"""
// the mask is read a little to the side of where the pixel is, so its smooth outline wanders
float2 wuv = UV + (float2(n1, n3) - 0.5) * 0.11 * Ragged + (float2(n2, n4) - 0.5) * 0.035 * Ragged;
float Mask = Texture2DSample(MaskTex, MaskTexSampler, wuv).r;
float m = Mask * Amount;
Opacity = m;
""" + ripples(2) + r"""
// the shallow water at the shore is calmer than the middle
float deep = saturate((m - 0.3333) * 4.0);
float3 Nw = normalize(float3(-acc * 0.5 * Ripple * (0.35 + 0.65 * deep), 1.0));
// what a mirror of water shows at a low angle in fog is the fog; Lumen reflections do not see it
float NoV = saturate(dot(Nw, normalize(V)));
float F = 0.02 + 0.98 * pow(1.0 - NoV, 5.0);
Emis = Fog.rgb * F;
return Nw;
"""
        wp = E(m, unreal.MaterialExpressionWorldPosition, -1300, -300)
        tm = E(m, unreal.MaterialExpressionTime, -1300, -200)
        cv = E(m, unreal.MaterialExpressionCameraVectorWS, -1300, -100)
        mask = E(m, unreal.MaterialExpressionTextureObjectParameter, -1300, 0, parameter_name='PuddleMask')
        uv0 = E(m, unreal.MaterialExpressionTextureCoordinate, -1300, 150)
        if old_mask is not None:
            mask.set_editor_property('texture', old_mask)
        rain = coll(m, mpc, 'RainIntensity', -1300, 250)
        amt = coll(m, mpc, 'PuddleAmount', -1300, 350)
        fog = coll(m, mpc, 'FogMirror', -1300, 450)
        rip = E(m, unreal.MaterialExpressionScalarParameter, -1300, 560, parameter_name='RippleStrength', default_value=1.0)
        rag = E(m, unreal.MaterialExpressionScalarParameter, -1300, 650, parameter_name='RaggedEdge', default_value=1.0)
        cu = custom(m, CODE, CM.CMOT_FLOAT3, ['WP', 'T', 'V', 'MaskTex', 'UV', 'Rain', 'Amount', 'Fog', 'Ripple', 'Ragged'],
                    [('Opacity', CM.CMOT_FLOAT1), ('Emis', CM.CMOT_FLOAT3)], -700, 0, 'DvorPuddle')
        link(wp, '', cu, 'WP'); link(tm, '', cu, 'T'); link(cv, '', cu, 'V'); link(mask, '', cu, 'MaskTex'); link(uv0, '', cu, 'UV')
        link(rain, '', cu, 'Rain'); link(amt, '', cu, 'Amount'); link(fog, '', cu, 'Fog'); link(rip, '', cu, 'Ripple'); link(rag, '', cu, 'Ragged')
        water = E(m, unreal.MaterialExpressionVectorParameter, -700, -250, parameter_name='WaterColor', default_value=unreal.LinearColor(0.012, 0.013, 0.014, 1.0))
        rough = E(m, unreal.MaterialExpressionScalarParameter, -700, 420, parameter_name='Roughness', default_value=0.025)
        spec = E(m, unreal.MaterialExpressionScalarParameter, -700, 510, parameter_name='Specular', default_value=0.5)
        prop(water, '', P.MP_BASE_COLOR); prop(cu, '', P.MP_NORMAL); prop(cu, 'Opacity', P.MP_OPACITY_MASK); prop(cu, 'Emis', P.MP_EMISSIVE_COLOR)
        prop(rough, '', P.MP_ROUGHNESS); prop(spec, '', P.MP_SPECULAR)
        finish(m, 'M_Dvor_Puddle')

# ---------------------------------------------------------------------------------------------------------------------
def make_lit(name):
    """The streak / splash material keeps its graph (own glow, opacity) and gets a lit base colour on top."""
    m = unreal.load_asset(MASTER + '/' + name)
    if m is None:
        res['errors'].append(name + ' not found')
        return
    m.modify()
    m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
    m.set_editor_property('translucency_lighting_mode', unreal.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL)
    if MEL.get_material_property_input_node(m, P.MP_BASE_COLOR) is None:
        col = None
        em = MEL.get_material_property_input_node(m, P.MP_EMISSIVE_COLOR)
        if em is not None:
            for i in MEL.get_inputs_for_material_expression(m, em):
                if i is not None and i.get_class().get_name() == 'MaterialExpressionVectorParameter':
                    col = i
        if col is None:
            col = E(m, unreal.MaterialExpressionVectorParameter, -700, -300, parameter_name='RainColor', default_value=unreal.LinearColor(0.55, 0.6, 0.66, 1.0))
        lit = E(m, unreal.MaterialExpressionScalarParameter, -700, -420, parameter_name='Lit', default_value=0.7)
        mul = E(m, unreal.MaterialExpressionMultiply, -400, -380)
        link(col, '', mul, 'A'); link(lit, '', mul, 'B')
        prop(mul, '', P.MP_BASE_COLOR)
        ro = E(m, unreal.MaterialExpressionConstant, -400, -250, r=0.35)
        prop(ro, '', P.MP_ROUGHNESS)
    # a streak right before the eye was a white stick: the fade-in by distance starts later and takes longer
    # (the graph has  saturate((PixelDepth - 25) / 220)  in its opacity)
    seen = set()
    def fix(e, depth=0):
        if e is None or e.get_name() in seen or depth > 8:
            return
        seen.add(e.get_name())
        cn = e.get_class().get_name()
        ins = MEL.get_inputs_for_material_expression(m, e)
        if cn == 'MaterialExpressionSubtract' and any(i is not None and i.get_class().get_name() == 'MaterialExpressionPixelDepth' for i in ins):
            e.set_editor_property('const_b', 140.0)
            res['done'].append(name + ' fade start 140')
        if cn == 'MaterialExpressionDivide' and any(i is not None and i.get_class().get_name() == 'MaterialExpressionSubtract' for i in ins):
            e.set_editor_property('const_b', 520.0)
        for i in ins:
            fix(i, depth + 1)
    if name == 'M_Dvor_RainStreak':
        fix(MEL.get_material_property_input_node(m, P.MP_OPACITY))
    finish(m, name)


if want('streak'):
    make_lit('M_Dvor_RainStreak')
if want('splash'):
    make_lit('M_Dvor_RainSplash')

# ---------------------------------------------------------------------------------------------------------------------
if want('lens'):
    BASE = '/Game/Dvor2007/PostProcess'
    name = 'M_PP_LensRain'
    p = BASE + '/' + name
    m = EA.load_asset(p) if EA.does_asset_exist(p) else AT.create_asset(name, BASE, unreal.Material, unreal.MaterialFactoryNew())
    m.modify()
    MEL.delete_all_material_expressions(m)
    m.set_editor_property('material_domain', unreal.MaterialDomain.MD_POST_PROCESS)
    m.set_editor_property('blendable_location', unreal.BlendableLocation.BL_SCENE_COLOR_AFTER_TONEMAPPING)
    try:
        m.set_editor_property('blendable_priority', -20)   # under the pink world and the player's screen look
    except Exception as e:
        res['errors'].append('lens priority %s' % e)
    LOOK = 'SceneTextureLookup(ViewportUVToSceneTextureUV(%s, PPI_PostProcessInput0), PPI_PostProcessInput0, false).rgb'
    CODE = r"""
float2 vuv = GetViewportUV(Parameters);
float2 sz = View.ViewSizeAndInvSize.xy;
float aspect = sz.x / max(sz.y, 1.0);
// drops on the lens: the screen is cut into cells, a cell carries at most one drop that is born, sits and dries;
// "Amount" decides how many cells carry one, and the middle of the picture gets fewer than the edges
float2 off = float2(0.0, 0.0);
float cover = 0.0;
float spec = 0.0;
for (int L = 0; L < 2; L++)
{
    float cells = (L == 0) ? 6.0 : 10.0;
    float life = (L == 0) ? 3.8 : 2.6;
    float2 q = float2(vuv.x * aspect, vuv.y) * cells + ((L == 0) ? float2(0.0, 0.0) : float2(3.7, 1.9));
    float2 id = floor(q);
    float2 f = q - id;
    for (int j = -1; j <= 1; j++)
    {
        for (int i = -1; i <= 1; i++)
        {
            float2 c = id + float2(i, j);
            float h0 = frac(sin(dot(c, float2(419.2, 371.9))) * 43758.5453);
            float t = T / life + h0;
            float n = floor(t);
            float a = t - n;
            float3 h = frac(sin(float3(dot(c + n * 0.37, float2(127.1, 311.7)), dot(c - n * 0.71, float2(269.5, 183.3)), dot(c + n * 1.13, float2(93.989, 67.345)))) * 24634.6345);
            float2 cuv = float2((c.x + 0.5 - ((L == 0) ? 0.0 : 3.7)) / (cells * aspect), (c.y + 0.5 - ((L == 0) ? 0.0 : 1.9)) / cells);
            float edge = saturate(length((cuv - 0.5) * float2(1.0, 1.0)) * 2.1);
            float on = step(h.z, Amount * 0.5 * lerp(0.25, 1.0, edge * edge));
            float2 centre = float2(i, j) + 0.25 + 0.5 * h.xy;
            centre.y += a * a * 0.30 * (0.3 + h.x);
            float2 d = f - centre;
            float rad = (0.09 + 0.15 * h.y) * ((L == 0) ? 1.0 : 0.8);
            float r = length(d) / rad;
            float fade = smoothstep(0.0, 0.05, a) * (1.0 - smoothstep(0.5, 1.0, a));
            float inside = (1.0 - smoothstep(0.78, 1.0, r)) * fade * on;
            off += -d * inside * (1.0 - 0.55 * r * r) * 0.55 / cells;
            cover = max(cover, inside);
            spec += inside * smoothstep(0.5, 0.95, r) * saturate(-d.y / rad) * 0.5;
        }
    }
}
float2 uv2 = vuv + float2(off.x / aspect, off.y);
float3 col = %(c0)s;
if (cover > 0.01)
{
    // the picture inside a drop is a little soft
    float2 px = 3.0 * View.ViewSizeAndInvSize.zw;
    float3 s = %(c1)s + %(c2)s + %(c3)s + %(c4)s;
    col = lerp(col, 0.4 * col + 0.15 * s, cover);
    col = col * (1.0 + 0.08 * cover) + spec * 0.05;
}
return col;
""" % {'c0': LOOK % 'uv2', 'c1': LOOK % '(uv2 + float2(px.x, 0.0))', 'c2': LOOK % '(uv2 - float2(px.x, 0.0))', 'c3': LOOK % '(uv2 + float2(0.0, px.y))',
       'c4': LOOK % '(uv2 - float2(0.0, px.y))'}
    cu = custom(m, CODE, CM.CMOT_FLOAT3, ['T', 'S', 'Amount'], [], -300, 0, 'DvorLensRain')
    tm = E(m, unreal.MaterialExpressionTime, -700, -100)
    st = E(m, unreal.MaterialExpressionSceneTexture, -700, 50)
    st.set_editor_property('scene_texture_id', unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0)
    am = E(m, unreal.MaterialExpressionScalarParameter, -700, 250, parameter_name='Amount', default_value=0.0)
    link(tm, '', cu, 'T'); link(st, 'Color', cu, 'S'); link(am, '', cu, 'Amount')
    prop(cu, '', P.MP_EMISSIVE_COLOR)
    finish(m, name)


# ---------------------------------------------------------------------------------------------------------------------
if want('glass'):
    m = unreal.load_asset(MASTER + '/M_Dvor_Glass')
    if m is None:
        res['errors'].append('M_Dvor_Glass not found')
    else:
        m.modify()
        MEL.delete_all_material_expressions(m)
        m.set_editor_property('tangent_space_normal', False)
        CODE = r"""
// drops on a pane (RainDrops > 0): fine beads (2-5 mm) and fewer big ones (6-11 mm) that sit, are replaced now and then,
// and the big ones creep down a little before they go. The pane's own coordinates: along it and up. Far from the eye the
// beads fade out: smaller than a pixel they would only sparkle.
float3 Nw = normalize(N);
Cover = 0.0;
if (Drops > 0.001)
{
    float3 Th = normalize(cross(float3(0.0, 0.0, 1.0), Nw) + float3(0.0001, 0.0, 0.0));
    float2 p = float2(dot(WP, Th), WP.z);
    float2 slope = float2(0.0, 0.0);
    float cover = 0.0;
    float near = 1.0 - smoothstep(220.0, 520.0, Depth);
    for (int L = 0; L < 2; L++)
    {
        float cell = (L == 0) ? 0.85 : 2.4;
        float life = (L == 0) ? 9.0 : 15.0;
        float2 q = p / cell + ((L == 0) ? float2(0.0, 0.0) : float2(5.1, 2.7));
        float2 id = floor(q);
        float2 f = q - id;
        for (int j = -1; j <= 1; j++)
        {
            for (int i = -1; i <= 1; i++)
            {
                float2 c = id + float2(i, j);
                float h0 = frac(sin(dot(c, float2(419.2, 371.9))) * 43758.5453);
                float t = T / life + h0;
                float n = floor(t);
                float a = t - n;
                float3 h = frac(sin(float3(dot(c + n * 0.37, float2(127.1, 311.7)), dot(c - n * 0.71, float2(269.5, 183.3)), dot(c + n * 1.13, float2(93.989, 67.345)))) * 24634.6345);
                float on = step(h.z, Drops * ((L == 0) ? 0.60 : 0.30));
                float2 centre = float2(i, j) + 0.12 + 0.76 * h.xy;      // anywhere in its cell: no rows, no columns
                float hs = frac(h.x * 7.31 + h.y * 3.17);
                if (L == 1) { centre.y -= smoothstep(0.55, 1.0, a) * 0.8 * (0.4 + h.x); }
                float2 d = f - centre;
                d.y /= 1.0 + 0.3 * h.x;                      // a bead hangs: taller than wide
                float rad = (L == 0) ? (0.10 + 0.20 * hs * hs) : (0.10 + 0.12 * hs);
                float r = length(d) / rad;
                float fade = smoothstep(0.0, 0.02, a) * (1.0 - smoothstep(0.96, 1.0, a));
                float inside = (1.0 - smoothstep(0.7, 1.0, r)) * fade * on * near;
                slope += (d / rad) * inside;
                cover = max(cover, inside);
            }
        }
    }
    Nw = normalize(Nw + (Th * slope.x + float3(0.0, 0.0, 1.0) * slope.y) * 1.2);
    Cover = cover;
}
return Nw;
"""
        wp = E(m, unreal.MaterialExpressionWorldPosition, -1200, -200)
        vn = E(m, unreal.MaterialExpressionVertexNormalWS, -1200, -100)
        tm = E(m, unreal.MaterialExpressionTime, -1200, 0)
        dr = E(m, unreal.MaterialExpressionScalarParameter, -1200, 100, parameter_name='RainDrops', default_value=0.0)
        pd = E(m, unreal.MaterialExpressionPixelDepth, -1200, 200)
        cu = custom(m, CODE, CM.CMOT_FLOAT3, ['WP', 'N', 'T', 'Drops', 'Depth'], [('Cover', CM.CMOT_FLOAT1)], -700, -100, 'DvorGlassDrops')
        link(wp, '', cu, 'WP'); link(vn, '', cu, 'N'); link(tm, '', cu, 'T'); link(dr, '', cu, 'Drops'); link(pd, '', cu, 'Depth')
        tint = E(m, unreal.MaterialExpressionVectorParameter, -700, -350, parameter_name='Tint', default_value=unreal.LinearColor(0.6, 0.66, 0.66, 1.0))
        op = E(m, unreal.MaterialExpressionScalarParameter, -700, 150, parameter_name='Opacity', default_value=0.12)
        ro = E(m, unreal.MaterialExpressionScalarParameter, -700, 330, parameter_name='Roughness', default_value=0.04)
        sp = E(m, unreal.MaterialExpressionScalarParameter, -700, 420, parameter_name='Specular', default_value=1.0)
        # a bead is a little more solid than the clean pane
        mul = E(m, unreal.MaterialExpressionMultiply, -400, 200, const_b=0.10)
        add = E(m, unreal.MaterialExpressionAdd, -250, 150)
        link(cu, 'Cover', mul, 'A'); link(op, '', add, 'A'); link(mul, '', add, 'B')
        prop(tint, '', P.MP_BASE_COLOR); prop(add, '', P.MP_OPACITY); prop(ro, '', P.MP_ROUGHNESS); prop(sp, '', P.MP_SPECULAR); prop(cu, '', P.MP_NORMAL)
        finish(m, 'M_Dvor_Glass')
        # which panes the rain reaches: the balcony door of the hero's flat, the front of the shop
        # (the panes of the hero's flat - windows and the balcony door - are MI_Glass_FlatWindow)
        for inst, v in (('MI_Glass_FlatWindow', 1.0), ('MI_Glass_BalconyGlass', 1.0), ('MI_Glass_ShopWindow', 0.7), ('MI_Glass_ShopDoorIn', 0.5)):
            mi = unreal.load_asset('/Game/Dvor2007/Materials/Instances/' + inst)
            if mi is None:
                res['errors'].append('no instance ' + inst)
                continue
            mi.modify()
            MEL.set_material_instance_scalar_parameter_value(mi, 'RainDrops', v)
            MEL.update_material_instance(mi)
            res['done'].append('%s RainDrops=%.1f saved=%s' % (inst, v, EA.save_loaded_asset(mi, False)))

print('RAINM_ ' + json.dumps(res, ensure_ascii=False))
unreal.log('RAINM_ ' + json.dumps(res, ensure_ascii=False))
