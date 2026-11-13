# -*- coding: utf-8 -*-
"""Stage16F probe: black blobs, slides, barrels, puddles, lights, cars, facades."""
import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
res={"log":[],"near_container":[],"slides":[],"pg":[],"barrels":[],"fences":[],
     "puddles":[],"lights":[],"cars":[],"facades":[],"blackish":[],"canopies":[]}
def L(s): res["log"].append(s); U.log("DVOR_S16F "+s)

def mats(a):
    ms=[]
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try:
            m=c.static_mesh
            mn=m.get_name() if m else "?"
        except Exception:
            mn="?"
        for i in range(c.get_num_materials()):
            mat=c.get_material(i)
            ms.append("%s|%s"%(mn, mat.get_name() if mat else "NONE"))
    return ms

def info(a):
    t=a.get_actor_location(); o,e=a.get_actor_bounds(False)
    lb=a.get_actor_label() or a.get_name()
    cl=a.get_class().get_name()
    tags=[str(x) for x in a.tags]
    return {"lb":lb,"cl":cl,"pos":[round(t.x),round(t.y),round(t.z)],
            "ext":[round(e.x),round(e.y),round(e.z)],"tags":tags,"mats":mats(a)[:6],
            "hidden":a.is_hidden_ed() if hasattr(a,'is_hidden_ed') else None}

# courtyard AABB roughly
def in_yard(x,y):
    return -4500<=x<=4500 and -4500<=y<=-500

near_red=(1200,3200,-3800,-2500)  # container/red car zone from shots

for a in S.EAS.get_all_level_actors():
    lb=(a.get_actor_label() or a.get_name() or "")
    t=a.get_actor_location()
    o,e=a.get_actor_bounds(False)
    cl=a.get_class().get_name()
    low=lb.lower()

    # canopies / huge cubes
    if "canopy" in low or ("cube" in low and e.x>800 and e.y>800):
        res["canopies"].append(info(a))

    # near container zone
    if near_red[0]<=t.x<=near_red[1] and near_red[2]<=t.y<=near_red[3]:
        if e.x>50 or e.y>50 or e.z>50 or "puddle" in low or "decal" in low or "shadow" in low:
            res["near_container"].append(info(a))

    # slides / playground
    if re.search(r"slide|gorka|karusel|buratino|rainbow|monkey|sandbox|rocket|turtle|teeter|basket|swing|pg_", low, re.I) or lb.startswith("S16_PG"):
        res["pg"].append(info(a))
        if "slide" in low or "gorka" in low:
            res["slides"].append(info(a))

    # barrels
    if "barrel" in low or "bochka" in low:
        res["barrels"].append(info(a))

    # fences
    if "fence" in low or "ogor" in low:
        if in_yard(t.x,t.y) or ("S16" in lb):
            res["fences"].append({"lb":lb,"pos":[round(t.x),round(t.y),round(t.z)],
                                  "tags":[str(x) for x in a.tags]})

    # puddles
    if "puddle" in low:
        if in_yard(t.x,t.y) or (-4000<=t.x<=4000 and -4000<=t.y<=0):
            res["puddles"].append(info(a))

    # lights
    if "streetlight" in low or "light" in low and ("LGT" in lb or isinstance(a,(U.PointLight,U.SpotLight,U.RectLight))):
        if in_yard(t.x,t.y) or "StreetLight" in lb:
            inten=None; col=None
            try:
                for c in a.get_components_by_class(U.LightComponent):
                    inten=float(c.intensity); col=[c.light_color.r,c.light_color.g,c.light_color.b]
            except Exception: pass
            d=info(a); d["intensity"]=inten; d["color"]=col
            res["lights"].append(d)
    if isinstance(a,(U.PointLight,U.SpotLight,U.RectLight)):
        if in_yard(t.x,t.y):
            inten=None; col=None
            try:
                for c in a.get_components_by_class(U.LightComponent):
                    inten=float(c.intensity); col=[c.light_color.r,c.light_color.g,c.light_color.b]
            except Exception: pass
            d=info(a); d["intensity"]=inten; d["color"]=col
            res["lights"].append(d)

    # cars
    if re.search(r"car|matiz|volga|gaz|mercedes|w124|lada|vaz|uaz|bukh|sedan|auto|vehicle", low, re.I):
        res["cars"].append(info(a))

    # facade / wall sections that might mismatch
    if re.search(r"wall|facade|panel|block_|plain|section|entrance|door", low, re.I):
        if in_yard(t.x,t.y) or abs(t.x)<6000:
            ms=mats(a)
            if any(re.search(r"plain|white|bright|concrete|canopy|none", m, re.I) for m in ms) or "Block_" in lb or "Wall" in lb:
                if e.z>100 or "Door" in lb or "Entrance" in lb or "Wall" in lb or "Block_" in lb:
                    res["facades"].append(info(a))

    # blackish: no material / WorldGrid / default
    ms=mats(a)
    if any(("NONE" in m) or ("WorldGrid" in m) or ("BasicShape" in m) or ("DefaultMaterial" in m) for m in ms):
        if in_yard(t.x,t.y) or near_red[0]<=t.x<=near_red[1]:
            res["blackish"].append(info(a))

# also list all actors with very large XY extent in yard (black blob candidates)
big=[]
for a in S.EAS.get_all_level_actors():
    t=a.get_actor_location(); o,e=a.get_actor_bounds(False)
    if not in_yard(t.x,t.y) and not (near_red[0]-500<=t.x<=near_red[1]+500):
        continue
    if e.x*e.y > 400000 and e.z < 400:  # flat-ish huge
        big.append(info(a))
res["huge_flat"]=big

L("near=%d slides=%d pg=%d barrels=%d fences=%d puddles=%d lights=%d cars=%d facades=%d blackish=%d canopies=%d huge=%d"%(
    len(res["near_container"]),len(res["slides"]),len(res["pg"]),len(res["barrels"]),
    len(res["fences"]),len(res["puddles"]),len(res["lights"]),len(res["cars"]),
    len(res["facades"]),len(res["blackish"]),len(res["canopies"]),len(res["huge_flat"])))

path=os.path.join(OUT,"s16f_probe.json")
with open(path,"w",encoding="utf-8") as f: json.dump(res,f,ensure_ascii=False,indent=2)
L("wrote "+path)
print("OK", path)
