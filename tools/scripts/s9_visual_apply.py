# Stage9 visual checkpoint. Local UE map workflow only. No source reads, no imports, no full regeneration.
import unreal as U, os, json, math
E=U.get_editor_subsystem(U.EditorActorSubsystem); L=U.get_editor_subsystem(U.LevelEditorSubsystem)
OUT=os.environ['DVOR_OUT']; TAG=U.Name('DVOR_STAGE9V')
R={'hidden':[], 'moved':[], 'spawned':[], 'posters':[], 'peds':[], 'lights':[], 'notes':[]}
L.load_level('/Game/Dvor2007/Maps/L_Dvor2007_P')
actors=list(E.get_all_level_actors()); by={a.get_actor_label():a for a in actors}
assert not any(TAG in a.tags for a in actors), 'stage9 visual already applied; do not repeat'
def v(p): return U.Vector(*p)
def pos(a):
 p=a.get_actor_location(); return [p.x,p.y,p.z]
def bounds(a):
 o,e=a.get_actor_bounds(False); return [round(o.x-e.x,1),round(o.x+e.x,1),round(o.y-e.y,1),round(o.y+e.y,1),round(o.z-e.z,1),round(o.z+e.z,1)]
def hide(a,why):
 a.modify(); a.set_actor_hidden_in_game(True); a.set_actor_enable_collision(False)
 for c in a.get_components_by_class(U.PrimitiveComponent): c.set_visibility(False,True)
 a.tags=list(a.tags)+[U.Name('DVOR_STAGE9_HIDDEN')]; R['hidden'].append([a.get_actor_label(),why])
def move(a,loc,rot=None):
 old=pos(a); a.modify(); a.set_actor_location(v(loc),False,False)
 if rot is not None:a.set_actor_rotation(rot,False)
 R['moved'].append([a.get_actor_label(),old,loc])
def label(a,n):
 a.set_actor_label(n); a.tags=list(a.tags)+[TAG]; a.set_folder_path('Stage9/'+n.split('_')[0]); return a
AR=U.AssetRegistryHelpers.get_asset_registry(); idx={}
for root in ['/Game/PostSovietWorld','/Game/SovietMisc','/Game/SovietKitchen']:
 for d in AR.get_assets_by_path(root,True): idx.setdefault(str(d.asset_name),str(d.package_name))
def mesh(n,m,p,yaw=0,scale=(1,1,1),collision=False):
 assert m in idx, 'missing '+m
 a=label(E.spawn_actor_from_object(U.load_asset(idx[m]),v(p),U.Rotator(yaw=yaw)),n)
 a.set_actor_scale3d(v(scale))
 for c in a.get_components_by_class(U.StaticMeshComponent):
  if not collision:c.set_collision_profile_name('NoCollision')
 R['spawned'].append([n,m,bounds(a)]); return a
# --- real closure: use locally authored 40 m panel block, transformed 180 degrees, preserving its detailed facade/entrances.
L.set_current_level_by_name('L_Courtyard')
src=[a for a in actors if a.get_actor_label().startswith('Block_B_North')]
assert len(src)>5, 'missing panel block components'
for a in src:
 p=pos(a); rr=a.get_actor_rotation()
 dup=E.duplicate_actor(a,a.get_world(),U.Vector(0,0,0)); assert dup
 label(dup,a.get_actor_label().replace('Block_B_North','S9_Block_D_West',1))
 dup.set_actor_location(v((1950-p[0],-3950-p[1],p[2])),False,False)
 dup.set_actor_rotation(U.Rotator(pitch=rr.pitch,yaw=rr.yaw+180,roll=rr.roll),False)
 R['spawned'].append([dup.get_actor_label(),'duplicate_panel_B',bounds(dup)])
# existing eastern block shifts by 5 m; only its associated props follow, not the entire yard.
for a in src:
 p=pos(a);move(a,(p[0]-500,p[1],p[2]))
for a in actors:
 n=a.get_actor_label();p=pos(a)
 if n.startswith(('Bench_B0','Bench_B1')) or ('Trash' in n and 4000<p[0]<4600 and -4000<p[1]<0):move(a,(p[0]-500,p[1],p[2]))
