# Stage 35: assets of the craft beer «НЯ!» world flip.
#   /Game/Dvor2007/PostProcess/M_PP_Kawaii      - pastel pink grade + world-space print (hearts / dots / sparkles on every
#       surface, from scene depth + normals), floating hearts, twinkles, pink vignette. Blended in by weight from C++.
#   /Game/Dvor2007/Props/Beer/T_BeerLabel_Nya   - the label wrap
#   /Game/Dvor2007/Audio/Kawaii/S_KawaiiLoop (looping), S_KawaiiStart, S_KawaiiEnd - original cute music
import unreal
EA = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
res = {'errors': []}

def imp(src, dest, name):
    t = unreal.AssetImportTask()
    t.filename = src; t.destination_path = dest; t.destination_name = name
    t.automated = True; t.replace_existing = True; t.save = True
    AT.import_asset_tasks([t])
    a = EA.load_asset(dest + '/' + name)
    if not a: res['errors'].append('import ' + name)
    return a

tex = imp('D:/dvor2007_work/gen/beer/T_BeerLabel_Nya.png', '/Game/Dvor2007/Props/Beer', 'T_BeerLabel_Nya')
if tex:
    tex.set_editor_property('srgb', True); EA.save_loaded_asset(tex, False)
snd = {}
for n in ('S_KawaiiLoop', 'S_KawaiiStart', 'S_KawaiiEnd'):
    a = imp('D:/dvor2007_work/gen/kawaii/%s.wav' % n, '/Game/Dvor2007/Audio/Kawaii', n)
    if a:
        if n == 'S_KawaiiLoop': a.set_editor_property('looping', True)
        EA.save_loaded_asset(a, False); snd[n] = round(a.get_editor_property('duration'), 2)
res['sounds'] = snd

