# Stage 8 kitchen: replace PH placeholders / orphan parts with the authored SovietKitchen assembly (BP_FurnitureKicthen01-03 etc.).
# Layout is transferred 1:1 from the pack's own demo level /Game/SovietKitchen/Levels/Kitchen (relative transforms kept per group).
# Re-runnable: actors tagged DVOR_STAGE8K are removed first. Grok Bot 2026-11-08.
import unreal, json, os
OUT = os.environ["DVOR_OUT"]
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
LES.set_current_level_by_name("L_Flat")
AR = unreal.AssetRegistryHelpers.get_asset_registry()
SM = {str(a.asset_name): str(a.package_name) for a in AR.get_assets_by_path("/Game/SovietKitchen", True)}
res = {"log": [], "spawned": [], "removed": [], "moved": []}
def log(s): res["log"].append(s); unreal.log("DVOR_S8K " + s)
TAG = unreal.Name("DVOR_STAGE8K")
all_actors = EAS.get_all_level_actors()
for a in all_actors:
    if TAG in a.tags: EAS.destroy_actor(a)
all_actors = EAS.get_all_level_actors()
byl = {a.get_actor_label(): a for a in all_actors}
# 1) remove: orphaned door parts of the deleted CC0 buffet (bug: doors floating), PH kitchen boxes, CC-BY stove/table (replaced), box curtains / fin radiator
REMOVE_PREFIX = ("K_Buffet_part", "PH_SinkUnit_", "PH_WorkCab_", "PH_WallCab1_", "PH_WallCab2_", "PH_Fridge_", "K_Radiator_Fin", "K_Curtain_", "K_CurtainRod",
                 "K_GasStove_CCBY", "COL_K_GasStove", "K_Table_CCBY_", "COL_K_Table", "K_Ceiling_Socket", "K_Ceiling_Bulb")
for a in all_actors:
    l = a.get_actor_label()
    if a.get_level().get_outer().get_name() == "L_Flat" and l.startswith(REMOVE_PREFIX):
        res["removed"].append(l); EAS.destroy_actor(a)
log("removed %d" % len(res["removed"]))
def spawn(name, mesh, loc, yaw=0.0, scale=1.0, pitch=0.0, roll=0.0, col=False, folder="Flat/Kitchen8"):
    if mesh.startswith("BP_"):
        cls = unreal.load_class(None, "/Game/SovietKitchen/Blueprints/%s.%s_C" % (mesh, mesh))
        a = EAS.spawn_actor_from_class(cls, unreal.Vector(*loc), unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw))
    else:
        m = unreal.load_asset(SM[mesh])
        a = EAS.spawn_actor_from_object(m, unreal.Vector(*loc), unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw))
    if a is None:
        log("FAIL " + name); return None
    a.set_actor_scale3d(unreal.Vector(scale, scale, scale) if not isinstance(scale, tuple) else unreal.Vector(*scale))
    a.set_actor_label(name); a.set_folder_path(folder); a.tags = [TAG, unreal.Name("DVOR_GEN")]
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        c.set_editor_property("mobility", unreal.ComponentMobility.STATIC) if not mesh.startswith("BP_") else None
        if not col: c.set_collision_profile_name("NoCollision")
    o, e = a.get_actor_bounds(False)
    res["spawned"].append([name, mesh, [round(o.x - e.x), round(o.x + e.x), round(o.y - e.y), round(o.y + e.y), round(o.z - e.z), round(o.z + e.z)]])
    return a
