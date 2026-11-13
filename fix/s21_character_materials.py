for role in ['fox','raccoon','hyena','bear_v2_fursuit']:
    base='/Game/Dvor2007/Characters/Furries/'+role
    m=material21('M_Fur_'+role);m.set_editor_property('two_sided',True)
    for suffix,prop in [('base_color',MP.MP_BASE_COLOR),('normal',MP.MP_NORMAL),('roughness',MP.MP_ROUGHNESS),('metallic',MP.MP_METALLIC)]:
        tex=EAL.load_asset(base+'/T_'+role+'_'+suffix)
        if suffix=='normal':tex.set_editor_property('compression_settings',unreal.TextureCompressionSettings.TC_NORMALMAP);tex.set_editor_property('srgb',False)
        elif suffix!='base_color':tex.set_editor_property('compression_settings',unreal.TextureCompressionSettings.TC_MASKS);tex.set_editor_property('srgb',False)
        EAL.save_loaded_asset(tex,False)
        sam=unreal.MaterialSamplerType.SAMPLERTYPE_COLOR if suffix=='base_color' else (unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL if suffix=='normal' else unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
        e=ex20(m,unreal.MaterialExpressionTextureSample,texture=tex,sampler_type=sam);output20(e,m,prop,'RGB' if suffix in ['base_color','normal'] else 'R')
    finish20(m)
    sk=EAL.load_asset(base+'/SK_'+role);slots=list(sk.get_editor_property('materials'))
    for slot in slots:slot.set_editor_property('material_interface',m)
    sk.set_editor_property('materials',slots);EAL.save_loaded_asset(sk,False)
    for path in EAL.list_assets(base+'/Anims',True,False):
        anim=EAL.load_asset(path)
        if isinstance(anim,unreal.AnimSequence):
            anim.set_editor_property('force_root_lock',True);anim.set_editor_property('enable_root_motion',False);EAL.save_loaded_asset(anim,False)
    print(role,sk.get_bounds(),[(p.split('/')[-1]) for p in EAL.list_assets(base+'/Anims',True,False)])
