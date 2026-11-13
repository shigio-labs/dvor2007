# -*- coding: utf-8 -*-
"""Stage16F SAFE: user screenshot fixes — no structural demolish."""
import unreal as U, os, sys, json, math, random, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]; TAG="DVOR_STAGE16F"
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
S.index("/Game/PostSovietWorld/Meshes","/Game/PostSovietWorld/Blueprint",
        "/Game/PostSovietWorld/Material","/Game/Dvor2007/ThirdParty","/Game/Dvor2007")
res={"log":[],"removed":[],"hidden":[],"moved":[],"tagged_noknock":0,
     "lights_dimmed":[],"lights_removed":[],"windows_lit":0,"puddles_fixed":[],
     "parking_slots":[],"pg_layout":[],"facade_fixed":[],"spawned":[],
     "doors_pending":[],"near_blob":[]}
def L(s):
    res["log"].append(s); U.log("DVOR_S16F "+s)
rnd=random.Random(2007)

def alive(a):
    try:
        if a is None: return False
        a.get_actor_location(); return True
    except Exception:
        return False

def destroy(a, reason):
    lb=a.get_actor_label() or a.get_name()
    t=a.get_actor_location()
    res["removed"].append([lb, round(t.x), round(t.y), reason])
    S.EAS.destroy_actor(a)

def hide(a, reason):
    lb=a.get_actor_label() or a.get_name()
    t=a.get_actor_location()
    a.set_actor_hidden_in_game(True)
    try: a.set_is_temporarily_hidden_in_editor(True)
    except Exception: pass
    for c in a.get_components_by_class(U.PrimitiveComponent):
        try: c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
        except Exception: pass
        try: c.set_visibility(False)
        except Exception: pass
    res["hidden"].append([lb, round(t.x), round(t.y), reason])

def mats_of(a):
    out=[]
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try: mn=c.static_mesh.get_name() if c.static_mesh else "?"
        except Exception: mn="?"
        for i in range(c.get_num_materials()):
            m=c.get_material(i)
            out.append((c,i,mn, m.get_name() if m else "NONE", m))
    return out

def in_yard(x,y):
    return -4800<=x<=4800 and -4800<=y<=-400

MATIZ_CLEAR=(2200,2800,-3700,-3150)
def in_matiz(x,y):
    x0,x1,y0,y1=MATIZ_CLEAR
    return x0<=x<=x1 and y0<=y<=y1

STRUCT_KEEP=re.compile(r"(Door|Wall|Panel|Block_.*_P_|Tower|Ground|Lawn|Road|Curb|Island_Ground|Matiz|StreetLight|Bench|Window)", re.I)

# ----- inventory blob zone (container/red car) -----
BLOB=(1400,3400,-3900,-2400)
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or a.get_name()
    t=a.get_actor_location(); o,e=a.get_actor_bounds(False)
    if BLOB[0]<=t.x<=BLOB[1] and BLOB[2]<=t.y<=BLOB[3]:
        if e.x>80 or e.y>80 or e.z>40:
            res["near_blob"].append([lb, round(t.x), round(t.y), round(e.x), round(e.y), round(e.z),
                                     [m[3] for m in mats_of(a)[:4]]])
L("near_blob=%d"%len(res["near_blob"]))

# 1) SAFE black fix: HIDE canopies only; hide Leaves_ISM if present (black planes);
#    destroy only clearly untextured NON-structural in blob zone
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    t=a.get_actor_location(); o,e=a.get_actor_bounds(False)
    # canopies: hide (they render as black slabs at night)
    if re.search(r"_Canopy$|Canopy_", lb) or lb.endswith("Canopy"):
        hide(a, "canopy_black_slab")
        continue
    # leaf ISM mega-planes often show as black voids
    if lb.startswith("Leaves_ISM"):
        hide(a, "leaves_ism_black")
        continue
    # untextured junk in blob zone only
    if BLOB[0]<=t.x<=BLOB[1] and BLOB[2]<=t.y<=BLOB[3]:
        if STRUCT_KEEP.search(lb): continue
        ms=mats_of(a); matns=[m[3] for m in ms]
        if any(x in ("NONE","WorldGridMaterial","DefaultMaterial") for x in matns) or any("BasicShape" in m[2] for m in ms):
            destroy(a, "blob_untextured")

L("after_blob hidden=%d removed=%d"%(len(res["hidden"]), len(res["removed"])))

