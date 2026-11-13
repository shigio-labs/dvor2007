import unreal,json
ea=unreal.EditorAssetLibrary;at=unreal.AssetToolsHelpers.get_asset_tools()
base='/Game/Dvor2007/Shop26/Cashier';sk=ea.load_asset(base+'/SK_Cashier')
for name in ['A_Cashier_Idle','A_Cashier_Checkout']:
 o=unreal.FbxImportUI();o.import_mesh=False;o.import_animations=True;o.import_as_skeletal=True;o.import_materials=False;o.import_textures=False;o.mesh_type_to_import=unreal.FBXImportType.FBXIT_ANIMATION;o.automated_import_should_detect_type=False;o.skeleton=sk.get_editor_property('skeleton')
 t=unreal.AssetImportTask();t.filename='D:/dvor2007_work/auto/s26/generated/'+name+'.fbx';t.destination_path=base;t.destination_name=name;t.automated=True;t.replace_existing=True;t.save=True;t.options=o
 at.import_asset_tasks([t]);print('Reimport',name,t.imported_object_paths);assert ea.does_asset_exist(base+'/'+name)
for script in ['s26_layout.py','s26_goods.py']:
 exec(compile(open('E:/dvor2007/fix/'+script,encoding='utf-8').read(),script,'exec'))
assert all('WorldGridMaterial' not in str(s.material_interface) for s in sk.get_editor_property('materials'))
owned=[a for a in EAS.get_all_level_actors() if a.get_actor_label().startswith('S26_')]
assert len(owned)==len({a.get_actor_label() for a in owned})
json.dump({'s26_actors':len(owned),'unique_labels':True,'cashier_materials':[s.material_interface.get_path_name() for s in sk.get_editor_property('materials')],'cashier_bounds':str(sk.get_bounds()),'product_count':7},open('D:/dvor2007_work/auto/s26/asset_audit.json','w'),indent=2)
print('AUDIT',len(owned),'unique S26 actors; all cashier materials present')
assert unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
