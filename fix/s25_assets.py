import unreal,json,re,os,math
EA=unreal.EditorAssetLibrary;AT=unreal.AssetToolsHelpers.get_asset_tools()
OUT='D:/dvor2007_work/auto/s25'
original=EA.load_asset('/Game/Dvor2007/ThirdParty/Cars/Matiz/Matiz/StaticMeshes/Matiz_Body')
known={str(s.material_slot_name):s.material_interface for s in original.static_materials}
print('original slots',list(known))
for name in ['MatizShell','MatizDoor']:
 t=unreal.AssetImportTask();t.filename=OUT+'/model/'+name+'.fbx';t.destination_path='/Game/Dvor2007/Geometry/S25';t.destination_name=name;t.automated=True;t.replace_existing=True;t.save=True
 o=unreal.FbxImportUI();o.import_mesh=True;o.import_materials=False;o.import_textures=False;o.import_animations=False;o.import_as_skeletal=False;o.mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH
 o.static_mesh_import_data.combine_meshes=True;o.static_mesh_import_data.auto_generate_collision=True;o.static_mesh_import_data.import_rotation=unreal.Rotator(yaw=90);t.options=o
 AT.import_asset_tasks([t]);m=EA.load_asset(t.destination_path+'/'+name)
 for i,s in enumerate(m.static_materials):
  key=str(s.material_slot_name);match=known.get(key)
  if not match:
   k=re.sub(r'[^\w]','_',key)
   match=next((v for n,v in known.items() if re.sub(r'[^\w]','_',n)==k),None)
  if match:m.set_material(i,match)
  else:print('UNMATCHED',name,key)
 EA.save_loaded_asset(m,False)
 print(name,m.get_bounding_box(),[(str(s.material_slot_name),str(s.material_interface)) for s in m.static_materials])
print(unreal.AnimPoseExtensions.set_bone_pose.__doc__)