# 2) playground: one slide, space pieces
PG_TARGETS={
    "S16_PG_Sandbox": (-200,-2100),
    "S16_PG_Buratino": (200,-2050),
    "S16_PG_Swing": (700,-2100),
    "S16_PG_Carousel": (1200,-2200),
    "S16_PG_Slide": (400,-2500),
    "S16_PG_Rainbow": (-100,-2550),
    "S16_PG_Bars": (900,-2550),
    "S16_PG_Monkey": (1500,-2500),
    "S16_PG_Rocket": (1800,-2100),
    "S16_PG_Turtle": (-500,-2400),
    "S16_PG_Teeter": (1600,-2300),
    "S16_PG_Basket": (1100,-2700),
}
slides=[]
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if "slide" in lb.lower() or lb.startswith("S16_PG_Slide"):
        slides.append(a)
keep=None
for a in slides:
    if (a.get_actor_label() or "").startswith("S16_PG_Slide"):
        keep=a; break
if keep is None and slides: keep=slides[0]
for a in slides:
    if a is keep: continue
    destroy(a, "dup_slide")

# overlap dups among S16_PG only
seen={}
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if not lb.startswith("S16_PG_"): continue
    t=a.get_actor_location()
    typ=re.sub(r"_\d+$","",lb)
    cell=(typ, int(t.x/160), int(t.y/160))
    if cell in seen and a is not keep:
        destroy(a, "pg_overlap_dup")
    else:
        seen[cell]=a

for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    for pref,pos in PG_TARGETS.items():
        if lb==pref or lb.startswith(pref+"_"):
            if in_matiz(pos[0],pos[1]): continue
            old=a.get_actor_location()
            a.set_actor_location(U.Vector(pos[0],pos[1],old.z), False, False)
            r=a.get_actor_rotation(); a.set_actor_rotation(U.Rotator(0,r.yaw,0), False)
            res["moved"].append([lb, round(old.x), round(old.y), pos[0], pos[1]])
            res["pg_layout"].append([lb, pos[0], pos[1]])
            break
L("pg moved=%d removed=%d"%(len(res["moved"]), len(res["removed"])))

# 3) barrels + NoKnock fences
barrels=[]; fences=[]
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=(a.get_actor_label() or "")
    if "barrel" in lb.lower(): barrels.append(a)
    if "fence" in lb.lower() or "Fence" in lb: fences.append(a)

for a in barrels:
    if not alive(a): continue
    t=a.get_actor_location()
    near=False
    for f in fences:
        if not alive(f): continue
        ft=f.get_actor_location()
        if (t.x-ft.x)**2+(t.y-ft.y)**2 < 130**2:
            near=True; break
    if near or t.z>40:
        destroy(a, "barrel_in_fence_or_float")
    else:
        a.set_actor_location(U.Vector(t.x,t.y,5), False, False)
        a.set_actor_rotation(U.Rotator(0,a.get_actor_rotation().yaw,0), False)
        res["moved"].append([a.get_actor_label(), round(t.x), round(t.y), "grounded"])

for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if "fence" not in lb.lower() and "Fence" not in lb: continue
    tags=list(a.tags); names=set(str(x) for x in tags); ch=False
    if "NoKnock" not in names:
        tags.append(U.Name("NoKnock")); ch=True
    if "Knockable" in names:
        tags=[t for t in tags if str(t)!="Knockable"]; ch=True
    if ch:
        a.tags=tags; res["tagged_noknock"]+=1
L("noknock=%d"%res["tagged_noknock"])

# 7) puddles — only actors labeled Puddle_*
good=None
for name in ["MI_Puddle_2","MI_Puddle_1","MI_Puddle_01","MI_Puddle_Wet"]:
    if name in S._IDX:
        good=U.load_asset(S._IDX[name]); break
kept=0
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if not lb.startswith("Puddle"): continue
    t=a.get_actor_location()
    if not (-5000<=t.x<=5000 and -5000<=t.y<=500): continue
    if good and kept<3 and in_yard(t.x,t.y):
        for c in a.get_components_by_class(U.StaticMeshComponent):
            try:
                c.set_material(0, good); c.set_cast_shadow(False)
                # scale down opacity feel: slight Z lift
            except Exception: pass
        # make translucent-ish via scalar if MIC
        res["puddles_fixed"].append([lb, round(t.x), round(t.y), "keep"])
        kept+=1
    else:
        destroy(a, "black_puddle")
L("puddles kept=%d removed_total=%d"%(kept, len(res["removed"])))

# 8) hide Meshy-pending cars (W124, both Gaz24)
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""; low=lb.lower()
    if re.search(r"w124|gaz24|gaz.?24|volga|mercedes", low):
        hide(a, "await_meshy_replace")
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    if "matiz" in (a.get_actor_label() or "").lower():
        a.set_actor_hidden_in_game(False)
        try: a.set_is_temporarily_hidden_in_editor(False)
        except Exception: pass
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try: c.set_visibility(True)
            except Exception: pass

