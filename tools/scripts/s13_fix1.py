import unreal as U, json, os, collections
OUT=os.environ['DVOR_OUT']; R={'warn':[]}
EAL=U.EditorAssetLibrary; MEL=U.MaterialEditingLibrary
dst='/Game/Dvor2007/ThirdParty/PolyHaven/_Shared/M_PH_GltfDefault'
if not EAL.does_asset_exist(dst):
    EAL.duplicate_asset('/InterchangeAssets/gltf/M_Default',dst)
pm=U.load_asset(dst)
pm.set_editor_property('used_with_nanite',True); pm.set_editor_property('used_with_instanced_static_meshes',True); pm.set_editor_property('used_with_static_lighting',True)
MEL.recompile_material(pm); R['parent_saved']=EAL.save_loaded_asset(pm)
for p in ['food_apple_01/food_apple_01_1k/Materials/food_apple_01','lemon/lemon_1k/Materials/lemon','long_life_food/long_life_food_1k/Materials/long_life_food','yellow_onion/yellow_onion_1k/Materials/yellow_onion','russian_food_cans_01/russian_food_cans_01_1k/Materials/russian_food_cans_01']:
    mi=U.load_asset('/Game/Dvor2007/ThirdParty/PolyHaven/'+p)
    MEL.set_material_instance_parent(mi,pm); MEL.update_material_instance(mi)
    R.setdefault('mi',[]).append([p.split('/')[-1],mi.get_editor_property('parent').get_path_name(),EAL.save_loaded_asset(mi)])
U.EditorLevelLibrary.load_level('/Game/Dvor2007/Maps/L_Dvor2007_P')
E=U.get_editor_subsystem(U.EditorActorSubsystem)
by={a.get_actor_label():a for a in E.get_all_level_actors()}
c=by.get('Car_Parked_00')
if c:
    lv=c.get_level().get_outermost(); c.modify(); R['car_destroyed']=E.destroy_actor(c)
    R['car_saved']=U.EditorLoadingAndSavingUtils.save_packages([lv],False)
lamp=by['DeskLamp']; smc=lamp.get_component_by_class(U.StaticMeshComponent); mesh=smc.static_mesh; t=smc.get_world_transform()
vs=[]
for sec in range(mesh.get_num_sections(0)):
    v,tri,n,uv,tg=U.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,sec)
    for a,b in zip(v,n): vs.append((t.transform_location(a),t.transform_direction(b),sec))
R['sections']=mesh.get_num_sections(0)
R['mats']=[str(s.material_slot_name) for s in mesh.static_materials]
# bin vertices by x (4cm) with z range and count of downward normals
bins=collections.defaultdict(list)
for p,n,s in vs: bins[int((p.x-700)//4)].append((p,n,s))
R['xbins']=[[700+k*4,len(b),round(min(p.z for p,_,_ in b)),round(max(p.z for p,_,_ in b)),sum(1 for _,n,_ in b if n.z<-0.6),sorted(set(s for _,_,s in b))] for k,b in sorted(bins.items())]
for s in range(mesh.get_num_sections(0)):
    pts=[p for p,_,ss in vs if ss==s]
    R['sec%d'%s]=[len(pts),round(min(p.x for p in pts)),round(max(p.x for p in pts)),round(min(p.y for p in pts)),round(max(p.y for p in pts)),round(min(p.z for p in pts)),round(max(p.z for p in pts))]
dt=by.get('Desk_Top')
if dt: o,e=dt.get_actor_bounds(False); R['desk']=[round(o.x-e.x),round(o.x+e.x),round(o.y-e.y),round(o.y+e.y),round(o.z+e.z)]
json.dump(R,open(os.path.join(OUT,'fix1.json'),'w'),indent=0,default=str)
U.SystemLibrary.quit_editor()
