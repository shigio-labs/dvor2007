# Stage 36: M_PP_Kawaii v2 - the whole world is repainted, not tinted.
# Every opaque surface gets a clean pastel colour chosen from its own base colour (dark -> rose, mid -> pink, light -> milk,
# greens -> mint, blues -> baby blue, yellows -> butter, blood -> strawberry syrup), with tiles on floors, stripes and hearts on
# walls, stars on ceilings, soft "daylight" instead of the real lighting, white trims on creases, a rose outline on
# silhouettes and a pastel sky. Custom stencil: 1 = characters (keep their own colours, brighter), 2 = the hero's arms,
# 3 = his weapon (candy pink and white).
import unreal
EA = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
res = {'errors': []}

HEART = """
float2 {p} = float2(abs({f}.x) * {s}, {f}.y * {s} + 0.56);
float {d};
if ({p}.y + {p}.x > 1.0) {{ float2 q_{d} = {p} - float2(0.25, 0.75); {d} = sqrt(dot(q_{d}, q_{d})) - 0.35355; }}
else {{ float2 a_{d} = {p} - float2(0.0, 1.0); float m_{d} = 0.5 * max({p}.x + {p}.y, 0.0); float2 b_{d} = {p} - float2(m_{d}, m_{d}); {d} = sqrt(min(dot(a_{d}, a_{d}), dot(b_{d}, b_{d}))) * sign({p}.x - {p}.y); }}
"""

