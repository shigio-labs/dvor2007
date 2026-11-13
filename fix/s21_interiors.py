# Reduce lamps AND constrain local adaptation: the old zone went down to EV -1.5.
for n,v in [('S9_Bath_Light',28),('Hall_Light_LGT',32),('S18_Corridor_Light_LGT',18),('Lobby_Light_LGT',48),('S7_LobbyTube_LGT',24)]:
    one(n).light_component.set_editor_property('intensity',v)
for a in find('^Stair_.*Light_LGT'):
    a.light_component.set_editor_property('intensity',48 if 'N' in label(a) else 34)
for name,value in [('EXPO_Stairwell',2.2),('EXPO_Flat',1.4)]:
    a=one(name)
    for p,v in [('ev_min',value),('ev_max',value),('exposure_bias',-.2),('bloom_intensity',.12)]:a.set_editor_property(p,v)
    for c in a.get_components_by_class(unreal.PostProcessComponent):
        s=c.settings;s.set_editor_property('auto_exposure_min_brightness',value);s.set_editor_property('auto_exposure_max_brightness',value);s.set_editor_property('auto_exposure_bias',-.2);c.settings=s
# Blue spikes are the remaining arrow gizmos attached to decals.
for a in all_actors():
    for cls in [unreal.ArrowComponent,unreal.BillboardComponent]:
        for c in a.get_components_by_class(cls):c.set_visibility(False);c.set_hidden_in_game(True)
# Damp ceiling stains and selected cracks, using existing generated decals.
LES.set_current_level_by_name('L_Courtyard')
for i,(x,y,z,yaw,mat,size,pitch) in enumerate([
 (470,-5480,956,0,'/Game/Dvor2007/Materials/S18/MI_S18_Dec_leak_streaks_water',130,90),
 (740,-5180,676,15,'/Game/Dvor2007/Materials/S18/MI_S18_Dec_leak_streaks_water',95,90),
 (500,-4720,376,30,'/Game/Dvor2007/Materials/S18/MI_S18_Dec_leak_streaks_rust',110,90),
 (400,-5425,830,180,'/Game/SovietKitchen/Materials/Decals/Decal_Crack01_Mat',105,0),
 (800,-5210,570,0,'/Game/SovietKitchen/Materials/Decals/Decal_Crack01_Mat',80,0),
 (800,-4810,290,0,'/Game/Dvor2007/Materials/S18/MI_S18_Dec_leak_streaks_water',100,0)]):
    n='S21_Damp_%02d'%i;a=one(n)
    if not a:a=EAS.spawn_actor_from_class(unreal.DecalActor,V(x,y,z),R(pitch,yaw,90));a.set_actor_label(n)
    a.decal.set_decal_material(EAL.load_asset(mat));a.decal.set_editor_property('decal_size',V(8,size/2,size/2))
    for c in a.get_components_by_class(unreal.ArrowComponent):c.set_visibility(False)
# Remove old layered neighbour door geometry; keep architectural jambs.
for a in all_actors():
    n=label(a)
    if re.match(r'S10_Apt[123568]_[WE]_Leaf',n) or re.match(r'S12_Apt[123568]_[WE]_(Leaf|Part|Rosette|Lever|Peephole|Lock)',n):hide21(a,'superseded overlapping door/handle')
    if n.startswith('N400Door_') and not 'Number' in n:hide21(a,'superseded neighbour door hardware')
    if n in ['Op_NeighbourDoor_N400','S8_N400_Door02','S16G_Door_apt_wood_painted_8']:hide21(a,'replace complete door assembly')
# Complete generated doors have one coherent set of baked hardware and textures.
paths=['apt_dermantin','apt_wood_painted','apt_cheap_steel']
for i,(x,y,z,yaw) in enumerate([(405,-5176,120,90),(795,-5176,120,-90),(405,-5176,400,90),(795,-5176,400,-90),(405,-5176,680,90),(795,-5176,680,-90),(560,-5118,400,180)]):
    typ=paths[i%3];p='/Game/Dvor2007/ThirdParty/Meshy/Doors/'+typ+'/SM_'+typ
    a=mesh20('S21_NeighbourDoor_%02d'%i,p,(x,y,z),R(0,yaw),level='L_Courtyard',collision=True,mat='/Game/Dvor2007/Materials/Meshy/M_'+typ)
    b=smc(a).static_mesh.get_bounds().box_extent;a.set_actor_scale3d(V(79/(b.x*2),1,204/(b.z*2)))
    geom_place19(a,x,y,z)
# Apartment uses an existing generated leather door without the A-302 sticker.
skin=one('S17_DoorSkin_Apartment');smc(skin).set_static_mesh(EAL.load_asset('/Game/Dvor2007/ThirdParty/Meshy/Doors/apt_dermantin/SM_apt_dermantin'))
smc(skin).set_material(0,EAL.load_asset('/Game/Dvor2007/Materials/Meshy/M_apt_dermantin'))
b=smc(skin).static_mesh.get_bounds().box_extent
skin.set_actor_scale3d(V(79/(b.x*2),1,204/(b.z*2)));geom_place19(skin,560,-5108,680,yaw=180)
for n in ['S18_Dec_AptNum_11','S18_Dec_AptNum_08','N400Door_NumberPlate']:
    hide21(one(n),'remove old apartment numbering')
LES.set_current_level_by_name('L_Courtyard')
a=one('S21_Number67')
if not a:a=EAS.spawn_actor_from_class(unreal.TextRenderActor,V(560,-5121,897),R(0,-90));a.set_actor_label('S21_Number67')
a.text_render.set_text('67');a.text_render.set_world_size(11);a.text_render.set_horizontal_alignment(unreal.HorizTextAligment.EHTA_CENTER);a.text_render.set_text_render_color(unreal.Color(202,190,151,255))
note('S21: dimmed interior light/exposure; damp ceiling/cracks; removed arrow gizmos; rebuilt neighbour doors; apartment 67')
save20()
