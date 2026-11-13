# Stage 35: blood decals no longer smear into long bands on surfaces perpendicular to the splat (wall/door-frame corners).
# Opacity *= saturate((|dot(geometric normal, decal axis)| - 0.35) * 3.5); the geometric normal comes from ddx/ddy of the
# reconstructed world position, the decal axis from TransformVector(Local->World) of +X (Local = decal space in decal materials).
import unreal
EA = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
FULL = '/Game/Dvor2007/FX/Blood/M_DvorBloodDecal'
m = EA.load_asset(FULL)
errors = []
P = unreal.MaterialProperty.MP_OPACITY
src = MEL.get_material_property_input_node(m, P)
src_out = MEL.get_material_property_input_node_output_name(m, P) if src else ''
already = False
if src and src.get_editor_property('desc') == 'S35_AngleFade':
    already = True

def node(cls, x, y, **props):
    e = MEL.create_material_expression(m, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e
def link(a, ao, b, bi):
    if not MEL.connect_material_expressions(a, ao, b, bi):
        errors.append('link %s.%s -> %s.%s' % (a.get_class().get_name(), ao, b.get_class().get_name(), bi))

if src and not already:
    X, Y = 200, 700
    wp = node(unreal.MaterialExpressionWorldPosition, X - 1400, Y)
    dx = node(unreal.MaterialExpressionDDX, X - 1200, Y - 60); link(wp, '', dx, 'Value')
    dy = node(unreal.MaterialExpressionDDY, X - 1200, Y + 60); link(wp, '', dy, 'Value')
    cr = node(unreal.MaterialExpressionCrossProduct, X - 1000, Y); link(dx, '', cr, 'A'); link(dy, '', cr, 'B')
    n = node(unreal.MaterialExpressionNormalize, X - 820, Y); link(cr, '', n, 'VectorInput')
    ax = node(unreal.MaterialExpressionConstant3Vector, X - 1200, Y + 220, constant=unreal.LinearColor(1, 0, 0, 0))
    tr = node(unreal.MaterialExpressionTransform, X - 1000, Y + 220,
              transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL,
              transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    link(ax, '', tr, '')
    an = node(unreal.MaterialExpressionNormalize, X - 820, Y + 220); link(tr, '', an, 'VectorInput')
    dp = node(unreal.MaterialExpressionDotProduct, X - 640, Y + 100); link(n, '', dp, 'A'); link(an, '', dp, 'B')
    ab = node(unreal.MaterialExpressionAbs, X - 480, Y + 100); link(dp, '', ab, '')
    s1 = node(unreal.MaterialExpressionAdd, X - 340, Y + 100, const_b=-0.35); link(ab, '', s1, 'A')
    s2 = node(unreal.MaterialExpressionMultiply, X - 200, Y + 100, const_b=3.5); link(s1, '', s2, 'A')
    fade = node(unreal.MaterialExpressionSaturate, X - 60, Y + 100); link(s2, '', fade, '')
    mul = node(unreal.MaterialExpressionMultiply, X + 120, Y, desc='S35_AngleFade')
    link(src, src_out, mul, 'A'); link(fade, '', mul, 'B')
    if not MEL.connect_material_property(mul, '', P):
        errors.append('output opacity')
    MEL.recompile_material(m)
    EA.save_loaded_asset(m, False)
res = {'source': src.get_class().get_name() if src else None, 'source_out': src_out, 'already': already, 'errors': errors,
       'expressions': MEL.get_num_material_expressions(m)}
print('S35_DECALFADE', res)
result = res
