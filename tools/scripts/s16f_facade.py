# -*- coding: utf-8 -*-
"""Fix mistaken wall_clock facade mats; unify bright Plain01 to majority Plain02."""
import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
S.index("/Game/PostSovietWorld/Meshes","/Game/PostSovietWorld/Material","/Game/PostSovietWorld/Blueprint","/Game/Dvor2007")
res={"log":[],"fixed":[],"panel":None,"candidates":[]}
def L(s): res["log"].append(s); U.log("DVOR_S16F "+s)

def alive(a):
    try:
        if a is None: return False
        a.get_actor_location(); return True
    except Exception:
        return False

# find good panel/outside wall mats
cands=[]
for name,pkg in S._IDX.items():
    if re.search(r"WallPlain02.*Outside|WallOutside.*Plain02|MI_WallPlain02", name, re.I):
        cands.append(name)
    if re.search(r"MI_WallPanel|MI_Panelka|MI_Col_Panel", name, re.I):
        cands.append(name)
res["candidates"]=sorted(set(cands))[:40]
L("mat_cands=%d"%len(res["candidates"]))

panel=None
for pref in ["MI_WallPlain02_WallOutside01","MI_WallPlain02_WallOutside02","MI_WallPlain02",
             "MI_WallPanel","MI_Col_Panel"]:
    if pref in S._IDX:
        panel=U.load_asset(S._IDX[pref]); break
if panel is None:
    # majority mat among WallPlain02 actors
    counts={}
    assets={}
    for a in S.EAS.get_all_level_actors():
        if not alive(a): continue
        lb=a.get_actor_label() or ""
        if "WallPlain02" not in lb and "WallPanel" not in lb: continue
        for c in a.get_components_by_class(U.StaticMeshComponent):
            for i in range(c.get_num_materials()):
                m=c.get_material(i)
                if not m: continue
                n=m.get_name()
                if "clock" in n.lower(): continue
                if re.search(r"wall|panel|outside|concrete|plaster", n, re.I):
                    counts[n]=counts.get(n,0)+1; assets[n]=m
    if counts:
        best=max(counts, key=counts.get)
        panel=assets[best]
        L("majority=%s count=%d"%(best, counts[best]))

res["panel"]=panel.get_name() if panel else None
L("panel=%s"%res["panel"])

# fix wall_clock and remaining Plain01 outliers on building walls
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if not re.search(r"WallPlain|WallPanel|Block_.*_P_|Entrance|Facade", lb): continue
    t=a.get_actor_location()
    for c in a.get_components_by_class(U.StaticMeshComponent):
        for i in range(c.get_num_materials()):
            m=c.get_material(i)
            mn=m.get_name() if m else "NONE"
            if panel and (("clock" in mn.lower()) or re.search(r"Plain01_WallOutside|CanopyConcrete|FauxStone", mn, re.I)):
                try:
                    c.set_material(i, panel)
                    res["fixed"].append([lb, mn, panel.get_name(), round(t.x), round(t.y)])
                except Exception as ex:
                    L("fail %s %s"%(lb,ex))

# also add more parking slots if few
existing=0
occupied=[]
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if lb.startswith("S16F_ParkSlot_"): existing+=1
    low=lb.lower(); t=a.get_actor_location()
    try: hid=a.is_hidden_in_game()
    except Exception: hid=False
    if hid: continue
    if re.search(r"car|matiz|volga|gaz|mercedes|lada|vaz|uaz|sedan|bukh", low):
        occupied.append((t.x,t.y))

extra=[(500,-3650,90),(-800,-3650,90),(1000,-1850,180),(-2800,-1850,180),(2900,-2400,0),(2600,-2800,0)]
def close(x,y,pts,d=450):
    for px,py in pts:
        if (x-px)**2+(y-py)**2<d*d: return True
    return False
slots_added=0
slot_pts=[]
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if lb.startswith("S16F_ParkSlot_"):
        t=a.get_actor_location(); slot_pts.append((t.x,t.y))
for x,y,yaw in extra:
    if 2200<=x<=2800 and -3700<=y<=-3150: continue
    if close(x,y,occupied,500) or close(x,y,slot_pts,450): continue
    tp=S.EAS.spawn_actor_from_class(U.TargetPoint, U.Vector(x,y,5), U.Rotator(0,yaw,0))
    if tp:
        n="S16F_ParkSlot_%02d"%(existing+slots_added)
        tp.set_actor_label(n); tp.set_folder_path("Yard/Stage16F/Parking")
        tp.tags=[U.Name("DVOR_STAGE16F"), U.Name("DVOR_PARKSLOT")]
        slot_pts.append((x,y)); slots_added+=1
res["slots_added"]=slots_added
L("slots_added=%d fixed=%d"%(slots_added, len(res["fixed"])))
S.save()
path=os.path.join(OUT,"s16f_facade.json")
open(path,"w",encoding="utf-8").write(json.dumps(res,ensure_ascii=False,indent=2))
L("DONE")
print("OK",path)
