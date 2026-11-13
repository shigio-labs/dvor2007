"""Changes following actual gameplay review."""
for n in ['S16K_Mesh_Chair','S16K_Mesh_ChairLeg']:
    one(n).set_actor_rotation(R(0,0),False)
geom_place19(one('S16K_Mesh_DeskBooks_R'),643,-4572,756,yaw=0)
lo,hi=mesh_bounds19(one('S16K_Mesh_DeskBooks_R'))
geom_place19(one('S16K_Mesh_DeskBooks_L'),643,-4572,hi[2]+0.1,yaw=5)
geom_place19(one('S16K_Mesh_DeskLamp'),610,-4528,756,yaw=120)
one('LGT_DeskLamp_Spot').set_actor_location(V(616,-4540,793),False,False)
one('LGT_DeskLamp_Spot').set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(V(616,-4540,793),V(690,-4558,756)),False)
# Floor cladding above the core must be visible rather than covered by a filler slab.
a=one('S9_Bath_TileFloor');show20(a);a.set_actor_location(V(a.get_actor_location().x,a.get_actor_location().y,680.15),False,False)
for n in ['S20_BathCore_Floor','S9_Bath_Core_Floor']:
    a=one(n)
    if a:smc(a).set_material(0,EAL.load_asset('/Game/Dvor2007/Materials/S18/MI_S18_Bath_TileFloor'))
# Brighten ambient fill while retaining sunset instead of full daylight.
sun=one('LGT_Sun');sun.set_actor_rotation(R(-2,-145),False);sun.light_component.set_editor_property('intensity',0.7)
sky=one('LGT_SkyLight').light_component;sky.set_editor_property('intensity',0.7);sky.recapture_sky()
s=one('PPV_Global').settings
s.set_editor_property('auto_exposure_min_brightness',0.6);s.set_editor_property('auto_exposure_max_brightness',0.6)
one('PPV_Global').set_editor_property('settings',s)
# Complete the missing upper exterior bays with the same real modular facade kit.
# Player apartment windows below z=960 are left physically open.
for floor in range(3,9):
    z=120+floor*280
    for bay,x in enumerate([454.54545,818.18182]):
        mesh20('S20_Facade_%d_%d'%(floor,bay),'/Game/PostSovietWorld/Meshes/SM_WallWindowNarrow02',(x,-4526,z),scale=(1.212121,1,1))
        mesh20('S20_FacadeGlass_%d_%d'%(floor,bay),'/Game/PostSovietWorld/Meshes/SM_WindowNarrow01_Glass',(x,-4491,z),scale=(1.212121,1,1))
# A warm bulb reveals food on the shelves; shadowing contains it inside the closed cabinet.
LES.set_current_level_by_name('L_Flat')
lamp=one('S20_FridgeBulb')
if not lamp:lamp=EAS.spawn_actor_from_class(unreal.PointLight,V(859,-4862,777),R(0,0));lamp.set_actor_label('S20_FridgeBulb')
c=lamp.light_component;c.set_mobility(unreal.ComponentMobility.MOVABLE);c.set_editor_property('intensity_units',unreal.LightUnits.CANDELAS)
c.set_editor_property('intensity',1.8);c.set_editor_property('attenuation_radius',74);c.set_editor_property('use_temperature',True);c.set_editor_property('temperature',3600);c.set_editor_property('cast_shadows',True)
note('review: chair corrected; desk lamp cleared; bathroom floor tiled; ambient evening fill raised; missing upper facade bays clad; fridge shelves lit')
