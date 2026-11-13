exec(compile(open('E:/dvor2007/fix/s27_common.py',encoding='utf8').read(),'s27_common','exec'))
paving='/Game/Dvor2007/Materials/Instances/MI_Surf_asphalt_old_33p5x133p5'
soil='/Game/Dvor2007/Materials/S11/MI_S11_Soil'
cube('NorthWalk',(150,-150,4),(5900,190,8),paving,True,False)
cube('GarageBenchPad',(-2400,1560,4),(420,180,8),paving,True,False)
cube('RetailBenchPad',(-5330,-275,4),(420,180,8),paving,True,False)
a=actors['S27_WastePad'];a.modify();a.set_actor_enable_collision(True);a.static_mesh_component.modify();a.static_mesh_component.set_collision_profile_name('BlockAll');a.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS)
# Small tree pits where mature trees stand away from a continuous planting strip.
for i in [9,10,14,17,18]:
 a=actors['S27_Tree_%02d'%i];p=a.get_actor_location()
 cube('TreePit_%02d'%i,(p.x,p.y,3),(320,330,6),soil,False,False)
 for j in range(3):
  dx=[-95,70,115][j];dy=[85,-110,100][j]
  mesh('PitShrub_%02d_%d'%(i,j),'/Game/Dvor2007/Geometry/S20/SM_DeadMaple',(p.x+dx,p.y+dy,6),height=75+j*20,yaw=i*47+j*36,shadow=False,pivot=True)
  decal('PitLeaves_%02d_%d'%(i,j),'/Game/Dvor2007/ThirdParty/Megascans/Autumn/MI_LeafDecal_DryLitter',(p.x+dx,p.y+dy,14),160,140,37*j)
# Shift the working corner out of the last garage; stacks keep their support heights.
for suffix in ['Pallet','Crate','Can','Tyre']:
 for a in actors.values():
  n=a.get_actor_label()
  if n=='S27_Work'+suffix+'_1' or n.startswith('S27_Work'+suffix+'_1_'):
   a.modify();p=a.get_actor_location();p.x+=110+(35 if suffix=='Can' else 0);a.set_actor_location(p,False,True)
# Space the bicycle wheels instead of overlapping two long meshes end to end.
a=actors['S27_Bicycle_0'];a.modify();p=a.get_actor_location();p.x-=55;a.set_actor_location(p,False,True)
# A steel stand gives the bicycles a physical reason to remain upright.
iron='/Game/Dvor2007/Materials/S20/M_BalconyRust'
for i,x in enumerate([-1905,-1710,2020]):
 for j,dx in enumerate([-45,45]):cube('BikeStandPost_%d_%d'%(i,j),(x+dx,-115,46),(4,4,76),iron,False)
 cube('BikeStandTop_%d'%i,(x,-115,84),(94,4,4),iron,False)
save();json.dump({'owned':owned,'note':'Physical support slabs, tree pits, spaced bicycles and corrected garage work corner'},open(OUT+'/support_fixes.json','w'),indent=2)
print('SUPPORT',len(owned),'objects')
