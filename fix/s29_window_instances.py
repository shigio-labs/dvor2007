import json,unreal
r=[]
for name,a in aa.items():
 if ('Block_C_East' in name):
  for c in a.get_components_by_class(unreal.InstancedStaticMeshComponent):
   for i in range(c.get_instance_count()):
    t=c.get_instance_transform(i,True);p=t.translation
    if abs(p.y+50)<110 and abs(p.z-570)<150 and any(abs(p.x-x)<100 for x in [492.769,1073.077,-667.846]):
     r.append([name,i,p.to_tuple(),t.scale3d.to_tuple(),t.rotation.rotator().to_tuple()])
print(json.dumps(r))
