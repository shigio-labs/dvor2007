import unreal as U,os,json
E=U.get_editor_subsystem(U.EditorActorSubsystem);L=U.get_editor_subsystem(U.LevelEditorSubsystem);L.load_level('/Game/Dvor2007/Maps/L_Dvor2007_P');by={a.get_actor_label():a for a in E.get_all_level_actors()}
for n in ['S9_Switch_Room','S9_Switch_Room_Plate']:
 a=by[n];a.modify();a.set_actor_location(U.Vector(600,-4911,820),False,False);a.set_actor_rotation(U.Rotator(yaw=0),False)
# Keep furniture exactly where it was; disable only extra interaction hitboxes with failed approaches.
for n in ['S9_Seat_Chair','S9_Seat_StoolB']:
 a=by[n];a.modify();a.set_actor_enable_collision(False);a.tags=list(a.tags)+[U.Name('DVOR_STAGE9_DISABLEDSEAT')]
# New metadata-only audit, posterior geometry orientation and kitchen lamp bounds.
R={'disabled_seats':['S9_Seat_Chair','S9_Seat_StoolB'],'switch_room':[600,-4911,820],'details':[]}
for n in ['S9_Kitchen_CeilingLamp','S9_Bath_Lamp','S9_Bath_Toilet','S9_Bath_Mirror','S9_Bath_Tub','S9_Bath_Sink']:
 a=by[n];o,e=a.get_actor_bounds(False);R['details'].append([n,[o.x-e.x,o.x+e.x,o.y-e.y,o.y+e.y,o.z-e.z,o.z+e.z]])
U.EditorLoadingAndSavingUtils.save_dirty_packages(True,True);U.log('DVOR_S9_FINAL_PLACEMENT '+json.dumps(R));json.dump(R,open(os.path.join(os.environ['DVOR_OUT'],'final_placement.json'),'w'));U.SystemLibrary.quit_editor()