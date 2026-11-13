exec(compile(open('E:/dvor2007/fix/s29_scene.py',encoding='utf8').read().split("LS.set_current_level_by_name('L_ShopInterior')")[0],'helpers','exec'))
LS.set_current_level_by_name('L_Courtyard')
mats=[]
for i,power in enumerate([1.2,1.7,2.2]):
 path=base+'/MI_LivedWindow%d'%i
 m=EA.load_asset(path)
 if not m:m=EA.duplicate_asset('/Game/PostSovietWorld/Materials/MI_GlassMaster04',path)
 ML.set_material_instance_scalar_parameter_value(m,'EmissivePower',power)
 ML.set_material_instance_vector_parameter_value(m,'EmissiveColor',unreal.LinearColor(.8,.44,.18,1))
 ML.set_material_instance_vector_parameter_value(m,'BC',unreal.LinearColor(.17,.10,.04,1))
 ML.set_material_instance_scalar_parameter_value(m,'Metallic',0)
 ML.set_material_instance_scalar_parameter_value(m,'GlassRghnss',.8)
 EA.save_loaded_asset(m,False);mats.append(m)
wc=aa['S12_Block_C_East_SM_WindowWide01_Glass'].get_components_by_class(unreal.InstancedStaticMeshComponent)[0];wc.modify()
original=[]
for k,idx in enumerate([11,13,16,18,29,51,54,61,64,76,80,99,102,136,162,165,170,181,202,214,242,258,273]):
 n='S29_LivedWindow%d'%idx
 if n in aa:continue
 tr=wc.get_instance_transform(idx,True);original.append({'index':idx,'transform':tr.export_text()})
 a=actor('LivedWindow%d'%idx);a.static_mesh_component.set_static_mesh(wc.static_mesh);a.set_actor_transform(tr,False,True)
 a.static_mesh_component.set_material(1,mats[k%3]);a.set_actor_enable_collision(False)
 tr.scale3d=V(0,0,0);wc.update_instance_transform(idx,tr,True,True,True)
if original:json.dump(original,open('D:/dvor2007_work/auto/s29/window_lights_originals.json','w'),indent=2)
LS.set_current_level_by_name('L_Dvor2007_P')
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
print('LIVED_WINDOWS',len(original))
