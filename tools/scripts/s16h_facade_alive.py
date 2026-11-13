# -*- coding: utf-8 -*-
"""s16h: opposite panel facades look alive — emissive window quads (cheap), curtains,
silhouettes/plants, balcony laundry/bulbs. Moderate like night refs. No bulk delete."""
import unreal as U, os, sys, json, re, math, random
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]; TAG="DVOR_STAGE16H"
rnd=random.Random(2007)
res={"log":[],"wins":[],"curtains":[],"sills":[],"balconies":[],"culled_lights":0,"reviewed":[]}
def L(s): res["log"].append(s); U.log("DVOR_S16H "+s)
def alive(a):
    try:
        if a is None: return False
        a.get_actor_location(); return True
    except Exception: return False

S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
S.index("/Game/PostSovietWorld/Meshes","/Game/PostSovietWorld/Material","/Game/Dvor2007","/Engine/BasicShapes")

# Remove ONLY our prior S16H emissive planes / extras (not functional actors)
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if lb.startswith("S16H_WinEmi_") or lb.startswith("S16H_Curtain_") or lb.startswith("S16H_Sill_") or lb.startswith("S16H_BalLaundry_") or lb.startswith("S16H_BalBulb_"):
        S.EAS.destroy_actor(a)

# Cap real point WinLights to ~22 (perf); keep variety
wins_pts=[]
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if lb.startswith("S16G_WinLight_") or lb.startswith("S16H_WinLight_"):
        wins_pts.append(a)
wins_pts.sort(key=lambda a:(a.get_actor_label() or ""))
keep=22
for a in wins_pts[keep:]:
    S.EAS.destroy_actor(a); res["culled_lights"]+=1
L("winlights_kept=%d culled=%d"%(min(keep,len(wins_pts)), res["culled_lights"]))

# Find plane mesh
plane=None
for n in ["Plane","SM_Plane","1M_Cube"]:
    if n in S._IDX:
        plane=U.load_asset(S._IDX[n]); break
if plane is None:
    # engine basic
    plane=U.EditorAssetLibrary.load_asset("/Engine/BasicShapes/Plane")
L("plane=%s"%(plane.get_name() if plane else None))

# emissive-ish materials: reuse bright warm MIs if present
emi_cands=[]
for n in ["MI_Emissive_Warm","MI_WindowLit","MI_LightGlow","MI_Flat_InteriorWarm","MI_WallInside01","MI_InteriorWall"]:
    if n in S._IDX: emi_cands.append(U.load_asset(S._IDX[n]))
curtain_mats=[]
for n in ["MI_Curtain","MI_Tulle","MI_Fabric_01","MI_Cloth","MI_WallInside02"]:
    if n in S._IDX: curtain_mats.append(U.load_asset(S._IDX[n]))
L("emi_mats=%d curtain_mats=%d"%(len(emi_cands),len(curtain_mats)))

# Collect window-ish positions on courtyard-facing facades
slots=[]
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    t=a.get_actor_location(); o,e=a.get_actor_bounds(False)
    if not (-5500<=t.x<=5500 and -5500<=t.y<=500): continue
    if re.search(r"WallWindow|WindowWide|WindowNarrow", lb):
        slots.append({"x":t.x,"y":t.y,"z":t.z,"lb":lb,"kind":"window","e":(e.x,e.y,e.z)})
    elif re.search(r"WallBalcony|Balcony", lb) and e.z>80:
        slots.append({"x":t.x,"y":t.y,"z":t.z,"lb":lb,"kind":"balcony","e":(e.x,e.y,e.z)})
    elif re.search(r"WallPlain|Block_.*_P_W", lb) and e.z>200:
        # synthetic window grid on plain walls facing yard
        for zi in range(1, min(8, int(e.z/280)+2)):
            z=t.z - e.z + zi*280 + 140
            if 180<=z<=2800:
                slots.append({"x":t.x,"y":t.y,"z":z,"lb":lb,"kind":"synth","e":(80,40,60)})

rnd.shuffle(slots)
# 25% lit windows among window/synth; balconies separate
win_slots=[s for s in slots if s["kind"] in ("window","synth")]
bal_slots=[s for s in slots if s["kind"]=="balcony"]
n_lit=max(18, min(48, int(len(win_slots)*0.26)))
lit=win_slots[:n_lit]
res["reviewed"].append({"win_slots":len(win_slots),"bal_slots":len(bal_slots),"n_lit":n_lit})

warm=[(1.0,0.72,0.38),(1.0,0.82,0.48),(0.95,0.6,0.3),(1.0,0.55,0.22),(0.9,0.78,0.5)]
cool_tv=[(0.55,0.75,1.0),(0.45,0.65,0.95),(0.6,0.8,1.0)]

def spawn_plane(name, loc, scale, yaw, folder):
    if not plane: return None
    a=S.EAS.spawn_actor_from_class(U.StaticMeshActor, U.Vector(loc[0],loc[1],loc[2]), U.Rotator(0,yaw,0))
    if not a: return None
    a.set_actor_label(name); a.set_folder_path(folder)
    a.tags=[U.Name(TAG), U.Name("DVOR_FACADE_ALIVE")]
    a.set_actor_scale3d(U.Vector(scale[0],scale[1],scale[2]))
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try:
            c.set_static_mesh(plane)
            c.set_cast_shadow(False)
            c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
        except Exception: pass
    return a

