import unreal as U, json, os
OUT=os.environ['DVOR_OUT']; R={'nocol':0,'levels':set()}
U.EditorLevelLibrary.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
E=U.get_editor_subsystem(U.EditorActorSubsystem)
KEEP=('S13_Stenka_Back','S13_Stenka_SideL','S13_Stenka_SideR')
pk={}
for a in E.get_all_level_actors():
    l=a.get_actor_label()
    if not l.startswith('S13_') or l in KEEP: continue
    ch=False
    for c in a.get_components_by_class(U.PrimitiveComponent):
        if c.get_collision_profile_name()!='NoCollision' or c.get_collision_enabled()!=U.CollisionEnabled.NO_COLLISION:
            a.modify(); c.modify(); c.set_collision_profile_name('NoCollision'); c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION); ch=True
    if ch:
        R['nocol']+=1; p=a.get_level().get_outermost(); pk[p.get_name()]=p
R['levels']=list(pk); R['saved']=U.EditorLoadingAndSavingUtils.save_packages(list(pk.values()),False) if pk else None
json.dump(R,open(os.path.join(OUT,'nocol.json'),'w'),indent=0)
U.SystemLibrary.quit_editor()
