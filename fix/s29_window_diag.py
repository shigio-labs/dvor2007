import unreal,json
exec(compile(open('E:/dvor2007/fix/s29_scene.py',encoding='utf8').read().split("LS.set_current_level_by_name('L_ShopInterior')")[0],'helpers','exec'))
r=[]
for a in aa.values():
 p=a.get_actor_location()
 for c in a.get_components_by_class(unreal.PrimitiveComponent):
  o,e,radius=unreal.SystemLibrary.get_component_bounds(c)
  if abs(o.x-492.769)<e.x+5 and abs(o.y+15)<e.y+200 and abs(o.z-600)<e.z+20:
   r.append({'a':a.get_actor_label(),'class':a.get_class().get_name(),'c':c.get_name(),'bounds':[str(o),str(e)],'loc':str(p),'visible':c.is_visible(),'hidden':a.get_editor_property('hidden'),'mesh':str(getattr(c,'static_mesh',None)),'materials':[str(x) for x in c.get_materials()] if isinstance(c,unreal.MeshComponent) else []})
json.dump(r,open('D:/dvor2007_work/auto/s29/window_occluders.json','w'),indent=2)
print('NEAR WINDOW',len(r))
print('ALL SKELETALS',[(a.get_actor_label(),str(a.get_actor_location()),str(c.get_skinned_asset()),a.get_editor_property('hidden')) for a in aa.values() for c in a.get_components_by_class(unreal.SkeletalMeshComponent)])

