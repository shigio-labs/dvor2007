# -*- coding: utf-8 -*-
"""Open walk gaps at known stuck waypoints: VaultFence/Hockey/thin S16 barriers. List+review, no delete."""
import unreal as U, os, sys, json, re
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
GAP=200
pat=re.compile(r"VaultFence|Hockey|S16_PG_Fence|Fence|Barrier|Curb_Island|S16_Wire|S16_Branch|Parkour|Vault", re.I)
keep=re.compile(r"StreetLight|Car|Matiz|Tree|Door|Canopy|Curtain|Rain_|Leaves_ISM|Block_.*_P_|Ground|Lawn|Road", re.I)

for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if keep.search(lb): continue
    if not pat.search(lb): continue
    t=a.get_actor_location(); o,e=a.get_actor_bounds(False)
    meshes=[]
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try:
            if c.static_mesh: meshes.append(c.static_mesh.get_name())
        except Exception: pass
    for wx,wy in WAYPTS:
        near = (abs(t.x-wx)<=GAP and abs(t.y-wy)<=GAP) or ((o.x-e.x-40)<=wx<=(o.x+e.x+40) and (o.y-e.y-40)<=wy<=(o.y+e.y+40))
        # also open every other S16_PG_Fence along x strip 500-900
        along = ("S16_PG_Fence" in lb or "VaultFence" in lb or "Hockey" in lb) and 500<=t.x<=900 and -3800<=t.y<=-1400
        if not (near or along): continue
        res["reviewed"].append([lb, round(t.x), round(t.y), round(e.x), round(e.y), meshes[:2], [wx,wy] if near else "along"])
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try: c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
            except Exception: pass
        # nudge aside for visual gap if small
        if e.x<200 and e.y<200:
            a.set_actor_location(U.Vector(t.x-220 if abs(t.x-700)<250 else t.x, t.y, t.z), False, False)
            res["gaps"].append([lb, round(t.x), round(t.y), "nudge+nocollide"])
        else:
            res["gaps"].append([lb, round(t.x), round(t.y), "nocollide"])
        break

# specifically open gaps in S16_PG_Fence rows at y~-3180 and y~-1580 by removing collision on segments with x in 500..1000
# (none currently at 700 — place intentional walk openings by nocollide on nearest east/west neighbors too)
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if not lb.startswith("S16_PG_Fence"): continue
    t=a.get_actor_location()
    if 300<=t.x<=1200 and t.y in (-3180,-1580) or (300<=t.x<=1200 and -3200<=t.y<=-1500 and abs(t.y+3180)<50 or abs(t.y+1580)<50):
        if any(g[0]==lb for g in res["gaps"]): continue
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try: c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
            except Exception: pass
        res["gaps"].append([lb, round(t.x), round(t.y), "row_open"])
        res["reviewed"].append([lb, round(t.x), round(t.y), "row"])

# near (1945,-3804): FenceA1 at y=-4160; VaultFence; open nearby
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""; t=a.get_actor_location()
    if abs(t.x-1945)<250 and abs(t.y+3804)<350 and pat.search(lb):
        if any(g[0]==lb for g in res["gaps"]): continue
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try: c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
            except Exception: pass
        a.set_actor_location(U.Vector(t.x, t.y-120, t.z), False, False)
        res["gaps"].append([lb, round(t.x), round(t.y), "exit_stick"])

L("reviewed=%d gaps=%d"%(len(res["reviewed"]), len(res["gaps"])))
S.save()
open(os.path.join(OUT,"s16h_corridor_open.json"),"w",encoding="utf-8").write(json.dumps(res,ensure_ascii=False,indent=2))
print("OK")
