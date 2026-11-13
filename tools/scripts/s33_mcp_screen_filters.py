# Stage 33 (MCP): whole-screen looks as post-process materials (after tonemapping), switched in game with F7/F8.
#   M_PP_Kino2007  - lifted teal-green blacks, warm highlights, desaturation, 24 fps grain, vignette
#   M_PP_Phone2007 - 2007 camera phone: VGA-ish sensor pixels, 8x8 JPEG blocks in dark flat areas, oversharpening,
#                    low dynamic range, chroma noise in the dark, cold-magenta cast, lens vignette (date stamp is drawn by the HUD)
#   M_PP_PS1       - 240-line virtual pixels (nearest), 4x4 Bayer dither, 15-bit colour (render resolution is lowered in C++)
#   M_PP_VHS       - tape wobble, rolling tracking band, smeared/shifted chroma, scanlines, noise, head-switching noise
#   M_PP_Noir      - ink outlines from depth/normals, posterized paper-grey, saturated reds (blood) kept red, grain
import unreal, json
EA = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
BASE = '/Game/Dvor2007/PostProcess'
PPI = 'PPI_PostProcessInput0'
LOOK = 'SceneTextureLookup(ViewportUVToSceneTextureUV({uv}, {id}), {id}, {f}).rgb'
def L(uv, f='false', id=PPI): return LOOK.format(uv=uv, id=id, f=f)

KINO = """
float2 vuv = GetViewportUV(Parameters);
float2 sz = View.ViewSizeAndInvSize.xy;
float3 c = %s;
float3 W = float3(0.299, 0.587, 0.114);
float l = dot(c, W);
float3 sh = float3(0.04, 0.055, 0.05), hi = float3(1.0, 0.965, 0.87);
c = sh + c * (hi - sh);
c = lerp(dot(c, W).xxx, c, 0.86);
c = c + (c - 0.5) * 0.06;
float2 g = floor(vuv * sz / max(1.0, sz.y / 900.0)) + floor(T * 24.0) * float2(23.0, 11.0);
float n = frac(sin(dot(g, float2(12.9898, 78.233))) * 43758.5453) + frac(sin(dot(g, float2(39.346, 11.135))) * 24634.6345) - 1.0;
c += n * 0.032 * (1.0 - l * 0.6);
float2 d = vuv - 0.5;
c *= 1.0 - dot(d, d) * 0.5;
return saturate(c);
""" % L('vuv')

PHONE = """
float2 vuv = GetViewportUV(Parameters);
float2 sz = View.ViewSizeAndInvSize.xy;
float sp = max(1.0, floor(sz.y / 480.0));
float2 cell = sp / sz;
float2 cuv = (floor(vuv / cell) + 0.5) * cell;
float3 c = %s;
float2 blk = cell * 8.0;
float2 b0 = floor(cuv / blk) * blk;
float3 m = 0;
[unroll] for (int i = 0; i < 3; i++) { [unroll] for (int j = 0; j < 3; j++) { m += %s; } }
m /= 9.0;
float3 W = float3(0.299, 0.587, 0.114);
float lum = dot(c, W), lm = dot(m, W);
float flatk = saturate(1.0 - abs(lum - lm) * 9.0) * saturate(1.1 - lum * 1.5);
c = lerp(c, m + (c - m) * 0.3, flatk * 0.8);
float3 nb = %s + %s + %s + %s;
c += (c - nb * 0.25) * 0.8;
c = saturate((c - 0.035) * 1.2);
c = lerp(dot(c, W).xxx, c, 0.8) * float3(0.98, 0.965, 1.05);
float2 q = floor(cuv / cell) + floor(T * 24.0) * float2(17.0, 31.0);
float h1 = frac(sin(dot(q, float2(12.9898, 78.233))) * 43758.5453);
float h2 = frac(sin(dot(q, float2(39.346, 11.135))) * 24634.6345);
float dk = 1.0 - saturate(lum * 2.4);
c += (float3(h1, h2, 1.0 - h1) - 0.5) * (0.03 + 0.1 * dk) * float3(1.0, 0.75, 1.2);
float2 d = vuv - 0.5;
c *= 1.0 - dot(d, d) * 0.85;
return saturate(c);
""" % (L('cuv'), L('b0 + (float2(i, j) + 0.5) * blk / 3.0', 'true'),
       L('cuv + float2(cell.x, 0)', 'true'), L('cuv - float2(cell.x, 0)', 'true'), L('cuv + float2(0, cell.y)', 'true'), L('cuv - float2(0, cell.y)', 'true'))

