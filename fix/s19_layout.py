"""Support-aware placement, complete playground equipment, functional fridge skin."""
import unreal, json
def archive19(a,why):
    a.set_actor_hidden_in_game(True);a.set_actor_enable_collision(False)
    a.set_is_temporarily_hidden_in_editor(True)
    for c in a.get_components_by_class(unreal.PrimitiveComponent):
        c.set_visibility(False);c.set_hidden_in_game(True)
    a.set_folder_path('Archive/S19/RedundantProps')
    note('archived '+label(a)+': '+why)
def mesh_bounds19(a):
    bs=[unreal.SystemLibrary.get_component_bounds(c) for c in a.get_components_by_class(unreal.StaticMeshComponent) if c.static_mesh and c.is_visible()]
    if not bs:raise RuntimeError('No visible geometry '+label(a))
    low=[min(o.to_tuple()[i]-e.to_tuple()[i] for o,e,r in bs) for i in range(3)]
    high=[max(o.to_tuple()[i]+e.to_tuple()[i] for o,e,r in bs) for i in range(3)]
    return low,high
def geom_place19(a,x,y,z,scale=None,yaw=None):
    if scale is not None:a.set_actor_scale3d(V(scale,scale,scale))
    if yaw is not None:a.set_actor_rotation(R(0,yaw),False)
    lo,hi=mesh_bounds19(a);l=a.get_actor_location()
    a.set_actor_location(V(l.x+x-(lo[0]+hi[0])/2,l.y+y-(lo[1]+hi[1])/2,l.z+z-lo[2]),False,False)
    note('geometry placed '+label(a)+' bottom='+str(mesh_bounds19(a)[0][2]))

# The source assets already contain two speakers, and one mouse with its pad.
archive19(one('S16K_Mesh_SpeakerL'),'second copy of an already complete stereo pair')
archive19(one('S16K_Mesh_Mouse'),'duplicate mouse intersected the mouse included with the pad')
geom_place19(one('S16K_Mesh_SpeakerR'),762,-4523,756)
geom_place19(one('S16K_Mesh_MousePad'),765,-4566,756,scale=0.82,yaw=0)
geom_place19(one('S16K_Mesh_LCD'),714,-4523,756)
geom_place19(one('S16K_Mesh_Keyboard'),714,-4562,756)
geom_place19(one('S16K_Mesh_DeskLamp'),612,-4530,756)
geom_place19(one('S16K_Mesh_DeskBooks_R'),616,-4570,756,yaw=0)
lo,hi=mesh_bounds19(one('S16K_Mesh_DeskBooks_R'))
geom_place19(one('S16K_Mesh_DeskBooks_L'),616,-4570,hi[2]+0.1,yaw=5)
geom_place19(one('S16K_Mesh_HDDClosed'),641,-4545,756,yaw=0)
geom_place19(one('S16K_Mesh_HDDOpen'),658,-4545,756,yaw=0)
geom_place19(one('S16K_Mesh_Floppies'),648,-4573,756,yaw=0)
geom_place19(one('S16K_Mesh_CDs'),649,-4520,756,scale=0.8,yaw=0)
geom_place19(one('S16K_Mesh_Jewels'),675,-4520,756,yaw=0)
geom_place19(one('S16K_Mesh_Mug'),678,-4572,756,yaw=20)
geom_place19(one('S16K_Mesh_Ashtray'),679,-4546,756)
geom_place19(one('S16K_Mesh_Phone'),743,-4576,756,yaw=-15)
# Decorative bottle components share their parent's transform, but aren't attached.
for host,x,y in [('S16K_Mesh_Soda',783,-4545),('S16K_Mesh_Beer0',694,-4538)]:
    a=one(host);old=a.get_actor_location();geom_place19(a,x,y,756);delta=a.get_actor_location()-old
    for ch in all_actors('L_Flat'):
        if label(ch).startswith(host+'__'):ch.set_actor_location(ch.get_actor_location()+delta,False,False)
one('LGT_DeskLamp_Spot').set_actor_location(V(612,-4543,795),False,False)
one('LGT_DeskLamp_Bounce').set_actor_location(V(641,-4548,781),False,False)
one('LGT_CRT_Glow').set_actor_location(V(714,-4545,782),False,False)

# Put the fridge feet on the same 680 cm floor as the cabinets. Keep hidden old
# internal pieces aligned too, and attach the visible door to the real hinge.
body=one('S17B_Fridge_Body');lo,hi=mesh_bounds19(body);dz=680-lo[2]
for a in find('^S17B_Fridge|^S10_Fridge'):
    if not a.get_attach_parent_actor():a.set_actor_location(a.get_actor_location()+V(0,0,dz),False,False)
door=one('S10_Fridge_Door');skin=one('S17B_Fridge_DoorSkin')
hinge=next(c for c in door.get_components_by_class(unreal.SceneComponent) if c.get_name()=='Hinge')
skin.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
skin.attach_to_component(hinge,'',unreal.AttachmentRule.KEEP_WORLD,unreal.AttachmentRule.KEEP_WORLD,unreal.AttachmentRule.KEEP_WORLD,False)
lo,hi=mesh_bounds19(body)
geom_place19(one('K8_Breadbasket01'),831,-4853,hi[2]+0.1)
geom_place19(one('K8_FoodBox2'),852,-4880,hi[2]+0.1)
note('fridge body grounded, visible door attached to Hinge, top props supported')

# Ground composite actors using visible mesh bounds, excluding editor helper bounds.
for n,x,y,sc in [('PG_LadderFrame',1950,-2750,0.65),('S16_PG_Swing_0',-1900,-2080,0.65),
                  ('PG_Teeter',-300,-2800,1.0),('S16_PG_Swing_1',200,-2800,1.0)]:
    a=one(n)
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        c.set_visibility(True);c.set_hidden_in_game(False)
    geom_place19(a,x,y,6,scale=sc)
if not one('S19_Playground_Swing'):
    LES.set_current_level_by_name('L_Courtyard')
    new_swing=EAS.spawn_actor_from_class(EAL.load_blueprint_class('/Game/PostSovietWorld/Blueprint/BP_Teeter'),V(1500,-2080,6),R(0,90))
    new_swing.set_actor_label('S19_Playground_Swing');new_swing.set_folder_path('Courtyard/S19/Playground')
archive19(one('S16_PG_Carousel'),'incomplete fairground platform; replaced by a complete courtyard swing')
geom_place19(one('S19_Playground_Swing'),1500,-2080,6,scale=0.6,yaw=90)
geom_place19(one('S16_PG_Rocket'),2250,-2100,6)
# The seesaw plank had no support: use a complete existing pivot/base assembly.
archive19(one('S16_PG_Teeter'),'loose seesaw plank without its support')
geom_place19(one('S16_PG_Swing_1'),-1900,-2790,6)
note('playground equipment grounded, reduced oversize frames, replaced incomplete props')
print('saved',unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True))
with open(S18_OUT+'/layout_log.json','w',encoding='utf-8') as f:json.dump(LOG19,f,ensure_ascii=False,indent=2)
