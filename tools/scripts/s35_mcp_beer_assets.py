# Stage 35: beer brand assets - three label wraps and two bottle materials.
#   /Game/Dvor2007/Props/Beer/T_BeerLabel_{Volga,Nine,Miner}
#   M_DvorBeerLabel (opaque, BaseColor = texture parameter "Label", glossy), M_DvorBeerGlass (opaque tinted glass, "Glass")
import unreal, os
EA = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
DEST = '/Game/Dvor2007/Props/Beer'
SRC = 'D:/dvor2007_work/gen/beer/'
res = {'textures': [], 'errors': []}
tex = {}
for n in ('Volga', 'Nine', 'Miner'):
    t = unreal.AssetImportTask()
    t.filename = SRC + 'T_BeerLabel_%s.png' % n; t.destination_path = DEST; t.destination_name = 'T_BeerLabel_' + n
    t.automated = True; t.replace_existing = True; t.save = True
    AT.import_asset_tasks([t])
    a = EA.load_asset(DEST + '/T_BeerLabel_' + n)
    if not a: res['errors'].append('import ' + n); continue
    a.set_editor_property('srgb', True)
    a.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_WORLD)
    EA.save_loaded_asset(a, False)
    tex[n] = a; res['textures'].append(a.get_name())

def fresh(name):
    full = DEST + '/' + name
    if EA.does_asset_exist(full): EA.delete_asset(full)
    return AT.create_asset(name, DEST, unreal.Material, unreal.MaterialFactoryNew())
def node(m, cls, x, y, **props):
    e = MEL.create_material_expression(m, cls, x, y)
    for k, v in props.items(): e.set_editor_property(k, v)
    return e

m = fresh('M_DvorBeerLabel')
ts = node(m, unreal.MaterialExpressionTextureSampleParameter2D, -500, 0, parameter_name='Label')
if 'Volga' in tex: ts.set_editor_property('texture', tex['Volga'])
ro = node(m, unreal.MaterialExpressionScalarParameter, -500, 260, parameter_name='Roughness', default_value=0.24)
sp = node(m, unreal.MaterialExpressionConstant, -500, 360, r=0.6)
for e, o, prop in ((ts, 'RGB', unreal.MaterialProperty.MP_BASE_COLOR), (ro, '', unreal.MaterialProperty.MP_ROUGHNESS), (sp, '', unreal.MaterialProperty.MP_SPECULAR)):
    if not MEL.connect_material_property(e, o, prop): res['errors'].append('label out %s' % prop)
MEL.recompile_material(m); EA.save_loaded_asset(m, False)

g = fresh('M_DvorBeerGlass')
gc = node(g, unreal.MaterialExpressionVectorParameter, -500, 0, parameter_name='Glass', default_value=unreal.LinearColor(0.02, 0.09, 0.03, 1))
gr = node(g, unreal.MaterialExpressionConstant, -500, 260, r=0.1)
gs = node(g, unreal.MaterialExpressionConstant, -500, 360, r=0.75)
for e, o, prop in ((gc, 'RGB', unreal.MaterialProperty.MP_BASE_COLOR), (gr, '', unreal.MaterialProperty.MP_ROUGHNESS), (gs, '', unreal.MaterialProperty.MP_SPECULAR)):
    if not MEL.connect_material_property(e, o, prop): res['errors'].append('glass out %s' % prop)
MEL.recompile_material(g); EA.save_loaded_asset(g, False)
res['materials'] = [m.get_name(), g.get_name()]
print('S35_BEER', res)
result = res