PS1 = """
float2 vuv = GetViewportUV(Parameters);
float2 sz = View.ViewSizeAndInvSize.xy;
float rows = max(120.0, Rows);
float2 grid = float2(floor(rows * sz.x / sz.y), rows);
float2 p = floor(vuv * grid);
float2 suv = (p + 0.5) / grid;
float3 c = %s;
uint x = ((uint)p.x) & 3u, y = ((uint)p.y) & 3u, xy = x ^ y;
float b = float((xy & 1u) * 8u + (y & 1u) * 4u + ((xy >> 1) & 1u) * 2u + ((y >> 1) & 1u)) / 16.0 - 0.469;
c = floor(saturate(c) * 31.0 + b + 0.5) / 31.0;
return c;
""" % L('suv')

VHS = """
float2 vuv = GetViewportUV(Parameters);
float2 sz = View.ViewSizeAndInvSize.xy;
float t = T;
float band = frac(t * 0.06);
float tear = saturate(1.0 - abs(vuv.y - (1.0 - band)) * 30.0);
float2 v = vuv;
v.x += sin(v.y * 160.0 + t * 25.0) * 0.0007 + tear * 0.01 * sin(t * 47.0 + v.y * 280.0);
v.y += sin(t * 2.1) * 0.0005;
float3 W = float3(0.299, 0.587, 0.114);
float3 c = %s;
float3 cs = 0;
[unroll] for (int i = 0; i < 6; i++) { cs += %s; }
cs /= 6.0;
float yv = dot(c, W);
float3 col = yv + (cs - dot(cs, W)) * 0.9;
float sl = 0.9 + 0.1 * sin(vuv.y * sz.y * 1.5708);
float n = frac(sin(dot(floor(vuv * float2(320.0, sz.y * 0.5)) + floor(t * 30.0) * float2(13.0, 7.0), float2(12.9898, 78.233))) * 43758.5453);
col = col * sl + (n - 0.5) * 0.06 + tear * (n - 0.35) * 0.45;
col = lerp(dot(col, W).xxx, col, 0.78) * 0.9 + 0.055;
float hs = saturate((vuv.y - 0.968) * 45.0);
col = lerp(col, n.xxx * 0.85, hs * 0.75);
float2 d = vuv - 0.5;
col *= 1.0 - dot(d, d) * 0.45;
return saturate(col);
""" % (L('v', 'true'), L('v + float2((i - 1.5) * 2.0 / 640.0 + 0.004, 0)', 'true'))