FZ = 680.0
# demo -> ours. East run (demo wall face x=152, ours 1164): dx 1012; dy -4688 keeps FK03 clear of the window curtains.
RX, RY = 1012.0, -4688.0
RUN = [  # name, mesh, demo loc, yaw, scale, collision
    ("FK01_Sink", "BP_FurnitureKicthen01", (150, -111, 0), 0, 1, True),
    ("FK02_Drawers", "BP_FurnitureKicthen02", (141, -42, 0), 0, 1, True),
    ("FK03_Cupboard", "BP_FurnitureKicthen03", (141, 97, 0), 0, 1, True),
    ("Stove01", "Stove01", (149, 23, 0), 180, 1, True), ("Stove01_add", "Stove01_add", (149, 23, 0), 180, 1, False), ("Stove01_add01", "Stove01_add01", (149, 23, 0), 180, 1, False),
    ("Hood01", "Hood01", (150, 23, 0), 180, 1, False), ("Hood01_Hose01", "Hood01_Hose01", (150, 23, 0), 180, 1, False), ("Hood01_add01", "Hood01_add01", (150, 23, 0), 180, 1, False),
    ("Sink01", "Sink01", (150, -110, 0), -180, 1, False), ("Sink01_add01", "Sink01_add01", (150, -110, 0), 180, 1, False), ("Sink01_add02", "Sink01_add02", (150, -110, 0), 180, 1, False),
    ("DishRack", "FurnitureKicthen02_add01", (140, -50, 0), 180, 1, False), ("Shelf", "FurnitureKicthen02_add02", (150, 111, 0), 180, 1, False),
    ("Appliances", "KitchenAppliances01_solid", (150, -44, 139), 0, 1, False), ("Microwave01", "Microwave01", (128, 113, 85), 180, 1, False),
    ("PowerSocket_Counter", "PowerSocket01", (150, 90, 100), 0, 1, False),
    ("CleaningPowder01", "CleaningPowder01", (146, -81, 85), 0, 1, False), ("Detergent01", "Detergent01", (148, -89, 85), 179, 1, False),
    ("Sponge01", "Sponge01", (125, -87, 85), -10, 1, False), ("Coffee01", "Coffee01", (118, -31, 85), 50, 1, False),
    ("Cup01", "Cup01", (121, -77, 85), -171, 1, False), ("Cup03", "Cup03", (132, -79, 85), 50, 1, False),
    ("Cauldron01", "Cauldron01", (136, -61, 85), 66, 1, False), ("Vinegar01", "Vinegar01", (139, -43, 85), 16, 1, False),
    ("Caster3", "Caster01", (124, -51, 85), 0, 0.78, False), ("Spoon01", "Spoon01", (129, -45, 85), 149, 1, False),
    ("Fork01", "Fork01", (117, -21, 85), 24, 1, False), ("Plate2", "Plate01", (134, -21, 85), 0, 1, False), ("Plate5", "Plate03", (129, -35, 85), 36, 1, False),
    ("Plate3", "Plate02", (113, -60, 85), 12, 1, False), ("FoodBox01", "FoodBox01", (140, 74, 85), -87, 0.79, False), ("Teapo01", "Teapo01", (114, 72, 85), 65, 1, False),
    ("Pan03", "Pan03", (127, 36, 88), 42, 1, False), ("Pan03_Cap01", "Pan03_Cap01", (127, 36, 88), 7, 1, False),
    ("Pan01", "Pan01", (127, 10, 88), 5, 1, False), ("Pan01_Cap01", "Pan01_Cap01", (127, 10, 88), -11, 1, False),
    ("FryingPan01", "FryingPan01", (102, 34, 88), -64, 1, False), ("Pan02", "Pan02", (101, 10, 88), -126, 1, False),
]
for n, m, (x, y, z), yaw, sc, col in RUN:
    spawn("K8_" + n, m, (x + RX, y + RY, z + FZ), yaw, sc, col=col)
a = spawn("K8_KitchenBoard01", "KitchenBoard01", (150 + RX, -128 + RY, 107 + FZ), -180, 1, pitch=-83)
a = spawn("K8_Pan02_Cap01", "Pan02_Cap01", (101 + RX, 13 + RY, 88 + FZ), 111, 1, pitch=5, roll=2)
a = spawn("K8_Pan03_Cap2", "Pan03_Cap01", (135 + RX, -58 + RY, 79 + FZ), 0, 1.16, roll=-3)
a = spawn("K8_Opener2", "Opener01", (109 + RX, -35 + RY, 85 + FZ), -109, 1, pitch=-2, roll=-5)
# window wall (demo wall face y=179 / window centre x=0 -> ours y=-4500 / x=1000), curtains lowered 14 cm under our 265 cm ceiling
WX, WY, WZ = 1000.0, -4679.0, FZ - 14.0
for n, m, yaw in (("Curtain01_left", "Curtain01_left", 180), ("Curtain01_right", "Curtain01_right", 180), ("Cornise01", "Cornise01", 180)):
    spawn("K8_" + n, m, (0 + WX, 150 + WY, 0 + WZ), yaw, 1)
