# -*- coding: utf-8 -*-
"""Stage16F: user-screenshot fixes for L_Courtyard."""
import unreal as U, os, sys, json, math, random, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]; TAG="DVOR_STAGE16F"
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
S.index(
 "/Game/PostSovietWorld/Meshes","/Game/PostSovietWorld/Blueprint",
 "/Game/PostSovietWorld/Material","/Game/Dvor2007/ThirdParty","/Game/Dvor2007"
)
res={"log":[],"removed":[],"hidden":[],"moved":[],"tagged_noknock":0,
     "lights_dimmed":[],"lights_removed":[],"windows_lit":0,
     "puddles_fixed":[],"parking_slots":[],"pg_layout":[],"facade_fixed":[],
     "spawned":[],"doors_pending":[]}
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

actors=list(S.EAS.get_all_level_actors())
slides=[]; pg=[]; barrels=[]; fences=[]; canopies=[]; blackish=[]; facades=[]; containers=[]
for a in actors:
    lb=(a.get_actor_label() or a.get_name() or "")
    t=a.get_actor_location(); o,e=a.get_actor_bounds(False)
    low=lb.lower()
    if "slide" in low or lb.startswith("S16_PG_Slide"): slides.append(a)
    if lb.startswith("S16_PG_") or re.search(r"buratino|karusel|carousel|rainbow|monkey|sandbox|rocket|turtle|teeter|swing|basket", low):
        pg.append(a)
    if "barrel" in low: barrels.append(a)
    if "fence" in low or "ograda" in low: fences.append(a)
    if "canopy" in low or (e.x>1500 and e.y>800 and e.z<400 and "ground" not in low and "lawn" not in low and "island" not in low):
        canopies.append(a)
    if "container" in low: containers.append(a)
    if re.search(r"wall|facade|block_|entrance|door|plain", low): facades.append(a)
    for c,i,mn,matn,m in mats_of(a):
        if matn in ("NONE","WorldGridMaterial","DefaultMaterial") or "BasicShape" in mn:
            blackish.append(a); break

L("inv slides=%d pg=%d barrels=%d fences=%d canopies=%d blackish=%d containers=%d"%(
    len(slides),len(pg),len(barrels),len(fences),len(canopies),len(blackish),len(containers)))

# 1) black canopy / untextured blobs
for a in list(canopies):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    t=a.get_actor_location(); o,e=a.get_actor_bounds(False)
    ms=mats_of(a); matns=[m[3] for m in ms]
    if "Canopy" in lb or (e.x>2000 and e.y>1000 and e.z<300):
        if any("Canopy" in x or "Col_Canopy" in x or x=="NONE" for x in matns) or e.x>2500:
            destroy(a, "black_canopy_or_huge_flat")

for a in list(blackish):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    t=a.get_actor_location()
    if not in_yard(t.x,t.y) and not (1000<=t.x<=3500 and -4000<=t.y<=-2000):
        continue
    if re.search(r"ground|lawn|road|asph|island_ground|curb", lb, re.I):
        continue
    destroy(a, "untextured_blackish")

ZONE_BLOB=(1400,3400,-3900,-2400)
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    t=a.get_actor_location(); o,e=a.get_actor_bounds(False)
    if not (ZONE_BLOB[0]<=t.x<=ZONE_BLOB[1] and ZONE_BLOB[2]<=t.y<=ZONE_BLOB[3]):
        continue
    ms=mats_of(a); matns=[m[3] for m in ms]
    if any(x in ("NONE","WorldGridMaterial","DefaultMaterial") for x in matns):
        if not re.search(r"matiz|ground|road|curb", lb, re.I):
            destroy(a, "blob_zone_untextured")
    if e.x>800 and e.y>800 and e.z<30 and ("Shadow" in lb or "Plane" in lb or "Blob" in lb):
        destroy(a, "shadow_plane")
L("after_blob removed=%d"%len(res["removed"]))

# 2) playground dedupe + layout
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
slides_alive=[a for a in slides if alive(a)]
keep_slide=None
for a in slides_alive:
    lb=a.get_actor_label() or ""
    if lb.startswith("S16_PG_Slide"):
        keep_slide=a; break
if keep_slide is None and slides_alive:
    keep_slide=slides_alive[0]
for a in slides_alive:
    if a is keep_slide: continue
    destroy(a, "dup_slide")

