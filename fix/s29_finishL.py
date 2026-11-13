exec(compile(open('E:/dvor2007/fix/s29_scene.py',encoding='utf8').read().split("LS.set_current_level_by_name('L_ShopInterior')")[0],'helpers','exec'))
LS.set_current_level_by_name('L_Courtyard')
o=unreal.FbxImportUI();o.automated_import_should_detect_type=False;o.mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH;o.import_materials=False;o.import_textures=False;o.static_mesh_import_data.combine_meshes=True;o.static_mesh_import_data.auto_generate_collision=False
t=unreal.AssetImportTask();t.filename='D:/dvor2007_work/auto/s29/generated/SM_LiveWindowPanel29.fbx';t.destination_path=base;t.destination_name='SM_LiveWindowPanel29';t.automated=True;t.save=True;t.options=o;t.factory=unreal.FbxFactory();AT.import_asset_tasks([t])
m=EA.load_asset(base+'/SM_LiveWindowPanel29');assert m
ns=m.get_editor_property('nanite_settings');ns.enabled=True;m.set_editor_property('nanite_settings',ns);EA.save_loaded_asset(m,False)
a=aa['S12_Block_C_East_SM_WallWindowWide02'];c=a.get_components_by_class(unreal.InstancedStaticMeshComponent)[0]
old=[]
for i in [77,136,141]:
 tr=c.get_instance_transform(i,True);old.append(dict(index=i,pos=tr.translation.to_tuple(),rotation=tr.rotation.rotator().to_tuple(),scale=tr.scale3d.to_tuple()))
 n=actor('LiveWindowWall%d'%i);n.static_mesh_component.modify();n.static_mesh_component.set_static_mesh(m);n.set_actor_transform(tr,False,True)
 for slot in range(n.static_mesh_component.get_num_materials()):n.static_mesh_component.set_material(slot,EA.load_asset('/Game/PostSovietWorld/Materials/MI_WallWindowWide01'))
 n.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
 a.modify();c.modify();tr.scale3d=V(0,0,0);c.update_instance_transform(i,tr,True,True,True)
json.dump(old,open('D:/dvor2007_work/auto/s29/window_panels_originals.json','w'),indent=2)
for idx in [15,21,60]:
 a=aa['S29_ClearWindow%d'%idx];a.modify();a.set_actor_hidden_in_game(False)
for label,a in aa.items():
 if label.startswith('S29_LiveWindow') and not label.startswith('S29_LiveWindowWall'):
  a.modify();a.set_actor_hidden_in_game(True)
assert unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
print('LIVE_WINDOW_FACADES_SAVED')
