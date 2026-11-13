"""Meshy body has single-sided body panels visible through the open window holes."""
a=one('S16G_Car_niva2121')
p='/Game/Dvor2007/Materials/S20/M_NivaTwoSided'
if not EAL.does_asset_exist(p):EAL.duplicate_asset(smc(a).get_material(0).get_path_name(),p)
m=EAL.load_asset(p)
m.set_editor_property('two_sided',True)
m.set_editor_property('blend_mode',unreal.BlendMode.BLEND_OPAQUE)
MEL.recompile_material(m);EAL.save_loaded_asset(m,False)
smc(a).set_material(0,m)
note('Niva body keeps scanned maps, opaque and two-sided: missing reverse faces restored')
save20()
