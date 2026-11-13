exec(compile(open('E:/dvor2007/fix/s29_scene.py',encoding='utf8').read().split("LS.set_current_level_by_name('L_ShopInterior')")[0],'helpers','exec'))
LS.set_current_level_by_name('L_ShopInterior')
a=aa['S26_BreadShelfBack'];a.modify();a.set_actor_location(V(-5104,-3210,101.5),False,True)
for n,a in aa.items():
 if n.startswith(('S26_Bread0_','S26_Bread1_','S26_Bread2_')):
  a.modify();p=a.get_actor_location();p.x=-5145.045;a.set_actor_location(p,False,True)
a=aa['S26_Product_bread'];a.modify();a.set_actor_location(V(-5155,-3210,144),False,True)
a.get_editor_property('selection').modify();a.get_editor_property('selection').set_box_extent(V(24,54,31))
LS.set_current_level_by_name('L_Courtyard')
for n,a in aa.items():
 if n.startswith(('S25_PackLabel','S25_PharmacyShelf')):archive(a)
 if n.startswith('S29_PharmacyBlind'):
  a.modify();s=a.get_actor_scale3d();s.y=.11;a.set_actor_scale3d(s)
# Persist the extra Armature root added while importing the generated FBX.
for p in ['/Game/Dvor2007/Characters/Player/SK_Player','/Game/Dvor2007/Characters/Player/SK_Player_Skeleton']:
 o=EA.load_asset(p)
 if o:EA.save_loaded_asset(o,False)
LS.set_current_level_by_name('L_Dvor2007_P')
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
print('S29_C_APPLIED')