def push_inward(x,y,z, dist=35.0):
    # push toward courtyard center roughly (0,-2500)
    cx,cy=0.0,-2500.0
    dx,dy=cx-x,cy-y
    d=math.sqrt(dx*dx+dy*dy)+1e-3
    return (x+dx/d*dist, y+dy/d*dist, z)

for i,s in enumerate(lit):
    x,y,z=s["x"],s["y"],s["z"]
    ix,iy,iz=push_inward(x,y,z,40)
    # yaw face courtyard
    yaw=math.degrees(math.atan2(-(0-x), (-2500-y))) + 90  # rough
    # better: face toward center
    yaw=math.degrees(math.atan2(iy-y, ix-x))+90
    tint=warm[i%len(warm)]
    if i%6==0: tint=cool_tv[i%len(cool_tv)]
    # emissive quad
    a=spawn_plane("S16H_WinEmi_%02d"%i, (ix,iy,iz), (0.9,0.01,0.7), yaw, "Yard/Stage16H/WinEmi")
    if a and emi_cands:
        mat=emi_cands[i%len(emi_cands)]
        for c in a.get_components_by_class(U.StaticMeshComponent):
            try: c.set_material(0, mat)
            except Exception: pass
    # cheap point light only for every 3rd (perf) — reuse intensity low
    if i%3==0:
        pl=S.EAS.spawn_actor_from_class(U.PointLight, U.Vector(ix,iy,iz), U.Rotator())
        if pl:
            pl.set_actor_label("S16H_WinLight_%02d"%i)
            pl.set_folder_path("Yard/Stage16H/WinLights")
            pl.tags=[U.Name(TAG), U.Name("DVOR_WINLIGHT")]
            for c in pl.get_components_by_class(U.LightComponent):
                try:
                    c.set_intensity(220+(i%4)*30)
                    c.set_light_color(U.LinearColor(tint[0],tint[1],tint[2],1))
                    c.set_editor_property("attenuation_radius", 260.0)
                    c.set_cast_shadows(False)
                except Exception: pass
    res["wins"].append([i, round(x), round(y), round(z), list(tint)])
    # curtain/tulle variety ~70% of lit
    if i%10 < 7 and curtain_mats:
        cx,cy,cz=push_inward(x,y,z,28)
        ca=spawn_plane("S16H_Curtain_%02d"%i, (cx,cy,cz), (0.85,0.01,0.65), yaw, "Yard/Stage16H/Curtains")
        if ca:
            for c in ca.get_components_by_class(U.StaticMeshComponent):
                try: c.set_material(0, curtain_mats[i%len(curtain_mats)])
                except Exception: pass
            res["curtains"].append(i)
    # sill plant/silhouette ~30%
    if i%10 < 3:
        sx,sy,sz=push_inward(x,y,z-40,45)
        sa=spawn_plane("S16H_Sill_%02d"%i, (sx,sy,sz), (0.35,0.01,0.25), yaw, "Yard/Stage16H/Sills")
        if sa: res["sills"].append(i)

# balconies: laundry planes + dim bulbs on ~35%
rnd.shuffle(bal_slots)
for i,s in enumerate(bal_slots[:max(6, int(len(bal_slots)*0.35))]):
    x,y,z=s["x"],s["y"],s["z"]
    ix,iy,iz=push_inward(x,y,z,20)
    yaw=math.degrees(math.atan2(iy-y, ix-x))+90
    la=spawn_plane("S16H_BalLaundry_%02d"%i, (ix,iy,iz+40), (1.2,0.01,0.5), yaw, "Yard/Stage16H/Balcony")
    if la and curtain_mats:
        for c in la.get_components_by_class(U.StaticMeshComponent):
            try: c.set_material(0, curtain_mats[i%len(curtain_mats)])
            except Exception: pass
    if i%2==0:
        pl=S.EAS.spawn_actor_from_class(U.PointLight, U.Vector(ix,iy,iz+60), U.Rotator())
        if pl:
            pl.set_actor_label("S16H_BalBulb_%02d"%i)
            pl.set_folder_path("Yard/Stage16H/Balcony")
            pl.tags=[U.Name(TAG)]
            for c in pl.get_components_by_class(U.LightComponent):
                try:
                    c.set_intensity(120)
                    c.set_light_color(U.LinearColor(1.0,0.85,0.55,1))
                    c.set_editor_property("attenuation_radius", 180.0)
                    c.set_cast_shadows(False)
                except Exception: pass
    res["balconies"].append([i, round(x), round(y), round(z)])

L("wins=%d curtains=%d sills=%d bal=%d"%(len(res["wins"]),len(res["curtains"]),len(res["sills"]),len(res["balconies"])))
S.save()
open(os.path.join(OUT,"s16h_facade_alive.json"),"w",encoding="utf-8").write(json.dumps(res,ensure_ascii=False,indent=2))
L("DONE")
print("OK")
