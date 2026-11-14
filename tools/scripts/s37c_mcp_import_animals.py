# Stage 37c (editor, through MCP): the yard animals with real fur.
#   textures T_S37C_<animal>_BC / _N, material M_S37C_Fur (+ one instance per animal), skeletal meshes SK_S37C_<animal>
#   in /Game/Dvor2007/Environment/S37C/Animals (new assets: the stage 37b ones are left alone until the game uses these).
import json, sys, importlib
import unreal
sys.path.insert(0, r'D:\dvor2007_work\scripts')
import s37_lib, s37c_lib
importlib.reload(s37_lib); importlib.reload(s37c_lib)
from s37c_lib import *
SRC = 'D:/dvor2007_work/gen/s37c_animals'
DEST = BASE + '/Animals'
res = {'errors': [], 'meshes': {}}
T = {}
for n in ('cat_sit', 'cat_walk', 'dog'):
    T[n] = (tex_import('%s/T_S37C_%s_BC.png' % (SRC, n), DEST), tex_import('%s/T_S37C_%s_N.png' % (SRC, n), DEST, normal=True))
m = fresh('M_S37C_Fur', DEST)
bc = sample(m, T['cat_sit'][0], -900, -100, param='BaseTex')
tint = expr(m, unreal.MaterialExpressionVectorParameter, -900, -320, parameter_name='Tint', default_value=unreal.LinearColor(1, 1, 1, 1))
mul = expr(m, unreal.MaterialExpressionMultiply, -600, -150); link(bc, 'RGB', mul, 'A'); link(tint, '', mul, 'B')
# a soft rim: fur catches the light at grazing angles
fres = expr(m, unreal.MaterialExpressionFresnel, -900, 150)
fz = expr(m, unreal.MaterialExpressionScalarParameter, -900, 320, parameter_name='Fuzz', default_value=0.35)
fm = expr(m, unreal.MaterialExpressionMultiply, -700, 200); link(fres, '', fm, 'A'); link(fz, '', fm, 'B')
one_ = expr(m, unreal.MaterialExpressionAdd, -520, 200); link(fm, '', one_, 'A'); link(const(m, 1.0, -700, 330), '', one_, 'B')
fin = expr(m, unreal.MaterialExpressionMultiply, -350, -50); link(mul, '', fin, 'A'); link(one_, '', fin, 'B')
to_prop(fin, '', MP.MP_BASE_COLOR)
nn = sample(m, T['cat_sit'][1], -900, 500, True, param='NormalTex'); to_prop(nn, 'RGB', MP.MP_NORMAL)
rg = expr(m, unreal.MaterialExpressionScalarParameter, -600, 420, parameter_name='Rough', default_value=0.86); to_prop(rg, '', MP.MP_ROUGHNESS)
sp = expr(m, unreal.MaterialExpressionScalarParameter, -600, 560, parameter_name='Spec', default_value=0.22); to_prop(sp, '', MP.MP_SPECULAR)
try: MEL.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH)
except Exception as ex: res['errors'].append('usage %r' % (ex,))
M = finish(m)
for name in ('cat_sit', 'cat_walk', 'dog'):
    mi = mi_make('MI_S37C_Fur_' + name, M, DEST, textures={'BaseTex': T[name][0], 'NormalTex': T[name][1]})
    opt = unreal.FbxImportUI()
    opt.import_mesh = True; opt.import_as_skeletal = True; opt.import_materials = False; opt.import_textures = False; opt.import_animations = False
    opt.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH
    opt.create_physics_asset = False
    sk = opt.skeletal_mesh_import_data
    sk.normal_import_method = unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    t = unreal.AssetImportTask()
    t.filename = '%s/SK_S37_%s.fbx' % (SRC, name)
    t.destination_path = DEST; t.destination_name = 'SK_S37C_' + name
    t.automated = True; t.replace_existing = True; t.save = True; t.options = opt
    try: AT.import_asset_tasks([t])
    except Exception as ex:
        res['errors'].append('%s %r' % (name, ex)); continue
    mesh = EA.load_asset(DEST + '/SK_S37C_' + name)
    if not isinstance(mesh, unreal.SkeletalMesh):
        res['errors'].append('no skeletal mesh for %s (%s) %s' % (name, type(mesh).__name__, [str(p) for p in t.imported_object_paths])); continue
    mats = mesh.get_editor_property('materials'); new = []
    for sm_ in mats:
        sm_.set_editor_property('material_interface', mi); new.append(sm_)
    mesh.set_editor_property('materials', new)
    EA.save_loaded_asset(mesh, False)
    b = mesh.get_bounds(); skel = mesh.get_editor_property('skeleton')
    res['meshes'][name] = {'slots': len(new), 'origin': [round(b.origin.x, 1), round(b.origin.y, 1), round(b.origin.z, 1)], 'extent': [round(b.box_extent.x, 1), round(b.box_extent.y, 1), round(b.box_extent.z, 1)],
                           'skeleton': skel.get_name() if skel else None, 'bones': len(mesh.get_editor_property('skeleton').get_editor_property('bone_tree')) if skel else 0}
res['errors'] += LOG['errors']
result = res
print('S37C_ANIMALS', json.dumps(res))
