exec(compile(open('E:/dvor2007/fix/s29_scene.py',encoding='utf8').read().split("LS.set_current_level_by_name('L_ShopInterior')")[0],'helpers','exec'))
o=unreal.FbxImportUI();o.automated_import_should_detect_type=False;o.mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH;o.import_materials=False;o.import_textures=False;o.static_mesh_import_data.combine_meshes=True;o.static_mesh_import_data.auto_generate_collision=False
t=unreal.AssetImportTask();t.filename='D:/dvor2007_work/auto/s29/generated/SM_WindowCore29C.fbx';t.destination_path=base;t.destination_name='SM_WindowCore29C';t.automated=True;t.save=True;t.options=o;t.factory=unreal.FbxFactory();AT.import_asset_tasks([t])
core=EA.load_asset(base+'/SM_WindowCore29C');assert core
core.get_editor_property('body_setup').set_editor_property('collision_trace_flag',unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE);EA.save_loaded_asset(core,False)
a=aa['Block_C_East_Core0'];a.modify();c=a.static_mesh_component;c.modify();c.set_static_mesh(core)
for k in range(3):
 a=aa['S29_OccupiedWindow%d'%k];a.modify();a.point_light_component.modify();a.point_light_component.set_intensity(25)
backmat=EA.load_asset(base+'/M_S29_WindowBackdrop');ML.delete_all_material_expressions(backmat)
e=ML.create_material_expression(backmat,unreal.MaterialExpressionConstant3Vector);e.constant=unreal.LinearColor(.06,.036,.018,1);ML.connect_material_property(e,'',unreal.MaterialProperty.MP_EMISSIVE_COLOR);ML.connect_material_property(e,'',unreal.MaterialProperty.MP_BASE_COLOR);ML.recompile_material(backmat);EA.save_loaded_asset(backmat,False)
w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
checks=[]
for x in [1073.077,-667.846,492.769]:
 hs=unreal.SystemLibrary.line_trace_multi(w,V(x,-150,600),V(x,10,600),unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,True,[],unreal.DrawDebugTrace.NONE)
 checks.append([x,[h.to_tuple()[9].get_actor_label() for h in hs] if hs else []])
print('WINDOW_OPENINGS',checks)
assert all(not row[1] for row in checks)
assert unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
print('WINDOW_C_SAVED')