NOIR = """
float2 vuv = GetViewportUV(Parameters);
float2 sz = View.ViewSizeAndInvSize.xy;
float2 o = max(1.0, sz.y / 720.0) / sz;
float3 c = %s;
float d0 = SceneTextureLookup(ViewportUVToSceneTextureUV(vuv, PPI_SceneDepth), PPI_SceneDepth, false).r;
float3 n0 = SceneTextureLookup(ViewportUVToSceneTextureUV(vuv, PPI_WorldNormal), PPI_WorldNormal, false).rgb;
float ed = 0, en = 0;
[unroll] for (int i = 0; i < 4; i++) {
  float2 q = vuv + (i == 0 ? float2(o.x, 0) : i == 1 ? float2(-o.x, 0) : i == 2 ? float2(0, o.y) : float2(0, -o.y));
  float dd = SceneTextureLookup(ViewportUVToSceneTextureUV(q, PPI_SceneDepth), PPI_SceneDepth, false).r;
  ed += abs(dd - d0) / max(min(dd, d0), 1.0);
  float3 nn = SceneTextureLookup(ViewportUVToSceneTextureUV(q, PPI_WorldNormal), PPI_WorldNormal, false).rgb;
  en += saturate(1.0 - dot(nn, n0));
}
float edge = saturate(saturate(ed * 4.0 - 0.06) + saturate(en * 0.7 - 0.45));
float3 W = float3(0.299, 0.587, 0.114);
float l = dot(c, W);
float lp = lerp(l, floor(l * 4.0 + 0.5) / 4.0, 0.7);
float3 col = lp * float3(0.96, 0.94, 0.89);
float red = saturate((0.42 - max(c.g, c.b) / max(c.r, 0.001)) * 6.0) * saturate((c.r - 0.06) * 8.0);
col = lerp(col, float3(0.78, 0.05, 0.04) * (0.35 + 0.9 * l), red);
col = lerp(col, float3(0.03, 0.03, 0.03), edge * 0.92);
float2 g = floor(vuv * sz) + floor(T * 24.0) * float2(19.0, 7.0);
col += (frac(sin(dot(g, float2(12.9898, 78.233))) * 43758.5453) - 0.5) * 0.035;
return saturate(col);
""" % L('vuv')

def build(name, code, extra=()):
    p = BASE + '/' + name
    m = EA.load_asset(p) if EA.does_asset_exist(p) else AT.create_asset(name, BASE, unreal.Material, unreal.MaterialFactoryNew())
    m.modify(); MEL.delete_all_material_expressions(m)
    m.set_editor_property('material_domain', unreal.MaterialDomain.MD_POST_PROCESS)
    m.set_editor_property('blendable_location', unreal.BlendableLocation.BL_SCENE_COLOR_AFTER_TONEMAPPING)
    cu = MEL.create_material_expression(m, unreal.MaterialExpressionCustom, -300, 0)
    cu.set_editor_property('code', code)
    cu.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    cu.set_editor_property('description', name)
    names = ['T', 'S'] + [e[0] for e in extra]
    ins = []
    for n in names:
        ci = unreal.CustomInput(); ci.set_editor_property('input_name', n); ins.append(ci)
    cu.set_editor_property('inputs', ins)
    tm = MEL.create_material_expression(m, unreal.MaterialExpressionTime, -700, -100)
    MEL.connect_material_expressions(tm, '', cu, 'T')
    # scene texture reference so the post-process inputs are bound (the code samples them directly)
    st = MEL.create_material_expression(m, unreal.MaterialExpressionSceneTexture, -700, 50)
    st.set_editor_property('scene_texture_id', unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0)
    MEL.connect_material_expressions(st, 'Color', cu, 'S')
    y = 200
    for n, kind, val in extra:
        if kind == 'scalar':
            e = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -700, y)
            e.set_editor_property('parameter_name', n); e.set_editor_property('default_value', val)
            MEL.connect_material_expressions(e, '', cu, n)
        else:
            e = MEL.create_material_expression(m, unreal.MaterialExpressionSceneTexture, -700, y)
            e.set_editor_property('scene_texture_id', val)
            MEL.connect_material_expressions(e, 'Color', cu, n)
        y += 150
    MEL.connect_material_property(cu, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m); EA.save_loaded_asset(m, False)
    st_ = MEL.get_statistics(m)
    return [st_.num_pixel_shader_instructions, st_.num_samplers]

res = {}
res['M_PP_Kino2007'] = build('M_PP_Kino2007', KINO)
res['M_PP_Phone2007'] = build('M_PP_Phone2007', PHONE)
res['M_PP_PS1'] = build('M_PP_PS1', PS1, [('Rows', 'scalar', 240.0)])
res['M_PP_VHS'] = build('M_PP_VHS', VHS)
res['M_PP_Noir'] = build('M_PP_Noir', NOIR, [('SD', 'scene', unreal.SceneTextureId.PPI_SCENE_DEPTH), ('WN', 'scene', unreal.SceneTextureId.PPI_WORLD_NORMAL)])
print('S33_FILTERS', json.dumps(res))
result = res
