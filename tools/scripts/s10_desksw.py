import unreal as U, json
E=U.get_editor_subsystem(U.EditorActorSubsystem);L=U.get_editor_subsystem(U.LevelEditorSubsystem)
L.load_level('/Game/Dvor2007/Maps/L_Dvor2007_P');W=U.EditorLevelLibrary.get_editor_world();by={a.get_actor_label():a for a in E.get_all_level_actors()}
sw=by['S9_Switch_Desk'];pl=by['S9_Switch_Desk_Plate'];res=[]
eyes=[(625,-4677,834),(650,-4640,834),(700,-4650,834)]
def first(a,b):
 h=U.SystemLibrary.line_trace_single(W,U.Vector(*a),U.Vector(*b),U.TraceTypeQuery.TRACE_TYPE_QUERY1,True,[],U.DrawDebugTrace.NONE,True)
 if not h:return None
 return next((v for v in h.to_tuple() if isinstance(v,U.Actor)),None)
best=None
for z in (780,800,820,840,860):
 for x in (725,745,765,780,705,685,660):
  sw.set_actor_location(U.Vector(x,-4497,z),False,False)
  ok=sum(1 for e in eyes if (lambda h:h is not None and h.get_actor_label()=='S9_Switch_Desk')(first(e,(x,-4497,z))))
  res.append([x,z,ok])
  if ok==len(eyes) and best is None:best=(x,z)
 if best:break
if best:
 x,z=best;sw.modify();sw.set_actor_location(U.Vector(x,-4497,z),False,False);pl.modify();pl.set_actor_location(U.Vector(x,-4499.95,z),False,False)
 U.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
U.log('DVOR_S10_DESKSW best=%s tried=%s'%(best,json.dumps(res)));U.SystemLibrary.quit_editor()
