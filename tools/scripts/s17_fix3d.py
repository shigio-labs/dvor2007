# -*- coding: utf-8 -*-
import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
res = {"log": []}
EAS = U.get_editor_subsystem(U.EditorActorSubsystem)
def L(s):
    res["log"].append(s); U.log("DVOR_S17F3D " + s)
def lab(a):
    try: return a.get_actor_label() or "?"
    except Exception: return "?"
def alive(a):
    try: a.get_actor_location(); return True
    except Exception: return False
def dirty(a):
    try: a.modify()
    except Exception: pass
    try:
        pkg = a.get_outermost()
        if pkg:
            try: pkg.mark_package_dirty()
            except Exception:
                try: pkg.set_dirty_flag(True)
                except Exception: pass
    except Exception: pass
def setloc(a,x,y,z):
    dirty(a); a.set_actor_location(U.Vector(float(x),float(y),float(z)), False, True); dirty(a)
def setrot(a,pitch=0.0,yaw=0.0,roll=0.0):
    dirty(a); a.set_actor_rotation(U.Rotator(pitch=float(pitch), yaw=float(yaw), roll=float(roll)), True); dirty(a)
def actors():
    return [a for a in (EAS.get_all_level_actors() or []) if alive(a)]
def first(name):
    for a in actors():
        if lab(a)==name: return a
    return None
L("=== START s17_fix3d ===")
# restore Tsoi graffiti
g = first("S12_Graf_TsoiZhiv_Lobby")
if g:
    L("graf before loc=%s rot=%s bounds=%s" % (g.get_actor_location(), g.get_actor_rotation(), S.bounds(g)))
    setrot(g, pitch=0.0, yaw=-90.0, roll=-90.0)
    setloc(g, 400.4, -4860.0, 232.0)
    L("graf restored loc=%s rot=%s bounds=%s" % (g.get_actor_location(), g.get_actor_rotation(), S.bounds(g)))
else:
    L("graf not found")
# park the real izh van
izh = first("S16G_Car_izh2715_kabluk") or first("S16G_Car_izh2715")
if izh:
    L("izh before %s loc=%s bounds=%s" % (lab(izh), izh.get_actor_location(), S.bounds(izh)))
    izh.set_actor_hidden_in_game(False)
    try: izh.set_is_temporarily_hidden_in_editor(False)
    except Exception: pass
    izh.set_actor_enable_collision(True)
    for c in izh.get_components_by_class(U.PrimitiveComponent):
        try:
            c.set_hidden_in_game(False, False); c.set_visibility(True, False)
            c.set_collision_enabled(U.CollisionEnabled.QUERY_AND_PHYSICS)
        except Exception: pass
    setrot(izh, pitch=0.0, yaw=0.0, roll=0.0)
    setloc(izh, -2000.0, -3280.0, izh.get_actor_location().z)
    b = S.bounds(izh)
    setloc(izh, -2000.0, -3280.0, izh.get_actor_location().z - b[4])
    L("izh parked %s loc=%s bounds=%s" % (lab(izh), izh.get_actor_location(), S.bounds(izh)))
else:
    L("izh van not found")
# matiz
found=[]
for a in actors():
    n=lab(a)
    if re.search(r"Matiz|matiz", n):
        found.append((n, a.get_actor_location(), S.bounds(a), a.is_hidden() if hasattr(a,'is_hidden') else a.is_actor_hidden_in_game() if hasattr(a,'is_actor_hidden_in_game') else "?"))
        L("MATIZ %s loc=%s bounds=%s" % (n, a.get_actor_location(), S.bounds(a)))
if not found:
    L("NO MATIZ ACTOR FOUND")
    for a in actors():
        n=lab(a)
        if re.search(r"Car_|_Car|VAZ|Uaz|Volga", n, re.I):
            loc=a.get_actor_location()
            if loc.x>-8000:
                L("car %s loc=%s hidden=%s" % (n, loc, a.is_actor_hidden_in_game() if hasattr(a,'is_actor_hidden_in_game') else "?"))
try:
    U.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    U.get_editor_subsystem(U.LevelEditorSubsystem).save_current_level()
    S.save()
    L("saved")
except Exception as ex:
    L("save %s" % ex)
json.dump(res, open(os.path.join(OUT,"s17_fix3d.json"),"w",encoding="utf-8"), ensure_ascii=False, indent=2, default=str)
L("=== END s17_fix3d ===")
