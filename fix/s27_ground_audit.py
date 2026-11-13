exec(compile(open('E:/dvor2007/fix/s27_common.py',encoding='utf8').read(),'s27_common','exec'))
w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
ignore=[a for a in actors.values() if a.get_actor_label().startswith('S27_') or a.get_editor_property('hidden')]
rows=[]
for a in actors.values():
 n=a.get_actor_label()
 if not n.startswith(('S27_Bench_','S27_Bin_','S27_Bicycle_','S27_Bottle_','S27_Tree_','S27_WorkPallet_','S27_WasteDumpster','S27_WasteBag')) or n.endswith('_Trunk'):continue
 p,e=a.get_actor_bounds(False)
 h=unreal.SystemLibrary.line_trace_single(w,V(p.x,p.y,400),V(p.x,p.y,-300),unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,unreal.DrawDebugTrace.NONE)
 d=h.to_dict() if h else {}
 rows.append({'name':n,'bottom':p.z-e.z,'centre':p.to_tuple(),'floor':d['impact_point'].z if h else None,'hit':d['hit_actor'].get_actor_label() if h else None})
json.dump(rows,open(OUT+'/support_audit.json','w'),indent=2)
for row in rows:print(row)
