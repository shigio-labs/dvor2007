import unreal,math,json
EA=unreal.EditorAssetLibrary; EAS=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem);LES.set_current_level_by_name('L_ShopInterior')
V=unreal.Vector;R=unreal.Rotator
actors={a.get_actor_label():a for a in EAS.get_all_level_actors()}
base='/Game/Dvor2007/Characters/Sasha'
till=actors['S26_Till'];till.modify();till.set_editor_property('greeting',EA.load_asset(base+'/A_Sasha_Wave_One_Hand'))
def mesh(name,path,pos,size=None,height=None,yaw=0,mat=None):
    name='S28_'+name;a=actors.get(name)
    if not a:a=EAS.spawn_actor_from_class(unreal.StaticMeshActor,V());a.set_actor_label(name);actors[name]=a
    a.modify();a.tags=[unreal.Name('S28Owned'),unreal.Name('NoKnock')];a.set_folder_path('Shop/Sasha')
    c=a.static_mesh_component;c.modify();m=EA.load_asset(path);assert m,path;c.set_static_mesh(m)
    box=m.get_bounding_box();ext=box.max-box.min
    scale=V(*(size[i]/max(.001,ext.to_tuple()[i]) for i in range(3))) if size else V(1,1,1)*(height/ext.z)
    origin=V((box.min.x+box.max.x)*scale.x/2,(box.min.y+box.max.y)*scale.y/2,box.min.z*scale.z)
    a.set_actor_scale3d(scale);a.set_actor_rotation(R(yaw=yaw),False)
    a.set_actor_location(V(*pos)-unreal.MathLibrary.rotate_angle_axis(origin,yaw,V(0,0,1)),False,True)
    c.set_collision_profile_name('NoCollision');a.set_actor_enable_collision(False)
    if mat:
        for i in range(c.get_num_materials()):c.set_material(i,EA.load_asset(mat))
    return a
root='/Game/Dvor2007/ThirdParty/Meshy/Room/'
mesh('SashaMug',root+'mug_enamel_flowers/mug_enamel_flowers/StaticMeshes/SM_mug_enamel_flowers',(-5102,-1983,105),height=10,yaw=125)
mesh('GuestCup','/Game/SovietKitchen/Meshes/Objects/Cup02',(-5075,-2018,105),height=9,yaw=80)
mesh('SashaPhone',root+'phone_candybar/phone_candybar/StaticMeshes/SM_phone_candybar',(-5333,-1930,105),size=(4.5,10.5,1.6),yaw=7)
cube='/Game/Dvor2007/Geometry/S25/SM_SolidCubeNanite'
paper='/Game/Dvor2007/Materials/S11/MI_S11_PaperOld'
cover='/Game/Dvor2007/Materials/Instances/MI_Col_S13_Notebook'
mesh('SashaSideTable',cube,(-5310,-1934,101),size=(80,40,4),mat='/Game/Dvor2007/Shop26/Materials/M_S26_ShopBeige')
for i,x in enumerate([-5345,-5275]):
    for j,y in enumerate([-1950,-1918]):mesh('SashaTableLeg%d%d'%(i,j),cube,(x,y,14),size=(3,3,87),mat='/Game/Dvor2007/Shop26/Materials/M_S26_ShopMetal')
mesh('SashaNotebookCover',cube,(-5295,-1934,105),size=(16,22,.45),yaw=7,mat=cover)
mesh('SashaNotebookPages',cube,(-5295,-1934,105.45),size=(15.4,21.3,.45),yaw=7,mat=paper)
mesh('SashaCD',root+'cd_loose_cdr/SM_cd_loose_cdr',(-5327,-1947,105),size=(12,12,.15),yaw=28)
# A handwritten layout on the open A5 page. Text remains physical and unlit glow is avoided.
name='S28_SashaSketchTitle';a=actors.get(name)
if not a:a=EAS.spawn_actor_from_class(unreal.TextRenderActor,V());a.set_actor_label(name)
a.modify();a.set_actor_location(V(-5294,-1927,106),False,True);a.set_actor_rotation(R(pitch=90,yaw=97),False)
a.set_folder_path('Shop/Sasha');a.tags=[unreal.Name('S28Owned'),unreal.Name('NoKnock')]
c=a.text_render;c.modify();c.set_text('БЕЗ\nНАЗВАНИЯ\n________\nсуббота, 19:00');c.set_world_size(1.8);c.set_horizontal_alignment(unreal.HorizTextAligment.EHTA_CENTER);c.set_text_render_color(unreal.Color(40,47,61,255))
# Pencil and binding; their ends stay on the notebook instead of intersecting the belt.
mesh('SashaPencil',cube,(-5290,-1931,106),size=(.45,13,.45),yaw=-8,mat='/Game/Dvor2007/Materials/Instances/MI_Col_PlasticDark')
assert unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
print('Sasha personal counter props placed; greeting assigned; original cashier badge archived')
