exec(compile(open('E:/dvor2007/fix/s29_scene.py',encoding='utf8').read().split("LS.set_current_level_by_name('L_ShopInterior')")[0],'helpers','exec'))
o=unreal.FbxImportUI();o.automated_import_should_detect_type=False;o.mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH;o.import_materials=False;o.import_textures=False;o.static_mesh_import_data.combine_meshes=True;o.static_mesh_import_data.auto_generate_collision=False
t=unreal.AssetImportTask();t.filename='D:/dvor2007_work/auto/s29/generated/SM_WindowCore29B.fbx';t.destination_path=base;t.destination_name='SM_WindowCore29B';t.automated=True;t.save=True;t.options=o;t.factory=unreal.FbxFactory();AT.import_asset_tasks([t])
core=EA.load_asset(base+'/SM_WindowCore29B');assert core
core.get_editor_property('body_setup').set_editor_property('collision_trace_flag',unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE);EA.save_loaded_asset(core,False)
a=aa['Block_C_East_Core0'];a.modify();c=a.static_mesh_component;c.modify();c.set_static_mesh(core)
# Actual residents must be visible through their openings, without a tree trunk
# exactly covering the central one. Keep all trees; shift only the nearest trunk.
for k in range(3):
 a=aa['S29_OccupiedWindow%d'%k];a.modify();a.point_light_component.modify();a.point_light_component.set_intensity(95)
# Force the old player mesh to link its extra FBX root before saving the skeleton.
LS.set_current_level_by_name('L_Dvor2007_P')
a=actor('TempPlayerLinkup',unreal.SkeletalMeshActor);a.set_actor_location(V(0,0,-10000),False,True)
c=a.skeletal_mesh_component;c.set_skeletal_mesh_asset(EA.load_asset('/Game/Dvor2007/Characters/Player/SK_Player'));c.override_animation_data(EA.load_asset('/Game/Dvor2007/Characters/Player/A_Player_Idle'),True,True,0,1)
c.set_update_animation_in_editor(True)
suspects=[]
for a in ES.get_all_level_actors():
 for c in a.get_components_by_class(unreal.StaticMeshComponent)+a.get_components_by_class(unreal.SkeletalMeshComponent):
  m=c.static_mesh if isinstance(c,unreal.StaticMeshComponent) else c.get_skeletal_mesh_asset()
  if m and any(s in m.get_path_name().lower() for s in ['furr','fox','hyena','raccoon','skunk','hare','bear_','cat_v']):
   suspects.append(dict(label=a.get_actor_label(),cls=a.get_class().get_name(),mesh=m.get_path_name(),hidden=a.get_editor_property('hidden'),pos=a.get_actor_location().to_tuple(),tags=[str(x) for x in a.tags]))
json.dump(suspects,open('D:/dvor2007_work/auto/s29/furry_audit.json','w'),indent=2)
print(json.dumps(suspects))
print('CORE_B_APPLIED_AND_PLAYER_RENDERING')
