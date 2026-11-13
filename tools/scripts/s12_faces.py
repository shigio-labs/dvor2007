import unreal as U, json, os, math, collections
OUT=os.environ['DVOR_OUT']
U.EditorLevelLibrary.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
E=U.get_editor_subsystem(U.EditorActorSubsystem)
faces=collections.defaultdict(lambda:{'n':0,'u0':1e9,'u1':-1e9,'z0':1e9,'z1':-1e9,'w':collections.Counter(),'h':collections.Counter(),'types':collections.Counter(),'mi':collections.Counter()})
other=[]
for a in E.get_all_level_actors():
  l=a.get_actor_label()
  isms=a.get_components_by_class(U.InstancedStaticMeshComponent)
  if not isms: continue
  for c in isms:
    m=c.get_editor_property('static_mesh');mn=m.get_name() if m else None
    mats=[x.get_name() if x else None for x in c.get_materials()]
    cnt=c.get_instance_count()
    if mn!='Plane':
      other.append((l,c.get_name(),mn,mats[:2],cnt));continue
    for i in range(cnt):
      t=c.get_instance_transform(i,True)
      n=t.rotation.rotate_vector(U.Vector(0,0,1))
      s=t.scale3d;loc=t.translation
      # plane 100x100 local XY
      ax=t.rotation.rotate_vector(U.Vector(1,0,0));ay=t.rotation.rotate_vector(U.Vector(0,1,0))
      nk=(round(n.x),round(n.y),round(n.z))
      if abs(nk[0])==1: pc=round(loc.x);u=loc.y
      elif abs(nk[1])==1: pc=round(loc.y);u=loc.x
      else: pc=round(loc.z);u=loc.x
      # sizes: which local axis is vertical
      wx=abs(s.x)*100;wy=abs(s.y)*100
      if abs(ax.z)>0.9: h,w=wx,wy
      else: h,w=wy,wx
      key=(nk,pc)
      f=faces[key];f['n']+=1;f['u0']=min(f['u0'],u-w/2);f['u1']=max(f['u1'],u+w/2);f['z0']=min(f['z0'],loc.z-h/2);f['z1']=max(f['z1'],loc.z+h/2)
      f['w'][round(w)]+=1;f['h'][round(h)]+=1;f['types'][l.split('_P_')[-1] if '_P_' in l else l]+=1;f['mi'][mats[0]]+=1
res=[]
for k,f in sorted(faces.items(),key=lambda kv:(kv[0][0],kv[0][1])):
  res.append({'normal':k[0],'plane':k[1],'n':f['n'],'u':[round(f['u0']),round(f['u1'])],'z':[round(f['z0']),round(f['z1'])],'w':dict(f['w'].most_common(6)),'h':dict(f['h'].most_common(4)),'types':dict(f['types'].most_common(8))})
json.dump({'faces':res,'other':other},open(os.path.join(OUT,'faces.json'),'w'),indent=0,default=str)
for r in res: U.log('DVOR_F '+json.dumps(r))
U.log('DVOR_O %d other ISM comps'%len(other))
for o in other[:80]: U.log('DVOR_O '+json.dumps(o,default=str))
