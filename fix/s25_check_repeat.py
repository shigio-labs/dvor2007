import unreal,json
from pathlib import Path
eas=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
def vec(v):return [round(x,3) for x in v.to_tuple()]
def snapshot():
 out={}
 for a in eas.get_all_level_actors():
  components=[]
  for c in a.get_components_by_class(unreal.StaticMeshComponent):
   d={'name':c.get_name(),'loc':vec(c.get_world_location()),'rot':vec(c.get_world_rotation()),'scale':vec(c.get_world_scale()),'collision':str(c.get_collision_profile_name()),'materials':[str(c.get_material(i).get_path_name()) if c.get_material(i) else None for i in range(c.get_num_materials())]}
   if isinstance(c,unreal.InstancedStaticMeshComponent):
    d['instances']=[{'loc':vec(c.get_instance_transform(i,True).translation),'rot':vec(c.get_instance_transform(i,True).rotation.rotator()),'scale':vec(c.get_instance_transform(i,True).scale3d)} for i in range(c.get_instance_count())]
   components.append(d)
  out[a.get_path_name()]={'label':a.get_actor_label(),'loc':vec(a.get_actor_location()),'rot':vec(a.get_actor_rotation()),'scale':vec(a.get_actor_scale3d()),'hidden':a.get_editor_property('hidden'),'tags':sorted(set(str(t) for t in a.tags)),'components':components}
 return out
script=Path('E:/dvor2007/fix/s25_reapply.py')
exec(compile(script.read_text(),str(script),'exec'),{})
before=snapshot()
exec(compile(script.read_text(),str(script),'exec'),{})
after=snapshot()
diff=[{'path':k,'label':after.get(k,before.get(k))['label'],'before':before.get(k),'after':after.get(k)} for k in set(before)|set(after) if before.get(k)!=after.get(k)]
result={'actors_first':len(before),'actors_second':len(after),'owned_first':sum(v['label'].startswith('S25_') for v in before.values()),'owned_second':sum(v['label'].startswith('S25_') for v in after.values()),'identical':not diff,'changed':diff}
Path('D:/dvor2007_work/auto/s25/repeat_check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
print({k:v for k,v in result.items() if k!='changed'})
print('DIFF',[(d['label'],d['path']) for d in diff][:20])
