exec(compile(open('E:/dvor2007/fix/s27_common.py',encoding='utf8').read(),'s27_common','exec'))
uvcode=r'''
float3 a=abs(N);float2 p=a.z>max(a.x,a.y)?P.xy:(a.x>a.y?P.yz:P.xz);
float2 f=float2(frac((p.x+5181.818)/363.636),1-frac((p.y-120)/280));
return float2(.115,.168)+float2(.774,.718)*f;
'''
root='/Game/PostSovietWorld/Textures/T_WallPlain01_WallOutside01_'
def tiled_inputs(m):
 wp=ex(m,unreal.MaterialExpressionWorldPosition);vn=ex(m,unreal.MaterialExpressionVertexNormalWS)
 uv=custom(m,['P','N'],uvcode,unreal.CustomMaterialOutputType.CMOT_FLOAT2);link(wp,uv,'P');link(vn,uv,'N')
 t=ex(m,unreal.MaterialExpressionTextureSample,texture=EA.load_asset(root+'BC'));link(uv,t,'UVs')
 nt=ex(m,unreal.MaterialExpressionTextureSample,texture=EA.load_asset(root+'Norm'),sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL);link(uv,nt,'UVs')
 return wp,vn,t,nt
# Atlas padding is not part of the tile surface: exclude it before world projection.
m=material('M_PanelTileWeathered');m.set_editor_property('tangent_space_normal',False)
wp,vn,t,nt=tiled_inputs(m)
c=custom(m,['P','N','T'],r'''
float3 a=abs(N);float2 p=a.z>max(a.x,a.y)?P.xy:(a.x>a.y?P.yz:P.xz);
float2 f=frac(float2((p.x+5181.818)/363.636,(p.y-120)/280));
float2 edge=min(f,1-f)*float2(363.636,280);
float joint=1-smoothstep(2,3.6,min(edge.x,edge.y));
return lerp(T,float3(.03,.032,.03),joint);
''');link(wp,c,'P');link(vn,c,'N');link(t,c,'T','RGB');out(c,m,MP.MP_BASE_COLOR)
n=custom(m,['T','N'],'float3 a=abs(N);float3 v=normalize(float3(T.xy*.3,T.z));return normalize(a.z>max(a.x,a.y)?float3(v.x,v.y,v.z*sign(N.z)):(a.x>a.y?float3(v.z*sign(N.x),v.x,-v.y):float3(v.x,v.z*sign(N.y),-v.y)));')
link(nt,n,'T','RGB');link(vn,n,'N');out(n,m,MP.MP_NORMAL);out(const(m,.85),m,MP.MP_ROUGHNESS);out(const(m,.28),m,MP.MP_SPECULAR);finish(m)
# The remaining lower panels contain painted window masks. Preserve the original
# window/frame/emissive logic, replacing only the wall surface and its normal map.
parent_path=BASE+'/M_PanelWindowTile'
parent=EA.load_asset(parent_path) if EA.does_asset_exist(parent_path) else EA.duplicate_asset('/Game/Dvor2007/Materials/S11/M_Dvor_Facade',parent_path)
parent.modify()
main=next(e for e in MEL.get_material_expressions(parent) if isinstance(e,unreal.MaterialExpressionCustom) and 'float3 bt =' in e.get_editor_property('code'))
if 'S27_NATIVE_TILES' not in main.get_editor_property('code'):
 wp,vn,t,nt=tiled_inputs(parent)
 ins=list(main.get_editor_property('inputs'))
 for name in ['TileColor','TileNormal']:
  i=unreal.CustomInput();i.set_editor_property('input_name',name);ins.append(i)
 main.modify();main.set_editor_property('inputs',ins)
 code=main.get_editor_property('code').replace('float3 fc =','// S27_NATIVE_TILES: keep the existing window masks below.\ncol = TileColor;\nfloat3 fc =')
 code=code.replace('float cr = Texture2DSample(ConcR,ConcRSampler,wuv).r;','float cr = .85;')
 code=code.replace('float2 ns = Texture2DSample(ConcN,ConcNSampler,wuv).rg*2.0-1.0;','float2 ns = TileNormal.xy;')
 code=code.replace('ns *= 0.6*','ns *= 0.3*')
 main.set_editor_property('code',code)
 link(t,main,'TileColor','RGB');link(nt,main,'TileNormal','RGB')
finish(parent)
changed=[]
for a in list(actors.values()):
 if not a.get_actor_label().startswith('Block_A_West_P_'):continue
 for c in a.get_components_by_class(unreal.StaticMeshComponent):
  for i in range(c.get_num_materials()):
   old=c.get_material(i)
   if not old or not isinstance(old,unreal.MaterialInstanceConstant):continue
   original=old.get_name().removeprefix('S27_')
   if not original.startswith('MI_Panel_'):continue
   path=BASE+'/S27_'+original
   mi=EA.load_asset(path) if EA.does_asset_exist(path) else EA.duplicate_asset(old.get_path_name().split('.')[0],path)
   mi.modify();MEL.set_material_instance_parent(mi,parent);MEL.update_material_instance(mi);EA.save_loaded_asset(mi,False)
   a.modify();c.modify();c.set_material(i,mi);changed.append(a.get_actor_label())
# Last work corner was too close to the old planter. Place it beyond that planter.
x,y=4730,2310;i=2
mesh('WorkPallet_2','/Game/PostSovietWorld/Meshes/Port/SM_Pallet1',(x,y,0),size=(115,78,14),yaw=19,col=True)
mesh('WorkCrate_2','/Game/Dvor2007/ThirdParty/Wave2/Props/CardboardBox/cardboard_box_01_1k/StaticMeshes/cardboard_box_01_1k',(x+8,y+4,14),height=46,yaw=34,col=True,loose=True)
mesh('WorkCan_2','/Game/PostSovietWorld/Meshes/Furniture/SM_Canistre',(x-85,y+25,0),height=44,yaw=86,col=True,loose=True)
for j in range(2):mesh('WorkTyre_2_%d'%j,'/Game/PostSovietWorld/Meshes/Port/SM_Tire_01',(x+105,y+28,j*19),size=(63,63,19),yaw=46+j*31,col=True)
save();json.dump({'original_window_shader_preserved':True,'panel_instances_overridden':changed,'work_corner_2':[4730,2310]},open(OUT+'/facade_final.json','w'),indent=2)
print('FACADE FINAL',len(changed),'panel batches; atlas padding excluded; window details preserved')