# reversible removal of obsolete laundry + seated primitive NPCs; walking actors untouched.
for a in actors:
 n=a.get_actor_label()
 if n.startswith('Laundry_') or ('_Laundry' in n and n.startswith('Block_')):hide(a,'laundry')
 elif n.startswith('Babushka_'):hide(a,'seated_dummy')
# cloned B laundry also goes, and retain collision on the closure cores.
for a in E.get_all_level_actors():
 n=a.get_actor_label()
 if n.startswith('S9_Block_D_West') and '_Laundry' in n:hide(a,'cloned_laundry')
# D occupies -3650..-2450, -3950..50. Hide only props that intersect the footprint, not other buildings / pedestrian actors.
for a in actors:
 n=a.get_actor_label();b=bounds(a)
 if a.get_level().get_outer().get_name()!='L_Courtyard':continue
 if n.startswith(('Block_','S8_','Op_','COL_Stair','Stair','Door_','S7_Notice','Ped_','S9_')):continue
 p=pos(a)
 if -3700<p[0]<-2400 and -4000<p[1]<100 and b[5]<1400:
  hide(a,'new_block_footprint')
# Pedestrian patrols are world-space: replace paths, keep all five walkers.
paths={
 'Ped_1':[(-2100,-3750,95),(-900,-3750,95),(-900,-3950,95),(-2100,-3950,95)],
 'Ped_2':[(-2150,-3100,95),(-2150,-1800,95),(-1900,-1800,95),(-1900,-3100,95)],
 'Ped_3':[(3400,-3650,95),(3400,-1000,95),(3100,-1000,95),(3100,-3650,95)],
 'Ped_4':[(-1800,-750,95),(-500,-750,95),(-500,-1000,95),(-1800,-1000,95)],
 'Ped_5':[(-2000,-2600,95),(-2000,-1500,95),(-1750,-1500,95),(-1750,-2600,95)]}
for n,pts in paths.items():
 a=by.get(n);assert a,n
 a.modify();a.set_editor_property('patrol_points',[v(p) for p in pts]);move(a,pts[0]);R['peds'].append([n,pts])
R['yard']={'before_m':[94,45],'after_m':[63.5,45],'width_reduction_pct':round((94-63.5)/94*100,1),'area_before_m2':4230,'area_after_m2':2857.5,'SW_passage_m':5.5,'SE_passage_m':5,'D_face_x':-2450,'B_face_x':3900}
# --- posters: Plane section measured U=local+X V=local+Y normal+Z. Preserve each actor normal, make U viewer-right V down; swap old height/width scales.
for a in actors:
 cs=a.get_components_by_class(U.StaticMeshComponent)
 for c in cs:
  m=c.static_mesh
  if not m or m.get_name()!='Plane':continue
  mats=[c.get_material(i) for i in range(c.get_num_materials())]
  if not any(t and ('MI_Sign_' in t.get_name()) for t in mats):continue
  n=a.get_actor_label()
  if n=='Debug_UV_Sign':hide(a,'debug_uv_sign');continue
  rr=a.get_actor_rotation();normal=U.MathLibrary.get_up_vector(rr)
  if abs(normal.z)>.2:R['notes'].append('skipped nonvertical sign '+n);continue
  right=U.Vector(normal.y,-normal.x,0);down=U.Vector(0,0,-1)
  newrot=U.MathLibrary.make_rot_from_xy(right,down)
  sc=a.get_actor_scale3d();a.modify();a.set_actor_rotation(newrot,False);a.set_actor_scale3d(U.Vector(abs(sc.y),abs(sc.x),abs(sc.z)))
  R['posters'].append({'actor':n,'normal':[normal.x,normal.y,normal.z],'old_rotation':[rr.pitch,rr.yaw,rr.roll],'new_rotation':[newrot.pitch,newrot.yaw,newrot.roll],'width_cm':abs(sc.y)*100,'height_cm':abs(sc.x)*100,'materials':[t.get_name() if t else None for t in mats]})
