import unreal,json,os
EA=unreal.EditorAssetLibrary;AT=unreal.AssetToolsHelpers.get_asset_tools();ML=unreal.MaterialEditingLibrary
BASE='/Game/Dvor2007/Characters/Sasha31';OUT='D:/dvor2007_work/auto/s31'
old=EA.load_asset('/Game/Dvor2007/Prologue29/SK_Sasha29')
ui=unreal.FbxImportUI();ui.automated_import_should_detect_type=False
ui.mesh_type_to_import=unreal.FBXImportType.FBXIT_SKELETAL_MESH;ui.import_as_skeletal=True;ui.import_mesh=True;ui.import_animations=False
ui.import_materials=False;ui.import_textures=False;ui.create_physics_asset=False;ui.skeleton=old.skeleton
ui.skeletal_mesh_import_data.set_editor_property('import_morph_targets',True)
t=unreal.AssetImportTask();t.filename=OUT+'/SK_Sasha31.fbx';t.destination_path=BASE;t.destination_name='SK_Sasha31';t.automated=True;t.save=True;t.replace_existing=True;t.options=ui;t.factory=unreal.FbxFactory()
AT.import_asset_tasks([t]);sk=EA.load_asset(BASE+'/SK_Sasha31');assert sk
def plain(n,col,rough):
 m=EA.load_asset(BASE+'/'+n) if EA.does_asset_exist(BASE+'/'+n) else AT.create_asset(n,BASE,unreal.Material,unreal.MaterialFactoryNew())
 ML.delete_all_material_expressions(m)
 c=ML.create_material_expression(m,unreal.MaterialExpressionConstant3Vector);c.constant=unreal.LinearColor(*col,1)
 ML.connect_material_property(c,'',unreal.MaterialProperty.MP_BASE_COLOR)
 r=ML.create_material_expression(m,unreal.MaterialExpressionConstant);r.r=rough;ML.connect_material_property(r,'',unreal.MaterialProperty.MP_ROUGHNESS)
 ML.set_material_usage(m,unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH);ML.set_material_usage(m,unreal.MaterialUsage.MATUSAGE_MORPH_TARGETS)
 ML.recompile_material(m);EA.save_loaded_asset(m,False);return m
mouth=plain('M_Mouth31',(.026,.006,.009),.82);teeth=plain('M_Teeth31',(.58,.54,.44),.45)
skin=EA.load_asset('/Game/Dvor2007/Characters/Sasha/M_Sasha');ML.set_material_usage(skin,unreal.MaterialUsage.MATUSAGE_MORPH_TARGETS);EA.save_loaded_asset(skin,False)
slots=list(sk.materials)
for i,s in enumerate(slots):
 n=str(s.material_slot_name);s.material_interface=teeth if 'Teeth' in n else (mouth if 'Mouth' in n else skin);slots[i]=s
sk.materials=slots;EA.save_loaded_asset(sk,False)
soundpath='/Game/Dvor2007/Voice/Sasha';t=unreal.AssetImportTask();t.filename=OUT+'/Sasha_Hello.wav';t.destination_path=soundpath;t.destination_name='SW_Sasha_Hello';t.automated=True;t.save=True;t.replace_existing=True
AT.import_asset_tasks([t]);sw=EA.load_asset(soundpath+'/SW_Sasha_Hello');assert sw
sw.set_editor_property('loading_behavior',unreal.SoundWaveLoadingBehavior.FORCE_INLINE)
sw.set_editor_property('virtualization_mode',unreal.VirtualizationMode.PLAY_WHEN_SILENT)
sw.set_editor_property('volume',1.0);sw.set_editor_property('pitch',1.0);EA.save_loaded_asset(sw,False)
till=next(a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if a.get_actor_label()=='S26_Till')
till.modify();cash=till.get_editor_property('cashier');cash.modify();cash.set_skeletal_mesh_asset(sk)
for i,s in enumerate(slots):cash.set_material(i,s.material_interface)
assert unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
res=dict(mesh=sk.get_path_name(),morphs=[m.get_name() for m in sk.get_editor_property('morph_targets')],sound=sw.get_path_name(),duration=sw.get_editor_property('duration'),bounds=str(sk.get_bounds()),materials=[str(s.material_slot_name) for s in slots])
json.dump(res,open(OUT+'/import.json','w'),indent=2);print('S31_IMPORTED',json.dumps(res))