seen={}
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if not (lb.startswith("S16_PG_") or "Basket" in lb or "Slide" in lb):
        continue
    t=a.get_actor_location()
    typ=re.sub(r"_\d+$","",lb)
    cell=(typ, int(t.x/150), int(t.y/150))
    if cell in seen and a is not keep_slide:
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
for a in list(barrels):
    if not alive(a): continue
    t=a.get_actor_location(); o,e=a.get_actor_bounds(False)
    near_fence=False
    for f in fences:
        if not alive(f): continue
        ft=f.get_actor_location()
        if (t.x-ft.x)**2+(t.y-ft.y)**2 < 120**2:
            near_fence=True; break
    if near_fence or t.z>40:
        destroy(a, "barrel_in_fence_or_float")
    else:
        a.set_actor_location(U.Vector(t.x,t.y,5), False, False)
        a.set_actor_rotation(U.Rotator(0, a.get_actor_rotation().yaw, 0), False)
        res["moved"].append([a.get_actor_label(), round(t.x), round(t.y), "grounded"])

for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    low=lb.lower()
    if ("fence" not in low) and ("ograda" not in low) and ("Fence" not in lb):
        continue
    tags=list(a.tags)
    names=set(str(x) for x in tags)
    changed=False
    if "NoKnock" not in names:
        tags.append(U.Name("NoKnock")); changed=True
    if "Knockable" in names:
        tags=[t for t in tags if str(t)!="Knockable"]; changed=True
    if changed:
        a.tags=tags; res["tagged_noknock"]+=1
L("noknock_fences=%d"%res["tagged_noknock"])

# 7) puddles
good_puddle=None
for name in ["MI_Puddle_Wet","MI_WaterPuddle","M_Puddle","MI_Puddle_01","MI_Puddle_1","MI_Puddle_2"]:
    if name in S._IDX:
        good_puddle=U.load_asset(S._IDX[name]); break
if good_puddle is None:
    ar=U.AssetRegistryHelpers.get_asset_registry()
    for aasset in ar.get_assets_by_path("/Game", True):
        n=str(aasset.asset_name)
        if re.search(r"puddle.*wet|wet.*puddle|water.*puddle", n, re.I):
            good_puddle=U.load_asset(str(aasset.package_name)); break
            break

for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if "Puddle" not in lb and "puddle" not in lb: continue
    t=a.get_actor_location()
    if not (-5000<=t.x<=5000 and -5000<=t.y<=500): continue
    if good_puddle and len(res["puddles_fixed"])<4 and in_yard(t.x,t.y):
        for c in a.get_components_by_class(U.StaticMeshComponent):
            try:
                c.set_material(0, good_puddle); c.set_cast_shadow(False)
            except Exception: pass
        for c in a.get_components_by_class(U.DecalComponent):
            try: c.set_decal_material(good_puddle)
            except Exception: pass
        res["puddles_fixed"].append([lb, round(t.x), round(t.y), "retarget"])
    else:
        destroy(a, "black_puddle")
L("puddles_fixed=%d removed=%d"%(len(res["puddles_fixed"]), len(res["removed"])))

# 8) hide black Volga / Mercedes / untextured cars (Meshy pending)
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""; low=lb.lower()
    if re.search(r"volga|gaz.?24|gaz24|mercedes|w124", low):
        hide(a, "await_meshy_replace"); continue
    if re.search(r"car|auto|sedan|vehicle", low):
        ms=mats_of(a)
        if any(m[3] in ("NONE","WorldGridMaterial","DefaultMaterial") for m in ms):
            hide(a, "untextured_car")
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    if "matiz" in (a.get_actor_label() or "").lower():
        a.set_actor_hidden_in_game(False)
        try: a.set_is_temporarily_hidden_in_editor(False)
        except Exception: pass

# 4) parking slots
occupied=[]
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=(a.get_actor_label() or "").lower(); t=a.get_actor_location()
    try: hid=a.is_hidden_in_game()
    except Exception: hid=False
    if hid: continue
    if re.search(r"car|matiz|volga|gaz|mercedes|lada|vaz|uaz|sedan|vehicle|bukh", lb) or U.Name("DVOR_CAR") in a.tags:
        occupied.append((t.x,t.y))

for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    if (a.get_actor_label() or "").startswith("S16F_ParkSlot_"):
        S.EAS.destroy_actor(a)

