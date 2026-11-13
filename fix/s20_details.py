"""Furnish the buffet and add varied, smaller stairwell graffiti."""
for n,y in [('S12_Food_CondMilk2',-4720),('S12_Food_Tomatoes',-4737),('S12_Food_Sardines',-4770)]:geom_place19(one(n),852,y,776.5)
for i,(path,x,y,z) in enumerate([
    ('Cup01',831,-4715,837.2),('Cup03',831,-4730,837.2),('Cup01',831,-4775,837.2),
    ('Plate01',831,-4752,837.2),('Plate01',831,-4752,838.1),('Plate01',831,-4752,839.0),
    ('Coffee01',833,-4773,777.0),('Bowl01',846,-4753,776.5)]):
    a=mesh20('S20_Buffet_%02d'%i,'/Game/SovietKitchen/Meshes/Objects/'+path,(x,y,z),level='L_Flat')
    geom_place19(a,x,y,z)
LES.set_current_level_by_name('L_Courtyard')
graff20=[
 ('marker_hearts_arrow',400,-5290,260,38,180),('scratch_tsoi_zhiv',800,-5530,400,48,0),
 ('marker_seryoga_loh',400,-5505,440,50,180),('tag_cluster_01_KRAZ',800,-5270,470,45,0),
 ('marker_elektrik_tel',800,-5530,660,43,0),('scratch_dima_2007',400,-5480,700,38,180),
 ('tag_cluster_05_ZHUK',400,-5260,765,53,180),('marker_hearts_arrow',800,-5490,880,38,0),
 ('marker_katya_dima',400,-5460,930,45,180),('spray_peace_sign',800,-5290,220,35,0),
 ('marker_kto_ukral_lampochku',400,-5430,610,48,180),('tag_cluster_04_DYM',800,-5470,520,55,0),
 ('tag_cluster_03_VOROBEY',400,-4800,205,60,180),('scratch_tsoi_zhiv',800,-4680,150,48,0),
 ('marker_hearts_arrow',400,-4650,125,35,180),('tag_cluster_02_SHUMNY',800,-4830,245,55,0)]
for i,(mat,x,y,z,size,yaw) in enumerate(graff20):
    n='S20_Graffiti_%02d'%i;a=one(n)
    if not a:a=EAS.spawn_actor_from_class(unreal.DecalActor,V(x,y,z),R(0,yaw,(i%5-2)*3));a.set_actor_label(n)
    a.decal.set_decal_material(EAL.load_asset('/Game/Dvor2007/Materials/S18/MI_S18_Dec_'+mat))
    a.decal.set_editor_property('decal_size',V(6,size/2,size/2));a.decal.set_editor_property('sort_order',3)
    a.set_folder_path('S20/Podyezd/Graffiti')
    for c in a.get_components_by_class(unreal.BillboardComponent):c.set_visibility(False)
note('buffet furnished with cups, dishes and food; 16 additional varied stairwell/lobby inscriptions')
