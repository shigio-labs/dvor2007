# Stage 38 (editor python: MCP or the commandlet): the material of the rope - a braided clothes line.
#   /Game/Dvor2007/Prologue38/M_S38_Rope
# Procedural (no textures): two families of strands woven at 45 degrees, four of each round the cord, one of them a blue
# tracer thread; the height of the weave shades the grooves and makes the normal. UV: U round the rope 0..1, V along it in
# circumferences (see FDvorRopeMesh::AddTube).
import unreal
EA = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
res = {'errors': []}
DST = '/Game/Dvor2007/Prologue38'
NAME = 'M_S38_Rope'

if not EA.does_directory_exist(DST):
    EA.make_directory(DST)
path = DST + '/' + NAME
m = EA.load_asset(path) if EA.does_asset_exist(path) else None
if m is None:
    m = AT.create_asset(NAME, DST, unreal.Material, unreal.MaterialFactoryNew())
else:
    MEL.delete_all_material_expressions(m)


def E(cls, x, y, **props):
    e = MEL.create_material_expression(m, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


def link(a, ao, b, bi):
    if not MEL.connect_material_expressions(a, ao, b, bi):
        res['errors'].append('link %s.%s->%s.%s' % (a.get_class().get_name(), ao, b.get_class().get_name(), bi))


def custom(code, out, inputs, x, y):
    cu = E(unreal.MaterialExpressionCustom, x, y)
    cu.set_editor_property('code', code)
    cu.set_editor_property('output_type', out)
    ins = []
    for n in inputs:
        ci = unreal.CustomInput(); ci.set_editor_property('input_name', n); ins.append(ci)
    cu.set_editor_property('inputs', ins)
    return cu


WEAVE = """
struct FWeave
{
 // x = height of the weave 0..1, y = 1 on a strand of the first family, z = number of that strand, w = how deep in a groove
 float4 At(float2 UV)
 {
  float2 p = UV * 8.0;
  float a = (p.x + p.y) * 0.5, b = (p.x - p.y) * 0.5;
  float fa = frac(a), fb = frac(b), ca = floor(a), cb = floor(b);
  float over = fmod(abs(ca + cb), 2.0);
  float ha = sqrt(saturate(1.0 - abs(fa * 2.0 - 1.0)));
  float hb = sqrt(saturate(1.0 - abs(fb * 2.0 - 1.0)));
  // the strand on top arches over the cell, the one under it sags in the middle
  float topA = ha * (0.55 + 0.45 * sin(3.14159 * fb)), lowA = ha * (0.5 - 0.18 * sin(3.14159 * fb));
  float topB = hb * (0.55 + 0.45 * sin(3.14159 * fa)), lowB = hb * (0.5 - 0.18 * sin(3.14159 * fa));
  float hA = lerp(lowA, topA, over), hB = lerp(topB, lowB, over);
  float h = max(hA, hB);
  float isA = step(hB, hA);
  return float4(h, isA, lerp(cb, ca, isA), 1.0 - smoothstep(0.0, 0.45, h));
 }
};
FWeave W;
"""

uv = E(unreal.MaterialExpressionTextureCoordinate, -1100, 0)

COLOUR = WEAVE + """
float4 w = W.At(UV);
// fibres: fine streaks along the rope, and a slow change of how dirty the cord is
float f1 = frac(sin(dot(floor(float2(UV.x * 96.0, UV.y * 7.0)), float2(12.9898, 78.233))) * 43758.5453);
float f2 = 0.5 + 0.5 * sin(UV.y * 0.9 + sin(UV.y * 0.31) * 2.0);
float3 cord = lerp(float3(0.50, 0.47, 0.40), float3(0.66, 0.64, 0.58), f1 * 0.5 + f2 * 0.5);
// one strand of the first family is the blue tracer thread
float tracer = w.y * step(fmod(abs(w.z), 4.0), 0.5);
cord = lerp(cord, float3(0.07, 0.16, 0.42), tracer * 0.9);
float shade = lerp(0.30, 1.0, smoothstep(0.05, 0.75, w.x));
return float4(cord * shade, 0.92 - 0.14 * w.x);
"""
col = custom(COLOUR, unreal.CustomMaterialOutputType.CMOT_FLOAT4, ['UV'], -700, 0)
link(uv, '', col, 'UV')
rgb = E(unreal.MaterialExpressionComponentMask, -350, -40, r=True, g=True, b=True, a=False); link(col, '', rgb, '')
rough = E(unreal.MaterialExpressionComponentMask, -350, 100, r=False, g=False, b=False, a=True); link(col, '', rough, '')

NORMAL = WEAVE + """
float e = 0.012;
float h0 = W.At(UV).x, hu = W.At(UV + float2(e, 0.0)).x, hv = W.At(UV + float2(0.0, e)).x;
float k = 0.055;
return normalize(float3(-(hu - h0) / e * k, -(hv - h0) / e * k, 1.0));
"""
nrm = custom(NORMAL, unreal.CustomMaterialOutputType.CMOT_FLOAT3, ['UV'], -700, 300)
link(uv, '', nrm, 'UV')

for e, pr in ((rgb, unreal.MaterialProperty.MP_BASE_COLOR), (rough, unreal.MaterialProperty.MP_ROUGHNESS), (nrm, unreal.MaterialProperty.MP_NORMAL)):
    if not MEL.connect_material_property(e, '', pr):
        res['errors'].append('property %s' % pr)
spec = E(unreal.MaterialExpressionConstant, -350, 200, r=0.25)
if not MEL.connect_material_property(spec, '', unreal.MaterialProperty.MP_SPECULAR):
    res['errors'].append('specular')
MEL.recompile_material(m)
res['saved'] = EA.save_loaded_asset(m, False)
res['expressions'] = MEL.get_num_material_expressions(m)
print('S38_ROPE_MAT', res)
result = res
