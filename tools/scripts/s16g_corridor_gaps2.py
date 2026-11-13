# -*- coding: utf-8 -*-
"""s16g: LIST then open walk gaps in Black_Fence along x~700 and near (1945,-3804).
Never bulk-delete. Restore actors wrongly shifted by prior corridor pass."""
import unreal as U, os, sys, json, re, math
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]; TAG="DVOR_STAGE16G"
res={"log":[],"reviewed":[],"gaps":[],"restored":[],"waypoints":[],"nocollide":[]}
def L(s): res["log"].append(s); U.log("DVOR_S16G "+s)
def alive(a):
    try:
        if a is None: return False
        a.get_actor_location(); return True
    except Exception: return False

S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
S.index("/Game/PostSovietWorld/Meshes","/Game/PostSovietWorld/Material","/Game/Dvor2007")

# restore known misplaced from prior bad gap pass
RESTORE={
    "PG_Sandbox": (450.0, -1800.0),  # was listed at this before shift; prefer SAFE from s16f
    "S16_PG_Sandbox": (-600.0, -2100.0),
    "Curb_Island_S2": (1960.0, -3300.0),
}
# prefer playground SAFE coords
RESTORE["PG_Sandbox"]=(-600.0,-2100.0)

for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    for key,pos in RESTORE.items():
        if lb==key or lb.startswith(key+"_"):
            t=a.get_actor_location()
            # re-enable collision
            for c in a.get_components_by_class(U.PrimitiveComponent):
                try: c.set_collision_enabled(U.CollisionEnabled.QUERY_AND_PHYSICS)
                except Exception:
                    try: c.set_collision_enabled(U.CollisionEnabled.QUERY_ONLY)
                    except Exception: pass
            a.set_actor_location(U.Vector(pos[0], pos[1], t.z), False, False)
            res["restored"].append([lb, round(t.x), round(t.y), pos[0], pos[1]])
            break
    # leaves / wire: only re-enable collision if we zeroed it and they're not fences
    if lb in ("S16_Leaf_006","S16_Leaf_021","S16_Wire_01"):
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try: c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
            except Exception: pass

# waypoints where route sticks (steering)
WAYPTS=[
    (700, -3670), (700, -3000), (700, -2300), (700, -1550),
    (1945, -3804),
]
res["waypoints"]=[[x,y] for x,y in WAYPTS]
GAP_R=140.0  # radius around waypoint to open

# LIST all fence-like actors for review (by label OR mesh name)
fence_re_lb=re.compile(r"Fence|Ograda|Zabor|Barrier|Railing|BlackFence|Black_Fence", re.I)
fence_re_mesh=re.compile(r"Fence|Ograda|Zabor|BlackFence", re.I)
skip_re=re.compile(r"BalRail|Balcony|Window|Door|Ground|Lawn|Road|Asph|StreetLight|Sky|PostProcess|PlayerStart|Matiz|S16G_Car|Rain_|Leaves_ISM|NavMesh|Block_.*_P_|Antenna|Dish|LiftRoom", re.I)

candidates=[]
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    t=a.get_actor_location(); o,e=a.get_actor_bounds(False)
    mesh_names=[]
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try:
            if c.static_mesh: mesh_names.append(c.static_mesh.get_name())
        except Exception: pass
    is_fence = bool(fence_re_lb.search(lb) or any(fence_re_mesh.search(m) for m in mesh_names))
    if not is_fence: continue
    if skip_re.search(lb): continue
    # corridor strip or near exit stick point
    near_corr = (400<=o.x<=1000 or 400<=t.x<=1000) and (-3900<=o.y<=-1400 or -3900<=t.y<=-1400)
    near_exit = (1700<=t.x<=2200 and -4000<=t.y<=-3600) or (1700<=o.x<=2200 and -4000<=o.y<=-3600)
    # also: thin long fences anywhere in yard that cross x=700
    crosses700 = (o.x-e.x<=750 and o.x+e.x>=650) and (-3900<=o.y<=-1400)
    if not (near_corr or near_exit or crosses700): continue
    entry=[lb, round(t.x), round(t.y), round(e.x), round(e.y), round(e.z), mesh_names[:3]]
    candidates.append((a, entry, t, o, e))
    res["reviewed"].append(entry)

L("reviewed_fences=%d"%len(candidates))

# Open gaps: for each waypoint, disable collision on fence actors whose bounds overlap waypoint
# Prefer NO_COLLISION on the segment; if actor is huge spanning many y, only clear collision
# when the actor center is near the waypoint OR extent is small enough to be a segment.
for a,entry,t,o,e in candidates:
    opened=False
    for wx,wy in WAYPTS:
        # AABB vs point (expanded)
        if (o.x-e.x-GAP_R)<=wx<=(o.x+e.x+GAP_R) and (o.y-e.y-GAP_R)<=wy<=(o.y+e.y+GAP_R):
            # if fence is a long run (ey>400), shift a 2.5m "gate" by moving actor only when
            # its center is within GAP_R*1.5 of waypoint; else just no-collision for small segments
            dist=math.sqrt((t.x-wx)**2+(t.y-wy)**2)
            if e.y>500 and dist>GAP_R*2:
                continue
            for c in a.get_components_by_class(U.PrimitiveComponent):
                try:
                    c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
                except Exception: pass
            # nudge small segments aside to visually open gap
            if e.x<120 and e.y<350:
                nx = t.x-180 if abs(t.x-700)<200 else (t.x-120)
                a.set_actor_location(U.Vector(nx, t.y, t.z), False, False)
                res["gaps"].append([entry[0], round(t.x), round(t.y), wx, wy, "nudge+nocollide"])
            else:
                res["gaps"].append([entry[0], round(t.x), round(t.y), wx, wy, "nocollide"])
            res["nocollide"].append(entry[0])
            opened=True
            break
    if opened:
        tags=list(a.tags)
        if "NoKnock" not in set(str(x) for x in tags):
            tags.append(U.Name("NoKnock")); a.tags=tags

# If no fence actors found by mesh, fall back: any thin StaticMesh in strip with collision
if len(res["gaps"])==0:
    L("fallback_scan_thin_colliders")
    for a in S.EAS.get_all_level_actors():
        if not alive(a): continue
        lb=a.get_actor_label() or ""
        if skip_re.search(lb): continue
        if re.search(r"Car|Tree|Bush|Light|Puddle|Bench|Slide|Swing|Container|Door|Canopy|Curtain|Buffet|Blocker|COL_", lb, re.I):
            continue
        t=a.get_actor_location(); o,e=a.get_actor_bounds(False)
        # thin vertical-ish barriers
        if not (e.x<80 and e.y>80 and e.z>40): continue
        for wx,wy in WAYPTS:
            if abs(t.x-wx)<GAP_R and abs(t.y-wy)<GAP_R:
                res["reviewed"].append([lb, round(t.x), round(t.y), round(e.x), round(e.y), round(e.z), ["fallback"]])
                for c in a.get_components_by_class(U.PrimitiveComponent):
                    try: c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
                    except Exception: pass
                a.set_actor_location(U.Vector(t.x-160, t.y, t.z), False, False)
                res["gaps"].append([lb, round(t.x), round(t.y), wx, wy, "fallback"])
                break

L("gaps=%d restored=%d reviewed=%d"%(len(res["gaps"]), len(res["restored"]), len(res["reviewed"])))
S.save()
open(os.path.join(OUT,"s16g_corridor_gaps2.json"),"w",encoding="utf-8").write(json.dumps(res,ensure_ascii=False,indent=2))
L("DONE")
print("OK")
