exec(compile(open('E:/dvor2007/fix/s27_common.py',encoding='utf8').read(),'s27_common','exec'))
# Match the original tiled facade kit exactly, including its normal/roughness maps.
# The previous generic concrete normal made the central bay look like masonry.
m=material('M_PanelTileWeathered');m.set_editor_property('tangent_space_normal',False)
wp=ex(m,unreal.MaterialExpressionWorldPosition);vn=ex(m,unreal.MaterialExpressionVertexNormalWS)
uv=custom(m,['P','N'],r'''
float3 a=abs(N);float2 p=a.z>max(a.x,a.y)?P.xy:(a.x>a.y?P.yz:P.xz);
return float2(frac((p.x+5181.818)/363.636),1-frac((p.y-120)/280));
''',unreal.CustomMaterialOutputType.CMOT_FLOAT2)
link(wp,uv,'P');link(vn,uv,'N')
root='/Game/PostSovietWorld/Textures/T_WallPlain01_WallOutside01_'
t=ex(m,unreal.MaterialExpressionTextureSample,texture=EA.load_asset(root+'BC'));link(uv,t,'UVs');out(t,m,MP.MP_BASE_COLOR,'RGB')
nt=ex(m,unreal.MaterialExpressionTextureSample,texture=EA.load_asset(root+'Norm'),sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL);link(uv,nt,'UVs')
n=custom(m,['T','N'],'float3 a=abs(N);float3 v=normalize(float3(T.xy*.45,T.z));return normalize(a.z>max(a.x,a.y)?float3(v.x,v.y,v.z*sign(N.z)):(a.x>a.y?float3(v.z*sign(N.x),v.x,-v.y):float3(v.x,v.z*sign(N.y),-v.y)));')
link(nt,n,'T','RGB');link(vn,n,'N');out(n,m,MP.MP_NORMAL)
rt=ex(m,unreal.MaterialExpressionTextureSample,texture=EA.load_asset(root+'HRM'),sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS);link(uv,rt,'UVs');out(rt,m,MP.MP_ROUGHNESS,'G')
out(const(m,.28),m,MP.MP_SPECULAR);finish(m)
native=EA.load_asset('/Game/PostSovietWorld/Materials/MI_WallWindowNarrow_WallOutsideWindowNarrow_BC')
matched=[]
for a in list(actors.values()):
 if a.get_actor_label().startswith('S20_Facade_'):
  a.modify();c=a.static_mesh_component;c.modify();c.set_material(1,native);matched.append(a.get_actor_label())
# Old straight wire fragments no longer join anything after the compact layout move.
oldw=[]
for a in list(actors.values()):
 if a.get_actor_label().startswith('S16_Wire_'):archive(a);oldw.append(a.get_actor_label())
iron='/Game/Dvor2007/Materials/Instances/MI_Col_S7_Cable'
def rod(name,p0,p1,diam):
 p0=V(*p0);p1=V(*p1);dv=p1-p0
 a=mesh(name,'/Engine/BasicShapes/Cylinder',((p0+p1)*.5).to_tuple(),size=(diam,diam,dv.length()),ground=False,mat=iron,col=False,shadow=False)
 a.set_actor_rotation(unreal.MathLibrary.make_rot_from_z(dv),False);return a
for i,(start,end) in enumerate([((-1800,-4492,1200),(-2100,-86,1150)),((1700,-4492,1120),(2300,-86,1100))]):
 pts=[]
 for k in range(25):
  t=k/24;pts.append(tuple(start[j]*(1-t)+end[j]*t-(4*155*t*(1-t) if j==2 else 0) for j in range(3)))
 for k in range(24):rod('Telecom_%d_%02d'%(i,k),pts[k],pts[k+1],1.2)
 for k,p in enumerate([start,end]):
  cube('TelecomAnchor_%d_%d'%(i,k),p,(18,5,26),iron,False,False)
  rod('TelecomEye_%d_%d'%(i,k),(p[0],p[1]-5,p[2]),(p[0],p[1]+5,p[2]),3)
# Keep a full capsule-width pedestrian lane between the bicycles and the wall.
paving='/Game/Dvor2007/Materials/Instances/MI_Surf_asphalt_old_33p5x133p5'
cube('NorthWalk',(150,-150,4),(5900,210,8),paving,True,False)
for i,x in enumerate([-1905,-1710,2020]):
 mesh('Bicycle_%d'%i,'/Game/SovietMisc/Meshes/Objects/SM_Bicycle0'+str(1+i%2),(x,-215,8),height=105,yaw=0,col=True,loose=True)
 for j,dx in enumerate([-45,45]):cube('BikeStandPost_%d_%d'%(i,j),(x+dx,-245,46),(4,4,76),iron,False)
 cube('BikeStandTop_%d'%i,(x,-245,84),(94,4,4),iron,False)
# Working corners sit beside garage walls, clear of the old concrete planters.
# Supports remain fixed; the crates and cans are the loose hand-sized objects.
for i,(x,y) in enumerate([(-1400,2320),(2200,2470),(4400,2310)]):
 mesh('WorkPallet_%d'%i,'/Game/PostSovietWorld/Meshes/Port/SM_Pallet1',(x,y,0),size=(115,78,14),yaw=5+i*7,col=True)
 a=actors['S27_WorkPallet_%d'%i];a.tags=[t for t in a.tags if str(t)!='Knockable']
 mesh('WorkCrate_%d'%i,'/Game/Dvor2007/ThirdParty/Wave2/Props/CardboardBox/cardboard_box_01_1k/StaticMeshes/cardboard_box_01_1k',(x+8,y+4,14),height=46,yaw=17*i,col=True,loose=True)
 mesh('WorkCan_%d'%i,'/Game/PostSovietWorld/Meshes/Furniture/SM_Canistre',(x-85,y+25,0),height=44,yaw=i*43,col=True,loose=True)
 for j in range(2):
  a=mesh('WorkTyre_%d_%d'%(i,j),'/Game/PostSovietWorld/Meshes/Port/SM_Tire_01',(x+105,y+28,j*19),size=(63,63,19),yaw=i*23+j*31,col=True)
  a.tags=[t for t in a.tags if str(t)!='Knockable']
save();json.dump({'matched_modular_panels':matched,'archived_wires':oldw,'new_cables':2,'wire_segments':48,'work_corners':[[-1400,2320],[2200,2470],[4400,2310]]},open(OUT+'/refinements.json','w'),indent=2)
print('REFINED',len(matched),'native facade panels;',len(oldw),'wire fragments replaced with 2 anchored cables')