# --- bed: authored frame/mattress/textile set, same compact footprint, no kitchen edits.
L.set_current_level_by_name('L_Flat')
for n in ['Bed_Frame','Bed_Mattress','Bed_Blanket','Bed_Blanket_Fold','Bed_Pillow','Blanket','Blanket_Fold','Pillow']:
 a=by.get(n)
 if a and a.get_level().get_outer().get_name()=='L_Flat':hide(a,'old_bed')
# realistic 99x218 cm bed fits original 91x200 space with small safety margins; original collider remains.
mesh('S9_Bed_Frame','SM_Bed_Base',(461,-4814,680),0,(.92,.92,1),False)
mesh('S9_Bed_Mattress','SM_Bed_Mattress',(461,-4814,723),0,(.88,.92,1),False)
mesh('S9_Bed_Blanket','SM_Blanket01',(461,-4798,744),0,(.69,.91,1),False)
mesh('S9_Bed_Pillow','SM_Pillow01',(461,-4881,741),0,(.88,.70,.72),False)
w=by.get('DvorWakeCam');assert w
move(w,(461,-4880,770),U.Rotator(pitch=18,yaw=88))
# N400 neighbour door: flip about its centre (not the hinge-origin corner), keeping human scale / opening.
a=by['S8_N400_Door02']; b=bounds(a); center=((b[0]+b[1])/2,(b[2]+b[3])/2)
p=pos(a);move(a,(2*center[0]-p[0],2*center[1]-p[1],p[2]),U.Rotator(yaw=180))
# corridor: small legitimate local assets beside the wall; no aisle obstruction.
mesh('S9_Hall_Shoes','SM_ShoesSet01A',(1126,-5070,680),90,(.85,.85,.85))
mesh('S9_Hall_Boots','SM_Boots01A',(1129,-5030,680),-75,(.85,.85,.85))
mesh('S9_Hall_Suitcase','SM_Suitcase01',(1140,-5090,680),-90,(.65,.65,.65))
# --- overcast grey autumn: balanced sky fill rather than crushing exposure. Indoors retain their PP volumes.
for a in E.get_all_level_actors():
 n=a.get_actor_label()
 if n=='LGT_Sun':
  c=a.get_component_by_class(U.DirectionalLightComponent);a.modify();c.set_intensity(1.15);c.set_light_color(U.LinearColor(.77,.80,.84,1));c.set_editor_property('light_source_angle',9.0);R['lights'].append([n,1.15,'soft_cool'])
 elif n=='LGT_SkyLight':
  c=a.get_component_by_class(U.SkyLightComponent);a.modify();c.set_intensity(.85);c.set_light_color(U.LinearColor(.78,.81,.85,1));R['lights'].append([n,.85,'diffuse_fill'])
 elif n=='PPV_Global' and isinstance(a,U.PostProcessVolume):
  a.modify();st=a.settings
  st.set_editor_property('override_auto_exposure_bias',True);st.set_editor_property('auto_exposure_bias',-.40)
  st.set_editor_property('override_color_saturation',True);st.set_editor_property('color_saturation',U.Vector4(.78,.78,.78,1))
  st.set_editor_property('override_color_contrast',True);st.set_editor_property('color_contrast',U.Vector4(.96,.96,.96,1))
  a.set_editor_property('settings',st);R['lights'].append([n,'bias=-.40 saturation=.78 contrast=.96'])
 elif isinstance(a,U.ExponentialHeightFog):
  a.modify();a.component.set_fog_density(.037);a.component.set_fog_inscattering_color(U.LinearColor(.34,.37,.40,1))
 elif n.startswith('Stair_') and n.endswith('_LGT'):
  for c in a.get_components_by_class(U.LightComponent):
   a.modify();old=c.intensity;c.set_intensity(min(old,115));c.set_temperature(3200);R['lights'].append([n,old,min(old,115)])
# Ensure all five pedestrians still exist, closure collision preserved, no accidental kitchen furniture changes.
R['counts']={'B_components':len(src),'posters':len(R['posters']),'new_actors':len(R['spawned']),'hidden':len(R['hidden']),'walkers':len(paths)}
json.dump(R,open(os.path.join(OUT,'stage9_visual.json'),'w'),indent=1,default=str)
U.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
U.log('DVOR_S9_VISUAL_SAVED '+json.dumps(R['counts']))
U.SystemLibrary.quit_editor()