# 4) parking slots
occupied=[]
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=(a.get_actor_label() or "").lower(); t=a.get_actor_location()
    try: hid=a.is_hidden_in_game()
    except Exception: hid=False
    if hid: continue
    if re.search(r"car|matiz|volga|gaz|mercedes|lada|vaz|uaz|sedan|vehicle|bukh", lb):
        occupied.append((t.x,t.y))
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    if (a.get_actor_label() or "").startswith("S16F_ParkSlot_"):
        S.EAS.destroy_actor(a)
CAND=[(800,-3600,90),(1200,-3600,90),(1600,-3600,90),(-400,-3600,90),(200,-3600,90),
      (2800,-3000,0),(3000,-2600,0),(3000,-2200,0),
      (-2000,-3600,90),(-1600,-3600,90),(-1200,-3600,90),
      (2400,-1800,180),(2000,-1800,180),(1600,-1800,180),(-2400,-1800,180),(-2000,-1800,180)]
def too_close(x,y,pts,d=420):
    for px,py in pts:
        if (x-px)**2+(y-py)**2 < d*d: return True
    return False
slots=[]
for x,y,yaw in CAND:
    if in_matiz(x,y): continue
    if 3200<=x<=3900 and -4100<=y<=-3200: continue
    if too_close(x,y,occupied,500): continue
    if too_close(x,y,[(s[1],s[2]) for s in slots],450): continue
    tp=S.EAS.spawn_actor_from_class(U.TargetPoint, U.Vector(x,y,5), U.Rotator(0,yaw,0))
    if tp:
        n="S16F_ParkSlot_%02d"%len(slots)
        tp.set_actor_label(n); tp.set_folder_path("Yard/Stage16F/Parking")
        tp.tags=[U.Name(TAG), U.Name("DVOR_PARKSLOT")]
        slots.append([n,x,y,yaw])
res["parking_slots"]=slots
L("slots=%d"%len(slots))

# 5) dim street lights / remove extras / window lights
intensities=[]
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""; t=a.get_actor_location()
    comps=a.get_components_by_class(U.LightComponent)
    if not comps: continue
    if not (in_yard(t.x,t.y) or "StreetLight" in lb or lb.endswith("_LGT") or (-5500<=t.x<=5500 and -5500<=t.y<=500)):
        continue
    for c in comps:
        try: intensities.append((a,c,float(c.intensity),lb,t))
        except Exception: pass
intensities.sort(key=lambda x: -x[2])
kept_street=0
for i,(a,c,old,lb,t) in enumerate(intensities):
    if "S16F_Win" in lb or "WinLight" in lb: continue
    is_street=("StreetLight" in lb or lb.endswith("_LGT"))
    if is_street:
        kept_street+=1
        if kept_street>4:
            try:
                c.set_visibility(False); c.set_intensity(0)
                res["lights_removed"].append([lb, round(t.x), round(t.y), old])
            except Exception: pass
            continue
        new=min(old*0.20, 700.0)
        try:
            c.set_intensity(new)
            c.set_light_color(U.LinearColor(1.0, 0.78, 0.48, 1.0))
            try: c.set_editor_property("attenuation_radius", min(float(c.attenuation_radius)*0.65, 1600))
            except Exception: pass
            try: c.set_editor_property("bloom_scale", 0.03)
            except Exception: pass
            res["lights_dimmed"].append([lb, old, new])
        except Exception as ex:
            L("dim_fail "+str(ex))
    else:
        if old>2000 or i%3==0:
            try:
                c.set_visibility(False); c.set_intensity(0)
                res["lights_removed"].append([lb, round(t.x), round(t.y), old])
            except Exception: pass
        else:
            try:
                new=min(old*0.22, 500)
                c.set_intensity(new)
                c.set_light_color(U.LinearColor(1.0, 0.75, 0.45, 1.0))
                res["lights_dimmed"].append([lb, old, new])
            except Exception: pass
L("lights dim=%d rem=%d"%(len(res["lights_dimmed"]), len(res["lights_removed"])))

for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    if (a.get_actor_label() or "").startswith("S16F_WinLight_"):
        S.EAS.destroy_actor(a)

wins=[]
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    t=a.get_actor_location(); o,e=a.get_actor_bounds(False)
    if re.search(r"WallWindow|WindowWide|WindowNarrow", lb):
        if -6000<=t.x<=6000: wins.append((t.x,t.y,t.z))
