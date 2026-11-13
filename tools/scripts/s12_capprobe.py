import unreal as U
U.EditorLevelLibrary.load_level('/Game/Dvor2007/Maps/L_Dvor2007_P')
W=U.EditorLevelLibrary.get_editor_world()
OBJ=[U.ObjectTypeQuery.OBJECT_TYPE_QUERY1,U.ObjectTypeQuery.OBJECT_TYPE_QUERY2]
for i in range(0,11):
 x=668-10.8*i;y=-4999-4.6*i
 ov=U.SystemLibrary.capsule_overlap_actors(W,U.Vector(x,y,775),36,88,OBJ,None,[]) or []
 U.log('DVOR_CO %d %d %s'%(x,y,sorted(set(a.get_actor_label() for a in ov if not isinstance(a,U.Volume)))))
U.SystemLibrary.quit_editor()
