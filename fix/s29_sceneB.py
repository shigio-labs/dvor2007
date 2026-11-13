exec(compile(open('E:/dvor2007/fix/s29_scene.py',encoding='utf8').read().split("LS.set_current_level_by_name('L_ShopInterior')")[0],'helpers','exec'))
src='D:/dvor2007_work/auto/s29/generated'
def imp(file,name,opt=None):
 if EA.does_asset_exist(base+'/'+name):return EA.load_asset(base+'/'+name)
 t=unreal.AssetImportTask();t.filename=src+'/'+file;t.destination_path=base;t.destination_name=name;t.automated=True;t.save=True
 if opt:t.options=opt;t.factory=unreal.FbxFactory()
 AT.import_asset_tasks([t]);return EA.load_asset(base+'/'+name)
def texmat(n):
 tx=imp(n+'.png',n);m=EA.load_asset(base+'/M_'+n)
 if not m:
  m=AT.create_asset('M_'+n,base,unreal.Material,unreal.MaterialFactoryNew());e=ML.create_material_expression(m,unreal.MaterialExpressionTextureSample);e.texture=tx;ML.connect_material_property(e,'RGB',unreal.MaterialProperty.MP_BASE_COLOR)
  c=ML.create_material_expression(m,unreal.MaterialExpressionConstant);c.r=.72;ML.connect_material_property(c,'',unreal.MaterialProperty.MP_ROUGHNESS);ML.recompile_material(m);EA.save_loaded_asset(m,False)
 return m
def sign(n,p,w,h,m,yaw=0):
 a=mesh(n,'/Engine/BasicShapes/Plane',p,(w,h,1),matl=m);a.set_actor_rotation(R(pitch=0,yaw=yaw-90,roll=90),False);return a
LS.set_current_level_by_name('L_ShopInterior')
for n in ['S29_ImpulsePrice','S29_Department0','S29_Department1','S29_Department2']:archive(aa[n])
sign('TeaPrice',(-5063,-2122,142),40,7.5,texmat('T_Tea29'),-90)
for n,p,w,tex,yaw in [('BreadDepartment',(-5134,-3209,226),94,'Bread',180),('MilkDepartment',(-5834,-2740,239),150,'Drinks',0),('GroceryDepartment',(-5395,-2700,210),150,'Food',0)]:
 sign(n,p,w,w*.18,EA.load_asset('/Game/Dvor2007/Shop26/Materials/M_T_S26_'+tex),yaw)
opt=unreal.FbxImportUI();opt.automated_import_should_detect_type=False;opt.mesh_type_to_import=unreal.FBXImportType.FBXIT_ANIMATION;opt.import_mesh=False;opt.import_animations=True;opt.import_as_skeletal=True;opt.import_materials=False;opt.import_textures=False;opt.skeleton=EA.load_asset('/Game/Dvor2007/Characters/Sasha/SK_Sasha_Skeleton')
anim=imp('anim_cashier_checkout.fbx','A_Sasha_Checkout29B',opt)
ev=unreal.AnimPoseEvaluationOptions();ev.should_retarget=False;ev.evaluation_type=unreal.AnimDataEvalType.RAW
poses=[unreal.AnimPoseExtensions.get_anim_pose_at_time(anim,i/30,ev) for i in range(151)]
for bone in ['Armature','Hips']:
 keys=[unreal.AnimPoseExtensions.get_bone_pose(p,bone,unreal.AnimPoseSpaces.LOCAL) for p in poses]
 if keys[0].scale3d.x<.02:
  anim.controller.open_bracket('Normalize units');anim.controller.set_bone_track_keys(bone,[k.translation*100 for k in keys],[k.rotation for k in keys],[k.scale3d*100 for k in keys]);anim.controller.close_bracket()
anim.set_editor_property('enable_root_motion',False);EA.save_loaded_asset(anim,False);aa['S26_Till'].modify();aa['S26_Till'].set_editor_property('scan',anim)
LS.set_current_level_by_name('L_Courtyard')
# Residents use aged skin, actual jacket/coverall textures and restful hand poses.
for n,kind,an in [('Neighbour_Nina','NeighbourB','Sit'),('Neighbour_Valya','NeighbourB','Sit'),('Mechanic_Wheel','MechanicB','Repair'),('Mechanic_Friend','MechanicB','Idle')]:
 a=aa['S29_'+n];c=a.skeletal_mesh_component;a.modify();c.modify();c.set_skeletal_mesh_asset(EA.load_asset(base+'/SK_'+kind));c.override_animation_data(EA.load_asset(base+'/A_'+kind+'_'+an),True,True,2.5 if 'Valya' in n else 0,1)
 if 'Valya' in n:
  a.set_actor_rotation(R(yaw=-12),False);a.set_actor_scale3d(V(.97,.97,.97))
