import unreal,json
EA=unreal.EditorAssetLibrary;MEL=unreal.MaterialEditingLibrary
EAS=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
AT=unreal.AssetToolsHelpers.get_asset_tools()
base='/Game/Dvor2007/FX/S24'
m=EA.load_asset(base+'/M_EveningSky') if EA.does_asset_exist(base+'/M_EveningSky') else AT.create_asset('M_EveningSky',base,unreal.Material,unreal.MaterialFactoryNew())
MEL.delete_all_material_expressions(m)
m.set_editor_property('shading_model',unreal.MaterialShadingModel.MSM_UNLIT)
m.set_editor_property('two_sided',True);m.set_editor_property('is_sky',True)
def node(c):return MEL.create_material_expression(m,c)
cv=node(unreal.MaterialExpressionCameraVectorWS)
tm=node(unreal.MaterialExpressionTime)
uv=node(unreal.MaterialExpressionTextureCoordinate)
pan=node(unreal.MaterialExpressionPanner);pan.set_editor_property('speed_x',.0013);pan.set_editor_property('speed_y',.0004)
MEL.connect_material_expressions(uv,'',pan,'Coordinate');MEL.connect_material_expressions(tm,'',pan,'Time')
tex=node(unreal.MaterialExpressionTextureSample);tex.set_editor_property('texture',EA.load_asset('/Engine/EngineSky/T_Sky_Clouds_M'))
MEL.connect_material_expressions(pan,'',tex,'UVs')
cust=node(unreal.MaterialExpressionCustom)
cust.set_editor_property('output_type',unreal.CustomMaterialOutputType.CMOT_FLOAT3)
inputs=[]
for name in ['View','Cloud']:
 inp=unreal.CustomInput();inp.set_editor_property('input_name',name);inputs.append(inp)
cust.set_editor_property('inputs',inputs)
cust.set_editor_property('code','''
float h=saturate(-View.z);
float3 horizon=float3(0.075,0.060,0.053);
float3 zenith=float3(0.014,0.023,0.041);
float3 sky=lerp(horizon,zenith,pow(h,0.45));
float cover=smoothstep(0.22,0.82,Cloud);
float3 clouds=lerp(float3(0.022,0.026,0.033),float3(0.048,0.049,0.053),Cloud);
return lerp(sky,clouds,cover*0.8)*1.4;
''')
MEL.connect_material_expressions(cv,'',cust,'View');MEL.connect_material_expressions(tex,'R',cust,'Cloud')
MEL.connect_material_property(cust,'',unreal.MaterialProperty.MP_EMISSIVE_COLOR)
MEL.recompile_material(m);EA.save_loaded_asset(m,False)
actors=EAS.get_all_level_actors()
sky=next((a for a in actors if a.get_actor_label()=='S24_EveningSky'),None)
if not sky:
 sky=EAS.spawn_actor_from_class(unreal.StaticMeshActor,unreal.Vector(0,0,-1000));sky.set_actor_label('S24_EveningSky')
sky.modify();c=sky.static_mesh_component;c.modify();c.set_static_mesh(EA.load_asset('/Engine/EngineSky/SM_SkySphere'));c.set_material(0,m)
c.set_collision_profile_name('NoCollision');c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION);c.set_cast_shadow(False)
sky.set_actor_scale3d(unreal.Vector(400,400,400));sky.set_folder_path('Lighting/Evening')
sky.tags=['DvorSky','NoKnock'];c.set_editor_property('receives_decals',False)
# Background luminance is independent of lamp/exposure tuning in the already finished interiors.
for a in actors:
 if a.get_class().get_name()=='VolumetricCloud':
  a.modify();a.set_actor_hidden_in_game(True)
  comp=a.get_component_by_class(unreal.VolumetricCloudComponent);comp.modify();comp.set_visibility(False)
for name in ['S_HordeCall','S_BottleBreak']:
 task=unreal.AssetImportTask();task.filename='E:/dvor2007/fix/s24_generated/'+name+'.wav';task.destination_path='/Game/Dvor2007/Audio/S24';task.destination_name=name;task.automated=True;task.save=True;task.replace_existing=True;AT.import_asset_tasks([task])
task=unreal.AssetImportTask();task.filename='E:/dvor2007/fix/s24_generated/SM_GlassShard.fbx';task.destination_path=base;task.destination_name='SM_GlassShard';task.automated=True;task.save=True;task.replace_existing=True
opt=unreal.FbxImportUI();opt.import_materials=False;opt.import_textures=False;opt.import_mesh=True;opt.mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH;opt.static_mesh_import_data.combine_meshes=True;opt.static_mesh_import_data.auto_generate_collision=False
task.options=opt;task.factory=unreal.FbxFactory();AT.import_asset_tasks([task])
assert EA.does_asset_exist(base+'/SM_GlassShard')
assert unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
print('Evening sky and bottle media saved')
