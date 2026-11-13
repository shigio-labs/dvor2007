import unreal as U, json, os
OUT=os.environ['DVOR_OUT']; R={}
U.EditorLevelLibrary.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
E=U.get_editor_subsystem(U.EditorActorSubsystem)
by={a.get_actor_label():a for a in E.get_all_level_actors() if a.get_level() and 'L_Flat' in a.get_level().get_outermost().get_name()}
for l in by:
    a=by[l]; lc=a.get_component_by_class(U.LightComponent)
    if lc: R[l]=[round(lc.intensity,1),str(lc.get_editor_property('intensity_units')).split('.')[-1][:-1] if True else '',round(lc.get_editor_property('attenuation_radius'),0) if hasattr(lc,'attenuation_radius') else None]
sp=by['LGT_DeskLamp_Spot']; c=sp.get_component_by_class(U.SpotLightComponent); sp.modify(); c.modify(); c.set_intensity(140.0); c.set_editor_property('inner_cone_angle',15.0); c.set_editor_property('outer_cone_angle',40.0)
bo=by['LGT_DeskLamp_Bounce']; b=bo.get_component_by_class(U.PointLightComponent); bo.modify(); b.modify(); b.set_intensity(2.5); bo.set_actor_location(U.Vector(735.0,-4537.0,795.0),False,False)
R['saved']=U.EditorLoadingAndSavingUtils.save_packages([sp.get_level().get_outermost()],False)
json.dump(R,open(os.path.join(OUT,'lamp.json'),'w'),indent=0)
U.SystemLibrary.quit_editor()

