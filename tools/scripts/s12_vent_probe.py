import unreal as U, itertools
U.EditorLevelLibrary.load_level('/Game/Dvor2007/Maps/L_Dvor2007_P')
E=U.get_editor_subsystem(U.EditorActorSubsystem)
acts=list(E.get_all_level_actors());by={a.get_actor_label():a for a in acts}
v=by['S11_Vent_C_6'];o,e=v.get_actor_bounds(False);vb=[o.x-e.x,o.x+e.x,o.y-e.y,o.y+e.y,o.z-e.z,o.z+e.z]
U.log('DVOR_V vent %s loc %s'%([round(x) for x in vb],v.get_actor_location()))
hits=[]
for a in acts:
 if not a.get_actor_label().startswith('S12_S9_Block_D_West'):continue
 for c in a.get_components_by_class(U.InstancedStaticMeshComponent):
  m=c.get_editor_property('static_mesh');bx=m.get_bounding_box()
  for i in range(c.get_instance_count()):
   t=c.get_instance_transform(i,True)
   pts=[U.MathLibrary.transform_location(t,U.Vector(x,y,z)) for x in (bx.min.x,bx.max.x) for y in (bx.min.y,bx.max.y) for z in (bx.min.z,bx.max.z)]
   b=[min(p.x for p in pts),max(p.x for p in pts),min(p.y for p in pts),max(p.y for p in pts),min(p.z for p in pts),max(p.z for p in pts)]
   if b[0]<vb[1] and b[1]>vb[0] and b[2]<vb[3] and b[3]>vb[2] and b[4]<vb[5] and b[5]>vb[4]:hits.append((a.get_actor_label(),i,[round(x) for x in b]))
U.log('DVOR_V hits %d %s'%(len(hits),hits[:8]))
U.SystemLibrary.quit_editor()
