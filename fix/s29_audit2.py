import unreal,json
ES=unreal.get_editor_subsystem(unreal.EditorActorSubsystem);aa={a.get_actor_label():a for a in ES.get_all_level_actors()}
out=[]
for n,a in aa.items():
 if any(s in n for s in ['S16G_Car','S15_Car','S12_Block_C_East','S25_Pharmacy','S29_Window','S29_Occupied']):
  o,e=a.get_actor_bounds(False);row=dict(n=n,hidden=a.get_editor_property('hidden'),p=list(a.get_actor_location().to_tuple()),b=[list(o.to_tuple()),list(e.to_tuple())],components=[])
  for c in a.get_components_by_class(unreal.StaticMeshComponent):
   d=dict(mesh=c.static_mesh.get_path_name() if c.static_mesh else '',mats=[c.get_material(i).get_path_name() if c.get_material(i) else '' for i in range(c.get_num_materials())],p=list(c.get_world_location().to_tuple()))
   if isinstance(c,unreal.InstancedStaticMeshComponent):
    d['instances']=[dict(i=i,p=list(c.get_instance_transform(i,True).translation.to_tuple())) for i in range(c.get_instance_count()) if c.get_instance_transform(i,True).translation.z<700]
   row['components'].append(d)
  out.append(row)
json.dump(out,open('D:/dvor2007_work/auto/s29/audit2.json','w'),indent=2)
for n in ['S26_Till','S12_Block_C_East_SM_WindowWide01_Glass']:
 a=aa[n];print(n,a.get_actor_location())
print('done',len(out))
