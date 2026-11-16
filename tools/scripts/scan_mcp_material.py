# Scan trial (editor python through MCP): the material for scanned surfaces and its instances.
#   /Game/Dvor2007/Scans/M_Dvor_Scan            master
#   /Game/Dvor2007/Scans/MI_Scan_<Name>         one instance per kind of surface (see INST below)
#
# Why a material of its own instead of M_Dvor_Surface: the levels are built of stretched engine cubes, so the old master
# needs one instance per wall size (the "Tiling" numbers in its name). This one lays the picture by WORLD position: a scan
# is 2 x 2 m everywhere, on any wall or floor, with no per-surface numbers. It also
#   - uses the scan's ambient occlusion and height (water collects in the low places first when it rains),
#   - blends a three-four times larger copy of the same picture in at a distance and lays a soft cloud over metres, so a
#     yard-sized surface does not read as a grid of 2 m tiles,
#   - keeps the rain response of the old master (MPC_Dvor_Weather.Wetness),
#   - rain pass (2026-11-16): flat wet ground mirrors the fog at a low angle (MirrorAmount x MPC FogMirror, set by the look
#     at run time), and where WaterSheets > 0 shallow sheets of water stand in its low places: mirror-smooth, metres
#     across, with the rings of the drops on them (RainRipples).
# The normal goes out in world space (the tangent frame is built from the projection axes, not from the cube's own UVs).
# Idempotent: assets are created once and then rebuilt in place (never deleted).
import json
import unreal

EA = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
DST = '/Game/Dvor2007/Scans'
res = {'errors': [], 'instances': {}}


def tex(key, kind):
    t = unreal.load_asset('%s/%s/T_Scan_%s_%s' % (DST, key, key, kind))
    if t is None:
        res['errors'].append('no texture %s %s' % (key, kind))
    return t


mpc = None
AR = unreal.AssetRegistryHelpers.get_asset_registry()
for a in AR.get_assets_by_class(unreal.TopLevelAssetPath('/Script/Engine', 'MaterialParameterCollection')):
    if str(a.asset_name) == 'MPC_Dvor_Weather':
        mpc = a.get_asset()
        res['mpc'] = str(a.package_name)
if mpc is None:
    res['errors'].append('MPC_Dvor_Weather not found')

path = DST + '/M_Dvor_Scan'
m = EA.load_asset(path) if EA.does_asset_exist(path) else None
if m is None:
    m = AT.create_asset('M_Dvor_Scan', DST, unreal.Material, unreal.MaterialFactoryNew())
else:
    MEL.delete_all_material_expressions(m)
m.set_editor_property('tangent_space_normal', False)
m.set_editor_property('used_with_instanced_static_meshes', True)
m.set_editor_property('used_with_nanite', True)


