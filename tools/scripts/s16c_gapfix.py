import unreal as U, os, sys, json
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]; TAG=U.Name("DVOR_STAGE16C")
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
res={"removed":[],"nocollision":[],"log":[]}
# Walk corridors that route uses: x~700 north-south through island; east path x~3550; north y~-1550
def near_corridor(x,y):
    if abs(x-700)<220 and -3400<y<-1400: return True   # main island NS path
    if abs(y+1550)<180 and -1000<x<3600: return True  # north lane inside island
    if abs(x-3550)<200 and -3800<y<-900: return True  # east road
    if abs(y+3350)<120 and -2200<x<2600: return True  # vault rail line on road shoulder - keep but no-collision gaps at x~700
    return False
for a in list(S.EAS.get_all_level_actors()):
    if TAG not in a.tags: continue
    lab=a.get_actor_label()
    o,e=a.get_actor_bounds(False)
    # remove fence/rail/pillar blocking corridors
    if lab.startswith(("S16_PG_Fence","S16_PG_FencePillar","S16_VaultRail","S16_VaultPost")):
        if near_corridor(o.x,o.y) or (lab.startswith("S16_Vault") and abs(o.x-700)<250):
            S.EAS.destroy_actor(a); res["removed"].append(lab); continue
    # garage row was at 3600,-3200+ which blocks east path x=3550
    if lab.startswith("S16_Garage"):
        if abs(o.x-3550)<300 or abs(o.x-3600)<300:
            # nudge east out of road
            p=a.get_actor_location()
            a.set_actor_location(U.Vector(p.x+450, p.y, p.z), False, False)
            res["log"].append("nudge "+lab)
    # parkour containers at 3000 may be ok; hockey ok
# also open south fence gaps at x=-600 and x=2000 for more access
for a in list(S.EAS.get_all_level_actors()):
    if TAG not in a.tags: continue
    lab=a.get_actor_label()
    if not lab.startswith("S16_PG_Fence"): continue
    o,e=a.get_actor_bounds(False)
    if abs(o.y+3180)<80 and (abs(o.x+600)<200 or abs(o.x-2000)<200 or abs(o.x-700)<250):
        S.EAS.destroy_actor(a); res["removed"].append(lab)
# fog density only
for a in S.EAS.get_all_level_actors():
    if a.get_actor_label()=="S16_HeightFog" or a.get_class().get_name()=="ExponentialHeightFog":
        try:
            fc=a.get_component_by_class(U.ExponentialHeightFogComponent)
            fc.set_editor_property("fog_density", 0.025)
            fc.set_editor_property("fog_height_falloff", 0.2)
            res["log"].append("fog dens tuned")
        except Exception as ex:
            res["log"].append("fog "+str(ex)[:80])
S.save()
json.dump(res, open(os.path.join(OUT,"gapfix.json"),"w"), indent=0)
U.log("DVOR_S16C_GAP removed=%d"%len(res["removed"]))
U.SystemLibrary.quit_editor()
