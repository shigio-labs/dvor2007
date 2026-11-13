# Stage 7b (Grok Bot 2026-11-08): flat fixes + kitchen in the next facade bay of Block_A.
# * CRT PC set (pivot offset put it 1.5 m OUTSIDE the facade) moved onto the desk, primitive PC boxes removed.
# * Wallpaper: per-wall isotropic tiling (no stretching); hall walls: wallpaper instead of cracked plaster.
# * Kitchen x 806..1180 / y -4904..-4500 + corridor y -5132..-4920 behind it (door from the hall), z 680..945,
#   cut into Block_A_West_Core1 (split into 4 solids), facade panel P_W1_1_D instance at x 820..1180 replaced by fills
#   around a real window. Appliances without a licensed mesh are clearly-labelled procedural PLACEHOLDERS (PH_*).
import unreal, json, os, math
OUT = os.environ["DVOR_OUT"]
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
EAL = unreal.EditorAssetLibrary
LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
from dvor import core as K, materials as M, config as C
res = {"log": [], "warn": [], "overlaps": []}
def log(s): res["log"].append(s); unreal.log("DVOR_S4 " + s)
def warn(s): res["warn"].append(s); unreal.log_warning("DVOR_S4 " + s)
lvn = lambda a: a.get_level().get_outer().get_name() if a.get_level() else "?"
def acts(level=None): return [a for a in EAS.get_all_level_actors() if level is None or lvn(a) == level]
def find(label, level=None):
    for a in acts(level):
        if a.get_actor_label() == label: return a
s = K.Scene("Stage7")
for a in acts():
    if unreal.Name("DVOR_STAGE7") in a.tags and lvn(a) in ("L_Flat",) and "Exposure" not in str(a.get_folder_path()):
        EAS.destroy_actor(a)
def B(label, x0, x1, y0, y1, z0, z1, mat, folder="Kitchen", collision=True, shadow=True, rot=None):
    return K.box(s, label, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), mat, rot, folder=folder, collision=collision, cast_shadow=shadow)
def Cy(label, x, y, z, d, h, mat, folder="Kitchen", rot=None):
    return K.cyl(s, label, (x, y, z), d, h, mat, rot, folder=folder, collision=False)
def bounds(a):
    o, e = a.get_actor_bounds(False); return [o.x - e.x, o.x + e.x, o.y - e.y, o.y + e.y, o.z - e.z, o.z + e.z]
# ------------------------------------------------------------------ 1. PC onto the desk
LES.set_current_level_by_name("L_Flat")
for lab in ("PC_Tower", "Keyboard", "MousePad", "Mouse"):
    a = find(lab, "L_Flat")
    if a: EAS.destroy_actor(a); log("removed primitive " + lab)
