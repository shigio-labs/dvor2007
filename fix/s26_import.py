import unreal,os,json
EA=unreal.EditorAssetLibrary;AT=unreal.AssetToolsHelpers.get_asset_tools();MEL=unreal.MaterialEditingLibrary
out='D:/dvor2007_work/auto/s26/generated';root='/Game/Dvor2007/Shop26'
def importfile(file,folder,name=None,options=None):
 path=root+'/'+folder+'/'+(name or os.path.splitext(os.path.basename(file))[0])
 if EA.does_asset_exist(path):return EA.load_asset(path)
 t=unreal.AssetImportTask();t.filename=file;t.destination_path=root+'/'+folder;t.destination_name=name or os.path.splitext(os.path.basename(file))[0];t.automated=True;t.replace_existing=True;t.save=True
 if options:t.options=options
 AT.import_asset_tasks([t]);print('IMPORT',t.destination_name,t.imported_object_paths)
 return EA.load_asset(t.destination_path+'/'+t.destination_name)
for f in os.listdir(out):
 if (f.endswith('.png') and (f.startswith('T_S26_') or f.startswith('M_Cashier_'))) or f.endswith('.wav'):importfile(out+'/'+f,'Textures' if f.endswith('.png') else 'Audio')
opt=unreal.FbxImportUI();opt.import_mesh=True;opt.import_as_skeletal=True;opt.import_animations=False;opt.import_materials=False;opt.import_textures=False;opt.create_physics_asset=False;opt.mesh_type_to_import=unreal.FBXImportType.FBXIT_SKELETAL_MESH;opt.automated_import_should_detect_type=False
sk=importfile(out+'/SK_Cashier.fbx','Cashier','SK_Cashier',opt);assert isinstance(sk,unreal.SkeletalMesh)
for n in ['Idle','Checkout']:
 o=unreal.FbxImportUI();o.import_mesh=False;o.import_animations=True;o.import_as_skeletal=True;o.import_materials=False;o.import_textures=False;o.mesh_type_to_import=unreal.FBXImportType.FBXIT_ANIMATION;o.automated_import_should_detect_type=False;o.skeleton=sk.get_editor_property('skeleton')
 importfile(out+'/A_Cashier_'+n+'.fbx','Cashier','A_Cashier_'+n,o)
opt=unreal.FbxImportUI();opt.import_mesh=True;opt.import_as_skeletal=False;opt.import_materials=False;opt.import_textures=False;opt.import_animations=False;opt.mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH;opt.automated_import_should_detect_type=False;opt.static_mesh_import_data.combine_meshes=True;opt.static_mesh_import_data.auto_generate_collision=True
checkout=importfile(out+'/SM_S26_Checkout.fbx','Fixtures','SM_S26_Checkout',opt)
def material(n,col=None,tex=None,alpha=False,rough=.7,metal=0,emissive=0):
 p=root+'/Materials/'+n
 m=EA.load_asset(p) if EA.does_asset_exist(p) else AT.create_asset(n,root+'/Materials',unreal.Material,unreal.MaterialFactoryNew())
 m.modify();MEL.delete_all_material_expressions(m)
 def expr(cls):return MEL.create_material_expression(m,cls)
 if tex:
  t=expr(unreal.MaterialExpressionTextureSample);t.texture=EA.load_asset(root+'/Textures/'+tex);MEL.connect_material_property(t,'RGB',unreal.MaterialProperty.MP_BASE_COLOR)
  if alpha:m.set_editor_property('blend_mode',unreal.BlendMode.BLEND_MASKED);m.set_editor_property('two_sided',True);MEL.connect_material_property(t,'A',unreal.MaterialProperty.MP_OPACITY_MASK)
 else:
  t=expr(unreal.MaterialExpressionConstant3Vector);t.constant=unreal.LinearColor(*(col or [.4,.4,.4]),1);MEL.connect_material_property(t,'',unreal.MaterialProperty.MP_BASE_COLOR)
 for value,prop in [(rough,unreal.MaterialProperty.MP_ROUGHNESS),(metal,unreal.MaterialProperty.MP_METALLIC)]:
  c=expr(unreal.MaterialExpressionConstant);c.r=value;MEL.connect_material_property(c,'',prop)
 if emissive:
  mul=expr(unreal.MaterialExpressionMultiply);mul.set_editor_property('const_b',emissive);MEL.connect_material_expressions(t,'RGB' if tex else '',mul,'A');MEL.connect_material_property(mul,'',unreal.MaterialProperty.MP_EMISSIVE_COLOR)
 MEL.recompile_material(m);EA.save_loaded_asset(m,False);return m
mats={}
for row in json.load(open(out+'/cashier_materials.json'))+json.load(open(out+'/furniture_materials.json')):
 n=row['name'];mats[n]=material(n,row.get('color'),n if row.get('texture') else None,row.get('alpha',False),row.get('rough',.72),row.get('metal',0))
for sm in sk.get_editor_property('materials'):
 n=str(sm.material_slot_name)
 if n not in mats:mats[n]=material(n,[.65,.57,.48])
 sm.material_interface=mats[n]
slots=sk.get_editor_property('materials')
for i in range(len(slots)):
 s=slots[i];s.material_interface=mats[str(s.material_slot_name)];slots[i]=s
 MEL.set_material_usage(s.material_interface,unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH)
sk.set_editor_property('materials',slots);EA.save_loaded_asset(sk,False)
for i,s in enumerate(checkout.get_editor_property('static_materials')):
 n=str(s.material_slot_name);checkout.set_material(i,mats[n])
ss=unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem);nn=checkout.get_editor_property('nanite_settings');nn.enabled=True;nn.fallback_relative_error=0;ss.set_nanite_settings(checkout,nn,True)
EA.save_loaded_asset(checkout,False)
for f in os.listdir(out):
 if f.startswith('T_S26_') and f.endswith('.png'):n=f[:-4];material('M_'+n,tex=n,rough=.8,emissive=.06)
print('CASHIER_MATS',[str(s.material_slot_name) for s in slots]);print('checkout bounds',checkout.get_bounding_box())
print('animations',EA.list_assets(root+'/Cashier'))
assert unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
