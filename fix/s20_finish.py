"""Scanned surface finishes and final desk alignment."""
def pbr_projection20(name,source,tint=(1,1,1),scale=.006,metal=0):
    m=material20(name);m.set_editor_property('tangent_space_normal',False)
    wp=ex20(m,unreal.MaterialExpressionWorldPosition);n=ex20(m,unreal.MaterialExpressionVertexNormalWS)
    uv=ex20(m,unreal.MaterialExpressionCustom,code='float3 a=abs(N);return (a.z>max(a.x,a.y)?P.xy:(a.x>a.y?P.yz:P.xz))*S;',output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT2,inputs=[input20('P'),input20('N'),input20('S')])
    link20(wp,uv,'P');link20(n,uv,'N');link20(constant20(m,scale),uv,'S')
    base='/Game/Dvor2007/Textures/CC0/PH_'+source+'/PH_'+source+'_'
    for suffix,prop in [('Albedo',MP.MP_BASE_COLOR),('Rough',MP.MP_ROUGHNESS),('AO',MP.MP_AMBIENT_OCCLUSION),('Normal',MP.MP_NORMAL)]:
        e=ex20(m,unreal.MaterialExpressionTextureSample,texture=EAL.load_asset(base+suffix));link20(uv,e,'UVs')
        if suffix=='Normal':
            e.set_editor_property('sampler_type',unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
            q=ex20(m,unreal.MaterialExpressionCustom,code='float3 a=abs(N);float3 v=T;return normalize(a.z>max(a.x,a.y)?float3(v.x,v.y,v.z*sign(N.z)):(a.x>a.y?float3(v.z*sign(N.x),v.x,v.y):float3(v.x,v.z*sign(N.y),v.y)));',output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3,inputs=[input20('T'),input20('N')]);link20(e,q,'T','RGB');link20(n,q,'N');output20(q,m,prop)
        elif suffix=='Albedo':
            q=ex20(m,unreal.MaterialExpressionMultiply);link20(e,q,'A','RGB');link20(color20(m,tint),q,'B');output20(q,m,prop)
        else:
            e.set_editor_property('sampler_type',unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR);output20(e,m,prop,'R')
    output20(constant20(m,metal),m,MP.MP_METALLIC)
    return finish20(m)
concrete20=pbr_projection20('M_FacadeWeatheredConcrete','painted_plaster_wall',(.62,.61,.56),.005)
sheet20=pbr_projection20('M_BalconyCorrugated','rusty_corrugated_iron',(.72,.77,.78),.008,.35)
rust20=pbr_projection20('M_BalconyRust','rusty_metal_02',(.48,.36,.28),.018,.5)
changed20=0
for a in all_actors('L_Courtyard'):
    if a.get_editor_property('hidden'):continue
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        for i,m in enumerate(c.get_materials()):
            if not m:continue
            name=m.get_name();new=None
            if re.search('MI_Col_(BalconyCladSheet)',name):new=sheet20
            elif re.search('MI_Col_(BalconyRailRust)',name):new=rust20
            elif re.search('MI_Col_(PanelHoleFill|PlinthConcrete|CanopyConcrete)',name):new=concrete20
            if new:c.set_material(i,new);changed20+=1
geom_place19(one('S16K_Mesh_DeskLamp'),615,-4562,756,yaw=300)
geom_place19(one('S16K_Mesh_DeskBooks_R'),655,-4536,756,yaw=0)
lo,hi=mesh_bounds19(one('S16K_Mesh_DeskBooks_R'))
geom_place19(one('S16K_Mesh_DeskBooks_L'),655,-4536,hi[2]+.1,yaw=5)
geom_place19(one('S20_BareTree_10'),1775,-4380,0)
for a in find('^WinWall_|^Op_Lobby_Front_'):
    lo,hi=mesh_bounds19(a)
    mesh20('S20_Exterior_'+label(a),'/Engine/BasicShapes/Cube',((lo[0]+hi[0])/2,hi[1]+.6,(lo[2]+hi[2])/2),scale=((hi[0]-lo[0])/100,.012,(hi[2]-lo[2])/100),mat=concrete20)
note('Final scanned facade/cladding PBR replacement: %d material slots; lamp shade rotated toward desk'%changed20)
save20()