fam = [a for a in acts("L_Flat") if a.get_actor_label().startswith("CRT_Monitor")]
if fam:
    mn = [1e9] * 3; mx = [-1e9] * 3
    for a in fam:
        b = bounds(a); mn = [min(mn[0], b[0]), min(mn[1], b[2]), min(mn[2], b[4])]; mx = [max(mx[0], b[1]), max(mx[1], b[3]), max(mx[2], b[5])]
    cx, cy = (mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2
    res["pc_before"] = [round(v) for v in mn + mx]
    if cy > -4500:     # still outside -> rotate +90 (front -X -> -Y) and drop onto the desk top (z 756)
        TX, TY = 676.0, -4547.0; dz = 756.0 - mn[2]
        for a in fam:
            if a.get_attach_parent_actor() is not None: continue
            l = a.get_actor_location(); rx, ry = K.rotate2d(l.x - cx, l.y - cy, 90.0); r = a.get_actor_rotation()
            a.modify(); a.set_actor_location_and_rotation(unreal.Vector(TX + rx, TY + ry, l.z + dz), unreal.Rotator(r.roll, r.pitch, r.yaw + 90.0), False, False)
    mn = [1e9] * 3; mx = [-1e9] * 3
    for a in fam:
        b = bounds(a); mn = [min(mn[0], b[0]), min(mn[1], b[2]), min(mn[2], b[4])]; mx = [max(mx[0], b[1]), max(mx[1], b[3]), max(mx[2], b[5])]
    res["pc_after"] = [round(v) for v in mn + mx]
    g = find("LGT_CRT_Glow", "L_Flat")
    if g: g.modify(); g.set_actor_location_and_rotation(unreal.Vector((mn[0] + mx[0]) / 2, mn[1] - 4, 790), unreal.Rotator(0, -90, 0), False, False)
    ok = 572 <= mn[0] and mx[0] <= 788 and -4590 <= mn[1] and mx[1] <= -4500
    log("pc on desk: %s %s" % (ok, res["pc_after"]))
# ------------------------------------------------------------------ 2. wallpaper tiling per wall
WP = 95.0
def wp_mi(w, h, tint=(1, 1, 1), tag="WP"):
    tu = max(0.5, round(w / WP * 4) / 4.0); tv = max(0.5, round(h / WP * 4) / 4.0)
    return M.mi(("S7_%s_%gx%g" % (tag, tu, tv)).replace(".", "p"), scalars={"WetResponse": 0, "RoughMin": 0.75, "RoughMax": 0.92},
                vectors={"Tiling": (tu, tv, 0, 0), "Tint": (tint[0], tint[1], tint[2], 1)}, textures={"BaseTex": "T_Wallpaper_Floral"})
n_wp = 0
for a in acts("L_Flat"):
    c = a.get_component_by_class(unreal.StaticMeshComponent)
    if c is None or c.get_num_materials() == 0 or c.get_material(0) is None: continue
    mname = c.get_material(0).get_name(); lab = a.get_actor_label()
    hall = lab.startswith("Hall_Wall") and "painted_plaster" in mname
    if not (mname.startswith(("MI_Flat_Wallpaper", "MI_Op_Wallpaper")) or hall): continue
    b = bounds(a); w = max(b[1] - b[0], b[3] - b[2]); h = b[5] - b[4]
    a.modify(); c.set_material(0, wp_mi(w, h, (0.86, 0.8, 0.68) if hall else (1, 1, 1), "WPH" if hall else "WP")); n_wp += 1
log("wallpaper re-tiled on %d walls" % n_wp)
# ------------------------------------------------------------------ 3. carve Block_A core + facade bay (L_Courtyard)
LES.set_current_level_by_name("L_Courtyard")
sc = K.Scene("Courtyard")
core1 = find("Block_A_West_Core1", "L_Courtyard")
if core1 is not None:
    cmat = core1.static_mesh_component.get_material(0); b = bounds(core1); H = b[5]
    EAS.destroy_actor(core1)
    for lab, x0, x1, y0, y1, z0, z1 in [("Block_A_West_Core1a", 1180, b[1], b[2], b[3], 0, H), ("Block_A_West_Core1b", 810, 1180, b[2], b[3], 0, 665),
                                        ("Block_A_West_Core1c", 810, 1180, b[2], b[3], 960, H), ("Block_A_West_Core1d", 810, 1180, b[2], -5132, 665, 960)]:
        K.box(sc, lab, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), cmat, folder="Buildings/Block_A_West")
    log("Core1 split for the kitchen void")
pan = find("Block_A_West_P_W1_1_D", "L_Courtyard"); fillm = None
hf = find("Block_A_West_HoleFill", "L_Courtyard")
if hf: fillm = hf.get_component_by_class(unreal.InstancedStaticMeshComponent).get_material(0)
if pan:
    ic = pan.get_component_by_class(unreal.InstancedStaticMeshComponent); rm = []
    for i in range(ic.get_instance_count()):
        t = ic.get_instance_transform(i, True).translation
        if 820 < t.x < 1180 and 680 < t.z < 960 and t.y > -4520: rm.append(i)
    for i in sorted(rm, reverse=True): ic.remove_instance(i)
    pan.modify(); log("facade panel instances removed: %s" % rm)
WX0, WX1, WZ0, WZ1 = 900.0, 1100.0, 765.0, 915.0
for lab, x0, x1, z0, z1 in [("S7_KFacadeFill_L", 818, WX0, 680, 960), ("S7_KFacadeFill_R", WX1, 1180, 680, 960), ("S7_KFacadeFill_B", WX0, WX1, 680, WZ0), ("S7_KFacadeFill_T", WX0, WX1, WZ1, 960)]:
    if find(lab, "L_Courtyard"): EAS.destroy_actor(find(lab, "L_Courtyard"))
    K.box(sc, lab, ((x0 + x1) / 2, -4486, (z0 + z1) / 2), (x1 - x0, 12, z1 - z0), fillm, folder="Buildings/Block_A_West")
