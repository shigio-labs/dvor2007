# -*- coding: utf-8 -*-
"""s16g: open corridor x~700 gaps; find/remove real exit-blocking container; porch darken."""
import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]; TAG="DVOR_STAGE16G"
res={"log":[],"gaps":[],"exit":[],"porch":[],"destroyed":[],"nudged":[]}
def L(s): res["log"].append(s); U.log("DVOR_S16G "+s)
def alive(a):
    try:
        if a is None: return False
        a.get_actor_location(); return True
    except Exception: return False

S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
S.index("/Game/PostSovietWorld/Meshes","/Game/PostSovietWorld/Material","/Game/Dvor2007")

# list actors intersecting corridor strip for review
CORR=(500,900,-3800,-1400)
hits=[]
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    t=a.get_actor_location(); o,e=a.get_actor_bounds(False)
    if o.x-e.x<=CORR[1] and o.x+e.x>=CORR[0] and o.y-e.y<=CORR[3] and o.y+e.y>=CORR[2]:
        if e.x<5 and e.y<5 and e.z<5: continue
        # skip ground/roads/lights/cars we want
        if re.search(r"Ground|Lawn|Road|Asph|StreetLight|Sky|PostProcess|PlayerStart|Matiz|S16G_Car|S16G_Win", lb, re.I):
            continue
        hits.append([lb, round(t.x), round(t.y), round(e.x), round(e.y), round(e.z)])
        # open gaps: fences / thin barriers / PG clutter in corridor
        if re.search(r"Fence|Ograda|Barrier|Railing|PG_|Slide|Bars|Rainbow|Bench|Curb_Island", lb, re.I) or lb.startswith("S16_"):
            # every ~350y open by shifting + no collision
            if int((t.y+4000)/350) % 2 == 0:
                a.set_actor_location(U.Vector(t.x-200 if abs(t.x-700)<200 else (500 if t.x>700 else 900), t.y, t.z), False, False)
                for c in a.get_components_by_class(U.PrimitiveComponent):
                    try: c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
                    except Exception: pass
                res["gaps"].append([lb, round(t.x), round(t.y)])
            else:
                # ensure NoKnock on remaining
                tags=list(a.tags)
                if "NoKnock" not in set(str(x) for x in tags):
                    tags.append(U.Name("NoKnock")); a.tags=tags
res["corridor_hits"]=hits[:80]
L("corridor_hits=%d gaps=%d"%(len(hits), len(res["gaps"])))

# Exit road end: look SE for shipping containers / large metal boxes
# user: blue steel container blocking end of road — also near (1945,-3804)
cands=[]
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    t=a.get_actor_location(); o,e=a.get_actor_bounds(False)
    if not (1200<=t.x<=4000 and -4200<=t.y<=-2800): continue
    mesh_names=[]
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try:
            if c.static_mesh: mesh_names.append(c.static_mesh.get_name())
        except Exception: pass
    big=e.x>100 or e.y>100 or e.z>100
    if re.search(r"Container|Kontainer|Cargo|Shipping|ParkourContainer", lb+(" ".join(mesh_names)), re.I) and big:
        cands.append([lb, round(t.x), round(t.y), round(e.x), round(e.y), round(e.z), mesh_names[:3]])
        # destroy only large containers in exit approach
        if t.y < -3300 and (e.x>120 or e.y>120):
            res["destroyed"].append([lb, round(t.x), round(t.y), "exit_container"])
            S.EAS.destroy_actor(a)
            res["exit"].append(["removed", lb, round(t.x), round(t.y)])
res["exit_cands"]=cands
L("exit_cands=%d destroyed=%d"%(len(cands), len(res["destroyed"])))

# clear remaining S16 clutter from east exit + matiz by nudge only
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""; t=a.get_actor_location()
    if not ((3200<=t.x<=3900 and -4100<=t.y<=-3200) or (2200<=t.x<=2800 and -3700<=t.y<=-3150) or (1700<=t.x<=2200 and -3900<=t.y<=-3600)):
        continue
    if re.search(r"Fence|Barrel|Pallet|Tire|Cardboard|Parkour|Vault|Branch", lb) and ("S16" in lb or "PG_" in lb):
        a.set_actor_location(U.Vector(t.x-700, t.y+200, t.z), False, False)
        res["nudged"].append([lb, round(t.x), round(t.y)])

# porch: darken bright entrance panels using pounded asphalt / outside01
dark=None
for cand in ["MI_WallOutsidePoundedAsphalt","MI_WallOutside01","MI_Col_Panel","MI_WallOutside02"]:
    if cand in S._IDX:
        dark=U.load_asset(S._IDX[cand]); L("porch_mat="+cand); break
if dark:
    for a in list(S.EAS.get_all_level_actors()):
        if not alive(a): continue
        lb=a.get_actor_label() or ""
        if not re.search(r"Entrance|WallPlain|Podyezd|Canopy|Block_.*Door|PlainHalf", lb, re.I): continue
        for c in a.get_components_by_class(U.StaticMeshComponent):
            for i in range(c.get_num_materials()):
                m=c.get_material(i); mn=m.get_name() if m else "NONE"
                if re.search(r"Outside02|Plain01|CanopyConcrete|FauxStone|White|Bright|WallOutside02", mn, re.I):
                    try:
                        c.set_material(i, dark)
                        res["porch"].append([lb, mn, dark.get_name()])
                    except Exception: pass
L("porch=%d nudged=%d"% (len(res["porch"]), len(res["nudged"])))

S.save()
open(os.path.join(OUT,"s16g_corridor_exit.json"),"w",encoding="utf-8").write(json.dumps(res,ensure_ascii=False,indent=2))
L("DONE")
print("OK")
