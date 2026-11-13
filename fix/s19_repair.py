"""Stage 19: deterministic repairs on the current editor scene; requires s18_lib helpers.
Backups are made before this script. Original generated meshes/textures stay intact.
"""
import unreal, json, os
LOG19=[]
def note(s):
    print(s);LOG19.append(s)
def visible(a):
    return not a.hidden and (not smc(a) or smc(a).is_visible())
def unique(lbl):
    found=[a for a in all_actors() if label(a)==lbl and visible(a)]
    if len(found)!=1:raise RuntimeError('Expected one visible actor: %s (%d)'%(lbl,len(found)))
    return found[0]
def place19(a,x,y,bottom,yaw=None):
    if yaw is not None:a.set_actor_rotation(R(0,yaw),False)
    o,e=bnds(a);l=a.get_actor_location()
    a.set_actor_location(V(l.x+x-o.x,l.y+y-o.y,l.z+bottom-o.z+e.z),False,False)
    note('placed '+label(a)+' '+str(r1(a.get_actor_location())))

# A hidden duplicate had the same label: prior dict(label -> actor) edited the wrong car.
volgas=[a for a in all_actors() if label(a)=='S16G_Car_gaz24_volga']
for a in volgas:
    if not visible(a):
        a.set_actor_label('S19_Archived_GAZ24_Duplicate')
        a.set_folder_path('Archive/S19/HiddenDuplicates')
        a.set_is_temporarily_hidden_in_editor(True)
place19(unique('S16G_Car_gaz24_volga'),-518.3,-3335,0)

# Collision-only safety walls were rendered with the editor checkerboard material.
for a in find('COL_Rail'):
    for c in a.get_components_by_class(unreal.PrimitiveComponent):
        c.set_visibility(False);c.set_hidden_in_game(True)
    note('hidden collision visual; collision retained: '+label(a))

# A specified HDRI and real-time capture were enabled simultaneously. Use the authored
# overcast HDRI as the dynamic sky source, so shadowed facades receive stable fill.
sky=unique('LGT_SkyLight').light_component
sky.set_mobility(unreal.ComponentMobility.MOVABLE)
sky.set_editor_property('real_time_capture',False)
sky.set_editor_property('source_type',unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP)
sky.set_editor_property('intensity',1.5)
sky.set_editor_property('light_color',unreal.Color(245,248,255,255))
sky.recapture_sky()
sun=unique('LGT_Sun');sun.set_actor_rotation(R(-18,-145),False)
sun.light_component.set_editor_property('intensity',18.0)
sun.light_component.set_editor_property('light_color',unreal.Color(255,255,255,255))
sun.light_component.set_editor_property('temperature',6800.0)
sun.light_component.set_editor_property('light_source_angle',12.0)
for a in all_actors():
    if not isinstance(a,unreal.Light):continue
    n=label(a);c=a.light_component
    if n.startswith('StreetLight_') or n.startswith('LampPost_'):
        c.set_editor_property('intensity',240.0)
        c.set_editor_property('light_color',unreal.Color(255,255,255,255))
        c.set_editor_property('temperature',2400.0)
        c.set_editor_property('volumetric_scattering_intensity',0.35)
    elif 'EntranceLamp' in n:
        c.set_editor_property('intensity',70.0)
        c.set_editor_property('temperature',2800.0)
        c.set_editor_property('volumetric_scattering_intensity',0.3)
    elif n=='LGT_Ceiling_On':c.set_editor_property('intensity',150.0)
    elif n=='LGT_DeskLamp_Spot':c.set_editor_property('intensity',75.0)
fog=unique('SKY_HeightFog').component
fog.set_editor_property('fog_density',0.012)
fog.set_editor_property('volumetric_fog_extinction_scale',0.6)
s=unique('PPV_Global').settings
for p,v in [('auto_exposure_min_brightness',-1.0),('auto_exposure_max_brightness',6.0),('auto_exposure_bias',0.0),('bloom_intensity',0.2),('vignette_intensity',0.2)]:
    s.set_editor_property('override_'+p,True);s.set_editor_property(p,v)
unique('PPV_Global').set_editor_property('settings',s)
note('balanced overcast HDRI, sun, practical lights and fog')
with open(S18_OUT+'/repair_log.json','w',encoding='utf-8') as f:json.dump(LOG19,f,ensure_ascii=False,indent=2)
print('saved',unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True))