# ------------------------------------------------------------------ 4. kitchen + corridor shell (L_Flat)
LES.set_current_level_by_name("L_Flat")
FZ = 680.0
paint = M.color_mi("S7_KitchenPaint", (0.62, 0.66, 0.58), 0.55, wet=0)
tiles = M.mi("S7_KitchenTiles", scalars={"WetResponse": 0, "RoughMin": 0.15, "RoughMax": 0.35}, vectors={"Tiling": (1.75, 0.75, 0, 0), "Tint": (0.9, 0.93, 0.92, 1)},
             textures={k: M.cc0_tex("PH_square_tiles", v) for k, v in (("BaseTex", "Albedo"), ("NormalTex", "Normal"), ("RoughTex", "Rough")) if M.cc0_tex("PH_square_tiles", v)})
lino = M.mi("S7_KitchenLino", scalars={"WetResponse": 0, "RoughMin": 0.35, "RoughMax": 0.6}, vectors={"Tiling": (3.5, 6.0, 0, 0)},
            textures={k: M.cc0_tex("PH_old_linoleum_flooring_01", v) for k, v in (("BaseTex", "Albedo"), ("NormalTex", "Normal"), ("RoughTex", "Rough")) if M.cc0_tex("PH_old_linoleum_flooring_01", v)})
ceil = EAL.load_asset(C.MAT_INST + "/MI_Col_FlatCeiling")
white = EAL.load_asset(C.MAT_INST + "/MI_Col_WindowFrameWhite")
glass = EAL.load_asset(C.MAT_INST + "/MI_Glass_FlatWindow")
trim = EAL.load_asset(C.MAT_INST + "/MI_Col_DoorTrimWhite")
B("K_Floor", 806, 1180, -5132, -4492, 665, 680, lino, "Kitchen/Shell")
B("K_Ceiling", 806, 1180, -5132, -4492, 945, 960, ceil, "Kitchen/Shell")
B("K_Wall_E", 1164, 1180, -5132, -4492, 680, 945, paint, "Kitchen/Shell")
B("K_Wall_CorrBack", 806, 1164, -5132, -5116, 680, 945, wp_mi(358, 265, (0.86, 0.8, 0.68), "WPH"), "Kitchen/Shell")
for lab, x0, x1, z0, z1 in [("K_WinWall_L", 806, WX0, 680, 945), ("K_WinWall_R", WX1, 1164, 680, 945), ("K_WinWall_B", WX0, WX1, 680, WZ0), ("K_WinWall_T", WX0, WX1, WZ1, 945)]:
    B(lab, x0, x1, -4500, -4492, z0, z1, paint, "Kitchen/Shell")
KD0, KD1 = 1040.0, 1120.0     # kitchen door (partition y -4920..-4904)
for lab, x0, x1, z0, z1 in [("K_Partition_A", 806, KD0, 680, 945), ("K_Partition_B", KD1, 1164, 680, 945), ("K_Partition_Top", KD0, KD1, 890, 945)]:
    B(lab, x0, x1, -4920, -4904, z0, z1, paint, "Kitchen/Shell")
B("K_WallW_Overlay", 806, 807, -4904, -4500, 680, 945, paint, "Kitchen/Shell", collision=False)
# hall wall with a doorway to the corridor
hw = find("Hall_Wall_L", "L_Flat"); hmat = None
if hw: hmat = hw.static_mesh_component.get_material(0); EAS.destroy_actor(hw)
HD0, HD1 = -5010.0, -4930.0
for lab, y0, y1, z0, z1 in [("Hall_Wall_L_A", -5116, HD0, 665, 960), ("Hall_Wall_L_B", HD1, -4920, 665, 960), ("Hall_Wall_L_Top", HD0, HD1, 890, 960)]:
    B(lab, 800, 810, y0, y1, z0, z1, hmat or paint, "Kitchen/Shell")