if len(wins)<15:
    for a in list(S.EAS.get_all_level_actors()):
        if not alive(a): continue
        lb=a.get_actor_label() or ""
        if not re.search(r"WallPlain|WallBalcony|Block_.*_P_", lb): continue
        t=a.get_actor_location(); o,e=a.get_actor_bounds(False)
        if e.z<200: continue
        for zi in range(1, int(e.z/300)+2):
            z=t.z - e.z + zi*300 + 150
            if 250<=z<=2600: wins.append((t.x,t.y,z))
rnd.shuffle(wins)
n_lit=min(48, max(10, int(len(wins)*0.13)))
tints=[(1.0,0.72,0.42),(1.0,0.85,0.55),(0.95,0.68,0.38),(0.75,0.88,1.0),(1.0,0.6,0.32)]
for i,(x,y,z) in enumerate(wins[:n_lit]):
    cx,cy=0.0,-2500.0
    dx,dy=cx-x,cy-y; dist=math.sqrt(dx*dx+dy*dy)+1e-3
    ox,oy=x+dx/dist*35, y+dy/dist*35
    pl=S.EAS.spawn_actor_from_class(U.PointLight, U.Vector(ox,oy,z), U.Rotator())
    if not pl: continue
    name="S16F_WinLight_%02d"%i
    pl.set_actor_label(name); pl.set_folder_path("Yard/Stage16F/Windows")
    pl.tags=[U.Name(TAG), U.Name("DVOR_WINLIGHT")]
    tint=tints[i%len(tints)]
    if i%8==0: tint=(0.65,0.8,1.0)  # TV cool
    for c in pl.get_components_by_class(U.LightComponent):
        try:
            c.set_intensity(160+(i%5)*35)
            c.set_light_color(U.LinearColor(tint[0],tint[1],tint[2],1))
            c.set_editor_property("attenuation_radius", 200.0)
            c.set_cast_shadows(False)
        except Exception:
            try: c.set_intensity(180)
            except Exception: pass
    res["windows_lit"]+=1
L("windows_lit=%d cand=%d"%(res["windows_lit"], len(wins)))

# 6) unify facade — material swap only on mismatched Plain/Canopy mats
panel=None
counts={}
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if not re.search(r"Wall|Panel|Block_.*_P_", lb): continue
    for c,i,mn,matn,m in mats_of(a):
        if m and re.search(r"panel|wall|concrete|plaster|facade", matn, re.I) and "Canopy" not in matn and "Plain01" not in matn:
            counts[matn]=counts.get(matn,0)+1
            if panel is None: panel=m
if counts:
    best=max(counts, key=counts.get)
    for a in list(S.EAS.get_all_level_actors()):
        if not alive(a): continue
        for c,i,mn,matn,m in mats_of(a):
            if matn==best and m: panel=m; break
        if panel: break
L("panel_mat=%s"% (panel.get_name() if panel else None))

for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""; t=a.get_actor_location()
    # entrance / mismatched sections near doors and plain halves
    if not re.search(r"Wall|Entrance|Plain|Block_.*_P_|DoorFrame|Facade", lb): continue
    if "Canopy" in lb: continue  # already hidden
    for c,i,mn,matn,m in mats_of(a):
        if panel and re.search(r"CanopyConcrete|Plain01|FauxStone|StoneBlock|WhiteBrick|NONE", matn, re.I):
            try:
                c.set_material(i, panel)
                res["facade_fixed"].append([lb, matn, panel.get_name(), round(t.x), round(t.y)])
            except Exception: pass
L("facade_fixed=%d"%len(res["facade_fixed"]))

# 9) tag doors for Meshy (do not destroy)
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if re.search(r"EntranceDoor|StairDoor|Door_Entrance|_Door$", lb) or (lb.endswith("Door") and "Window" not in lb):
        t=a.get_actor_location()
        if -6000<=t.x<=6000:
            res["doors_pending"].append([lb, round(t.x), round(t.y), round(t.z)])
            tags=list(a.tags)
            if "DVOR_MESHY_DOOR" not in set(str(x) for x in tags):
                tags.append(U.Name("DVOR_MESHY_DOOR")); a.tags=tags
L("doors_pending=%d"%len(res["doors_pending"]))

S.save()
path=os.path.join(OUT,"s16f_safe.json")
with open(path,"w",encoding="utf-8") as f:
    json.dump(res,f,ensure_ascii=False,indent=2)
L("DONE removed=%d hidden=%d moved=%d slots=%d wins=%d"%(
    len(res["removed"]),len(res["hidden"]),len(res["moved"]),len(res["parking_slots"]),res["windows_lit"]))
print("OK", path)