PPI = 'PPI_PostProcessInput0'
def L(uv): return 'SceneTextureLookup(ViewportUVToSceneTextureUV(%s, %s), %s, false).rgb' % (uv, PPI, PPI)
CODE = """
float2 vuv = GetViewportUV(Parameters);
float3 c = %s;
float depth = SceneTextureLookup(ViewportUVToSceneTextureUV(vuv, PPI_SceneDepth), PPI_SceneDepth, false).r;
float3 n = SceneTextureLookup(ViewportUVToSceneTextureUV(vuv, PPI_WorldNormal), PPI_WorldNormal, false).rgb;
float3 Wl = float3(0.299, 0.587, 0.114);
float l = dot(c, Wl);
// pastel grade: shadows turn rose, lights turn milk-pink, a little of the real colour stays as a tint
float l2 = saturate(pow(max(l, 0.0001), 0.66) * 1.22);          // lift the dark room: the pink world is bright and soft
float3 rose = float3(1.0, 0.52, 0.76), milk = float3(1.0, 0.95, 0.98);
float3 g = lerp(rose * (0.40 + l2 * 0.80), milk, saturate(l2 * 1.35 - 0.22));
g = lerp(g, c * float3(1.15, 0.95, 1.06) + float3(0.14, 0.05, 0.10), 0.30);
// print on the world: 64 cm cells, hearts on one colour of the checker, dots / sparkles on the other
float3 an = abs(n);
float3 wp = WP;
float2 uv = an.z > 0.62 ? wp.xy : (an.x > an.y ? wp.yz : wp.xz);
uv = uv / 64.0;
float2 cell = floor(uv);
float2 f = frac(uv) - 0.5;
float hsh = frac(sin(dot(cell, float2(12.9898, 78.233))) * 43758.5453);
float chk = fmod(abs(cell.x + cell.y), 2.0);
float2 hp = float2(abs(f.x) * 2.5, f.y * 2.5 + 0.56);
float hd;
if (hp.y + hp.x > 1.0) { float2 q = hp - float2(0.25, 0.75); hd = sqrt(dot(q, q)) - 0.35355; }
else { float2 q1 = hp - float2(0.0, 1.0); float m = 0.5 * max(hp.x + hp.y, 0.0); float2 q2 = hp - float2(m, m); hd = sqrt(min(dot(q1, q1), dot(q2, q2))) * sign(hp.x - hp.y); }
float heart = smoothstep(0.04, -0.04, hd) * step(0.22, hsh);
float dotp = smoothstep(0.17, 0.13, length(f)) * step(hsh, 0.6);
float star = saturate(0.004 / (abs(f.x) * abs(f.y) + 0.002) - 0.25) * smoothstep(0.36, 0.1, length(f)) * step(0.6, hsh);
float pat = chk < 0.5 ? heart : max(dotp, star);
float3 pc = chk < 0.5 ? float3(1.0, 0.34, 0.60) : float3(1.0, 1.0, 1.0);
float nearK = smoothstep(95.0, 170.0, depth);
float farK = 1.0 - smoothstep(2200.0, 5200.0, depth);
g = lerp(g, pc * (0.6 + 0.45 * l), pat * 0.5 * nearK * farK);
// hearts floating up the screen
float2 hg = float2(vuv.x * 7.0, vuv.y * 4.0 + T * 0.33);
float2 hc = floor(hg);
float hh = frac(sin(dot(hc, float2(27.1, 61.7))) * 4375.85);
float2 hf = frac(hg) - 0.5;
hf.x -= (hh - 0.5) * 0.5 + 0.07 * sin(T * 1.7 + hh * 20.0);
float2 fp = float2(abs(hf.x) * 5.6, -hf.y * 5.6 + 0.5);
float fd;
if (fp.y + fp.x > 1.0) { float2 q = fp - float2(0.25, 0.75); fd = sqrt(dot(q, q)) - 0.35355; }
else { float2 q1 = fp - float2(0.0, 1.0); float m = 0.5 * max(fp.x + fp.y, 0.0); float2 q2 = fp - float2(m, m); fd = sqrt(min(dot(q1, q1), dot(q2, q2))) * sign(fp.x - fp.y); }
float fh = smoothstep(0.06, -0.06, fd) * step(0.70, hh);
g = lerp(g, float3(1.0, 0.42, 0.68), fh * 0.62);
// twinkles
float2 sg = vuv * float2(19.0, 10.7);
float2 sc = floor(sg);
float sh = frac(sin(dot(sc, float2(41.3, 17.7))) * 9281.37);
float2 sd = frac(sg) - 0.5 - (float2(frac(sh * 7.1), frac(sh * 13.7)) - 0.5) * 0.6;
float tw = saturate(sin(T * (2.0 + sh * 3.0) + sh * 40.0) * 2.5 - 1.6);
float spark = saturate(0.0016 / (abs(sd.x) * abs(sd.y) + 0.0009) - 0.2) * smoothstep(0.24, 0.02, length(sd)) * tw * step(0.55, sh);
g += spark * float3(1.0, 0.92, 1.0);
// pink vignette
float2 d = vuv - 0.5;
g = lerp(g, float3(1.0, 0.56, 0.80), saturate(dot(d, d) * 1.5 - 0.14) * 0.6);
return saturate(g);
""" % L('vuv')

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
for n in ('T', 'S', 'SD', 'WN', 'WP'):
    ci = unreal.CustomInput(); ci.set_editor_property('input_name', n); ins.append(ci)
cu.set_editor_property('inputs', ins)
tm = MEL.create_material_expression(m, unreal.MaterialExpressionTime, -700, -150)
if not MEL.connect_material_expressions(tm, '', cu, 'T'): res['errors'].append('T')
y = 0
for n, sid in (('S', unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0), ('SD', unreal.SceneTextureId.PPI_SCENE_DEPTH), ('WN', unreal.SceneTextureId.PPI_WORLD_NORMAL)):
    st = MEL.create_material_expression(m, unreal.MaterialExpressionSceneTexture, -700, y)
    st.set_editor_property('scene_texture_id', sid)
    if not MEL.connect_material_expressions(st, 'Color', cu, n): res['errors'].append(n)
    y += 160
wpn = MEL.create_material_expression(m, unreal.MaterialExpressionWorldPosition, -700, y)
if not MEL.connect_material_expressions(wpn, '', cu, 'WP'): res['errors'].append('WP')
if not MEL.connect_material_property(cu, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR): res['errors'].append('emissive')
MEL.recompile_material(m); EA.save_loaded_asset(m, False)
st_ = MEL.get_statistics(m)
res['pp'] = [st_.num_pixel_shader_instructions, st_.num_samplers]
print('S35_KAWAII', res)
result = res
