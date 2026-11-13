import unreal as U, json
E=U.get_editor_subsystem(U.EditorActorSubsystem);L=U.get_editor_subsystem(U.LevelEditorSubsystem)
L.load_level('/Game/Dvor2007/Maps/L_Dvor2007_P');W=U.EditorLevelLibrary.get_editor_world();acts=list(E.get_all_level_actors());by={a.get_actor_label():a for a in acts}
near=[]
for a in acts:
 o,e=a.get_actor_bounds(False)
 if o.x+e.x>640 and o.x-e.x<790 and o.y+e.y>-4600 and o.y-e.y<-4495 and o.z+e.z>700 and o.z-e.z<950 and e.x<200:near.append([a.get_actor_label(),round(o.x-e.x),round(o.x+e.x),round(o.y-e.y),round(o.y+e.y),round(o.z-e.z),round(o.z+e.z)])
sw=by['S9_Switch_Desk'];pl=by['S9_Switch_Desk_Plate']
eyes=[(746.5,-4640,834),(700,-4650,834),(625,-4677,834)]
def first(a,b):
 h=U.SystemLibrary.line_trace_single(W,U.Vector(*a),U.Vector(*b),U.TraceTypeQuery.TRACE_TYPE_QUERY1,True,[],U.DrawDebugTrace.NONE,True)
 return next((v.get_actor_label() for v in h.to_tuple() if isinstance(v,U.Actor)),None) if h else None
res=[];best=None
for z in (830,850,800,780,870):
 for x in (765,745,725,780,700,680,660):
  sw.set_actor_location(U.Vector(x,-4503,z),False,False)
  hits=[first(e,(x,-4503,z)) for e in eyes];res.append([x,z,hits])
  if all(h=='S9_Switch_Desk' for h in hits) and best is None:best=(x,z)
 if best:break
if best:
 x,z=best;sw.modify();sw.set_actor_location(U.Vector(x,-4503,z),False,False);pl.modify();pl.set_actor_location(U.Vector(x,-4500.05,z),False,False);U.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
U.log('DVOR_S10_DESKSW2 best=%s near=%s tried=%s'%(best,json.dumps(near),json.dumps(res[:12])));U.SystemLibrary.quit_editor()