for lab, y0, y1, z0, z1 in [("Trim_HallDoor_L", HD0 - 7, HD0, 680, 897), ("Trim_HallDoor_R", HD1, HD1 + 7, 680, 897), ("Trim_HallDoor_T", HD0 - 7, HD1 + 7, 890, 897)]:
    B(lab, 798, 800, y0, y1, z0, z1, trim, "Kitchen/Trim", collision=False)
    B(lab + "_K", 810, 812, y0, y1, z0, z1, trim, "Kitchen/Trim", collision=False)
for lab, x0, x1, z0, z1 in [("Trim_KDoor_L", KD0 - 7, KD0, 680, 897), ("Trim_KDoor_R", KD1, KD1 + 7, 680, 897), ("Trim_KDoor_T", KD0 - 7, KD1 + 7, 890, 897)]:
    B(lab, x0, x1, -4922, -4920, z0, z1, trim, "Kitchen/Trim", collision=False)
    B(lab + "_K", x0, x1, -4904, -4902, z0, z1, trim, "Kitchen/Trim", collision=False)
# corridor: closed bathroom door (decor)
bd = M.color_mi("S7_BathDoorPaint", (0.78, 0.77, 0.72), 0.45, wet=0)
B("K_BathDoor", 900, 980, -5116, -5112, 680, 885, bd, "Kitchen/Decor", collision=False)
B("K_BathDoor_Handle", 968, 976, -5112, -5108, 775, 779, M.color_mi("S7_Chrome", (0.75, 0.75, 0.75), 0.25, metal=1.0, wet=0), "Kitchen/Decor", collision=False)
for lab, x0, x1, z0, z1 in [("Trim_Bath_L", 893, 900, 680, 892), ("Trim_Bath_R", 980, 987, 680, 892), ("Trim_Bath_T", 893, 987, 885, 892)]:
    B(lab, x0, x1, -5116, -5114, z0, z1, trim, "Kitchen/Trim", collision=False)
# window
for lab, x0, x1, z0, z1 in [("KWin_Top", WX0, WX1, WZ1 - 8, WZ1), ("KWin_Bot", WX0, WX1, WZ0, WZ0 + 8), ("KWin_L", WX0, WX0 + 8, WZ0, WZ1), ("KWin_R", WX1 - 8, WX1, WZ0, WZ1), ("KWin_Mid", 996, 1004, WZ0, WZ1)]:
    B(lab, x0, x1, -4502, -4490, z0, z1, white, "Kitchen/Window", collision=False)
K.plane(s, "KWin_Glass", (1000, -4495, (WZ0 + WZ1) / 2), (WX1 - WX0 - 16, WZ1 - WZ0 - 16), glass, K.R(roll=90), folder="Kitchen/Window", collision=False, cast_shadow=False)
B("KWin_Blocker", WX0, WX1, -4500, -4492, WZ0, WZ1, None, "Kitchen/Window", collision=True, shadow=False)
blk = find("KWin_Blocker", "L_Flat")
if blk: blk.set_actor_hidden_in_game(True); blk.static_mesh_component.set_visibility(False)
B("KWin_Sill", WX0 - 10, WX1 + 10, -4528, -4499, WZ0 - 4, WZ0, white, "Kitchen/Window", collision=False)
rad = M.color_mi("RadiatorPaint", (0.75, 0.74, 0.7), 0.5, metal=0.2, wet=0)
for i in range(14):
    x = 944 + i * 8.5
    B("K_Radiator_Fin%02d" % i, x, x + 6.5, -4516, -4504, 696, 752, rad, "Kitchen/Window", collision=False)