CODE = """
float2 vuv = GetViewportUV(Parameters);
float2 suv = ViewportUVToSceneTextureUV(vuv, PPI_SceneDepth);
float3 c = SceneTextureLookup(ViewportUVToSceneTextureUV(vuv, PPI_PostProcessInput0), PPI_PostProcessInput0, false).rgb;
float depth = SceneTextureLookup(suv, PPI_SceneDepth, false).r;
float3 n = SceneTextureLookup(suv, PPI_WorldNormal, false).rgb;
float3 bc = SceneTextureLookup(suv, PPI_BaseColor, false).rgb;
float ao = SceneTextureLookup(suv, PPI_AmbientOcclusion, false).r;
float st = SceneTextureLookup(suv, PPI_CustomStencil, false).r;
// a marked mesh behind a wall still writes its stencil: it counts only where it is the visible surface
float cdp = SceneTextureLookup(suv, PPI_CustomDepth, false).r;
if (cdp > depth + 6.0) st = 0.0;
float3 Wl = float3(0.299, 0.587, 0.114);
float l = dot(c, Wl);
float bl = dot(bc, Wl);
float mx = max(bc.r, max(bc.g, bc.b));
float mn = min(bc.r, min(bc.g, bc.b));
float sat = (mx - mn) / max(mx, 0.001);
float3 pink = float3(1.00, 0.74, 0.86);
float3 rose = float3(0.98, 0.56, 0.75);
float3 milk = float3(1.00, 0.96, 0.975);
float3 mint = float3(0.68, 0.93, 0.80);
float3 baby = float3(0.72, 0.86, 1.00);
float3 butter = float3(1.00, 0.93, 0.70);
float3 hot = float3(1.00, 0.27, 0.56);
float3 pal = lerp(rose, pink, smoothstep(0.02, 0.14, bl));
pal = lerp(pal, milk, smoothstep(0.26, 0.60, bl));
float k = smoothstep(0.16, 0.42, sat);
float isG = saturate((bc.g - max(bc.r, bc.b)) / max(mx, 0.001) * 4.0);
float isB = saturate((bc.b - max(bc.r, bc.g)) / max(mx, 0.001) * 4.0);
float isY = saturate((min(bc.r, bc.g) - bc.b) / max(mx, 0.001) * 2.2 - abs(bc.r - bc.g) / max(mx, 0.001) * 3.0);
pal = lerp(pal, mint, isG * k);
pal = lerp(pal, baby, isB * k);
pal = lerp(pal, butter, isY * k * 0.85);
// blood is far redder than any wood or brick: green and blue under a fifth of red
float blood = smoothstep(0.80, 0.92, sat) * smoothstep(0.24, 0.14, bc.g / max(bc.r, 0.001)) * smoothstep(0.26, 0.16, bc.b / max(bc.r, 0.001)) * smoothstep(0.012, 0.045, bc.r);
// warm woods and bricks: a deeper strawberry-milk, so furniture and doors stand out from the walls
float warm = saturate((bc.r - bc.g) / max(mx, 0.001) * 2.5) * smoothstep(0.30, 0.60, sat) * (1.0 - blood);
pal = lerp(pal, float3(0.97, 0.50, 0.70), warm * 0.75);
// print in world space
float3 an = abs(n);
float3 wp = WP;
float nearK = smoothstep(60.0, 140.0, depth);
float farK = 1.0 - smoothstep(3500.0, 9000.0, depth);
float prn = nearK * farK;
if (an.z > 0.62 && n.z > 0.0)
{
    float2 tu = wp.xy / 55.0;
    float2 tc = floor(tu);
    float chk = fmod(abs(tc.x + tc.y), 2.0);
    pal = lerp(pal, lerp(pal, milk, 0.55), chk * prn);
    float2 fg = abs(frac(tu) - 0.5);
    pal = lerp(pal, milk, smoothstep(0.482, 0.497, max(fg.x, fg.y)) * 0.6 * prn);
}
else if (an.z > 0.62)
{
    float2 su = wp.xy / 60.0;
    float2 sc = floor(su);
    float2 sf = frac(su) - 0.5;
    float shh = frac(sin(dot(sc, float2(41.3, 17.7))) * 9281.37);
    float star = saturate(0.004 / (abs(sf.x) * abs(sf.y) + 0.002) - 0.25) * smoothstep(0.36, 0.10, length(sf)) * step(0.5, shh);
    pal = lerp(pal, butter, star * prn);
}
else
{
    float2 wu = an.x > an.y ? wp.yz : wp.xz;
    float stripe = step(0.5, frac(wu.x / 44.0));
    pal = lerp(pal, lerp(pal, milk, 0.40), stripe * prn);
    float2 hu = wu / 72.0;
    float2 hc = floor(hu);
    float2 hf = frac(hu) - 0.5;
    float hsh = frac(sin(dot(hc, float2(12.9898, 78.233))) * 43758.5453);
    %(heart_wall)s
    float heart = smoothstep(0.04, -0.04, hd) * step(0.62, hsh);
    pal = lerp(pal, lerp(hot, milk, step(0.86, hsh)), heart * 0.8 * prn);
}
pal = lerp(pal, hot, blood);
// soft daylight: only a hint of the real shading stays
float light = l / (bl * 0.8 + 0.06);
float shd = lerp(0.70, 1.0, smoothstep(0.10, 1.0, light)) * lerp(0.80, 1.0, ao);
float3 g = pal * shd;
g += blood * saturate(l - 0.30) * 0.55;
// white trims on creases, a rose outline on silhouettes
float2 o = TS * 1.25;
float3 n1 = SceneTextureLookup(suv + float2(o.x, 0.0), PPI_WorldNormal, false).rgb;
float3 n2 = SceneTextureLookup(suv + float2(0.0, o.y), PPI_WorldNormal, false).rgb;
float d1 = SceneTextureLookup(suv + float2(o.x, 0.0), PPI_SceneDepth, false).r;
float d2 = SceneTextureLookup(suv + float2(0.0, o.y), PPI_SceneDepth, false).r;
float crease = smoothstep(0.10, 0.45, max(1.0 - dot(n, n1), 1.0 - dot(n, n2)));
float sil = smoothstep(0.03, 0.09, max(abs(d1 - depth), abs(d2 - depth)) / max(depth, 1.0));
float3 outline = float3(0.86, 0.38, 0.60);
g = lerp(g, milk, crease * (1.0 - sil) * 0.7 * farK);
g = lerp(g, outline, sil * 0.75);
// pastel sky with a few clouds
float skyK = smoothstep(40000.0, 90000.0, depth);
float3 dir = normalize(wp - CP);
float3 sk = lerp(float3(1.00, 0.82, 0.91), float3(0.72, 0.87, 1.00), saturate(dir.z * 1.6 + 0.25));
float2 cu = dir.xy / (abs(dir.z) + 0.35) * 1.7 + float2(T * 0.006, 0.0);
float2 ci = floor(cu);
float2 cf = frac(cu);
cf = cf * cf * (3.0 - 2.0 * cf);
float c00 = frac(sin(dot(ci, float2(127.1, 311.7))) * 43758.5453);
float c10 = frac(sin(dot(ci + float2(1.0, 0.0), float2(127.1, 311.7))) * 43758.5453);
float c01 = frac(sin(dot(ci + float2(0.0, 1.0), float2(127.1, 311.7))) * 43758.5453);
float c11 = frac(sin(dot(ci + float2(1.0, 1.0), float2(127.1, 311.7))) * 43758.5453);
float cn = lerp(lerp(c00, c10, cf.x), lerp(c01, c11, cf.x), cf.y);
sk = lerp(sk, float3(1.0, 1.0, 1.0), smoothstep(0.55, 0.80, cn) * saturate(dir.z * 3.0 + 0.2) * 0.85);
g = lerp(g, sk, skyK);
// characters keep their own colours (brighter, sweeter); the hero's arms a little; his weapon turns candy
if (st > 0.5 && st < 1.5)
{
    float3 cc = pow(saturate(c), 0.62) * 1.12;
    cc = lerp(cc, pink * (0.55 + 0.6 * dot(cc, Wl)), 0.22);
    g = lerp(cc, outline, sil * 0.6);
}
else if (st > 1.5 && st < 2.5)
{
    float3 hc2 = pow(saturate(c), 0.70) * 1.15;
    g = lerp(hc2, hc2 * float3(1.0, 0.86, 0.92), 0.6);
}
else if (st > 2.5)
{
    float wl = dot(pow(saturate(c), 0.60), Wl);
    float3 wc = lerp(hot, milk, smoothstep(0.22, 0.60, wl));
    g = wc * (0.72 + 0.40 * wl);
}
// hearts floating up the screen
float2 hg = float2(vuv.x * 7.0, vuv.y * 4.0 + T * 0.33);
float2 hgc = floor(hg);
float hh = frac(sin(dot(hgc, float2(27.1, 61.7))) * 4375.85);
float2 hgf = frac(hg) - 0.5;
hgf.x -= (hh - 0.5) * 0.5 + 0.07 * sin(T * 1.7 + hh * 20.0);
float2 ff = float2(hgf.x, -hgf.y);
%(heart_screen)s
float fh = smoothstep(0.06, -0.06, fd) * step(0.78, hh);
g = lerp(g, float3(1.0, 0.42, 0.68), fh * 0.55);
// twinkles
float2 sg = vuv * float2(19.0, 10.7);
float2 sgc = floor(sg);
float sh2 = frac(sin(dot(sgc, float2(41.3, 17.7))) * 9281.37);
float2 sd = frac(sg) - 0.5 - (float2(frac(sh2 * 7.1), frac(sh2 * 13.7)) - 0.5) * 0.6;
float tw = saturate(sin(T * (2.0 + sh2 * 3.0) + sh2 * 40.0) * 2.5 - 1.6);
float spark = saturate(0.0016 / (abs(sd.x) * abs(sd.y) + 0.0009) - 0.2) * smoothstep(0.24, 0.02, length(sd)) * tw * step(0.6, sh2);
g += spark * float3(1.0, 0.92, 1.0);
// soft pink vignette
float2 dv = vuv - 0.5;
g = lerp(g, float3(1.0, 0.60, 0.82), saturate(dot(dv, dv) * 1.4 - 0.16) * 0.45);
return saturate(g);
""" % {'heart_wall': HEART.format(p='hp', f='hf', s='2.5', d='hd'), 'heart_screen': HEART.format(p='fp', f='ff', s='5.6', d='fd').replace('+ 0.56', '+ 0.5')}