# A second jacket colour, retaining fabric detail instead of duplicating a flat outfit.
source=EA.load_asset(base+'/M_S29_NeighbourB_Clothes');mi=EA.load_asset(base+'/M_ValyaJacket')
if not mi:mi=EA.duplicate_asset(base+'/M_S29_NeighbourB_Clothes',base+'/M_ValyaJacket')
ML.delete_all_material_expressions(mi)
t=ML.create_material_expression(mi,unreal.MaterialExpressionTextureSample);t.texture=EA.load_asset(base+'/T_M_S29_NeighbourB_Clothes')
mul=ML.create_material_expression(mi,unreal.MaterialExpressionMultiply);c=ML.create_material_expression(mi,unreal.MaterialExpressionConstant3Vector);c.constant=unreal.LinearColor(1.28,.72,.71,1);ML.connect_material_expressions(t,'RGB',mul,'A');ML.connect_material_expressions(c,'',mul,'B');ML.connect_material_property(mul,'',unreal.MaterialProperty.MP_BASE_COLOR)
t=ML.create_material_expression(mi,unreal.MaterialExpressionTextureSample);t.texture=EA.load_asset(base+'/N_M_S29_NeighbourB_Clothes');t.sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL;ML.connect_material_property(t,'RGB',unreal.MaterialProperty.MP_NORMAL)
c=ML.create_material_expression(mi,unreal.MaterialExpressionConstant);c.r=.85;ML.connect_material_property(c,'',unreal.MaterialProperty.MP_ROUGHNESS);ML.set_material_usage(mi,unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH);ML.recompile_material(mi);EA.save_loaded_asset(mi,False)
sk=EA.load_asset(base+'/SK_NeighbourB')
for i,s in enumerate(sk.materials):
 if 'Clothes' in str(s.material_slot_name):aa['S29_Neighbour_Valya'].skeletal_mesh_component.set_material(i,mi)
for n,pow in [('S29_BenchWarm',14),('S29_RepairWarm',14)]:aa[n].modify();aa[n].point_light_component.modify();aa[n].point_light_component.set_intensity(pow)
# Place the repair vignette at the visible Izh van's front-left wheel, off the walking lane.
shift=V(820,0,0)
for n in ['S29_Mechanic_Wheel','S29_Mechanic_Friend','S29_Toolbox','S29_JackBase','S29_JackScrew','S29_SpareTyre','S29_RepairWarm']+[f'S29_RepairTools{i}' for i in range(3)]:
 a=aa[n];a.modify();p=a.get_actor_location()
 if p.x<-2000:a.set_actor_location(p+shift,False,True)
for i,kind in [(0,'NeighbourB'),(1,'MechanicB')]:
 a=aa['S29_WalkingNeighbour%d'%i];a.modify();a.set_editor_property('body_mesh',EA.load_asset(base+'/SK_'+kind));a.set_editor_property('idle_anim',EA.load_asset(base+'/A_'+kind+'_Idle'));a.set_editor_property('walk_anim',EA.load_asset(base+'/A_'+kind+'_Walk'))
# Pharmacy: supported white fascia, red sign, green frames, a shallow canopy.
for n,a in aa.items():
 if n.startswith(('S25_PharmacyPack','S29_PharmacyHours','S29_PharmacyBin')) or n=='S29_PharmacyLetters':archive(a)
sign('PharmacySign',(-4909,-3900,334),970,121,texmat('T_Pharmacy29'))
a=aa['S25_PharmacyCanopy'];a.modify();a.set_actor_location(V(-4910,-4050,282),False,True);a.set_actor_scale3d(V(1.02,2.7,.14))
darkglass=mat('M_PharmacyDarkGlass',(.026,.047,.039),.18,.15)
for n in ['S25_PharmacyDoor','S25_PharmacyWindow0','S25_PharmacyWindow1']:
 if n in aa:
  a=aa[n];a.modify();a.static_mesh_component.modify();a.static_mesh_component.set_material(0,darkglass)