curt = EAL.load_asset(C.MAT_INST + "/MI_Flat_Curtain")
B("K_Curtain_L", WX0 - 30, WX0 + 8, -4525, -4521, 772, 942, curt, "Kitchen/Window", collision=False)
B("K_Curtain_R", WX1 - 8, WX1 + 30, -4525, -4521, 772, 942, curt, "Kitchen/Window", collision=False)
Cy("K_CurtainRod", 1000, -4523, 939, 2, 280, white, "Kitchen/Window", K.R(roll=90, yaw=90))
# tile apron behind sink/stove (east wall)
B("K_TileApron", 1162, 1164, -4825, -4635, 770, 860, tiles, "Kitchen/Shell", collision=False)
# ------------------------------------------------------------------ 5. kitchen furniture
enamel = M.color_mi("S7_EnamelWhite", (0.74, 0.73, 0.68), 0.28, wet=0)
blackm = M.color_mi("S7_BlackEnamel", (0.03, 0.03, 0.03), 0.35, wet=0)
chrome = M.color_mi("S7_Chrome", (0.75, 0.75, 0.75), 0.25, metal=1.0, wet=0)
steel = M.color_mi("S7_SinkSteel", (0.6, 0.6, 0.6), 0.32, metal=1.0, wet=0)
cab = M.color_mi("S7_CabinetPaint", (0.66, 0.6, 0.48), 0.5, wet=0)
cabdoor = M.color_mi("S7_CabinetDoor", (0.7, 0.64, 0.52), 0.45, wet=0)
worktop = M.color_mi("S7_Worktop", (0.42, 0.41, 0.38), 0.4, wet=0)
dark = M.color_mi("S7_DarkGap", (0.02, 0.02, 0.02), 0.8, wet=0)
tablem = M.color_mi("S7_TableLaminate", (0.52, 0.46, 0.36), 0.42, wet=0)
oven_glass = M.color_mi("S7_OvenGlass", (0.03, 0.035, 0.035), 0.08, wet=0)
F = "Kitchen/Placeholder"
XE = 1164.0                      # east wall inner face; units are 60 deep, fronts at x 1104
def base_cabinet(name, y0, y1, h=82):
    B("PH_%s_Body" % name, XE - 58, XE, y0, y1, FZ + 10, FZ + h, cab, F)
    B("PH_%s_Plinth" % name, XE - 55, XE, y0 + 1, y1 - 1, FZ, FZ + 10, dark, F, collision=False)
    mid = (y0 + y1) / 2
    for k, (a0, a1) in enumerate(((y0 + 1, mid - 0.4), (mid + 0.4, y1 - 1))):
        B("PH_%s_Door%d" % (name, k), XE - 60, XE - 58, a0, a1, FZ + 12, FZ + h - 3, cabdoor, F, collision=False)
        hy = a1 - 5 if k == 0 else a0 + 5
        B("PH_%s_Knob%d" % (name, k), XE - 62, XE - 60, hy - 1, hy + 1, FZ + h - 18, FZ + h - 10, chrome, F, collision=False)
def sink(y0, y1):
    base_cabinet("SinkUnit", y0, y1)
    B("PH_SinkUnit_Top", XE - 61, XE, y0, y1, FZ + 82, FZ + 85, steel, F)
    B("PH_SinkUnit_BasinIn", XE - 50, XE - 12, y0 + 10, y1 - 10, FZ + 84.6, FZ + 85.2, dark, F, collision=False)
    Cy("PH_SinkUnit_FaucetPost", XE - 8, (y0 + y1) / 2, FZ + 97, 3, 24, chrome, F)
    B("PH_SinkUnit_FaucetSpout", XE - 26, XE - 8, (y0 + y1) / 2 - 1.2, (y0 + y1) / 2 + 1.2, FZ + 107, FZ + 109.5, chrome, F, collision=False)
    for k, dy in enumerate((-7, 7)):
        Cy("PH_SinkUnit_Tap%d" % k, XE - 8, (y0 + y1) / 2 + dy, FZ + 104, 4, 3, chrome, F)
