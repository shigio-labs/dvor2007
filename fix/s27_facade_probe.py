exec(compile(open('E:/dvor2007/fix/s27_common.py',encoding='utf8').read(),'s27_common','exec'))
w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
ignore=[a for a in actors.values() if a.get_editor_property('hidden')]
for x,z in [(650,150),(650,450),(650,600),(900,450),(1100,400),(425,1000),(650,1000),(1000,1000)]:
 h=unreal.SystemLibrary.line_trace_single(w,V(x,-4250,z),V(x,-4600,z),unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,True,ignore,unreal.DrawDebugTrace.NONE)
 if h:
  d=h.to_dict();c=d.get('hit_component');a=d.get('hit_actor');f=d.get('face_index')
  print(x,z,a.get_actor_label() if a else None,str(d.get('impact_point')),f,str(c.get_material_from_collision_face_index(f)) if c and f>=0 else '')
 else:print(x,z,'NOHIT')
m=EA.load_asset('/Game/Dvor2007/Materials/Instances/MI_Panel_515_W1_0_D')
print('PANEL_TEXTURES',[(t.get_path_name(),t.blueprint_get_size_x(),t.blueprint_get_size_y()) for t in MEL.get_material_used_textures(m)])
print('PANEL_PARAMS',[(str(p.parameter_info.name),str(p.parameter_value)) for p in m.texture_parameter_values])
