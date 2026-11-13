import unreal as U, re, collections, json, os
U.EditorLevelLibrary.load_level('/Game/Dvor2007/Maps/L_Dvor2007_P')
E=U.get_editor_subsystem(U.EditorActorSubsystem);MEL=U.MaterialEditingLibrary
acts=list(E.get_all_level_actors())
C=collections.Counter();MATS=collections.defaultdict(set);BL=collections.defaultdict(lambda:[1e9,-1e9,1e9,-1e9,0])
for a in acts:
 l=a.get_actor_label();m=re.match(r'^(.+?)_P_(W1|W2|BD|BL|PL|ST)_\d+_(D|L\d)$',l)
 if not m:continue
 for c in a.get_components_by_class(U.InstancedStaticMeshComponent):
  sm=c.get_editor_property('static_mesh')
  if not sm or sm.get_name()!='Plane':continue
  n=c.get_instance_count()
  for i in range(n):
   t=c.get_instance_transform(i,True);nv=t.rotation.rotate_vector(U.Vector(0,0,1))
   C[(m.group(1),(round(nv.x),round(nv.y)))]+=1
   b=BL[m.group(1)];p=t.translation;b[0]=min(b[0],p.x);b[1]=max(b[1],p.x);b[2]=min(b[2],p.y);b[3]=max(b[3],p.y);b[4]+=1
  mt=c.get_material(0);MATS[m.group(1)].add(mt.get_name() if mt else None)
out={'counts':{'%s %s'%k:v for k,v in C.items()},'bbox':{k:[round(x) for x in v] for k,v in BL.items()},'mats':{k:sorted(map(str,v)) for k,v in MATS.items()}}
# MI_Panel params
pp={}
for p in U.EditorAssetLibrary.list_assets('/Game/Dvor2007/Materials/Instances',False,False):
 n=p.split('/')[-1].split('.')[0]
 if n.startswith('MI_Panel'):
  mi=U.load_asset(p);d={}
  for tn in ('BaseTex','EmissiveTex','NormalTex'):
   try:
    t=MEL.get_material_instance_texture_parameter_value(mi,tn);d[tn]=t.get_name() if t else None
   except Exception:pass
  try:d['parent']=mi.get_editor_property('parent').get_name()
  except Exception:pass
  pp[n]=d
out['panel_mis']=pp
other=collections.Counter()
for a in acts:
 l=a.get_actor_label()
 if l.startswith(('Block_','Tower_','S9_Block','Far')) and '_P_' not in l:other[l.split('_Core')[0].split('_P')[0][:30]]+=1
out['other_block_actors']=dict(other.most_common(40))
for a in acts:
 if a.get_actor_label() in ('Car_Parked_00',):out['car00']=[str(a.get_actor_location()),a.get_level().get_outermost().get_name()]
lamps=[]
for a in acts:
 l=a.get_actor_label()
 if ('Lamp' in l or 'Desk' in l) and a.get_level().get_outermost().get_name().endswith('L_Flat'):
  o,e=a.get_actor_bounds(False);r=a.get_actor_rotation()
  lamps.append([l,a.get_class().get_name(),[round(o.x),round(o.y),round(o.z)],[round(e.x),round(e.y),round(e.z)],[round(r.pitch),round(r.yaw),round(r.roll)]])
out['lamps']=lamps
json.dump(out,open(os.path.join(os.environ['DVOR_OUT'],'probe13.json'),'w'),indent=1,default=str)
U.SystemLibrary.quit_editor()
