"""Remove obsolete clutter/collision, repair parked assemblies, and establish dusk."""
removed=[];disabled=[]
for a in all_actors():
    n=label(a)
    # Explicitly disable archived geometry in both editor and game.
    if a.hidden and a.get_class().get_name() in ['StaticMeshActor','Actor']:
        for c in a.get_components_by_class(unreal.StaticMeshComponent):
            c.set_visibility(False);c.set_hidden_in_game(True);c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        a.set_actor_enable_collision(False)
    if re.search('Laundry|Clothesline',n,re.I):
        hide20(a,'remove hanging laundry');removed.append(n)
    if re.search('^(Tree_(Maple|Birch)_|S16G_AutumnTree_)',n) and (a.hidden or not smc(a).is_visible()):
        a.set_actor_enable_collision(False)
        for c in a.get_components_by_class(unreal.PrimitiveComponent):c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        disabled.append(n)
    # These were old service editor glyphs, not leaves. Retain the real decal.
    for c in a.get_components_by_class(unreal.BillboardComponent):c.set_visibility(False);c.set_hidden_in_game(True)
for n in ['S16_PG_Buratino','S16_PG_Wolf','S16_PG_Hare','S16_DominoTable','S16_DominoChair_0','S16_DominoChair_1','S16_DominoChair_2','S16_DominoChair_3']:
    a=one(n)
    if a:hide20(a,'clear unrelated clutter and overlapping playground furniture')
# All exported parts share the original body-space origin.
car=one('S15_Car_VAZ2104')
for a in find('^S15_Car_VAZ2104_part'):
    a.set_actor_transform(car.get_actor_transform(),False,False)
    smc(a).set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
# Matiz: parked along the south curb, nose toward the open drive lane.
matiz=one('S14_DrivableCar_Matiz')
matiz.set_actor_location(V(1450,-3915,135),False,False);matiz.set_actor_rotation(R(0,180),False)
for c in matiz.get_components_by_class(unreal.LightComponent):c.set_visibility(False)
# Late evening. Fixed exterior exposure prevents the dark sky being lifted to noon.
sun=one('LGT_Sun');sun.set_actor_rotation(R(8,-145),False)
sun.light_component.set_editor_property('intensity',0.12)
sun.light_component.set_editor_property('temperature',8500.0)
sky=one('LGT_SkyLight').light_component;sky.set_editor_property('intensity',0.12);sky.recapture_sky()
fog=one('SKY_HeightFog').component
fog.set_editor_property('fog_density',0.026)
fog.set_editor_property('fog_height_falloff',0.16)
fog.set_editor_property('fog_inscattering_luminance',unreal.LinearColor(0.045,0.035,0.025,1))
fog.set_editor_property('volumetric_fog_extinction_scale',1.0)
for a in all_actors():
    if not isinstance(a,unreal.Light):continue
    n=label(a);c=a.light_component
    if n.startswith('StreetLight_') or n.startswith('LampPost_'):
        c.set_editor_property('intensity',460.0);c.set_editor_property('use_temperature',True)
        c.set_editor_property('temperature',2300.0 if sum(map(ord,n))%3 else 4300.0)
        c.set_editor_property('volumetric_scattering_intensity',1.2)
    elif 'EntranceLamp' in n:c.set_editor_property('intensity',85.0)
s=one('PPV_Global').settings
for p,v in [('auto_exposure_min_brightness',2.0),('auto_exposure_max_brightness',2.0),('auto_exposure_bias',0.0),('bloom_intensity',0.3),('vignette_intensity',0.25)]:
    s.set_editor_property('override_'+p,True);s.set_editor_property(p,v)
one('PPV_Global').set_editor_property('settings',s)
LES.editor_set_game_view(True)
note('laundry removed: %d; invisible tree colliders disabled: %d; VAZ assembled; Matiz parked with lights off; late evening set'%(len(removed),len(disabled)))
