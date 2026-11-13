exec(compile(open(r'E:\dvor2007\fix\s21_common.py',encoding='utf-8-sig').read(),'common','exec'))
S18_OUT=r'D:\dvor2007_work\auto\s23'
AT=unreal.AssetToolsHelpers.get_asset_tools()
for suffix in ['Jab','Hit']:
 base='/Game/Dvor2007/Characters/Furries/hyena'
 ui=unreal.FbxImportUI();ui.automated_import_should_detect_type=False;ui.mesh_type_to_import=unreal.FBXImportType.FBXIT_ANIMATION;ui.import_mesh=False;ui.import_animations=True;ui.skeleton=EAL.load_asset(base+'/SK_hyena').skeleton
 t=unreal.AssetImportTask();t.filename='E:/dvor2007/fix/s23_generated/A_Hyena_'+suffix+'.fbx';t.destination_path=base+'/Anims';t.destination_name='A_Hyena_'+suffix;t.automated=True;t.save=True;t.replace_existing=True;t.options=ui;t.factory=unreal.FbxFactory();AT.import_asset_tasks([t])
 a=EAL.load_asset(base+'/Anims/A_Hyena_'+suffix);a.set_editor_property('force_root_lock',True);a.set_editor_property('enable_root_motion',False);EAL.save_loaded_asset(a,False)
for name in ['Swing','Flesh','Hard']:
 t=unreal.AssetImportTask();t.filename='E:/dvor2007/fix/s23_generated/S_Melee'+name+'.wav';t.destination_path='/Game/Dvor2007/Audio';t.destination_name='S_Melee'+name;t.automated=True;t.save=True;AT.import_asset_tasks([t])
new=[('hare','Hop_with_Arms_Raised','Jump_Run','Rising_Flying_Kick','Slap_Reaction',70,245),('skunk','Confused_Scratch','run_fast_2','Step_Forward_and_Push','Face_Punch_Reaction_1',60,245),('cat_v1','Short_Breathe_and_Look_Around','Quick_Walk','Kick_a_Soccer_Ball','Hit_Reaction_1',80,165),('cat_v2_fursuit','Short_Breathe_and_Look_Around','Quick_Walk','Kick_a_Soccer_Ball','Hit_Reaction_1',80,175),('bear_v1','Chest_Pound_Taunt','Slow_Orc_Walk','Push_and_Walk_Forward','Gunshot_Reaction',155,115)]
for i,(role,idle,walk,attack,hit,hp,speed) in enumerate(new):
 old=one('Ped_'+str(i+1));name='S23_Enemy_'+role;a=one(name)
 if not a:
  assert old,name
  a=EAS.spawn_actor_from_class(unreal.DvorEnemy,old.get_actor_location());a.set_actor_label(name)
 base='/Game/Dvor2007/Characters/Furries/'+role
 a.set_editor_property('body_mesh',EAL.load_asset(base+'/SK_'+role));c=a.get_component_by_class(unreal.SkeletalMeshComponent);c.set_skeletal_mesh_asset(EAL.load_asset(base+'/SK_'+role));c.set_editor_property('override_materials',[])
 for prop,clip in [('idle_anim',idle),('walk_anim',walk),('attack_anim',attack),('hit_anim',hit)]:a.set_editor_property(prop,EAL.load_asset(base+'/Anims/A_'+role+'_'+clip))
 for prop,value in [('max_health',hp),('walk_speed',speed),('attack_damage',12 if i<4 else 23),('attack_range',115),('attack_cooldown',2.2+i*.15),('aggro_range',650),('seed',230+i),('enemy_role',i+4),('anim_walk_speed',200 if i<4 else 115)]:a.set_editor_property(prop,value)
 a.set_folder_path('S23/FurryEncounters');a.tags=['DvorEnemy','DvorPed']
 if old:EAS.destroy_actor(old)
save20()
print('S23_PREPARED',[(label(a),a.get_editor_property('body_mesh').get_name()) for a in all_actors() if isinstance(a,unreal.DvorPedestrian)])
