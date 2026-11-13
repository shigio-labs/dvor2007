# -*- coding: utf-8 -*-
"""Trim S16G window lights/trees for >=85 yard fps; keep mood."""
import unreal as U, os, sys, json
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]
res={"log":[],"removed_lights":0,"removed_trees":0}
def L(s): res["log"].append(s); U.log("DVOR_S16G "+s)
def alive(a):
    try:
        if a is None: return False
        a.get_actor_location(); return True
    except Exception: return False
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
wins=[]; trees=[]
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if lb.startswith("S16G_WinLight_"): wins.append(a)
    if lb.startswith("S16G_AutumnTree_") or lb.startswith("S16G_Bush_"): trees.append(a)
# keep ~18 window lights (was 30), destroy every other high index
wins.sort(key=lambda a: a.get_actor_label())
for i,a in enumerate(wins):
    if i>=18:
        S.EAS.destroy_actor(a); res["removed_lights"]+=1
    else:
        for c in a.get_components_by_class(U.LightComponent):
            try:
                c.set_cast_shadows(False)
                c.set_intensity(min(float(c.intensity), 320))
                c.set_editor_property("attenuation_radius", 260.0)
            except Exception: pass
# keep 8 trees + 2 bushes
trees.sort(key=lambda a: a.get_actor_label())
keep_t=10
for i,a in enumerate(trees):
    if i>=keep_t:
        S.EAS.destroy_actor(a); res["removed_trees"]+=1
    else:
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try: c.set_cast_shadow(False); c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
            except Exception: pass
# cars no cast shadow for parked
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if lb.startswith("S16G_Car_"):
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try: c.set_cast_shadow(False)
            except Exception: pass
S.save()
open(os.path.join(OUT,"s16g_perf.json"),"w",encoding="utf-8").write(json.dumps(res,indent=2))
L("DONE rm_lights=%d rm_trees=%d"%(res["removed_lights"],res["removed_trees"]))
print("OK")
