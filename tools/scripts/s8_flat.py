# Stage 8 flat details: room curtains/radiator, kitchen sill plants, hall & room small items (SovietKitchen + SovietMisc). Tag DVOR_STAGE8F.
import unreal, json, os, sys
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT = os.environ["DVOR_OUT"]; TAG = "DVOR_STAGE8F"
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P"); S.LES.set_current_level_by_name("L_Flat")
S.index("/Game/SovietKitchen", "/Game/SovietMisc")
res = {"log": [], "spawned": [], "removed": []}
res["log"].append("cleared %d" % S.clear(TAG))
for l in ("Curtain_L", "Curtain_R", "CurtainRod"):
    a = S.find(l, "L_Flat")
    if a: S.EAS.destroy_actor(a); res["removed"].append(l)
FZ = 680.0
sp = lambda *a, **k: S.spawn(res, TAG, *a, folder=k.pop("folder", "Flat/Stage8"), **k)
# room window (centre x 540, wall face y -4500): short curtains to the sill (desk stands at the wall), cornice, radiator + riser pipes
sz = 0.72; cz = 942.0 - 276.0 * sz
sp("F8_RoomCurtain_L", "Curtain01_left", (540.0, -4529.0 + 8.0 - 0.0, cz), 180, (1.0, 1.0, sz), folder="Flat/Stage8")
sp("F8_RoomCurtain_R", "Curtain01_right", (540.0, -4529.0 + 8.0, cz), 180, (1.0, 1.0, sz))
sp("F8_RoomCornice", "Cornise01", (540.0, -4529.0 + 8.0, FZ - 14.0), 180, 1)
sp("F8_RoomRadiator", "Radiator01", (552.0, -4529.0, FZ), 180, 1, col=True)
sp("F8_RoomRadiator_add", "Radiator01_add", (552.0, -4529.0, FZ), 180, (1, 1, 265.0 / 282.0))
# kitchen sill plants
sp("F8_KSill_Plant_C", "Plant01C", (945.0, -4514.0, 765.0), 20, 1)
sp("F8_KSill_Pot_D", "Flowerpot01D", (1060.0, -4514.0, 765.0), 0, 1); sp("F8_KSill_Plant_D", "Plant01D", (1060.0, -4514.0, 767.5), 40, 1)
# room: plant in the window corner, dumbbells by the bookshelf, suitcase on top of it, heater by the bed
sp("F8_Room_Plant_A", "Plant01A", (765.0, -4630.0, FZ), 15, 1)
sp("F8_Room_Dumbbell", "Dumbbell01", (485.0, -4690.0, FZ), 80, 1); sp("F8_Room_Weight", "Weight01", (488.0, -4650.0, FZ), 0, 1)
sp("F8_Room_Suitcase", "Suitcase01", (440.0, -4636.0, 886.5), 90, 1)
sp("F8_Room_Heater", "Heater01", (600.0, -4905.0, FZ), 0, 1)
# hall: vacuum cleaner (authored parts share one pivot), folded ironing board at the wall, shoes under the bench
for p in ("VacuumCleaner01Part01", "VacuumCleaner01Part02", "VacuumCleaner01Part03"):
    sp("F8_Hall_" + p, p, (450.0, -4975.0, FZ), 90, 1)
sp("F8_Hall_IroningBoard", "IroningBoard01B", (402.5, -5075.0, FZ), -90, 1)
sp("F8_Hall_Sneakers_A", "Sneakers01A", (655.0, -5070.0, FZ), 95, 1); sp("F8_Hall_Sneakers_B", "Sneakers01B", (672.0, -5068.0, FZ), 85, 1)
sp("F8_Hall_Shoes_A", "ShoesSet01A", (720.0, -5072.0, FZ), 90, 1); sp("F8_Hall_Shoes_C", "ShoesSet01C", (745.0, -5070.0, FZ), 92, 1)
sp("F8_Hall_SmoothingIron", "SmoothingIron01", (650.0, -5045.0, 735.0), 30, 1)
# kettle off the burner (pans there now) onto the table
k = S.find("K_Kettle", "L_Flat")
if k:
    o, e = k.get_actor_bounds(False); l = k.get_actor_location()
    k.set_actor_location(unreal.Vector(950.0 + (l.x - o.x), -4560.0 + (l.y - o.y), 763.0 + (l.z - (o.z - e.z))), False, False); res["log"].append("kettle -> table " + str(S.bounds(k)))
S.save()
json.dump(res, open(os.path.join(OUT, "s8_flat.json"), "w"), indent=0, default=str)
unreal.SystemLibrary.quit_editor()

