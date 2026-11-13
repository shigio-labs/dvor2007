import unreal,json
out=[]
for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
 n=a.get_actor_label();p=a.get_actor_location()
 if a.get_editor_property('hidden'):continue
 if (350<p.x<850 and -5650<p.y<-4920 and ('Stair' in n or 'Landing' in n or 'Step' in n)) or isinstance(a,unreal.SkyLight) or isinstance(a,unreal.DirectionalLight):
  o,e=a.get_actor_bounds(False);d=dict(n=n,p=list(p.to_tuple()),o=list(o.to_tuple()),e=list(e.to_tuple()))
  for c in a.get_components_by_class(unreal.LightComponent):d['intensity']=c.get_editor_property('intensity')
  out.append(d)
json.dump(out,open('D:/dvor2007_work/auto/s29/routes_geometry.json','w'),indent=2)
print(out)