BASE = '/Game/Dvor2007/PostProcess'; NAME = 'M_PP_Kawaii'
p = BASE + '/' + NAME
if EA.does_asset_exist(p): EA.delete_asset(p)
m = AT.create_asset(NAME, BASE, unreal.Material, unreal.MaterialFactoryNew())
m.set_editor_property('material_domain', unreal.MaterialDomain.MD_POST_PROCESS)
m.set_editor_property('blendable_location', unreal.BlendableLocation.BL_SCENE_COLOR_AFTER_TONEMAPPING)
try: m.set_editor_property('blendable_priority', -10)     # under the player's screen look (F7/F8)
except Exception as e: res['errors'].append('priority %s' % e)
cu = MEL.create_material_expression(m, unreal.MaterialExpressionCustom, -300, 0)
cu.set_editor_property('code', CODE)
cu.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT3)
cu.set_editor_property('description', NAME)
ins = []
names = ['T', 'S', 'SD', 'WN', 'BC', 'AO', 'CS', 'CD', 'WP', 'CP', 'TS']
for n in names:
    ci = unreal.CustomInput(); ci.set_editor_property('input_name', n); ins.append(ci)
cu.set_editor_property('inputs', ins)
tm = MEL.create_material_expression(m, unreal.MaterialExpressionTime, -700, -150)
if not MEL.connect_material_expressions(tm, '', cu, 'T'): res['errors'].append('T')
y = 0
ST = unreal.SceneTextureId
for n, sid in (('S', ST.PPI_POST_PROCESS_INPUT0), ('SD', ST.PPI_SCENE_DEPTH), ('WN', ST.PPI_WORLD_NORMAL), ('BC', ST.PPI_BASE_COLOR),
               ('AO', ST.PPI_AMBIENT_OCCLUSION), ('CS', ST.PPI_CUSTOM_STENCIL), ('CD', ST.PPI_CUSTOM_DEPTH)):
    st = MEL.create_material_expression(m, unreal.MaterialExpressionSceneTexture, -700, y)
    st.set_editor_property('scene_texture_id', sid)
    if not MEL.connect_material_expressions(st, 'Color', cu, n): res['errors'].append(n)
    y += 160
wpn = MEL.create_material_expression(m, unreal.MaterialExpressionWorldPosition, -700, y)
if not MEL.connect_material_expressions(wpn, '', cu, 'WP'): res['errors'].append('WP')
cpn = MEL.create_material_expression(m, unreal.MaterialExpressionCameraPositionWS, -700, y + 160)
if not MEL.connect_material_expressions(cpn, '', cu, 'CP'): res['errors'].append('CP')
tsn = MEL.create_material_expression(m, unreal.MaterialExpressionSceneTexelSize, -700, y + 320)
if not MEL.connect_material_expressions(tsn, '', cu, 'TS'): res['errors'].append('TS')
if not MEL.connect_material_property(cu, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR): res['errors'].append('emissive')
MEL.recompile_material(m); EA.save_loaded_asset(m, False)
print('S36_KAWAII', res)
result = res
