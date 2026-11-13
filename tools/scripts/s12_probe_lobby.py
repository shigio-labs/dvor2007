import unreal as U
U.EditorLevelLibrary.load_level('/Game/Dvor2007/Maps/L_Dvor2007_P')
E=U.get_editor_subsystem(U.EditorActorSubsystem);W=U.EditorLevelLibrary.get_editor_world()
VOL=[a for a in E.get_all_level_actors() if isinstance(a,U.Volume)]
for y in range(-4960,-4700,15):
 for z in (180,205,232,260):
  h=U.SystemLibrary.line_trace_single(W,U.Vector(430,y,z),U.Vector(395,y,z),U.TraceTypeQuery.TRACE_TYPE_QUERY1,True,VOL,U.DrawDebugTrace.NONE,True)
  t=h.to_tuple() if h else None
  if t and t[0]:
   ac=[x for x in t if isinstance(x,U.Actor)];vs=[x for x in t if isinstance(x,U.Vector)]
   U.log('DVOR_PR %d %d %s %.2f'%(y,z,ac[0].get_actor_label() if ac else '?',vs[0].x))
U.SystemLibrary.quit_editor()