def E(cls, x, y, **props):
    e = MEL.create_material_expression(m, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


def link(a, ao, b, bi):
    if not MEL.connect_material_expressions(a, ao, b, bi):
        res['errors'].append('link %s.%s->%s' % (a.get_name(), ao, bi))


ST = unreal.MaterialSamplerType
CODE = r"""
// which pair of world axes the picture is laid along: floors and ceilings X,Y; walls the horizontal axis and "down"
float3 an = abs(N);
float3 Ta, Ba;
if (an.z >= an.x && an.z >= an.y) { Ta = float3(1,0,0); Ba = float3(0,1,0); }
else if (an.x >= an.y)            { Ta = float3(0,1,0); Ba = float3(0,0,-1); }
else                              { Ta = float3(1,0,0); Ba = float3(0,0,-1); }
if (Rot > 0.5) { float3 t0 = Ta; Ta = Ba; Ba = -t0; }
float inv = 1.0 / max(Tile, 1.0);
float2 p = float2(dot(WP, Ta), dot(WP, Ba)) + Off.xy;
float3 dpx = ddx(WP);
float3 dpy = ddy(WP);
float2 gx = float2(dot(dpx, Ta), dot(dpx, Ba)) * inv;
float2 gy = float2(dot(dpy, Ta), dot(dpy, Ba)) * inv;
float2 uv = p * inv;
float3 T = normalize(Ta - N * dot(Ta, N));
float3 B = normalize(Ba - N * dot(Ba, N));
// a cheap depth illusion from the scan's height (off when HeightCm is 0)
if (HeightCm > 0.0)
{
    float h0 = Texture2DSampleGrad(TexORD, TexORDSampler, uv, gx, gy).b;
    float3 vt = float3(dot(V, T), dot(V, B), max(dot(V, N), 0.3));
    uv += (h0 - 0.5) * HeightCm * inv * vt.xy / vt.z;
}
float3 d = Texture2DSampleGrad(TexD, TexDSampler, uv, gx, gy).rgb;
float3 ord = Texture2DSampleGrad(TexORD, TexORDSampler, uv, gx, gy).rgb;
float2 nxy = Texture2DSampleGrad(TexN, TexNSampler, uv, gx, gy).rg * 2.0 - 1.0;
// far away the same picture, several times larger, takes over part of the colour: the 2 m repeat stops showing
float f = saturate((Depth - FarStart) / max(FarRange, 1.0)) * FarAmt;
float2 uvf = uv * FarScale + float2(0.37, 0.61);
float3 df = Texture2DSampleGrad(TexD, TexDSampler, uvf, gx * FarScale, gy * FarScale).rgb;
d = lerp(d, df, f);
// soft clouds over several metres (two sizes), brighter and darker patches
float2 mp = float2(p.x * 0.8 - p.y * 0.6, p.x * 0.6 + p.y * 0.8) / max(MacroCm, 1.0);
float m1 = Texture2DSampleLevel(TexM, TexMSampler, mp, 0).r;
float m2 = Texture2DSampleLevel(TexM, TexMSampler, mp * 0.27 + float2(0.5, 0.25), 0).r;
float mm = m1 + m2 - 1.0;
d *= 1.0 + mm * MacroAmt;
float ao = ord.r;
d *= lerp(1.0, ao, AOColor);
float lum = dot(d, float3(0.3, 0.59, 0.11));
d = lerp(float3(lum, lum, lum), d, Sat) * Tint.rgb;
float r = lerp(RoughMin, RoughMax, ord.g);
// rain: the low places of the scan get wet first
float wet = saturate(Wetness * WetResp * lerp(1.0, 2.0 * (1.0 - ord.b), WetByH));
// rain pass (2026-11-16): sheets of water. A slow cloud a few metres across says where water stands on flat wet ground;
// the scan's own height breaks its edge up, so a sheet ends in the grain of the asphalt and not in a drawn line
float flatw = saturate((N.z - 0.92) * 12.0) * saturate(Wetness * WetResp * 1.5);
float sheet = 0.0;
if (Sheets > 0.001 && flatw > 0.001)
{
    float cloud = m1 * 0.55 + m2 * 0.45 + (0.5 - ord.b) * 0.22;
    sheet = saturate((cloud - (0.70 - 0.20 * Sheets)) * 10.0) * flatw * PuddleAmt;
}
d *= lerp(1.0, WetDarken, wet) * lerp(1.0, 0.55, sheet);
r = lerp(lerp(r, WetRough, wet), 0.03, sheet);
float nzs = sqrt(saturate(1.0 - dot(nxy, nxy)));
float3 nt = normalize(float3(nxy * NStr * (1.0 - 0.6 * wet) * (1.0 - 0.5 * f) * (1.0 - sheet), max(nzs, 0.05)));
float3 nw = normalize(nt.x * T + nt.y * B + nt.z * N);
// the rings of the drops on the sheets, and the fog a wet surface mirrors at a low angle (Lumen reflections do not see
// fog; MPC FogMirror is set by the look and is black when the look is off)
float3 emis = float3(0.0, 0.0, 0.0);
if (flatw > 0.02)
{
    float nearw = saturate((2600.0 - Depth) / 800.0);
    if (Rain * RainRip * nearw * sheet > 0.001)
    {
        float2 P = WP.xy;
        float2 acc = float2(0.0, 0.0);
        for (int L = 0; L < 2; L++)
        {
            float cell = (L == 0) ? 19.0 : 31.0;
            float life = (L == 0) ? 0.75 : 1.1;
            float2 q = P / cell + ((L == 0) ? float2(0.0, 0.0) : float2(13.7, 5.3));
            float2 id = floor(q);
            float2 fq = q - id;
            for (int j = -1; j <= 1; j++)
            {
                for (int i = -1; i <= 1; i++)
                {
                    float2 c = id + float2(i, j);
                    float h0 = frac(sin(dot(c, float2(419.2, 371.9))) * 43758.5453);
                    float tt = RainT / life + h0;
                    float nn = floor(tt);
                    float a = tt - nn;
                    float3 h = frac(sin(float3(dot(c + nn * 0.37, float2(127.1, 311.7)), dot(c - nn * 0.71, float2(269.5, 183.3)), dot(c + nn * 1.13, float2(93.989, 67.345)))) * 24634.6345);
                    float on = step(h.z, Rain * 1.9);
                    float2 dd = (fq - (float2(i, j) + 0.15 + 0.7 * h.xy)) * cell;
                    float rr = length(dd);
                    float R = 1.5 + ((L == 0) ? 11.0 : 17.0) * a;
                    float w = 1.0 + 1.6 * a;
                    float x = (rr - R) / w;
                    acc += (dd / max(rr, 0.01)) * (-x * exp(-x * x) * 2.33) * (1.0 - a) * (1.0 - a) * on;
                }
            }
        }
        nw = normalize(nw + float3(-acc * 0.45 * RainRip * sheet * nearw, 0.0));
    }
    float NoV = saturate(dot(nw, normalize(V)));
    float F = 0.02 + 0.98 * pow(1.0 - NoV, 5.0);
    emis = FogMirror.rgb * F * lerp(flatw * Mirror * saturate(1.0 - r * 2.0), 1.0, sheet);
}
Nrm = nw;
Emis = emis;
Rough = saturate(r);
AO = ao;
return d;
"""

wp = E(unreal.MaterialExpressionWorldPosition, -1500, -300)
vn = E(unreal.MaterialExpressionVertexNormalWS, -1500, -200)
cv = E(unreal.MaterialExpressionCameraVectorWS, -1500, -100)
pd = E(unreal.MaterialExpressionPixelDepth, -1500, 0)
ins = [('WP', wp), ('N', vn), ('V', cv), ('Depth', pd)]
y = 100
for name, key, kind, st in (('TexD', 'Plaster', 'D', ST.SAMPLERTYPE_COLOR), ('TexN', 'Plaster', 'N', ST.SAMPLERTYPE_NORMAL), ('TexORD', 'Plaster', 'ORD', ST.SAMPLERTYPE_MASKS)):
    ins.append((name, E(unreal.MaterialExpressionTextureObjectParameter, -1500, y, parameter_name=name, texture=tex(key, kind), sampler_type=st)))
    y += 150
macro = unreal.load_asset(DST + '/T_Scan_Macro')
ins.append(('TexM', E(unreal.MaterialExpressionTextureObjectParameter, -1500, y, parameter_name='TexM', texture=macro, sampler_type=ST.SAMPLERTYPE_LINEAR_GRAYSCALE)))
y += 150
# name in the code, parameter name, default
SCALARS = [('Tile', 'TileCm', 200.0), ('Rot', 'Rot90', 0.0), ('HeightCm', 'HeightCm', 0.0), ('NStr', 'NormalStrength', 1.0), ('AOColor', 'AOColor', 0.5),
           ('Sat', 'Saturation', 1.0), ('RoughMin', 'RoughMin', 0.0), ('RoughMax', 'RoughMax', 1.0), ('MacroAmt', 'MacroAmount', 0.15), ('MacroCm', 'MacroCm', 700.0),
           ('FarStart', 'FarStart', 600.0), ('FarRange', 'FarRange', 1500.0), ('FarAmt', 'FarAmount', 0.5), ('FarScale', 'FarScale', 0.23),
           ('WetResp', 'WetResponse', 0.0), ('WetDarken', 'WetDarken', 0.6), ('WetRough', 'WetRoughness', 0.08), ('WetByH', 'WetByHeight', 0.5)]
for code_name, pname, default in SCALARS:
    ins.append((code_name, E(unreal.MaterialExpressionScalarParameter, -1100, y, parameter_name=pname, default_value=default)))
    y += 90
ins.append(('Tint', E(unreal.MaterialExpressionVectorParameter, -1100, y, parameter_name='Tint', default_value=unreal.LinearColor(1, 1, 1, 1))))
y += 200
ins.append(('Off', E(unreal.MaterialExpressionVectorParameter, -1100, y, parameter_name='OffsetCm', default_value=unreal.LinearColor(0, 0, 0, 0))))
y += 200
if mpc is not None:
    wet = E(unreal.MaterialExpressionCollectionParameter, -1100, y)
    wet.set_editor_property('collection', mpc)
    wet.set_editor_property('parameter_name', 'Wetness')
else:
    wet = E(unreal.MaterialExpressionConstant, -1100, y, r=0.0)
ins.append(('Wetness', wet))
ins.append(('RainT', E(unreal.MaterialExpressionTime, -1100, y + 100)))
for cn, pn, yy in (('Rain', 'RainIntensity', 200), ('FogMirror', 'FogMirror', 300)):
    if mpc is not None:
        ce = E(unreal.MaterialExpressionCollectionParameter, -1100, y + yy)
        ce.set_editor_property('collection', mpc)
        ce.set_editor_property('parameter_name', pn)
    else:
        ce = E(unreal.MaterialExpressionConstant, -1100, y + yy, r=0.0)
    ins.append((cn, ce))
ins.append(('RainRip', E(unreal.MaterialExpressionScalarParameter, -1100, y + 400, parameter_name='RainRipples', default_value=1.0)))
ins.append(('Mirror', E(unreal.MaterialExpressionScalarParameter, -1100, y + 490, parameter_name='MirrorAmount', default_value=0.6)))
ins.append(('Sheets', E(unreal.MaterialExpressionScalarParameter, -1100, y + 580, parameter_name='WaterSheets', default_value=0.0)))
if mpc is not None:
    pa = E(unreal.MaterialExpressionCollectionParameter, -1100, y + 670)
    pa.set_editor_property('collection', mpc)
    pa.set_editor_property('parameter_name', 'PuddleAmount')
else:
    pa = E(unreal.MaterialExpressionConstant, -1100, y + 670, r=1.0)
ins.append(('PuddleAmt', pa))

cu = E(unreal.MaterialExpressionCustom, -500, 0)
cu.set_editor_property('code', CODE)
cu.set_editor_property('description', 'DvorScan')
cu.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT3)
arr = []
for n, _ in ins:
    ci = unreal.CustomInput()
    ci.set_editor_property('input_name', n)
    arr.append(ci)
