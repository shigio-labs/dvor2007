"""Bare trees, real Megascans litter, and wind-driven falling leaf cards."""
rng20=random.Random(200711)
treepath='/Game/Dvor2007/Geometry/S20/SM_DeadMaple'
if not EAL.does_asset_exist(treepath):EAL.duplicate_asset('/Game/PostSovietWorld/Meshes/SM_TreeMapleDead',treepath)
treeasset=EAL.load_asset(treepath)
treeasset.get_editor_property('body_setup').set_editor_property('collision_trace_flag',unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
EAL.save_loaded_asset(treeasset,False)
# Keep footpaths, doors, driving lanes, swings and climbing frames clear.
trees20=[(-2350,-2500),(-1650,-1900),(-1100,-2870),(-580,-1820),(360,-1900),(1030,-2750),(2550,-1900),(2850,-2680),(-1900,-4290),(-850,-4290),(1775,-4380),(3070,-4290),(-2550,-410),(-1200,-410),(550,-410),(2780,-410),(4650,-1900),(4650,-3000)]
for i,(x,y) in enumerate(trees20):
    sc=rng20.uniform(0.9,1.25)
    a=mesh20('S20_BareTree_%02d'%i,treepath,(x,y,0),R(0,rng20.uniform(0,360)),(sc,sc,sc),collision=True)
    geom_place19(a,x,y,6 if -3250<y<-1500 and x<3100 else 0)
for i in range(32):
    x=-2800+i*190
    if 320<x<850 or 3150<x<3700:continue
    y=-4350+rng20.uniform(-25,30);sc=rng20.uniform(0.18,0.3)
    a=mesh20('S20_DryShrub_%02d'%i,treepath,(x,y,0),R(0,rng20.uniform(0,360)),(sc,sc,sc),collision=False)
    geom_place19(a,x,y,0)
for n in ['S16_Cardboard_1','S16_PG_Monkey']:
    if one(n):hide20(one(n),'clear surplus playground clutter')
aut='/Game/Dvor2007/ThirdParty/Megascans/Autumn/'
litter20=[EAL.load_asset(aut+'MI_LeafDecal_'+n) for n in ['Scatter','DryLitter','Poplar']]
for a in find('^LeafDecal_|^S16_Leaf_'):
    if isinstance(a,unreal.DecalActor):
        a.decal.set_decal_material(rng20.choice(litter20))
        a.decal.set_editor_property('decal_size',V(25,rng20.uniform(55,85),rng20.uniform(70,115)))
        for c in a.get_components_by_class(unreal.BillboardComponent):c.set_visibility(False)
LES.set_current_level_by_name('L_Courtyard')
for i in range(120):
    # Broken, irregular accumulations along edges, not a uniform carpet on roads.
    x=rng20.uniform(-2800,3400)
    y=rng20.choice([-4140,-3200,-1490,-640])+rng20.uniform(-55,55)
    a=one('S20_Litter_%03d'%i)
    if not a:a=EAS.spawn_actor_from_class(unreal.DecalActor,V(x,y,16),R(-90,rng20.uniform(0,360)));a.set_actor_label('S20_Litter_%03d'%i)
    a.decal.set_decal_material(litter20[i%3]);a.decal.set_editor_property('decal_size',V(28,rng20.uniform(65,130),rng20.uniform(65,105)))
    a.decal.set_editor_property('sort_order',2);a.set_folder_path('S20/Autumn/Litter')
    for c in a.get_components_by_class(unreal.BillboardComponent):c.set_visibility(False)
# One scanned leaf per card; animated rotation, drift, fall and end-of-life fade.
fall20=material20('M_FallingMaple')
fall20.set_editor_property('blend_mode',unreal.BlendMode.BLEND_MASKED);fall20.set_editor_property('two_sided',True)
base=ex20(fall20,unreal.MaterialExpressionTextureSample,texture=EAL.load_asset(aut+'Maple/Maple_Leaf_qkgmI2_BaseColor'))
tint=ex20(fall20,unreal.MaterialExpressionMultiply);link20(base,tint,'A','RGB');link20(color20(fall20,(1.35,0.58,0.12)),tint,'B');output20(tint,fall20,MP.MP_BASE_COLOR)
output20(constant20(fall20,0.83),fall20,MP.MP_ROUGHNESS)
op=ex20(fall20,unreal.MaterialExpressionTextureSample,texture=EAL.load_asset(aut+'Maple/Maple_Leaf_qkgmI2_Opacity'),sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
anim=ex20(fall20,unreal.MaterialExpressionCustom,output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT4,inputs=[input20(n) for n in ['P','C','T']],code='''
float seed=frac(sin(dot(C.xy,float2(0.0129898,0.078233)))*43758.5453);
float f=frac(T*(0.055+seed*0.025)+seed);
float a=T*(1.2+seed)+seed*6.28;
float3 q=P-C;
float3 r=float3(q.x*cos(a)-q.y*sin(a),q.x*sin(a)+q.y*cos(a),q.z);
float b=sin(a*0.73)*0.85;
r=float3(r.x,r.y*cos(b)-r.z*sin(b),r.y*sin(b)+r.z*cos(b));
float3 drift=float3(sin(a*0.4)*55+f*75,cos(a*0.37)*38,440*(1-f));
return float4(r-q+drift,saturate(f*25)*saturate((1-f)*25));''')
link20(ex20(fall20,unreal.MaterialExpressionWorldPosition),anim,'P')
link20(ex20(fall20,unreal.MaterialExpressionActorPositionWS),anim,'C')
link20(ex20(fall20,unreal.MaterialExpressionTime),anim,'T')
rgb=ex20(fall20,unreal.MaterialExpressionComponentMask,r=True,g=True,b=True,a=False);link20(anim,rgb)
output20(rgb,fall20,MP.MP_WORLD_POSITION_OFFSET)
alpha=ex20(fall20,unreal.MaterialExpressionComponentMask,r=False,g=False,b=False,a=True);link20(anim,alpha)
mask=ex20(fall20,unreal.MaterialExpressionMultiply);link20(op,mask,'A','R');link20(alpha,mask,'B');output20(mask,fall20,MP.MP_OPACITY_MASK)
finish20(fall20)
for i in range(96):
    x,y=trees20[i%len(trees20)];x+=rng20.uniform(-180,180);y+=rng20.uniform(-110,110)
    size=rng20.uniform(0.13,0.21)
    a=mesh20('S20_FallingLeaf_%03d'%i,'/Engine/BasicShapes/Plane',(x,y,18),R(rng20.uniform(-30,30),rng20.uniform(0,360),rng20.uniform(-45,45)),(size,size,size),mat=fall20)
    smc(a).set_editor_property('bounds_scale',60.0);smc(a).set_cast_shadow(False)
note('18 bare trees, dry shrubs, 120 Megascans litter patches, 96 animated scanned maple leaves; trees use surface collision instead of canopy hulls')
