"""Review corrections: upright new decals and opaque reverse faces on the red sedan."""
for i,a in enumerate(sorted(find('^S20_Graffiti_'),key=label)):
    r=a.get_actor_rotation();a.set_actor_rotation(R(0,r.yaw,90+(i%5-2)*3),False)
a=one('Car_Parked_02');c=smc(a)
for i in [0,1,3,4]:
    original=c.get_material(i);path='/Game/Dvor2007/Materials/S20/MI_RedCar_'+str(i)
    if not EAL.does_asset_exist(path):EAL.duplicate_asset(original.get_path_name(),path)
    m=EAL.load_asset(path);o=m.get_editor_property('base_property_overrides')
    o.set_editor_property('override_two_sided',True);o.set_editor_property('two_sided',True)
    m.set_editor_property('base_property_overrides',o);MEL.update_material_instance(m);EAL.save_loaded_asset(m,False);c.set_material(i,m)
note('New wall inscriptions set upright; red VAZ2107 opaque panel reverse faces restored')
save20()
