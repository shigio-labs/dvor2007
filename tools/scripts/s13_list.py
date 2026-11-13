import unreal as U, json, os, collections
OUT=os.environ['DVOR_OUT']
U.EditorLevelLibrary.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
E=U.get_editor_subsystem(U.EditorActorSubsystem)
c=collections.Counter(); ex=[]
for a in E.get_all_level_actors():
    l=a.get_actor_label()
    if l.startswith('S13_'):
        lv=a.get_level().get_outermost().get_name(); c[lv+' '+l.split('_')[1]]+=1
        if 'Flat' in lv or 'Room' in l or 'Stenka' in l or 'TV' in l or 'Hall' in l: ex.append([l,lv])
json.dump({'c':c,'ex':ex[:80]},open(os.path.join(OUT,'s13list.json'),'w'),indent=0)
U.SystemLibrary.quit_editor()
