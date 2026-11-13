exec(compile(open('E:/dvor2007/fix/s29_scene.py',encoding='utf8').read().split("LS.set_current_level_by_name('L_ShopInterior')")[0],'helpers','exec'))
LS.set_current_level_by_name('L_Courtyard')
a=aa['S12_Block_C_East_SM_WallWindowWide02'];c=a.get_components_by_class(unreal.InstancedStaticMeshComponent)[0];a.modify();c.modify()
# The panel pivot is its bottom: restore the row above the occupied windows.
for row in json.load(open('D:/dvor2007_work/auto/s29/window_panels_originals.json')):
 tr=unreal.Transform(location=V(*row['pos']),rotation=R(*row['rotation']),scale=V(*row['scale']))
 c.update_instance_transform(row['index'],tr,True,True,True)
 n=aa['S29_LiveWindowWall%d'%row['index']];n.modify();n.set_actor_hidden_in_game(True)
new=[]
for i in range(c.get_instance_count()):
 tr=c.get_instance_transform(i,True);p=tr.translation
 if abs(p.z-400)<1 and abs(p.y+50.571)<1 and any(abs(p.x-x)<1 for x in [1073.077,492.769,-667.846]):
  new.append(dict(index=i,pos=p.to_tuple(),rotation=tr.rotation.rotator().to_tuple(),scale=tr.scale3d.to_tuple()))
  n=actor('LiveWindowLowerWall%d'%i);n.static_mesh_component.modify();n.static_mesh_component.set_static_mesh(EA.load_asset(base+'/SM_LiveWindowPanel29'));n.set_actor_transform(tr,False,True)
  for slot in range(n.static_mesh_component.get_num_materials()):n.static_mesh_component.set_material(slot,EA.load_asset('/Game/PostSovietWorld/Materials/MI_WallWindowWide01'))
  n.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
  tr.scale3d=V(0,0,0);c.update_instance_transform(i,tr,True,True,True)
assert len(new)==3,new
json.dump(new,open('D:/dvor2007_work/auto/s29/window_lower_panels_originals.json','w'),indent=2)
print('LOWER_PANELS',new)
assert unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
