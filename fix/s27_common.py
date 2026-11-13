import unreal,json,math,random,os,re
EA=unreal.EditorAssetLibrary;MEL=unreal.MaterialEditingLibrary
EAS=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
AT=unreal.AssetToolsHelpers.get_asset_tools()
V=unreal.Vector;R=unreal.Rotator;MP=unreal.MaterialProperty
OUT='D:/dvor2007_work/auto/s27';BASE='/Game/Dvor2007/Environment/S27'
os.makedirs(OUT,exist_ok=True)
actors={a.get_actor_label():a for a in EAS.get_all_level_actors()}
owned=[]
def tags(a,*ts):a.tags=[unreal.Name(t) for t in sorted(set([str(t) for t in a.tags]+list(ts)))]
def actor(name,cls=unreal.StaticMeshActor):
 name='S27_'+name if not name.startswith('S27_') else name
 LES.set_current_level_by_name('L_Courtyard');a=actors.get(name)
 if not a:a=EAS.spawn_actor_from_class(cls,V());a.set_actor_label(name);actors[name]=a
 a.modify();tags(a,'S27Owned');a.set_folder_path('Stage27');owned.append(name)
 for c in a.get_components_by_class(unreal.BillboardComponent)+a.get_components_by_class(unreal.ArrowComponent):
  c.modify();c.set_hidden_in_game(True);c.set_visibility(False)
 return a
def archive(a):
 a.modify();a.set_actor_hidden_in_game(True);a.set_is_temporarily_hidden_in_editor(True);a.set_actor_enable_collision(False)
 tags(a,'S27Archived','NoKnock');a.set_folder_path('Archive/Stage27')
 for c in a.get_components_by_class(unreal.PrimitiveComponent):c.modify();c.set_hidden_in_game(True);c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
def mesh(name,path,pos,size=None,height=None,scale=1,yaw=0,ground=True,mat=None,col=False,loose=False,shadow=True,pivot=False):
 a=actor(name);c=a.static_mesh_component;c.modify();m=EA.load_asset(path);assert m,path;c.set_static_mesh(m)
 bb=m.get_bounding_box();extent=bb.max-bb.min
 if size:sc=V(*(size[i]/max(.01,extent.to_tuple()[i]) for i in range(3)))
 else:sc=V(1,1,1)*(height/extent.z if height else scale)
 rot=R(yaw=yaw);a.set_actor_rotation(rot,False);a.set_actor_scale3d(sc)
 loc=V(*pos)
 if ground:
  local=V(0 if pivot else (bb.min.x+bb.max.x)*.5*sc.x,0 if pivot else (bb.min.y+bb.max.y)*.5*sc.y,bb.min.z*sc.z)
  loc-=unreal.MathLibrary.rotate_angle_axis(local,yaw,V(0,0,1))
 a.set_actor_location(loc,False,True);a.set_actor_hidden_in_game(False);a.set_is_temporarily_hidden_in_editor(False);a.set_actor_enable_collision(col)
 c.set_collision_profile_name('BlockAll' if col else 'NoCollision');c.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS if col else unreal.CollisionEnabled.NO_COLLISION)
 c.set_cast_shadow(shadow)
 if mat:c.set_material(0,EA.load_asset(mat) if isinstance(mat,str) else mat)
 if loose:tags(a,'Knockable')
 else:tags(a,'NoKnock')
 if not col:tags(a,'DvorNoCollide')
 return a
def cube(n,p,size,mat,col=False,shadow=True):
 return mesh(n,'/Game/Dvor2007/Geometry/S25/SM_SolidCubeNanite',p,size=size,mat=mat,col=col,shadow=shadow,ground=False)
def ex(m,cls,**kw):
 e=MEL.create_material_expression(m,cls)
 for k,v in kw.items():e.set_editor_property(k,v)
 return e
def link(a,b,input='',output=''):assert MEL.connect_material_expressions(a,output,b,input),(a,b,input,output)
def out(e,m,prop,output=''):assert MEL.connect_material_property(e,output,prop)
def const(m,v):return ex(m,unreal.MaterialExpressionConstant,r=v)
def color(m,rgb):return ex(m,unreal.MaterialExpressionConstant3Vector,constant=unreal.LinearColor(*rgb,1))
def custom(m,names,code,typ=unreal.CustomMaterialOutputType.CMOT_FLOAT3):
 inputs=[]
 for n in names:
  i=unreal.CustomInput();i.set_editor_property('input_name',n);inputs.append(i)
 return ex(m,unreal.MaterialExpressionCustom,inputs=inputs,code=code,output_type=typ)
def material(name):
 path=BASE+'/'+name
 m=EA.load_asset(path) if EA.does_asset_exist(path) else AT.create_asset(name,BASE,unreal.Material,unreal.MaterialFactoryNew())
 m.modify();MEL.delete_all_material_expressions(m);return m
def finish(m):MEL.recompile_material(m);assert EA.save_loaded_asset(m,False);return m
def decal(name,path,p,w,h,yaw=0,depth=16):
 a=actor(name,unreal.DecalActor);a.set_actor_location(V(*p),False,True);a.set_actor_rotation(R(pitch=-90,yaw=yaw),False)
 c=a.decal;c.modify();c.set_decal_material(EA.load_asset(path));c.set_editor_property('decal_size',V(depth,w/2,h/2));c.set_editor_property('sort_order',3)
 tags(a,'NoKnock','DvorNoCollide');return a
def save():assert unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
