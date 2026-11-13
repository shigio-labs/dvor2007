import unreal,json
ES=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
W=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
aa={a.get_actor_label():a for a in ES.get_all_level_actors()}
V=unreal.Vector
print('BREAD',aa['S26_Product_bread'].get_actor_location())
for start,end in [((-5270,-3108,170),(-5098,-3210,146)),((-5270,-3130,170),(-5098,-3210,146)),((-5270,-3130,170),(-5170,-3210,146))]:
 hits=unreal.SystemLibrary.line_trace_multi(W,V(*start),V(*end),unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],unreal.DrawDebugTrace.NONE)
 print('TRACE',start,end,[h.export_text() for h in (hits or [])])
print('BLOCKER',unreal.find_object(None,'/Game/Dvor2007/Maps/L_ShopInterior.L_ShopInterior:PersistentLevel.StaticMeshActor_277').get_actor_label())
for n,a in aa.items():
 if n.startswith('S25_Pharmacy'):
  print(n,a.get_actor_location(),a.get_editor_property('hidden'),str(a.tags))
print('ITEMS')
for n,a in aa.items():
 if n.startswith('S26_Product'):
  print(n,a.get_actor_location(),a.get_class().get_name())
