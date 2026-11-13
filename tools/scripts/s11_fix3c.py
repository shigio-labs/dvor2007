import unreal as U
U.EditorLevelLibrary.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
EAS=U.get_editor_subsystem(U.EditorActorSubsystem)
acts={a.get_actor_label():a for a in EAS.get_all_level_actors()}
small=[]
for l,a in acts.items():
    if l.startswith(("S11_TyrePlanter_4","S11_TyreSoil_4","S11_TyrePlanter_10","S11_TyreSoil_10")): continue
    o,e=a.get_actor_bounds(False)
    if max(e.x,e.y)<600 and e.x>1 and abs(o.y+300)<700 and o.z<400: small.append((l,o,e))
def free(x,y,r=45):
    for l,o,e in small:
        if abs(x-o.x)<e.x+r and abs(y-o.y)<e.y+r: return l
    return None
done=[]
for k in ("4","10"):
    for x in list(range(-3300,-2300,60))+list(range(-1500,1500,60)):
        y=-280
        if free(x,y) is None and all(abs(x-d)>150 for d in done):
            for n in ("S11_TyrePlanter_","S11_TyreSoil_"):
                a=acts[n+k]; a.modify(); p=a.get_actor_location(); a.set_actor_location(U.Vector(x,y,p.z),False,True)
            done.append(x); break
U.log("DVOR_F3 placed %s"%done)
for k in ("4","10"):
    o,e=acts["S11_TyrePlanter_"+k].get_actor_bounds(False); U.log("DVOR_F3 t%s at %s %s"%(k,round(o.x),round(o.y)))
lv=acts["S11_TyrePlanter_4"].get_level(); pk=lv.get_outermost(); U.log("DVOR_F3 pkg %s"%pk.get_name()); ok=U.EditorLoadingAndSavingUtils.save_packages([pk],False)
U.log("DVOR_F3 saved=%s"%ok)
U.SystemLibrary.quit_editor()