cu.set_editor_property('inputs', arr)
outs = []
for n, t in (('Rough', unreal.CustomMaterialOutputType.CMOT_FLOAT1), ('Nrm', unreal.CustomMaterialOutputType.CMOT_FLOAT3), ('AO', unreal.CustomMaterialOutputType.CMOT_FLOAT1),
             ('Emis', unreal.CustomMaterialOutputType.CMOT_FLOAT3)):
    co = unreal.CustomOutput()
    co.set_editor_property('output_name', n)
    co.set_editor_property('output_type', t)
    outs.append(co)
cu.set_editor_property('additional_outputs', outs)
for n, e in ins:
    link(e, '', cu, n)
P = unreal.MaterialProperty
for out_name, prop in (('', P.MP_BASE_COLOR), ('Rough', P.MP_ROUGHNESS), ('Nrm', P.MP_NORMAL), ('AO', P.MP_AMBIENT_OCCLUSION), ('Emis', P.MP_EMISSIVE_COLOR)):
    if not MEL.connect_material_property(cu, out_name, prop):
        res['errors'].append('property ' + str(prop))
spec = E(unreal.MaterialExpressionScalarParameter, -500, 500, parameter_name='Specular', default_value=0.5)
if not MEL.connect_material_property(spec, '', P.MP_SPECULAR):
    res['errors'].append('specular')
