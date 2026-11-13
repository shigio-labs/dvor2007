exec(compile(open('E:/dvor2007/fix/s27_common.py',encoding='utf8').read(),'s27_common','exec'))
changes={'archived':[],'facade_slots':[]}
# Flat window cut-outs were placed in world space before the blocks moved.
# They are not rigged residents and are never valid gameplay objects.
for a in list(actors.values()):
 if a.get_actor_label().startswith(('S13_Sil_','S13_Smoker_')):
  archive(a);changes['archived'].append(a.get_actor_label())
# Continuous world-direction cloud field: no latitude/longitude UV, seam or polar pinch.
m=material('M_OvercastSky');m.set_editor_property('shading_model',unreal.MaterialShadingModel.MSM_UNLIT)
m.set_editor_property('two_sided',True);m.set_editor_property('is_sky',True)
q=custom(m,['View','T'],r'''
struct CloudNoise {
 float hash(float3 p){p=frac(p*.1031);p+=dot(p,p.yzx+33.33);return frac((p.x+p.y)*p.z);}
 float noise(float3 p){float3 i=floor(p),f=frac(p);f=f*f*(3-2*f);
 return lerp(lerp(lerp(hash(i),hash(i+float3(1,0,0)),f.x),lerp(hash(i+float3(0,1,0)),hash(i+float3(1,1,0)),f.x),f.y),
 lerp(lerp(hash(i+float3(0,0,1)),hash(i+float3(1,0,1)),f.x),lerp(hash(i+float3(0,1,1)),hash(i+float3(1,1,1)),f.x),f.y),f.z);}
 float fbm(float3 p){float v=0,a=.55;[unroll] for(int k=0;k<4;k++){v+=a*noise(p);p=p*2.03+float3(3.1,7.7,1.3);a*=.48;}return v;}
};
CloudNoise n;float3 d=normalize(-View);float h=saturate(d.z);
float3 p=d*float3(4.7,4.7,2.6)+float3(T*.0018,T*.0007,1.8);
float c=n.fbm(p);float shape=smoothstep(.24,.77,c);
float3 gradient=lerp(float3(.053,.047,.041),float3(.016,.024,.036),pow(h,.55));
float3 clouds=lerp(float3(.017,.021,.028),float3(.050,.054,.060),c);
return lerp(gradient,clouds,shape*.83)*1.4;
''')
link(ex(m,unreal.MaterialExpressionCameraVectorWS),q,'View');link(ex(m,unreal.MaterialExpressionTime),q,'T');out(q,m,MP.MP_EMISSIVE_COLOR);finish(m)
a=actors['S24_EveningSky'];a.modify();a.static_mesh_component.modify();a.static_mesh_component.set_material(0,m)
tags(a,'NoKnock','DvorNoCollide');changes['sky_material']=m.get_path_name()
# Weathered small tiles and structural panel seams use centimetres in world space.
# Only exterior surfaces are assigned this material; apartment wallpaper is separate.
m=material('M_PanelTileWeathered');m.set_editor_property('tangent_space_normal',False)
wp=ex(m,unreal.MaterialExpressionWorldPosition);vn=ex(m,unreal.MaterialExpressionVertexNormalWS)
uv=custom(m,['P','N'],'float3 a=abs(N);return (a.z>max(a.x,a.y)?P.xy:(a.x>a.y?P.yz:P.xz))/220;',unreal.CustomMaterialOutputType.CMOT_FLOAT2)
link(wp,uv,'P');link(vn,uv,'N')
base='/Game/Dvor2007/Textures/CC0/PH_precast_concrete_wall/PH_precast_concrete_wall_'
t=ex(m,unreal.MaterialExpressionTextureSample,texture=EA.load_asset(base+'Albedo'));link(uv,t,'UVs')
q=custom(m,['P','N','Tex'],r'''
float3 an=abs(N);float2 p=an.z>max(an.x,an.y)?P.xy:(an.x>an.y?P.yz:P.xz);
float2 cell=floor(p/5.4);float2 f=frac(p/5.4);float2 ed=min(f,1-f)*5.4;
float aa=max(length(fwidth(p)),.025);
float grout=1-smoothstep(.065-aa*.45,.14+aa*.45,min(ed.x,ed.y));
float rand=frac(sin(dot(cell,float2(12.9898,78.233)))*43758.5453);
float detail=clamp(dot(Tex,float3(.30,.59,.11))*1.9,.72,1.24);
float3 col=float3(.265,.272,.263)*detail*lerp(.88,1.08,rand);
col=lerp(col,float3(.105,.110,.104),grout*.82);
float2 panel=frac(float2((p.x+5181.818)/363.636,(p.y-120)/280));
float2 edge=min(panel,1-panel)*float2(363.636,280);
float seam=1-smoothstep(1.65-aa*.3,2.55+aa*.3,min(edge.x,edge.y));
float dirt=(1-smoothstep(0,170,P.z))*.23;
col*=1-dirt;
return lerp(col,float3(.045,.047,.045),seam*.94);
''')
link(wp,q,'P');link(vn,q,'N');link(t,q,'Tex','RGB');out(q,m,MP.MP_BASE_COLOR)
nt=ex(m,unreal.MaterialExpressionTextureSample,texture=EA.load_asset(base+'Normal'),sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL);link(uv,nt,'UVs')
n=custom(m,['T','N'],'float3 a=abs(N);float3 v=normalize(float3(T.xy*.4,T.z));return normalize(a.z>max(a.x,a.y)?float3(v.x,v.y,v.z*sign(N.z)):(a.x>a.y?float3(v.z*sign(N.x),v.x,v.y):float3(v.x,v.z*sign(N.y),v.y)));')
link(nt,n,'T','RGB');link(vn,n,'N');out(n,m,MP.MP_NORMAL)
out(const(m,.88),m,MP.MP_ROUGHNESS);out(const(m,.28),m,MP.MP_SPECULAR);finish(m)
for a in list(actors.values()):
 name=a.get_actor_label()
 if a.get_editor_property('hidden'):continue
 exterior=name.startswith(('S20_Exterior_','S7_KFacadeFill_'))
 wallmodule=name.startswith('S20_Facade_')
 structure=name.startswith('Block_') and any(s in name for s in ['_Core','_HoleFill','_BalParapet','_Plinth','_P_PL'])
 if not (exterior or wallmodule or structure):continue
 for c in a.get_components_by_class(unreal.StaticMeshComponent):
  for i in range(c.get_num_materials()):
   old=c.get_material(i)
   if wallmodule and i!=1:continue
   if not wallmodule and not exterior and old and not any(s in old.get_name() for s in ['FacadeWeathered','PlinthConcrete','PanelHoleFill','PanelTileWeathered']):continue
   a.modify();c.modify();c.set_material(i,m)
   changes['facade_slots'].append({'actor':name,'slot':i,'before':old.get_path_name() if old else None,'after':m.get_path_name()})
# Existing rear gardens were intersected by Block_C when it moved 8 m north.
# Move each complete garden group 2.8 m out beyond the north wall (including proxies).
baseline=json.load(open(OUT+'/scene_before.json',encoding='utf8'));bd={a['name']:a for a in baseline}
moved=[]
for a in list(actors.values()):
 name=a.get_actor_label()
 if not re.search(r'^S22_(Garden_[01]$|GardenLeaves_[01]_|Tree_[01]_|Shrub_[01]_)|^S25_Trunk_S22_Tree_[01]_',name):continue
 old=bd.get(name)
 if not old:continue
 a.modify();a.set_actor_location(V(*old['loc'])+V(0,280,0),False,True);tags(a,'S27Moved');moved.append(name)
changes['rear_garden_moved']=moved
save();json.dump(changes,open(OUT+'/repairs.json','w'),ensure_ascii=False,indent=2)
print('REPAIRED',len(changes['archived']),'orphan cut-outs;',len(changes['facade_slots']),'facade slots;',len(moved),'garden components')
