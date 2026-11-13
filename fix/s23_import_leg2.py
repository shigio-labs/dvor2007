import unreal
AT=unreal.AssetToolsHelpers.get_asset_tools();EA=unreal.EditorAssetLibrary;base='/Game/Dvor2007/Characters/FirstPerson'
ui=unreal.FbxImportUI();ui.automated_import_should_detect_type=False;ui.mesh_type_to_import=unreal.FBXImportType.FBXIT_SKELETAL_MESH;ui.import_as_skeletal=True;ui.import_mesh=True;ui.import_animations=False;ui.import_materials=False;ui.import_textures=False;ui.create_physics_asset=False
t=unreal.AssetImportTask();t.filename='E:/dvor2007/fix/s23_generated/SK_KickLeg.fbx';t.destination_path=base;t.destination_name='SK_KickLeg';t.automated=True;t.save=True;t.options=ui;t.factory=unreal.FbxFactory();AT.import_asset_tasks([t])
leg=EA.load_asset(base+'/SK_KickLeg');leg.set_editor_property('materials',EA.load_asset('/Game/Dvor2007/Characters/Player/SK_Player').get_editor_property('materials'));EA.save_loaded_asset(leg,False)
for name in ['A_KickFP','A_KickLow']:
 ui=unreal.FbxImportUI();ui.automated_import_should_detect_type=False;ui.mesh_type_to_import=unreal.FBXImportType.FBXIT_ANIMATION;ui.import_mesh=False;ui.import_animations=True;ui.skeleton=leg.skeleton
 t=unreal.AssetImportTask();t.filename='E:/dvor2007/fix/s23_generated/'+name+'.fbx';t.destination_path=base;t.destination_name=name;t.automated=True;t.save=True;t.options=ui;t.factory=unreal.FbxFactory();AT.import_asset_tasks([t])
 a=EA.load_asset(base+'/'+name)
 print(name,a.get_play_length())
 for time in [.26,.30,.34,.4]:
  pose=unreal.AnimPoseExtensions.get_anim_pose_at_time(a,time,unreal.AnimPoseEvaluationOptions());pt=unreal.AnimPoseExtensions.get_bone_pose(pose,'RightFoot',unreal.AnimPoseSpaces.WORLD).translation
  print(time,tuple(round(v,1) for v in [pt.y+27,-pt.x,pt.z]))
print('S23_LEG2_OK')
