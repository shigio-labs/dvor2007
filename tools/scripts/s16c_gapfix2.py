import unreal as U, os, sys, json
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]; TAG=U.Name("DVOR_STAGE16C")
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
res={"removed":[]}
# wider NS corridor around x=700 and clear south entry from road
for a in list(S.EAS.get_all_level_actors()):
    if TAG not in a.tags: continue
    lab=a.get_actor_label(); o,e=a.get_actor_bounds(False)
    kill=False
    if lab.startswith(("S16_PG_Fence","S16_PG_FencePillar","S16_Vault")):
        if abs(o.x-700)<320 and -3400<o.y<-1400: kill=True
        if abs(o.y+3180)<100 and 400<o.x<1000: kill=True
        if abs(o.y+1580)<100 and 400<o.x<1000: kill=True
    # tire border pieces that sit on walk corridor
    if lab.startswith("S16_PG_TireBorder_") and abs(o.x-700)<200 and -2000<o.y<-1600: kill=True
    if kill:
        S.EAS.destroy_actor(a); res["removed"].append(lab)
S.save(); json.dump(res, open(os.path.join(OUT,"gapfix2.json"),"w"), indent=0)
U.log("DVOR_S16C_GAP2 removed=%d"%len(res["removed"]))
U.SystemLibrary.quit_editor()