for n in ['S25_PharmacyHoursFace']:
 if n in aa:archive(aa[n])
sign('PharmacyHoursCard',(-4919,-4075,162),35,47,texmat('T_PharmacyHours29'))
for y in [-4390,-3540]:
 for n,mp,p,sz,mt in [('PharmacyPlanter%d'%y,'/Game/PostSovietWorld/Meshes/Furniture/SM_Flowerbed_01',(-4775,y,23),(85,85,45),green),('PharmacyWasteBin%d'%y,'/Game/PostSovietWorld/Meshes/Park/SM_Trashcan_01',(-4910,y,0),(35,35,68),None)]:
  a=mesh(n,mp,p,sz,matl=mt);o,e=a.get_actor_bounds(False);a.set_actor_location(a.get_actor_location()+V(0,0,4-o.z+e.z),False,True)
# Hollow only the pockets for occupied windows, preserving the rest of the structural core.
o=unreal.FbxImportUI();o.automated_import_should_detect_type=False;o.mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH;o.import_materials=False;o.import_textures=False;o.static_mesh_import_data.combine_meshes=True;o.static_mesh_import_data.auto_generate_collision=False
core=imp('SM_WindowCore29.fbx','SM_WindowCore29',o);assert core
a=aa['Block_C_East_Core0'];a.modify();c=a.static_mesh_component;c.modify();oldmat=c.get_material(0);c.set_static_mesh(core);c.set_material(0,oldmat);a.set_actor_scale3d(V(1,1,1))
bs=core.get_editor_property('body_setup');bs.set_editor_property('collision_trace_flag',unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE);EA.save_loaded_asset(core,False)
glass=EA.load_asset(base+'/M_WindowClear')
if not glass:
 glass=AT.create_asset('M_WindowClear',base,unreal.Material,unreal.MaterialFactoryNew());glass.set_editor_property('blend_mode',unreal.BlendMode.BLEND_TRANSLUCENT);glass.set_editor_property('two_sided',True)
 for val,prop in [(.10,unreal.MaterialProperty.MP_OPACITY),(.14,unreal.MaterialProperty.MP_ROUGHNESS)]:
  k=ML.create_material_expression(glass,unreal.MaterialExpressionConstant);k.r=val;ML.connect_material_property(k,'',prop)
 col=ML.create_material_expression(glass,unreal.MaterialExpressionConstant3Vector);col.constant=unreal.LinearColor(.13,.18,.21,1);ML.connect_material_property(col,'',unreal.MaterialProperty.MP_BASE_COLOR);ML.recompile_material(glass);EA.save_loaded_asset(glass,False)
wc=aa['S12_Block_C_East_SM_WindowWide01_Glass'].get_components_by_class(unreal.InstancedStaticMeshComponent)[0];wc.modify()
original=[]
for idx in [15,21,60]:
 n='S29_ClearWindow%d'%idx
 if n in aa:continue
 tr=wc.get_instance_transform(idx,True);original.append({'index':idx,'transform':tr.export_text()})
 w=actor('ClearWindow%d'%idx);w.static_mesh_component.set_static_mesh(wc.static_mesh);w.set_actor_transform(tr,False,True);w.static_mesh_component.set_material(1,glass);w.set_actor_enable_collision(False)
 tr.scale3d=V(0,0,0);wc.update_instance_transform(idx,tr,True,True,True)
if original:json.dump(original,open('D:/dvor2007_work/auto/s29/window_originals.json','w'),indent=2)
for k in range(3):
 a=aa['S29_WindowResident%d'%k];a.modify();c=a.skeletal_mesh_component;kind='MechanicB' if k%2 else 'NeighbourB';c.set_skeletal_mesh_asset(EA.load_asset(base+'/SK_'+kind));c.override_animation_data(EA.load_asset(base+'/A_'+kind+'_Walk'),True,True,k,0.6)
EA.save_loaded_asset(EA.load_asset('/Game/Dvor2007/Characters/Sasha/SK_Sasha_Skeleton'),False)
assert unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
print('SCENE_B_DONE',len(owned))
