# Stage 7c: place the six CC-BY 4.0 Sketchfab props (D:\asset\stage7, SHA256-verified, imported to /Game/Dvor2007/ThirdParty/Stage7).
# Scales from measured import bounds -> real-world sizes. Grok Bot 2026-11-08. Re-runnable (tag DVOR_STAGE7A).
import unreal, json, os
OUT = os.environ["DVOR_OUT"]
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
SMS = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem); EAL = unreal.EditorAssetLibrary
LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
from dvor import core as K, materials as M
res = {"log": [], "bounds": {}}
def log(s): res["log"].append(s); unreal.log("DVOR_S6 " + s)
lvn = lambda a: a.get_level().get_outer().get_name()
R7 = "/Game/Dvor2007/ThirdParty/Stage7/"
def SM(p): return EAL.load_asset(R7 + p)
TAG = unreal.Name("DVOR_STAGE7A")
for a in EAS.get_all_level_actors():
    if TAG in a.tags: EAS.destroy_actor(a)
def place(label, mesh, loc, rot, scale, folder, level, movable=False, collision=False):
    LES.set_current_level_by_name(level)
    a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*loc), rot)
    c = a.static_mesh_component
    if movable: c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_static_mesh(mesh); a.set_actor_scale3d(unreal.Vector(*scale))
    if not collision: c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    a.set_actor_label(label); a.set_folder_path("Dvor2007/Stage7/" + folder); a.tags = [TAG, unreal.Name("CCBY_STAGE7")]
    return a
def colbox(label, x0, x1, y0, y1, z0, z1, level, folder):
    LES.set_current_level_by_name(level)
    a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), unreal.Rotator())
    a.static_mesh_component.set_static_mesh(EAL.load_asset("/Engine/BasicShapes/Cube.Cube")); a.set_actor_scale3d(unreal.Vector((x1 - x0) / 100, (y1 - y0) / 100, (z1 - z0) / 100))
    a.set_actor_hidden_in_game(True); a.static_mesh_component.set_visibility(False); a.static_mesh_component.set_cast_shadow(False)
    a.set_actor_label(label); a.set_folder_path("Dvor2007/Stage7/" + folder); a.tags = [TAG]
def bnds(a):
    o, e = a.get_actor_bounds(False); return [round(o.x - e.x, 1), round(o.x + e.x, 1), round(o.y - e.y, 1), round(o.y + e.y, 1), round(o.z - e.z, 1), round(o.z + e.z, 1)]
# --- LODs for the heavy meshes (mailbox bent doors 37-39k tris, assembled radiator 56k tris)
heavy = ["mailboxes/apartment_mailboxes/StaticMeshes/defaultMaterial_10500d72e5654b972ce23016d6d0e963", "mailboxes/apartment_mailboxes/StaticMeshes/defaultMaterial_ecf5a9dd3016a899607149775e405929",
         "radiator/scene/StaticMeshes/Object_10"]
for p in heavy:
    m = SM(p)
    if m and SMS.get_lod_count(m) < 3:
        o = unreal.EditorScriptingMeshReductionOptions(); o.auto_compute_lod_screen_size = False
        o.reduction_settings = [unreal.EditorScriptingMeshReductionSettings(1.0, 1.0), unreal.EditorScriptingMeshReductionSettings(0.3, 0.35), unreal.EditorScriptingMeshReductionSettings(0.08, 0.12)]
        n = SMS.set_lods(m, o); EAL.save_loaded_asset(m); log("LODs %s -> %s" % (p.split("/")[-1][:30], n))
# --- 1. kitchen: buffet (dresser), gas stove (oven mesh only), table
for lab in [l for l in ("K_Buffet",)]:
    for a in EAS.get_all_level_actors():
        if a.get_actor_label() == lab or (a.get_attach_parent_actor() is not None and a.get_attach_parent_actor().get_actor_label() == lab):
            EAS.destroy_actor(a)
for a in EAS.get_all_level_actors():
    l = a.get_actor_label()
    if lvn(a) == "L_Flat" and (l.startswith("PH_GasStove_") or l.startswith("PH_Table_")): EAS.destroy_actor(a)
FZ = 680.0
s = 0.6
for i, n in enumerate(["Object_4", "Object_6", "Object_8", "Object_10", "Object_12", "Object_14", "Object_16", "Object_18", "Object_20", "Object_22", "Object_24", "Object_26", "Object_28",
                       "Object_30", "Object_32", "Object_34", "Object_36", "Object_38", "Object_40"]):
    m = SM("kitchen_cabinet/scene/StaticMeshes/" + n)
    if m: place("K_Buffet_CCBY_%s" % n, m, (808 + 46.6 * s, -4730, FZ + 90 * s), unreal.Rotator(), (s, s, s), "Kitchen/CCBY", "L_Flat")
colbox("COL_K_Buffet", 808, 865, -4799, -4661, FZ, FZ + 182, "L_Flat", "Kitchen/CCBY")
st = 1.12   # oven 52x38x75.6 -> 58x43x85 cm; front is +Y local -> yaw 90 faces -X (into kitchen from the east wall)
m = SM("gas_stove/gas_stove/StaticMeshes/Object_6")
# yaw 90: local X->+Y, local Y->-X.  local x -23.9..28.3 -> world y; local y -17.2..20.7 -> world x = T - y
place("K_GasStove_CCBY", m, (1162 - 17.2 * st, -4791.0, FZ), unreal.Rotator(yaw=90.0), (st, st, st), "Kitchen/CCBY", "L_Flat")
colbox("COL_K_GasStove", 1119, 1164, -4818, -4760, FZ, FZ + 85, "L_Flat", "Kitchen/CCBY")
ts = 0.375  # table 200x260x200 -> 75x97.5x75; drawer local +X -> yaw -90 => drawer faces -Y (room)
for n in ("Stol_Stol_0", "Jashchik_Jashchik_0"):
    place("K_Table_CCBY_%s" % n.split("_")[0], SM("soviet_table/soviet_table/StaticMeshes/" + n), (1000, -4583, FZ), unreal.Rotator(yaw=-90.0), (ts, ts, ts), "Kitchen/CCBY", "L_Flat")
