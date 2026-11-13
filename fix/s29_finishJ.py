exec(compile(open('E:/dvor2007/fix/s29_scene.py',encoding='utf8').read().split("LS.set_current_level_by_name('L_ShopInterior')")[0],'helpers','exec'))
o=unreal.FbxImportUI();o.automated_import_should_detect_type=False;o.mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH;o.import_materials=False;o.import_textures=False;o.static_mesh_import_data.combine_meshes=True;o.static_mesh_import_data.auto_generate_collision=False
t=unreal.AssetImportTask();t.filename='D:/dvor2007_work/auto/s29/generated/SM_WindowCore29D.fbx';t.destination_path=base;t.destination_name='SM_WindowCore29D';t.automated=True;t.save=True;t.options=o;t.factory=unreal.FbxFactory();AT.import_asset_tasks([t])
core=EA.load_asset(base+'/SM_WindowCore29D');assert core
core.get_editor_property('body_setup').set_editor_property('collision_trace_flag',unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE);EA.save_loaded_asset(core,False)
a=aa['Block_C_East_Core0'];a.modify();c=a.static_mesh_component;c.modify();c.set_static_mesh(core)
print('SWING_COMPONENTS',[(c.get_name(),c.get_class().get_name(),str(c.static_mesh) if isinstance(c,unreal.StaticMeshComponent) else '') for c in aa['S16_PG_Swing_0'].get_components_by_class(unreal.ActorComponent)])
r=[]
for a in ES.get_all_level_actors():
 p=a.get_actor_location()
 if abs(p.x+1371)<400 and abs(p.y+2481)<400 and p.z>150:
  r.append([a.get_actor_label(),a.get_class().get_name(),p.to_tuple()])
print('SWING_NEAR',r)
assert unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
