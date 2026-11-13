import unreal,json
old=[]
for label,i in [('S13_Block_C_East_WIN_warmc',10),('S13_Block_C_East_WIN_curtG',3),('S13_Block_C_East_WIN_dark',3)]:
 a=aa[label];c=a.get_components_by_class(unreal.InstancedStaticMeshComponent)[0];t=c.get_instance_transform(i,True)
 old.append(dict(actor=label,index=i,pos=t.translation.to_tuple(),rotation=t.rotation.rotator().to_tuple(),scale=t.scale3d.to_tuple()))
 a.modify();c.modify();t.scale3d=V(0,0,0);c.update_instance_transform(i,t,True,True,True)
json.dump(old,open('D:/dvor2007_work/auto/s29/window_backplate_originals.json','w'),indent=2)
assert unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
r={}
for a in aa.values():
 for c in a.get_components_by_class(unreal.StaticMeshComponent):
  m=c.static_mesh
  if m:
   p=m.get_path_name()
   if not any(s in p for s in ['/PostSovietWorld/Meshes/SM_Wall','/Engine/','/Geometry/','/Prologue29/']):
    r.setdefault(p,[]).append([a.get_actor_label(),a.get_actor_location().to_tuple()])
json.dump(r,open('D:/dvor2007_work/auto/s29/static_audit.json','w'),indent=2)
print('REMOVED_BACKPLATES',old)
print('STATIC_MESHES',list(r))