colbox("COL_K_Table", 952, 1048, -4621, -4545, FZ, FZ + 75, "L_Flat", "Kitchen/CCBY")
# kettle onto the new stove top
for a in EAS.get_all_level_actors():
    if a.get_actor_label() == "K_Kettle": a.modify(); l = a.get_actor_location(); a.set_actor_location(unreal.Vector(1136, -4800, FZ + 85.5), False, False)
# --- 2. stairwell: mailboxes (2 banks x 4), radiator, entrance door skin + intercom
for a in EAS.get_all_level_actors():
    if a.get_actor_label() == "Op_Mailboxes" or a.get_actor_label().startswith("Op_MailSlot_"): EAS.destroy_actor(a)
mb = ["defaultMaterial", "defaultMaterial_10500d72e5654b972ce23016d6d0e963", "defaultMaterial_46a94c55dae5314b3880af1cad31045b", "defaultMaterial_ecf5a9dd3016a899607149775e405929", "defaultMaterial_f4c32b4761e6fde5fd152600a9ac0e03"]
for row, tz in enumerate((1.0, 52.0)):
    for n in mb:
        if row == 1 and n.endswith("ac0e03"):   # upper bank: closed door instead of the second ajar one
            place("Op_Mailbox_CCBY_r1_closedB", SM("mailboxes/apartment_mailboxes/StaticMeshes/defaultMaterial_46a94c55dae5314b3880af1cad31045b"), (808.8, -4741 - 34.4, tz), unreal.Rotator(yaw=90.0), (1, 1, 1), "Stairwell/CCBY", "L_Courtyard")
            continue
        place("Op_Mailbox_CCBY_r%d_%s" % (row, n[-6:]), SM("mailboxes/apartment_mailboxes/StaticMeshes/" + n), (808.8, -4741, tz), unreal.Rotator(yaw=90.0), (1, 1, 1), "Stairwell/CCBY", "L_Courtyard")
rs = 0.46   # radiator 32x149x127 -> 15x69x58 cm; on lobby wall x=400, depth along local X -> world X with yaw 0
place("Op_Radiator_CCBY", SM("radiator/scene/StaticMeshes/Object_10"), (400 + 29.4 * rs + 3, -4700 + 47.5 * rs, 14 + 62.9 * rs), unreal.Rotator(), (rs, rs, rs), "Stairwell/CCBY", "L_Courtyard")
# entrance door skin on Door_Entrance hinge (leaf cube kept for collision, hidden)
door = [a for a in EAS.get_all_level_actors() if a.get_actor_label() == "Door_Entrance"][0]
hinge = [c for c in door.get_components_by_class(unreal.SceneComponent) if c.get_name() == "Hinge"][0]
door.modify()
for c in door.get_components_by_class(unreal.StaticMeshComponent):
    if c.get_name() in ("Leaf", "Handle"): c.modify(); c.set_visibility(False, False)
sy, sz = 99.0 / 88.5, 219.0 / 200.1
LES.set_current_level_by_name("L_Dvor2007_P")
skin = place("Door_Entrance_Skin_CCBY", SM("metal_door/metal_door/StaticMeshes/GlavnajaDvier_GlavnajaDvier_0"), (0, 0, 0), unreal.Rotator(), (1, 1, 1), "Stairwell/CCBY", "L_Dvor2007_P", movable=True)
skin.attach_to_component(hinge, "", unreal.AttachmentRule.KEEP_RELATIVE, unreal.AttachmentRule.KEEP_RELATIVE, unreal.AttachmentRule.KEEP_RELATIVE, False)
skin.root_component.set_relative_location(unreal.Vector(0, 58.6 * sy, -1.6 * sz), False, False)
skin.root_component.set_relative_rotation(unreal.Rotator(), False, False)
skin.root_component.set_relative_scale3d(unreal.Vector(-1, sy, sz))
for n in ["Domofon_Domofon_0"] + ["Knopka%s_KnopkiDomofona_0" % k for k in "0123456789BC"]:
    m = SM("metal_door/metal_door/StaticMeshes/" + n)
    if m: place("Op_Intercom_CCBY_" + n.split("_")[0], m, (634.5, -4504.3 + 0.0, 5.5), unreal.Rotator(yaw=90.0), (1, 1, 1), "Stairwell/CCBY", "L_Courtyard")
# CRT glow rect light: face -Y (S4 used a positional Rotator -> pitch by mistake)
for a in EAS.get_all_level_actors():
    if a.get_actor_label() == "LGT_CRT_Glow": a.modify(); a.set_actor_rotation(unreal.Rotator(yaw=-90.0), False)
# --- report
for a in EAS.get_all_level_actors():
    if TAG in a.tags and not a.get_actor_label().startswith(("Op_Intercom_CCBY_Knopka", "K_Buffet_CCBY_Object_1", "K_Buffet_CCBY_Object_2", "K_Buffet_CCBY_Object_3")):
        res["bounds"][a.get_actor_label()] = bnds(a)
res["saved"] = unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
json.dump(res, open(os.path.join(OUT, "s6.json"), "w"), indent=1)
unreal.SystemLibrary.quit_editor()


