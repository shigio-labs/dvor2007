exec(compile(open(r'E:\dvor2007\fix\s21_common.py',encoding='utf-8-sig').read(),'s21_common','exec'))
S18_OUT=r'D:\dvor2007_work\auto\s22';os.makedirs(S18_OUT,exist_ok=True)
assert not one('S22_LayoutApplied'),'Compaction already applied; do not apply twice'
def generic(x,y):
 if not(-5500<x<9000 and -4000<y<6000):return x,y
 xx=600+(x-600)*.82 if -2500<=x<=4000 else (x+558 if x<-2500 else x-612)
 return xx,(-4000+(y+4000)*.78 if y<0 else y-880)
def rule(n,x,y):
 if 'Block_A_' in n:return x,y,1,1
 if 'Block_B_' in n:return x-612,y*.78-880,1,.78
 if 'Block_C_' in n:return x*.82+108,y-880,.82,1
 if 'Block_D_' in n:return x+558,y*.78-880,1,.78
 if 'Block_Far_1' in n:return x-1800,y,1,1
 if 'Block_Far_2' in n:return x,y-1500,1,1
 if 'Block_Far_3' in n:return x-1800,y-1500,1,1
 if re.match(r'S21_Garage_\d',n):
  idx=int(n.split('_')[2]);return x+(43.2 if idx<8 else -612),y-880,1,1
 xx,yy=generic(x,y)
 stretch=any(k in n for k in ['Fence','Curb','Sidewalk','Path','Lawn','PlaygroundBase','Ground_Grass'])
 return xx,yy,(.82 if stretch and -2500<x<4000 else 1),(.78 if stretch and -4000<y<0 else 1)
def xf(n,t):
 p=t.translation;x,y,sx,sy=rule(n,p.x,p.y);t.translation=V(x,y,p.z)
 if sx!=1 or sy!=1:
  # Convert world-axis compression into local scale. All architecture is axis aligned.
  sc=t.scale3d;q=t.rotation
  ax=q.rotate_vector(V(1,0,0));ay=q.rotate_vector(V(0,1,0))
  t.scale3d=V(sc.x*(abs(ax.x)*sx+abs(ax.y)*sy+abs(ax.z)),sc.y*(abs(ay.x)*sx+abs(ay.y)*sy+abs(ay.z)),sc.z)
 return t
changed=[];instances=0
for a in all_actors():
 n=label(a)
 if a.get_editor_property('hidden') or lvl_name(a)!='L_Courtyard' or a.get_attach_parent_actor():continue
 if any(k in n for k in ['Ground_Asphalt','Ground_Base','Ground_Terrain']):continue
 if a.get_class().get_name() in ['WorldSettings','LevelBounds','SkyAtmosphere','DirectionalLight','SkyLight','ExponentialHeightFog']:continue
 ics=a.get_components_by_class(unreal.InstancedStaticMeshComponent)
 if ics:
  for c in ics:
   for i in range(c.get_instance_count()):
    t=c.get_instance_transform(i,True);c.update_instance_transform(i,xf(n,t),True,i==c.get_instance_count()-1,True);instances+=1
  changed.append(n);continue
 t=a.get_actor_transform();old=list(t.translation.to_tuple());t=xf(n,t)
 if list(t.translation.to_tuple())!=old or any(k in n for k in ['Block_B_','Block_C_','Block_D_']):a.set_actor_transform(t,False,True);changed.append(n)
 # Routes are absolute coordinates. Keep pedestrians and vehicle paths on the moved scene.
 for prop in ['patrol_points','waypoints']:
  try:
   points=list(a.get_editor_property(prop));new=[]
   for p in points:
    xx,yy=generic(p.x,p.y);new.append(V(xx,yy,p.z))
   a.set_editor_property(prop,new)
  except:pass
# Remove invalid empty imported PAZ components. These carry no visible geometry.
empties=[]
for a in all_actors():
 for c in a.get_components_by_class(unreal.StaticMeshComponent):
  m=c.static_mesh
  if m and '/bus_paz3205/' in m.get_path_name() and m.get_bounds().box_extent.length()<.001:
   empties.append((label(a),m.get_path_name()));c.set_static_mesh(None);c.set_collision_profile_name('NoCollision')
LES.set_current_level_by_name('L_Courtyard')
a=EAS.spawn_actor_from_class(unreal.TargetPoint,V(0,0,-500));a.set_actor_label('S22_LayoutApplied');a.set_actor_hidden_in_game(True)
json.dump({'actors':changed,'instances':instances,'empty_bus_components':empties,'open_court_before_m':[65,45],'open_court_after_m':[53.3,36.2]},open(S18_OUT+'/compaction.json','w'),ensure_ascii=False,indent=2)
print('COMPACT',len(changed),instances,'EMPTYBUS',len(empties));save20()
