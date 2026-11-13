# Stage 35: M_DvorBloodOverlay - translucent overlay material for blood that stays on meshes (fur, weapon, hands).
# Six blood spheres HitA..HitF (xyz = centre in pre-skinned local space, w = radius, mesh units) mask the stain, a 3D noise
# breaks the edge; "Blood" (0..1) raises coverage; "BloodTime" (world seconds of the last hit) dries the colour over DryTime.
import unreal
EA = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
PATH, NAME = '/Game/Dvor2007/FX/Blood', 'M_DvorBloodOverlay'
FULL = PATH + '/' + NAME
errors = []
if EA.does_asset_exist(FULL):
    EA.delete_asset(FULL)   # rebuild from scratch (no stale nodes)
m = AT.create_asset(NAME, PATH, unreal.Material, unreal.MaterialFactoryNew())
m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)
m.set_editor_property('translucency_lighting_mode', unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
for prop in ('used_with_skeletal_mesh', 'used_with_morph_targets'):
    try: m.set_editor_property(prop, True)
    except Exception as e: errors.append('usage %s: %s' % (prop, e))
try: m.set_editor_property('translucency_pass', unreal.MaterialTranslucencyPass.MTP_BEFORE_DOF)
except Exception as e: errors.append('pass: %s' % e)

def node(cls, x, y, **props):
    e = MEL.create_material_expression(m, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e
def link(a, ao, b, bi):
    if not MEL.connect_material_expressions(a, ao, b, bi):
        errors.append('link %s.%s -> %s.%s' % (a.get_class().get_name(), ao, b.get_class().get_name(), bi))
def scalar(name, v, x, y):
    return node(unreal.MaterialExpressionScalarParameter, x, y, parameter_name=name, default_value=v)
def vec(name, c, x, y):
    return node(unreal.MaterialExpressionVectorParameter, x, y, parameter_name=name, default_value=unreal.LinearColor(*c))
def op(cls, a, b, x, y, ao='', bo='', **props):
    e = node(cls, x, y, **props)
    link(a, ao, e, 'A')
    if b is not None: link(b, bo, e, 'B')
    return e
def one(cls, a, x, y, ao=''):
    e = node(cls, x, y); link(a, ao, e, ''); return e

X0 = -2200
pre = node(unreal.MaterialExpressionPreSkinnedPosition, X0, 0)
P = node(unreal.MaterialExpressionVertexInterpolator, X0 + 250, 0)
link(pre, '', P, '')
ns = scalar('NoiseScale', 0.25, X0 + 250, 200)
pn = op(unreal.MaterialExpressionMultiply, P, ns, X0 + 500, 150)
noise = node(unreal.MaterialExpressionNoise, X0 + 750, 150, noise_function=unreal.NoiseFunction.NOISEFUNCTION_SIMPLEX_TEX,
             levels=3, output_min=0.0, output_max=1.0, scale=1.0, quality=1)
link(pn, '', noise, '')

masks = []
for i, s in enumerate('ABCDEF'):
    y = -900 + i * 260
    h = vec('Hit' + s, (0, 0, 0, 0), X0 + 250, y)
    d = op(unreal.MaterialExpressionDistance, P, h, X0 + 550, y, bo='RGB')
    r = node(unreal.MaterialExpressionMax, X0 + 550, y + 110, const_b=0.0001)
    link(h, 'A', r, 'A')
    q = op(unreal.MaterialExpressionDivide, d, r, X0 + 800, y)
    om = one(unreal.MaterialExpressionOneMinus, q, X0 + 1000, y)
    masks.append(one(unreal.MaterialExpressionSaturate, om, X0 + 1180, y))
m01 = op(unreal.MaterialExpressionMax, masks[0], masks[1], X0 + 1400, -800)
m23 = op(unreal.MaterialExpressionMax, masks[2], masks[3], X0 + 1400, -400)
m45 = op(unreal.MaterialExpressionMax, masks[4], masks[5], X0 + 1400, 0)
ma = op(unreal.MaterialExpressionMax, m01, m23, X0 + 1600, -600)
M = op(unreal.MaterialExpressionMax, ma, m45, X0 + 1800, -300)

# v = M (0.55 + 0.6 N): stains only around the hit spheres (no speckles elsewhere);  th = 0.85 - 0.6 Blood;
# alpha = saturate((v - th) * 9) * OpacityMul
nn = node(unreal.MaterialExpressionMultiply, X0 + 2000, -150, const_b=0.6); link(noise, '', nn, 'A')
na = node(unreal.MaterialExpressionAdd, X0 + 2200, -150, const_b=0.55); link(nn, '', na, 'A')
v = op(unreal.MaterialExpressionMultiply, M, na, X0 + 2600, -250)
blood = scalar('Blood', 0.5, X0 + 2200, 100)
tb = node(unreal.MaterialExpressionMultiply, X0 + 2400, 100, const_b=-0.6); link(blood, '', tb, 'A')
th = node(unreal.MaterialExpressionAdd, X0 + 2600, 100, const_b=0.85); link(tb, '', th, 'A')
sub = op(unreal.MaterialExpressionSubtract, v, th, X0 + 2800, -100)
m9 = node(unreal.MaterialExpressionMultiply, X0 + 3000, -100, const_b=9.0); link(sub, '', m9, 'A')
sa = one(unreal.MaterialExpressionSaturate, m9, X0 + 3200, -100)
opm = scalar('OpacityMul', 0.95, X0 + 3200, 50)
alpha = op(unreal.MaterialExpressionMultiply, sa, opm, X0 + 3400, -100)

# drying: Fresh = saturate(1 - (Time - BloodTime) / DryTime)
tm = node(unreal.MaterialExpressionTime, X0 + 2200, 400)
bt = scalar('BloodTime', -1000.0, X0 + 2200, 520)
age = op(unreal.MaterialExpressionSubtract, tm, bt, X0 + 2400, 450)
dry = scalar('DryTime', 45.0, X0 + 2400, 600)
ad = op(unreal.MaterialExpressionDivide, age, dry, X0 + 2600, 500)
fr = one(unreal.MaterialExpressionOneMinus, ad, X0 + 2800, 500)
fresh = one(unreal.MaterialExpressionSaturate, fr, X0 + 3000, 500)

dark = vec('DarkColor', (0.035, 0.0015, 0.001, 1), X0 + 3000, 700)
wet = vec('FreshColor', (0.17, 0.006, 0.004, 1), X0 + 3000, 860)
kn1 = node(unreal.MaterialExpressionMultiply, X0 + 2600, 250, const_b=1.3); link(noise, '', kn1, 'A')
kn2 = node(unreal.MaterialExpressionAdd, X0 + 2800, 250, const_b=-0.15); link(kn1, '', kn2, 'A')
kn = one(unreal.MaterialExpressionSaturate, kn2, X0 + 3000, 250)
kf1 = node(unreal.MaterialExpressionMultiply, X0 + 3200, 500, const_b=0.65); link(fresh, '', kf1, 'A')
kf = node(unreal.MaterialExpressionAdd, X0 + 3400, 500, const_b=0.35); link(kf1, '', kf, 'A')
k = op(unreal.MaterialExpressionMultiply, kn, kf, X0 + 3600, 350)
base = node(unreal.MaterialExpressionLinearInterpolate, X0 + 3800, 600)
link(dark, 'RGB', base, 'A'); link(wet, 'RGB', base, 'B'); link(k, '', base, 'Alpha')
rough = node(unreal.MaterialExpressionLinearInterpolate, X0 + 3800, 800, const_a=0.62, const_b=0.3)
link(fresh, '', rough, 'Alpha')

for e, prop in ((base, unreal.MaterialProperty.MP_BASE_COLOR), (alpha, unreal.MaterialProperty.MP_OPACITY),
                (rough, unreal.MaterialProperty.MP_ROUGHNESS)):
    if not MEL.connect_material_property(e, '', prop):
        errors.append('output %s' % prop)
MEL.recompile_material(m)
EA.save_loaded_asset(m, False)
res = {
    'expressions': MEL.get_num_material_expressions(m),
    'scalars': [str(n) for n in MEL.get_scalar_parameter_names(m)],
    'vectors': [str(n) for n in MEL.get_vector_parameter_names(m)],
    'blend': str(m.get_editor_property('blend_mode')),
    'errors': errors,
}
print('S35_OVERLAY', res)
result = res