MEL.recompile_material(m)
res['saved'] = EA.save_loaded_asset(m, False)
res['expressions'] = MEL.get_num_material_expressions(m)

# what the old surfaces use, to start from the same colours
old = {}
for nm in ('MI_Col_S7_DadoBlue', 'MI_Col_S7_DadoStripe', 'MI_Surf_asphalt_wet_94x82', 'MI_S7_Whitewash_2p5x4p75'):
    for a in AR.get_assets_by_package_name('/Game/Dvor2007/Materials/Instances/' + nm):
        mi = a.get_asset()
        old[nm] = {'sc': {str(s.parameter_info.name): round(s.parameter_value, 3) for s in mi.scalar_parameter_values},
                   'vec': {str(v.parameter_info.name): [round(v.parameter_value.r, 3), round(v.parameter_value.g, 3), round(v.parameter_value.b, 3)] for v in mi.vector_parameter_values}}
res['old'] = old

# the instances live in their own file, so colours and sizes can be changed without rebuilding the master
exec(compile(open(r'D:\dvor2007_work\scripts\scan_mcp_instances.py', encoding='utf-8').read(), 'scan_mcp_instances.py', 'exec'))
res['instances'] = ires['instances']
res['errors'] += ires['errors']
print('SCAN_MATERIAL', json.dumps(res))
result = res
