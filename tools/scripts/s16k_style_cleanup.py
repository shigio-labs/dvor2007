# -*- coding: utf-8 -*-
"""Re-hide s16j P1 list; shrink/hide mid-yard cone bushes; keep small facade shrubs."""
import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]
res={"log":[],"rehides":0,"bush_hidden":0,"bush_kept":0,"bush_scaled":0}
def L(s): res["log"].append(s); U.log("DVOR_S16KCL "+s)
def alive(a):
    try:
        if a is None: return False
        a.get_actor_location(); return True
    except Exception: return False

S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")

# --- re-hide exact P1 labels ---
labels=set()
jp=r"D:\dvor2007_work\auto\ed_s16k_p1_20261110_050732\s16j_playtest_fix.json"
try:
    data=json.load(open(jp,encoding="utf-8"))
    for h in data.get("hidden") or []:
        if isinstance(h,list) and len(h)>=2:
            labels.add(h[1])
        elif isinstance(h,str):
            labels.add(h)
except Exception as ex:
    L("json "+str(ex))
L("p1_labels=%d"%len(labels))

# also hide known leftover placeholders if untextured white cubes in PG
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if lb in labels:
        try:
            a.set_actor_hidden_in_game(True)
            try: a.set_is_temporarily_hidden_in_editor(True)
            except Exception: pass
            for c in a.get_components_by_class(U.PrimitiveComponent):
                try:
                    c.set_visibility(False)
                    c.set_hidden_in_game(True, True)
                    c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
                except Exception: pass
            res["rehides"]+=1
        except Exception as ex:
            L("rehide "+lb+" "+str(ex))
L("rehides=%d"%res["rehides"])

# --- bushes: hide mid-yard / camera corridor; shrink facade ones ---
# keep only along facades: x<=-2400 or x>=2500 or y>=-1600 or y<=-3500 (edges)
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if not (lb.startswith("S16K_Bush_") or lb.startswith("S16K_Trunk_")):
        continue
    t=a.get_actor_location()
    mid = (80<=t.x<=1200 and -4300<=t.y<=-1600)
    open_yard = (-2300<t.x<2400 and -3450<t.y<-1650)
    if mid or open_yard:
        try:
            a.set_actor_hidden_in_game(True)
            for c in a.get_components_by_class(U.PrimitiveComponent):
                try:
                    c.set_visibility(False); c.set_hidden_in_game(True, True)
                    c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
                except Exception: pass
            res["bush_hidden"]+=1
        except Exception: pass
        continue
    # shrink remaining facade shrubs (cones are huge)
    if lb.startswith("S16K_Bush_"):
        try:
            a.set_actor_scale3d(U.Vector(0.45,0.45,0.55))
            res["bush_scaled"]+=1
        except Exception: pass
    res["bush_kept"]+=1
L("bush_hidden=%d kept=%d scaled=%d"%(res["bush_hidden"],res["bush_kept"],res["bush_scaled"]))

# orange fog assert
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    try: comps=list(a.get_components_by_class(U.ExponentialHeightFogComponent) or [])
    except Exception: comps=[]
    for c in comps:
        try:
            c.set_editor_property("fog_density", 0.038)
            c.set_editor_property("fog_inscattering_color", U.LinearColor(0.62, 0.34, 0.10, 1))
            try: c.set_editor_property("volumetric_fog", True)
            except Exception: pass
            res["fog"]=True
        except Exception as ex:
            L("fog "+str(ex))

S.save()
open(os.path.join(OUT,"s16k_style_cleanup.json"),"w",encoding="utf-8").write(json.dumps(res,ensure_ascii=False,indent=2))
L("DONE")
print("OK")