spawn("K8_Radiator01", "Radiator01", (0 + WX, 150 + WY, 0 + FZ), 180, 1, col=True)
spawn("K8_Radiator01_add", "Radiator01_add", (0 + WX, 150 + WY, 0 + FZ), 180, (1, 1, 265.0 / 282.0))
# west wall, door corner: fridge (demo -145,-105 yaw180 -> back on our wall x=807), things on top
FX, FY = 953.0, -4757.0
spawn("K8_Refrigerator01", "Refrigerator01", (-145 + FX, -105 + FY, FZ), 180, 1, col=True)
spawn("K8_Refrigerator01_Magnites01", "Refrigerator01_Magnites01", (-145 + FX, -105 + FY, FZ), 180, 1)
spawn("K8_Breadbasket01", "BP_Breadbasket01", (-118 + FX, -98 + FY, 139 + FZ), 180, 1)
spawn("K8_FoodBox2", "FoodBox01", (-98 + FX, -125 + FY, 139 + FZ), 12, 0.56)
spawn("K8_Radio01", "Radio01", (807.0, -4842.0, FZ + 197), 180, 1)
spawn("K8_PowerSocket_West", "PowerSocket02", (807.0, -4645.0, FZ + 100), 180, 1)
spawn("K8_Clock01", "Clock01", (807.0, -4600.0, FZ + 191), -90, 1); spawn("K8_Clock01_glass", "Clock01_glass", (807.0, -4600.0, FZ + 191), -90, 1)
# door wall (partition y=-4904, faces +Y): switch next to the kitchen door, towel hanger, vent
spawn("K8_Switcher01", "Switcher01", (1022.0, -4904.0 + 0.0, FZ + 140), -90, 1)
spawn("K8_Hanger01", "Hanger01", (975.0, -4904.0, FZ + 145), -90, 1); spawn("K8_Hanger01_add01", "Hanger01_add01", (959.0, -4902.0, FZ + 141), -90, 1)
spawn("K8_Vent01", "Vent01", (1000.0 + 110.0, -4903.0, FZ - 30), 180, 1)
# table group (demo table pivot -78,35 -> ours 1000,-4585)
TX, TY = 1078.0, -4620.0
for n, m, (x, y, z), yaw, sc, col in (
    ("Table01", "Table01", (-78, 35, 0), 0, 1, True), ("Table01_Oilcloth01", "Table01_Oilcloth01", (-78, 35, 0), 180, 1, False),
    ("Plate02", "Plate02", (-76, 35, 83), 0, 1, False), ("Grater01", "Grater01", (-76, 35, 84), -10, 1, False), ("Plate01", "Plate01", (-70, 59, 83), 0, 1, False),
    ("KitchenBoard02", "KitchenBoard02", (-112, 52, 83), 7, 1, False), ("Caster01", "Caster01", (-139, 33, 83), 0, 1, False), ("Caster2", "Caster01", (-143, 28, 83), -54, 1, False),
    ("Plate4", "Plate03", (-96, 51, 84), 0, 1, False), ("Knife3", "Knife02", (-54, 9, 83), 28, 1, False), ("Cup02", "Cup02", (-23, 3, 83), -52, 1, False),
    ("Spoon2", "Spoon01", (-31, 3, 83), 76, 0.45, False)):
    spawn("K8_" + n, m, (x + TX, y + TY, z + FZ), yaw, sc, col=col)
spawn("K8_Knife01", "Knife01", (-93 + TX, 62 + TY, 84 + FZ), -59, 1, pitch=5, roll=1)
spawn("K8_Taburet_A", "Taburet01", (1000.0, -4668.0, FZ), 0, 1, col=True)
spawn("K8_Taburet_B", "Taburet01", (1100.0, -4590.0, FZ), -6, 1, col=True)
spawn("K8_Bowl01", "Bowl01", (1100.0, -4590.0, FZ + 50), 0, 1)
# ceiling: chandelier (demo ceiling face 283 -> ours 945)
spawn("K8_Chandelier01", "Chandelier01", (985.0, -4700.0, 945.0 - 3.0), 0, 1); spawn("K8_Chandelier01_add01", "Chandelier01_add01", (985.0, -4700.0, 945.0 - 42.0), 0, 1)
lg = byl.get("K_Ceiling_LGT")
if lg: lg.set_actor_location(unreal.Vector(985.0, -4700.0, 895.0), False, False); res["moved"].append("K_Ceiling_LGT z895")
# kettle onto the new stove, wooden chair away from the table edge
k = byl.get("K_Kettle")
if k:
    o, e = k.get_actor_bounds(False); l = k.get_actor_location()
    k.set_actor_location(unreal.Vector(1127.0 + (l.x - o.x), -4646.0 + (l.y - o.y), 768.0 + (l.z - (o.z - e.z))), False, False); res["moved"].append("K_Kettle -> stove")
ch = byl.get("K_Chair_A")
if ch:
    l = ch.get_actor_location(); ch.set_actor_location(unreal.Vector(l.x - 16.0, l.y, l.z), False, False); res["moved"].append("K_Chair_A x-16")
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
json.dump(res, open(os.path.join(OUT, "s8_kitchen.json"), "w"), indent=0, default=str)
unreal.SystemLibrary.quit_editor()