def stove(y0, y1):
    yc = (y0 + y1) / 2
    B("PH_GasStove_Body", XE - 60, XE - 2, y0, y1, FZ, FZ + 84, enamel, F)
    B("PH_GasStove_Top", XE - 60, XE - 2, y0, y1, FZ + 84, FZ + 85, blackm, F, collision=False)
    B("PH_GasStove_Back", XE - 6, XE - 2, y0, y1, FZ + 85, FZ + 96, enamel, F, collision=False)
    B("PH_GasStove_OvenDoor", XE - 61.5, XE - 60, y0 + 3, y1 - 3, FZ + 10, FZ + 62, enamel, F, collision=False)
    B("PH_GasStove_OvenGlass", XE - 62, XE - 61.5, y0 + 12, y1 - 12, FZ + 25, FZ + 52, oven_glass, F, collision=False)
    B("PH_GasStove_OvenHandle", XE - 66, XE - 63, y0 + 8, y1 - 8, FZ + 57, FZ + 59.5, chrome, F, collision=False)
    for k in range(2):
        B("PH_GasStove_HandleStand%d" % k, XE - 63, XE - 61.5, (y0 + 9) if k == 0 else (y1 - 10), (y0 + 10) if k == 0 else (y1 - 9), FZ + 57, FZ + 59.5, chrome, F, collision=False)
    for k in range(4):
        Cy("PH_GasStove_Knob%d" % k, XE - 62, y0 + 9 + k * 12.5, FZ + 72, 4, 3, blackm, F, K.R(pitch=90))
    for k, (dx, dy) in enumerate(((-44, -13), (-44, 13), (-18, -13), (-18, 13))):
        Cy("PH_GasStove_Burner%d" % k, XE + dx, yc + dy, FZ + 86, 9, 1.6, M.color_mi("S7_BurnerMetal", (0.12, 0.11, 0.1), 0.5, metal=0.7, wet=0), F)
        for g in range(2):
            B("PH_GasStove_Grate%d_%d" % (k, g), XE + dx - (11 if g == 0 else 0.6), XE + dx + (11 if g == 0 else 0.6), yc + dy - (0.6 if g == 0 else 11), yc + dy + (0.6 if g == 0 else 11),
              FZ + 86.5, FZ + 88, blackm, F, collision=False)
def fridge(x0, y0):
    B("PH_Fridge_Body", x0, x0 + 58, y0, y0 + 60, FZ, FZ + 148, enamel, F)
    B("PH_Fridge_DoorGap", x0 + 58, x0 + 58.4, y0 + 1, y0 + 59, FZ + 6, FZ + 146, dark, F, collision=False)
    B("PH_Fridge_Door", x0 + 58.4, x0 + 61, y0 + 1, y0 + 59, FZ + 6, FZ + 146, enamel, F, collision=False)
    B("PH_Fridge_Handle", x0 + 61, x0 + 64, y0 + 52, y0 + 55, FZ + 95, FZ + 125, chrome, F, collision=False)
    B("PH_Fridge_Badge", x0 + 61, x0 + 61.3, y0 + 22, y0 + 38, FZ + 136, FZ + 140, chrome, F, collision=False)
def wall_cabinet(name, y0, y1):
    B("PH_%s_Body" % name, XE - 32, XE, y0, y1, FZ + 145, FZ + 215, cab, F, collision=False)
    mid = (y0 + y1) / 2
    for k, (a0, a1) in enumerate(((y0 + 1, mid - 0.4), (mid + 0.4, y1 - 1))):
        B("PH_%s_Door%d" % (name, k), XE - 34, XE - 32, a0, a1, FZ + 146, FZ + 214, cabdoor, F, collision=False)
        hy = a1 - 5 if k == 0 else a0 + 5
        B("PH_%s_Knob%d" % (name, k), XE - 36, XE - 34, hy - 1, hy + 1, FZ + 148, FZ + 156, chrome, F, collision=False)
def table(x0, x1, y0, y1, h=74):
    B("PH_Table_Top", x0, x1, y0, y1, FZ + h - 3, FZ + h, tablem, F)
    B("PH_Table_Apron", x0 + 4, x1 - 4, y0 + 4, y1 - 4, FZ + h - 11, FZ + h - 3, tablem, F, collision=False)
    for k, (lx, ly) in enumerate(((x0 + 5, y0 + 5), (x1 - 9, y0 + 5), (x0 + 5, y1 - 9), (x1 - 9, y1 - 9))):
        B("PH_Table_Leg%d" % k, lx, lx + 4, ly, ly + 4, FZ, FZ + h - 3, tablem, F, collision=False)
