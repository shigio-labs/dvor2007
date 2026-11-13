import unreal as U, os, sys, json
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
res={"near":[],"removed":[]}
TAG=U.Name("DVOR_STAGE16C")
for a in list(S.EAS.get_all_level_actors()):
    if a.get_level().get_outer().get_name()!="L_Courtyard": continue
    o,e=a.get_actor_bounds(False)
    # corridor box around stuck: x 500..900, y -3200..-2700
    if 500<o.x<900 and -3200<o.y<-2700:
        lab=a.get_actor_label()
        res["near"].append([lab, round(o.x), round(o.y), round(e.x), round(e.y), a.get_class().get_name(), [str(t) for t in a.tags][:4]])
        if TAG in a.tags and lab.startswith("S16_"):
            # remove blocking dress pieces in this corridor
            if any(lab.startswith(p) for p in ("S16_PG_Fence","S16_Vault","S16_PG_Tire","S16_Bench","S16_PG_Carousel","S16_PG_Rainbow","S16_Wire")):
                S.EAS.destroy_actor(a); res["removed"].append(lab)
# also disable collision on remaining S16_PG_Fence everywhere on south edge near x700
for a in list(S.EAS.get_all_level_actors()):
    if TAG not in a.tags: continue
    lab=a.get_actor_label(); o,e=a.get_actor_bounds(False)
    if lab.startswith("S16_PG_Fence") and abs(o.y+3180)<150 and 400<o.x<1100:
        for c in a.get_components_by_class(U.PrimitiveComponent):
            c.set_collision_profile_name("NoCollision")
        res["removed"].append("nocol:"+lab)
S.save()
json.dump(res, open(os.path.join(OUT,"corridor.json"),"w"), indent=0)
U.log("DVOR_S16C_CORR near=%d removed=%d"%(len(res["near"]),len(res["removed"])))
U.SystemLibrary.quit_editor()
