import unreal as U, json, os
OUT=os.environ['DVOR_OUT']; R={'warn':[]}
EAL=U.EditorAssetLibrary; MEL=U.MaterialEditingLibrary
for p in ['/Game/Dvor2007/ThirdParty/PolyHaven/food_apple_01/food_apple_01_1k/Materials/food_apple_01','/Game/Dvor2007/ThirdParty/PolyHaven/lemon/lemon_1k/Materials/lemon',
 '/Game/Dvor2007/ThirdParty/PolyHaven/long_life_food/long_life_food_1k/Materials/long_life_food','/Game/Dvor2007/ThirdParty/PolyHaven/yellow_onion/yellow_onion_1k/Materials/yellow_onion',
 '/Game/Dvor2007/ThirdParty/PolyHaven/russian_food_cans_01/russian_food_cans_01_1k/Materials/russian_food_cans_01']:
    m=U.load_asset(p)
    if not m: R['warn'].append('missing '+p); continue
    b=m.get_base_material() if not isinstance(m,U.Material) else m
    b.set_editor_property('used_with_nanite',True); b.set_editor_property('used_with_instanced_static_meshes',True)
    MEL.recompile_material(b); R.setdefault('nanite',[]).append([b.get_path_name(),EAL.save_loaded_asset(b)])
U.EditorLevelLibrary.load_level('/Game/Dvor2007/Maps/L_Dvor2007_P')
E=U.get_editor_subsystem(U.EditorActorSubsystem)
by={a.get_actor_label():a for a in E.get_all_level_actors()}
c=by.get('Car_Parked_00')
if c:
    R['car_level']=c.get_level().get_outermost().get_name(); c.modify(); R['car_destroyed']=E.destroy_actor(c)
lamp=by['DeskLamp']; R['lamp_cls']=lamp.get_class().get_name()
smc=lamp.get_component_by_class(U.StaticMeshComponent); mesh=smc.static_mesh; R['lamp_mesh']=mesh.get_path_name()
t=smc.get_world_transform(); R['lamp_xf']=[str(t.translation),str(t.rotation.rotator()),str(t.scale3d)]
vs=[]
for sec in range(mesh.get_num_sections(0)):
    v,tri,n,uv,tg=U.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,sec)
    for a,b in zip(v,n): vs.append((t.transform_location(a),t.transform_direction(b)))
R['nv']=len(vs)
zs=sorted(p.z for p,_ in vs); R['z']= [round(zs[0],1),round(zs[-1],1)]
# histogram along x/y/z to locate the shade
import collections
down=[p for p,n in vs if n.z<-0.6 and p.z>zs[0]+20]
R['ndown']=len(down)
if down:
    cx=sum(p.x for p in down)/len(down); cy=sum(p.y for p in down)/len(down); cz=sum(p.z for p in down)/len(down)
    R['down_c']=[round(cx,1),round(cy,1),round(cz,1)]
    R['down_ext']=[round(min(p.x for p in down)),round(max(p.x for p in down)),round(min(p.y for p in down)),round(max(p.y for p in down)),round(min(p.z for p in down)),round(max(p.z for p in down))]
hi=[p for p,_ in vs if p.z>zs[-1]-15]
R['top_ext']=[round(min(p.x for p in hi)),round(max(p.x for p in hi)),round(min(p.y for p in hi)),round(max(p.y for p in hi))]
lo=[p for p,_ in vs if p.z<zs[0]+5]
R['base_ext']=[round(min(p.x for p in lo)),round(max(p.x for p in lo)),round(min(p.y for p in lo)),round(max(p.y for p in lo))]
for l in ['LGT_DeskLamp_Spot','LGT_DeskLamp_Bounce']:
    a=by[l]; lc=a.get_component_by_class(U.LightComponent)
    d={'loc':str(a.get_actor_location()),'rot':str(a.get_actor_rotation()),'int':lc.intensity,'cls':lc.get_class().get_name(),'shadow':lc.cast_shadows}
    for k in ['inner_cone_angle','outer_cone_angle','attenuation_radius','source_radius','soft_source_radius','source_length','intensity_units','light_color','temperature','use_temperature']:
        try: d[k]=str(lc.get_editor_property(k))
        except Exception: pass
    R[l]=d
json.dump(R,open(os.path.join(OUT,'fix1.json'),'w'),indent=1,default=str)
U.SystemLibrary.quit_editor()
