import unreal,json,re
EA=unreal.EditorAssetLibrary
actors=unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
data=[]
for a in actors:
 n=a.get_actor_label()
 if re.search('S26_|S28_|Fridge|Refrig|Wake|Stand|PlayerStart|Door|Pharm|Aptek|Ped|Babush|Mechanic|WindowLit|WindowGlow|S13_Sil|S13_Smoker|Bed|Bench',n,re.I):
  o,e=a.get_actor_bounds(False)
  d=dict(label=n,cls=a.get_class().get_name(),pos=a.get_actor_location().to_tuple(),rot=a.get_actor_rotation().to_tuple(),bounds=[o.to_tuple(),e.to_tuple()],hidden=a.get_editor_property('hidden'),tags=[str(t) for t in a.tags],components=[])
  for c in a.get_components_by_class(unreal.StaticMeshComponent):
   m=c.static_mesh
   d['components'].append(dict(name=c.get_name(),mesh=m.get_path_name() if m else None,loc=c.get_world_location().to_tuple(),materials=[c.get_material(i).get_path_name() if c.get_material(i) else None for i in range(c.get_num_materials())]))
  for c in a.get_components_by_class(unreal.SkeletalMeshComponent):
   m=c.get_skeletal_mesh_asset();d['components'].append(dict(name=c.get_name(),mesh=m.get_path_name() if m else None,loc=c.get_world_location().to_tuple()))
  data.append(d)
json.dump(data,open('D:/dvor2007_work/auto/s29/scene.json','w'),indent=2)
print('AUDIT',len(data))
for d in data:
 if not d['label'].startswith(('S26_','S28_','S13_')):print(d['label'],d['pos'],d['cls'])
