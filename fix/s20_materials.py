"""Textured replacement finishes; originals remain untouched."""
MP=unreal.MaterialProperty
def material20(name):
    p='/Game/Dvor2007/Materials/S20/'+name
    m=EAL.load_asset(p) if EAL.does_asset_exist(p) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(name,'/Game/Dvor2007/Materials/S20',unreal.Material,unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m)
    return m
def ex20(m,cls,**props):
    e=MEL.create_material_expression(m,cls)
    for k,v in props.items():e.set_editor_property(k,v)
    return e
def constant20(m,v):return ex20(m,unreal.MaterialExpressionConstant,r=float(v))
def color20(m,v):return ex20(m,unreal.MaterialExpressionConstant3Vector,constant=unreal.LinearColor(*v,1))
def input20(name):
    i=unreal.CustomInput();i.set_editor_property('input_name',name);return i
def link20(a,b,p='',out=''):assert MEL.connect_material_expressions(a,out,b,p)
def output20(e,m,p,out=''):assert MEL.connect_material_property(e,out,p)
def finish20(m):MEL.layout_material_expressions(m);MEL.recompile_material(m);EAL.save_loaded_asset(m,False);return m
def solid20(name,color,rough,metal=0):
    m=material20(name);output20(color20(m,color),m,MP.MP_BASE_COLOR);output20(constant20(m,rough),m,MP.MP_ROUGHNESS);output20(constant20(m,metal),m,MP.MP_METALLIC);return finish20(m)
rubber20=solid20('M_TireRubber',(0.016,0.019,0.022),0.88)
cap20=solid20('M_WheelSteel',(0.22,0.24,0.25),0.53,0.85)
# VAZ body receives its actual PBR maps, opacity is deliberately opaque.
car20=material20('M_VAZ2104_Body')
carbase='/Game/Dvor2007/ThirdParty/car_vaz2104/vaz2104-BODY_Body_'
for suffix,prop in [('BaseColor',MP.MP_BASE_COLOR),('Normal',MP.MP_NORMAL),('Roughness',MP.MP_ROUGHNESS),('Metallic',MP.MP_METALLIC)]:
    tex=EAL.load_asset(carbase+suffix)
    e=ex20(car20,unreal.MaterialExpressionTextureSample,texture=tex)
    if suffix=='Normal':e.set_editor_property('sampler_type',unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    elif suffix!='BaseColor':e.set_editor_property('sampler_type',unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    output20(e,car20,prop,'RGB' if suffix in ['BaseColor','Normal'] else 'R')
finish20(car20)
for a in find('^S15_Car_VAZ2104'):
    c=smc(a);p=c.static_mesh.get_name()
    if p=='Plane':c.set_material(0,car20)
    elif p.startswith('Wheel'):c.set_material(0,rubber20)
    elif p.startswith('cap_'):c.set_material(0,cap20)
# Sample existing scanned plaster in world coordinates; no stretched cube UVs.
def projected20(name,color,rough,met=0,scale=0.005,enamel=False):
    m=material20(name)
    wp=ex20(m,unreal.MaterialExpressionWorldPosition)
    norm=ex20(m,unreal.MaterialExpressionVertexNormalWS)
    uv=ex20(m,unreal.MaterialExpressionCustom,code='float3 a=abs(N); return (a.z>max(a.x,a.y)?P.xy:(a.x>a.y?P.yz:P.xz))*S;',output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT2,inputs=[input20('P'),input20('N'),input20('S')])
    link20(wp,uv,'P');link20(norm,uv,'N');link20(constant20(m,scale),uv,'S')
    tex=ex20(m,unreal.MaterialExpressionTextureSample,texture=EAL.load_asset('/Game/Dvor2007/Textures/CC0/PH_painted_plaster_wall/PH_painted_plaster_wall_Albedo'))
    link20(uv,tex,'UVs')
    blend=ex20(m,unreal.MaterialExpressionLinearInterpolate,const_alpha=0.12 if enamel else 0.7)
    link20(color20(m,color),blend,'A')
    tint=ex20(m,unreal.MaterialExpressionMultiply);link20(tex,tint,'A','RGB');link20(color20(m,color),tint,'B');link20(tint,blend,'B')
    output20(blend,m,MP.MP_BASE_COLOR)
    output20(constant20(m,rough),m,MP.MP_ROUGHNESS);output20(constant20(m,met),m,MP.MP_METALLIC)
    return finish20(m)
enamel20=projected20('M_FridgeAgedEnamel',(0.72,0.68,0.56),0.36,0.12,0.025,True)
liner20=projected20('M_FridgeAgedLiner',(0.77,0.76,0.66),0.46,0,0.035,True)
for a in [one('S17B_Fridge_Body'),one('S17B_Fridge_DoorSkin')]:
    c=smc(a)
    for i in range(c.get_num_materials()):
        n=c.get_material(i).get_name()
        if 'Enamel' in n:c.set_material(i,enamel20)
        elif 'Interior' in n or 'Plastic' in n:c.set_material(i,liner20)
concrete20=projected20('M_FacadeWeatheredConcrete',(0.52,0.51,0.46),0.88)
count20=0
for a in all_actors('L_Courtyard'):
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        if not c.is_visible():continue
        for i,m in enumerate(c.get_materials()):
            if m and re.search('MI_Col_(PanelCore|BalconySlab|BalconyParapet)',m.get_name()):c.set_material(i,concrete20);count20+=1
note('PBR VAZ body, rubber tires and steel caps; textured enamel/liner; facade concrete on %d components'%count20)