CAND=[
 (800,-3600,90),(1200,-3600,90),(1600,-3600,90),
 (-400,-3600,90),(200,-3600,90),
 (2800,-3000,0),(3000,-2600,0),(3000,-2200,0),
 (-2000,-3600,90),(-1600,-3600,90),(-1200,-3600,90),
 (2400,-1800,180),(2000,-1800,180),(1600,-1800,180),
 (-2400,-1800,180),(-2000,-1800,180),
]
def too_close(x,y,pts,min_d=420):
    for px,py in pts:
        if (x-px)**2+(y-py)**2 < min_d**2: return True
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
        slots.append([n,x,y,yaw]); res["spawned"].append([n,"TargetPoint",[x,y,5]])
res["parking_slots"]=slots
L("parking_slots=%d"%len(slots))

# 5) dim lights / remove extras / window lights
intensities=[]
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""; t=a.get_actor_location()
    comps=a.get_components_by_class(U.LightComponent)
    if not comps: continue
    if not (in_yard(t.x,t.y) or "StreetLight" in lb or lb.endswith("_LGT") or "Window" in lb or (-5500<=t.x<=5500 and -5500<=t.y<=500)):
        continue
    for c in comps:
        try: intensities.append((a,c,float(c.intensity),lb))
        except Exception: pass
intensities.sort(key=lambda x: -x[2])
kept_street=0
for i,(a,c,old,lb) in enumerate(intensities):
    t=a.get_actor_location()
    if "Window" in lb or "WinLight" in lb or "S16F_Win" in lb: continue
    is_street=("StreetLight" in lb or lb.endswith("_LGT"))
    if is_street:
        kept_street+=1
        if kept_street>4:
            try:
                c.set_visibility(False); c.set_intensity(0)
                res["lights_removed"].append([lb, round(t.x), round(t.y), old])
            except Exception:
                destroy(a, "extra_streetlight")
            continue
        new=min(old*0.22, 800.0)
        try:
            c.set_intensity(new)
            c.set_light_color(U.LinearColor(1.0, 0.82, 0.55, 1.0))
            try: c.set_editor_property("attenuation_radius", min(float(c.attenuation_radius)*0.7, 1800))
            except Exception: pass
            try: c.set_editor_property("bloom_scale", 0.05)
            except Exception: pass
            try:
                c.set_editor_property("use_temperature", True)
                c.set_editor_property("temperature", 3200)
            except Exception: pass
            res["lights_dimmed"].append([lb, old, new])
        except Exception as ex:
            L("dim_fail %s %s"%(lb,ex))
    else:
        if old>2000 or i%3==0:
            try:
                c.set_visibility(False); c.set_intensity(0)
                res["lights_removed"].append([lb, round(t.x), round(t.y), old])
            except Exception: pass
        else:
            try:
                new=min(old*0.25, 600)
                c.set_intensity(new)
                c.set_light_color(U.LinearColor(1.0, 0.78, 0.5, 1.0))
                res["lights_dimmed"].append([lb, old, new])
            except Exception: pass
L("lights_dimmed=%d removed=%d"%(len(res["lights_dimmed"]), len(res["lights_removed"])))

for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    if (a.get_actor_label() or "").startswith("S16F_WinLight_"):
        S.EAS.destroy_actor(a)

win_positions=[]
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    t=a.get_actor_location(); o,e=a.get_actor_bounds(False)
    if re.search(r"WallWindow|WindowWide|WindowNarrow|SM_WallWindow", lb) or (re.search(r"window", lb, re.I) and 40<e.z<250):
        if -6000<=t.x<=6000:
            win_positions.append((t.x,t.y,t.z, lb))
if len(win_positions)<20:
    for a in list(S.EAS.get_all_level_actors()):
        if not alive(a): continue
        lb=a.get_actor_label() or ""
        if not re.search(r"WallPlain|WallBalcony|Block_|Facade|Panel", lb): continue
        t=a.get_actor_location(); o,e=a.get_actor_bounds(False)
        if e.z<200: continue
        for zi in range(1, int(e.z/280)+2):
            z=t.z - e.z + zi*280 + 140
            if 200<=z<=2800:
                win_positions.append((t.x, t.y, z, lb+"_synth"))

