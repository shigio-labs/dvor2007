# Stage 37 (editor, through MCP): the yard animals and the doghouse.
#   /Game/Dvor2007/Environment/S37/M_S37_VertexColor     base colour from the vertex colours (Tint, Gamma, Roughness)
#   /Game/Dvor2007/Environment/S37/Animals/<name>/...    cat_sit, cat_loaf, crow, dog_lying, doghouse (real size, pivot on the ground)
# Source: Meshy models re-baked to vertex colours by s37_rebake_blender.py.
# Lesson: never delete an asset other assets already use from a script (the forced delete hangs the editor) - build once, reuse.
import os, unreal
EA = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
res = {'errors': [], 'meshes': {}}

BASE = '/Game/Dvor2007/Environment/S37'
mp = BASE + '/M_S37_VertexColor'
if EA.does_asset_exist(mp):
    m = EA.load_asset(mp)
else:
    m = AT.create_asset('M_S37_VertexColor', BASE, unreal.Material, unreal.MaterialFactoryNew())
    vc = MEL.create_material_expression(m, unreal.MaterialExpressionVertexColor, -900, 0)
    gam = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -900, 200); gam.set_editor_property('parameter_name', 'Gamma'); gam.set_editor_property('default_value', 1.0)
    pw = MEL.create_material_expression(m, unreal.MaterialExpressionPower, -650, 0)
    MEL.connect_material_expressions(vc, 'RGB', pw, 'Base'); MEL.connect_material_expressions(gam, '', pw, 'Exp')
    tint = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -650, 250); tint.set_editor_property('parameter_name', 'Tint'); tint.set_editor_property('default_value', unreal.LinearColor(1, 1, 1, 1))
    mul = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -400, 0)
    MEL.connect_material_expressions(pw, '', mul, 'A'); MEL.connect_material_expressions(tint, 'RGB', mul, 'B')
    MEL.connect_material_property(mul, '', unreal.MaterialProperty.MP_BASE_COLOR)
    rough = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -400, 300); rough.set_editor_property('parameter_name', 'Roughness'); rough.set_editor_property('default_value', 0.85)
    MEL.connect_material_property(rough, '', unreal.MaterialProperty.MP_ROUGHNESS)
    spec = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -400, 420); spec.set_editor_property('r', 0.25)
    MEL.connect_material_property(spec, '', unreal.MaterialProperty.MP_SPECULAR)
    MEL.recompile_material(m); EA.save_loaded_asset(m, False)

SRC = 'D:/asset/meshy/s37/vc'
sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
for name in ('cat_sit', 'cat_loaf', 'crow', 'dog_lying', 'doghouse'):
    dest = BASE + '/Animals/' + name
    def find():
        for p in EA.list_assets(dest, True, False) or []:
            a = EA.load_asset(p)
            if isinstance(a, unreal.StaticMesh): return a
        return None
    found = find()
    if not found:
        t = unreal.AssetImportTask()
        t.filename = SRC + '/SM_S37_' + name + '.glb'
        t.destination_path = dest; t.automated = True; t.replace_existing = True; t.save = True
        try:
            AT.import_asset_tasks([t])
        except Exception as ex:
            res['errors'].append('%s %r' % (name, ex)); continue
        found = find()
    if not found:
        res['errors'].append('no static mesh for ' + name); continue
    found.set_material(0, m)
    # small movable props: no Nanite (the full 12k triangles everywhere, also in scene captures and ray tracing)
    try:
        ns = found.get_editor_property('nanite_settings')
        if ns.enabled:
            ns.enabled = False
            sub.set_nanite_settings(found, ns, True)
    except Exception as ex:
        res['errors'].append('nanite %s %r' % (name, ex))
    EA.save_loaded_asset(found, False)
    b = found.get_bounds()
    res['meshes'][name] = {'path': found.get_path_name().split('.')[0], 'tris': found.get_num_triangles(0), 'vc': sub.has_vertex_colors(found),
                           'extent': [round(b.box_extent.x, 1), round(b.box_extent.y, 1), round(b.box_extent.z, 1)]}
print('S37_ANIMALS', res)
result = res
