# Stage 8 fix-ups from s8_checks: table group away from the radiator riser, stool B clear of FK03, sill plant off the glass. Absolute targets (idempotent).
import unreal, json, os, sys
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT = os.environ["DVOR_OUT"]
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
res = {"log": []}
TABLE = ["K8_Table01", "K8_Table01_Oilcloth01", "K8_Plate02", "K8_Grater01", "K8_Plate01", "K8_KitchenBoard02", "K8_Caster01", "K8_Caster2", "K8_Plate4", "K8_Knife3", "K8_Cup02", "K8_Spoon2", "K8_Knife01", "K_Kettle"]
t = S.find("K8_Table01", "L_Flat"); dy = -4600.0 - t.get_actor_location().y     # table pivot target y=-4600 (was -4585)
for l in TABLE:
    a = S.find(l, "L_Flat")
    if a and abs(dy) > 0.5:
        p = a.get_actor_location(); a.modify(); a.set_actor_location(unreal.Vector(p.x, p.y + dy, p.z), False, False); res["log"].append("%s dy %.1f -> %s" % (l, dy, S.bounds(a)))
for l, x, y in (("K8_Taburet_B", 1088.0, -4600.0), ("K8_Bowl01", 1088.0, -4600.0)):
    a = S.find(l, "L_Flat"); p = a.get_actor_location(); a.modify(); a.set_actor_location(unreal.Vector(x, y, p.z), False, False); res["log"].append("%s -> %s" % (l, S.bounds(a)))
for l in ("F8_KSill_Plant_D", "F8_KSill_Pot_D"):
    a = S.find(l, "L_Flat"); p = a.get_actor_location(); a.modify(); a.set_actor_location(unreal.Vector(p.x, -4518.0, p.z), False, False); res["log"].append("%s -> %s" % (l, S.bounds(a)))
S.save()
json.dump(res, open(os.path.join(OUT, "fix.json"), "w"), indent=0, default=str)
unreal.SystemLibrary.quit_editor()