sink(-4700, -4640)
base_cabinet("WorkCab", -4760, -4700)
B("PH_WorkCab_Top", XE - 61, XE, -4760, -4700, FZ + 82, FZ + 85, worktop, F)
stove(-4815, -4760)
wall_cabinet("WallCab1", -4720, -4640); wall_cabinet("WallCab2", -4800, -4720)
fridge(808, -4898)
table(955, 1045, -4618, -4553)
# real meshes (Poly Haven CC0 / pack) where they exist
def prop(logical, label, loc, yaw, folder="Kitchen/Props"):
    a = K.spawn_logical(s, logical, label, loc, yaw, folder=folder)
    if a is None: warn("unresolved " + logical); return None
    for x in [a] + list(a.get_attached_actors() or []):
        x.set_folder_path("Dvor2007/Stage7/" + folder)
    return a
ch = prop("flat3.painted_wooden_chair_01", "K_Chair_A", (918, -4586, FZ), -90.0)
m = EAL.load_asset("/Game/PostSovietWorld/Meshes/Furniture/SM_Wood_Chair_01")
if m: K.spawn_mesh(s, "K_Chair_B_Pack", m, (1085, -4586, FZ), K.R(yaw=90), folder="Kitchen/Props")
ket = prop("flat.kettle_ph", "K_Kettle", (XE - 44, -4801, FZ + 88), 200.0)
buf = prop("flat3.vintage_cabinet_01", "K_Buffet", (840, -4700, FZ), -90.0)
lamp = prop("flat3.pull_chain_light_socket", "K_Ceiling_Socket", (985, -4700, 945), 0.0)
K.sphere(s, "K_Ceiling_Bulb", (985, -4700, 932), (6, 6, 8), M.color_mi("BulbGlow", (1.0, 0.82, 0.55), 0.3, wet=0, self_illum=10.0), folder="Kitchen/Props", cast_shadow=False, collision=False)
K.light(s, "K_Ceiling_LGT", unreal.PointLight, (985, -4700, 922), intensity=70.0, temperature=2800, attenuation=600, source_radius=3.0, folder="Kitchen/Props")
# buffet: fit against the west wall, inside the kitchen, not into the fridge
if buf:
    fam_b = [buf] + list(buf.get_attached_actors() or [])
    mn = [1e9] * 3; mx = [-1e9] * 3
    for a in fam_b:
        b = bounds(a); mn = [min(mn[0], b[0]), min(mn[1], b[2]), min(mn[2], b[4])]; mx = [max(mx[0], b[1]), max(mx[1], b[3]), max(mx[2], b[5])]
    dx = 808 - mn[0]; dy = (-4660 - (mx[1] - mn[1])) - mn[1] if mx[1] - mn[1] < 220 else 0
    dy = max(dy, -4830 - mn[1])
    l = buf.get_actor_location(); buf.modify(); buf.set_actor_location(unreal.Vector(l.x + dx, l.y + dy, l.z + (FZ - mn[2])), False, False)
    res["buffet_size"] = [round(mx[0] - mn[0]), round(mx[1] - mn[1]), round(mx[2] - mn[2])]
# ------------------------------------------------------------------ 6. intersection check of kitchen objects (top-level, collision-relevant)
items = [a for a in acts("L_Flat") if unreal.Name("DVOR_STAGE7") in a.tags and a.get_attach_parent_actor() is None and
         any(t in a.get_actor_label() for t in ("_Body", "Table_Top", "K_Chair", "K_Buffet", "PH_Fridge_Body", "PH_GasStove_Body"))]
bb = {a.get_actor_label(): bounds(a) for a in items}
labs = sorted(bb)
for i in range(len(labs)):
    for j in range(i + 1, len(labs)):
        a, b = bb[labs[i]], bb[labs[j]]
        ov = [min(a[1], b[1]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[2], b[2]), min(a[5], b[5]) - max(a[4], b[4])]
        if min(ov) > 1.5: res["overlaps"].append([labs[i], labs[j], [round(v, 1) for v in ov]])
inside = {l: (b[0] >= 805 and b[1] <= 1165 and b[2] >= -4906 and b[3] <= -4490 and b[4] >= 678) for l, b in bb.items()}
res["outside_kitchen"] = [l for l, v in inside.items() if not v]
res["bounds"] = {l: [round(v) for v in b] for l, b in bb.items()}
res["saved"] = unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
log("saved %s spawned %d" % (res["saved"], s.count))
json.dump(res, open(os.path.join(OUT, "s4.json"), "w"), indent=1, default=str)
unreal.SystemLibrary.quit_editor()
