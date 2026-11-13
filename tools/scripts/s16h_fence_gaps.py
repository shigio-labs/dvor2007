# -*- coding: utf-8 -*-
"""List actors whose MESH name contains Fence near corridor waypoints; open gaps (nocollide+nudge). No deletes."""
import unreal as U, os, sys, json, re, math
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]
res={"log":[],"reviewed":[],"gaps":[]}
def L(s): res["log"].append(s); U.log("DVOR_S16H "+s)
def alive(a):
    try:
        if a is None: return False
        a.get_actor_location(); return True
    except Exception: return False

S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")

WAYPTS=[(700,-3670),(700,-3000),(700,-2300),(700,-1550),(1945,-3804)]
GAP=160.0
fence_mesh=re.compile(r"Fence|Ograda|Zabor|BlackFence", re.I)
skip=re.compile(r"BalRail|Balcony|Window|StreetLight|PlayerStart|S16G_Car|Rain_|Leaves_ISM|NavMesh|Antenna|Dish", re.I)

for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if skip.search(lb): continue
    t=a.get_actor_location(); o,e=a.get_actor_bounds(False)
    meshes=[]
    comps=[]
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try:
            if c.static_mesh:
                mn=c.static_mesh.get_name(); meshes.append(mn)
                if fence_mesh.search(mn): comps.append(c)
        except Exception: pass
    # also InstancedStaticMesh
    for c in a.get_components_by_class(U.InstancedStaticMeshComponent):
        try:
            if c.static_mesh:
                mn=c.static_mesh.get_name(); meshes.append("ISM:"+mn)
                if fence_mesh.search(mn): comps.append(c)
        except Exception: pass
    if not comps and not fence_mesh.search(lb): continue
    if not comps and fence_mesh.search(lb):
        comps=list(a.get_components_by_class(U.PrimitiveComponent))
    # near any waypoint?
    hit_wp=None
    for wx,wy in WAYPTS:
        if (o.x-e.x-GAP)<=wx<=(o.x+e.x+GAP) and (o.y-e.y-GAP)<=wy<=(o.y+e.y+GAP):
            hit_wp=(wx,wy); break
        if abs(t.x-wx)<GAP and abs(t.y-wy)<GAP:
            hit_wp=(wx,wy); break
    entry=[lb, round(t.x), round(t.y), round(e.x), round(e.y), round(e.z), meshes[:4], hit_wp]
    res["reviewed"].append(entry)
    if not hit_wp: continue
    for c in comps:
        try: c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
        except Exception: pass
    # nudge small segments
    if e.x<150 and e.y<400:
        a.set_actor_location(U.Vector(t.x-180, t.y, t.z), False, False)
        res["gaps"].append([lb, round(t.x), round(t.y), hit_wp[0], hit_wp[1], "nudge+nocollide", meshes[:2]])
    else:
        res["gaps"].append([lb, round(t.x), round(t.y), hit_wp[0], hit_wp[1], "nocollide", meshes[:2]])

L("reviewed=%d gaps=%d"%(len(res["reviewed"]), len(res["gaps"])))
# if still 0 gaps, spawn invisible walk-through volumes? instead: disable collision on ANY thin collider at waypoints
if len(res["gaps"])==0:
    L("force_waypoint_clear")
    for wx,wy in WAYPTS:
        for a in S.EAS.get_all_level_actors():
            if not alive(a): continue
            lb=a.get_actor_label() or ""
            if skip.search(lb) or re.search(r"Ground|Lawn|Road|Asph|Car|Tree|Light|Puddle|Door|Matiz|Block_.*_P_|Canopy|Curtain|COL_|Blocker", lb, re.I):
                continue
            t=a.get_actor_location(); o,e=a.get_actor_bounds(False)
            if abs(t.x-wx)>GAP and not ((o.x-e.x)<=wx<=(o.x+e.x) and (o.y-e.y)<=wy<=(o.y+e.y)):
                continue
            if e.z<30: continue
            # only thin barriers
            if min(e.x,e.y)>100: continue
            if abs(t.y-wy)>GAP and not ((o.y-e.y)<=wy<=(o.y+e.y)): continue
            res["reviewed"].append([lb, round(t.x), round(t.y), round(e.x), round(e.y), round(e.z), ["force"], [wx,wy]])
            for c in a.get_components_by_class(U.PrimitiveComponent):
                try: c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
                except Exception: pass
            res["gaps"].append([lb, round(t.x), round(t.y), wx, wy, "force_nocollide"])

L("final_gaps=%d reviewed=%d"%(len(res["gaps"]), len(res["reviewed"])))
S.save()
open(os.path.join(OUT,"s16h_fence_gaps.json"),"w",encoding="utf-8").write(json.dumps(res,ensure_ascii=False,indent=2))
print("OK")