rnd.shuffle(win_positions)
n_lit=max(8, int(len(win_positions)*0.12)); n_lit=min(n_lit, 55)
warm_tints=[(1.0,0.75,0.45),(1.0,0.85,0.55),(0.95,0.7,0.4),(0.85,0.9,1.0),(1.0,0.65,0.35),(0.9,0.8,0.5)]
for i,(x,y,z,src) in enumerate(win_positions[:n_lit]):
    cx,cy=0.0,-2500.0
    dx,dy=cx-x, cy-y
    dist=math.sqrt(dx*dx+dy*dy)+1e-3
    ox,oy=x+dx/dist*40, y+dy/dist*40
    pl=S.EAS.spawn_actor_from_class(U.PointLight, U.Vector(ox,oy,z), U.Rotator())
    if not pl: continue
    name="S16F_WinLight_%02d"%i
    pl.set_actor_label(name); pl.set_folder_path("Yard/Stage16F/Windows")
    pl.tags=[U.Name(TAG), U.Name("DVOR_WINLIGHT")]
    tint=warm_tints[i%len(warm_tints)]
    if i%7==0: tint=(0.7,0.85,1.0)
    for c in pl.get_components_by_class(U.LightComponent):
        try:
            c.set_intensity(180 + (i%5)*40)
            c.set_light_color(U.LinearColor(tint[0],tint[1],tint[2],1))
            c.set_editor_property("attenuation_radius", 220.0)
            c.set_cast_shadows(False)
            c.set_mobility(U.ComponentMobility.STATIONARY)
        except Exception:
            try: c.set_intensity(200)
            except Exception: pass
    res["windows_lit"]+=1
    res["spawned"].append([name,"PointLight",[round(ox),round(oy),round(z)]])
L("windows_lit=%d candidates=%d"%(res["windows_lit"], len(win_positions)))

# 6) unify facade mats
panel_mat=None
for cand in ["MI_WallPanel","MI_Panel_01","MI_WallPlain02","M_PanelConcrete","MI_Col_Panel","MI_Surf_panel","MI_BuildingPanel","MI_Wall_Panelka"]:
    if cand in S._IDX:
        panel_mat=U.load_asset(S._IDX[cand]); break
if panel_mat is None:
    counts={}
    for a in facades:
        if not alive(a): continue
        for c,i,mn,matn,m in mats_of(a):
            if m and re.search(r"wall|panel|concrete|facade|plaster", matn, re.I):
                counts[matn]=counts.get(matn,0)+1
                if panel_mat is None: panel_mat=m
    if counts:
        best=max(counts.items(), key=lambda kv: kv[1])[0]
        for a in facades:
            if not alive(a): continue
            for c,i,mn,matn,m in mats_of(a):
                if matn==best and m:
                    panel_mat=m; break
            if panel_mat: break

for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""; t=a.get_actor_location()
    if not re.search(r"Wall|Facade|Block_|Entrance|Canopy|Plain|DoorFrame|Panel", lb): continue
    for c,i,mn,matn,m in mats_of(a):
        if re.search(r"CanopyConcrete|Plain01|White|Bright|StoneBlock|FauxStone|NONE", matn, re.I) or ("Plain" in lb and "02" not in matn):
            if panel_mat is not None:
                try:
                    c.set_material(i, panel_mat)
                    res["facade_fixed"].append([lb, matn, panel_mat.get_name(), round(t.x), round(t.y)])
                except Exception as ex:
                    L("facade_fail %s %s"%(lb,ex))
L("facade_fixed=%d"%len(res["facade_fixed"]))

# 9) tag doors for Meshy
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if re.search(r"EntranceDoor|StairDoor|Door_Entrance|S\d+_Door", lb) or (lb.endswith("Door") and "Window" not in lb):
        t=a.get_actor_location()
        if -6000<=t.x<=6000:
            res["doors_pending"].append([lb, round(t.x), round(t.y), round(t.z)])
            tags=list(a.tags)
            if "DVOR_MESHY_DOOR" not in set(str(x) for x in tags):
                tags.append(U.Name("DVOR_MESHY_DOOR")); a.tags=tags
L("doors_pending=%d"%len(res["doors_pending"]))

S.save()
path=os.path.join(OUT,"s16f_fix.json")
with open(path,"w",encoding="utf-8") as f:
    json.dump(res,f,ensure_ascii=False,indent=2)
L("DONE removed=%d hidden=%d moved=%d slots=%d wins=%d"%(
    len(res["removed"]),len(res["hidden"]),len(res["moved"]),len(res["parking_slots"]),res["windows_lit"]))
print("OK", path)
