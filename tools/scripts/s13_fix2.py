import unreal as U, json, os
OUT=os.environ['DVOR_OUT']; R={}
U.EditorLevelLibrary.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
E=U.get_editor_subsystem(U.EditorActorSubsystem)
by={a.get_actor_label():a for a in E.get_all_level_actors() if a.get_level() and 'L_Flat' in a.get_level().get_outermost().get_name()}
def bnd(a):
    o,e=a.get_actor_bounds(False); return [round(o.x-e.x,1),round(o.x+e.x,1),round(o.y-e.y,1),round(o.y+e.y,1),round(o.z-e.z,1),round(o.z+e.z,1)]
la=by['S13_TV_Lace']; b=bnd(la); s=la.get_actor_scale3d(); h=b[5]-b[4]; R['before']=b
la.modify(); la.set_actor_scale3d(U.Vector(s.x,s.y,s.z*1.5/h)); b2=bnd(la); l0=la.get_actor_location(); la.set_actor_location(U.Vector(l0.x,l0.y,l0.z+(b[4]-b2[4])),False,False)
R['lace']=bnd(la); R['saved']=U.EditorLoadingAndSavingUtils.save_packages([la.get_level().get_outermost()],False)
json.dump(R,open(os.path.join(OUT,'fix2.json'),'w'),indent=0)
U.SystemLibrary.quit_editor()
