exec(compile(open(r'E:\dvor2007\fix\s20_common.py',encoding='utf-8').read(),'s20_common.py','exec'))
S18_OUT=r'D:\dvor2007_work\auto\s21';os.makedirs(S18_OUT,exist_ok=True)
for path in [r'E:\dvor2007\fix\s20_materials.py']:
    tree=ast.parse(open(path,encoding='utf-8').read());exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef)],type_ignores=[]),path,'exec'))
MP=unreal.MaterialProperty
def material21(name):
    p='/Game/Dvor2007/Materials/S21/'+name
    m=EAL.load_asset(p) if EAL.does_asset_exist(p) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(name,'/Game/Dvor2007/Materials/S21',unreal.Material,unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m);return m
material20=material21
def hide21(a,why):
    if a:archive19(a,why);a.set_folder_path('Archive/S21')
