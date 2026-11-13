"""Match each material texture sampler to the imported texture's compression/color space."""
fixed=[]
for path in EAL.list_assets('/Game/Dvor2007/Materials/S20',recursive=True,include_folder=False):
    m=EAL.load_asset(path)
    if not isinstance(m,unreal.Material):continue
    for e in MEL.get_material_expressions(m):
        if not isinstance(e,unreal.MaterialExpressionTextureSample):continue
        t=e.get_editor_property('texture')
        if not t:continue
        compression=t.get_editor_property('compression_settings')
        if compression==unreal.TextureCompressionSettings.TC_NORMALMAP:s=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL
        elif compression==unreal.TextureCompressionSettings.TC_MASKS:s=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS
        elif t.get_editor_property('srgb'):s=unreal.MaterialSamplerType.SAMPLERTYPE_COLOR
        else:s=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR
        if e.get_editor_property('sampler_type')!=s:e.set_editor_property('sampler_type',s);fixed.append(t.get_name())
    MEL.recompile_material(m);EAL.save_loaded_asset(m,False)
note('Texture sampler types matched to actual imported textures: '+str(fixed))
save20()
