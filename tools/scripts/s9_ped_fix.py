import unreal as U,os,json
E=U.get_editor_subsystem(U.EditorActorSubsystem);L=U.get_editor_subsystem(U.LevelEditorSubsystem);L.load_level('/Game/Dvor2007/Maps/L_Dvor2007_P');by={a.get_actor_label():a for a in E.get_all_level_actors()}
paths={'Ped_2':[(700,-3300,95),(700,-1550,95)],'Ped_3':[(3550,-3500,95),(3550,-1000,95)]}
for n,pts in paths.items():
 a=by[n];a.modify();a.set_editor_property('patrol_points',[U.Vector(*p) for p in pts]);a.set_actor_location(U.Vector(*pts[0]),False,False)
U.EditorLoadingAndSavingUtils.save_dirty_packages(True,True);json.dump(paths,open(os.path.join(os.environ['DVOR_OUT'],'ped_fix.json'),'w'));U.log('DVOR_S9_PED_PATHS_USE_ROUTE_VERIFIED_LANES');U.SystemLibrary.quit_editor()