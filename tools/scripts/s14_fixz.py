import unreal as U, json, os
OUT=os.environ['DVOR_OUT']; R=[]
U.EditorLevelLibrary.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
E=U.get_editor_subsystem(U.EditorActorSubsystem)
LES=U.get_editor_subsystem(U.LevelEditorSubsystem)
W=U.EditorLevelLibrary.get_editor_world()
car=[a for a in E.get_all_level_actors() if a.get_class().get_name()=='DvorDrivableCar'][0]
LES.set_current_level_by_name('L_Courtyard')
ext=car.get_component_by_class(U.BoxComponent).get_unscaled_box_extent()
hits=U.SystemLibrary.line_trace_single(W,U.Vector(2500,-3420,500),U.Vector(2500,-3420,-200),U.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[car],U.DrawDebugTrace.NONE,True)
gz=0.0
if hits: gz=hits.to_tuple()[4].z
car.set_actor_location(U.Vector(2500,-3420,gz+ext.z+car.get_editor_property('ground_clearance')),False,False)
R.append(['ground',gz,'loc',str(car.get_actor_location()),'level',car.get_outer().get_outer().get_name()])
LES.save_current_level()
json.dump(R,open(os.path.join(OUT,'fix.json'),'w'),default=str)
U.SystemLibrary.quit_editor()
