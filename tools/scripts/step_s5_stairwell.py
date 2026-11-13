# Stage 7d: stairwell restyle (reference: narrow Soviet stairwell, blue oil-paint dado, whitewash, metal railings,
# pipes, wiring, switch, notices, moderate warm/cold light) + apartment / neighbour door hardware. Grok Bot 2026-11-08.
# Re-runnable: everything spawned is tagged DVOR_STAGE7S and removed first.
import unreal, json, os, math
OUT = os.environ["DVOR_OUT"]
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); EAL = unreal.EditorAssetLibrary
LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
from dvor import core as K, materials as M, config as C
res = {"log": []}
def log(s): res["log"].append(s); unreal.log("DVOR_S5 " + s)
lvn = lambda a: a.get_level().get_outer().get_name()
s = K.Scene("Stage7S")
for a in EAS.get_all_level_actors():
    if unreal.Name("DVOR_STAGE7S") in a.tags: EAS.destroy_actor(a)
LES.set_current_level_by_name("L_Courtyard")
def B(label, x0, x1, y0, y1, z0, z1, mat, folder="Stairwell", collision=False, shadow=False):
    return K.box(s, label, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), mat, folder=folder, collision=collision, cast_shadow=shadow)
def Cy(label, x, y, z, d, h, mat, rot=None, folder="Stairwell/Pipes"):
    return K.cyl(s, label, (x, y, z), d, h, mat, rot, folder=folder, collision=False)
# ---------------- materials
def plaster(w, h, tint=(0.80, 0.80, 0.77), tag="Whitewash"):
    tu = max(0.5, round(w / 200.0 * 4) / 4); tv = max(0.5, round(h / 200.0 * 4) / 4)
    return M.mi(("S7_%s_%gx%g" % (tag, tu, tv)).replace(".", "p"), scalars={"WetResponse": 0, "RoughMin": 0.8, "RoughMax": 0.95},
                vectors={"Tiling": (tu, tv, 0, 0), "Tint": (tint[0], tint[1], tint[2], 1)},
                textures={k: M.cc0_tex("PH_white_plaster_rough_01", v) for k, v in (("BaseTex", "Albedo"), ("NormalTex", "Normal"), ("RoughTex", "Rough")) if M.cc0_tex("PH_white_plaster_rough_01", v)})
blue = M.color_mi("S7_DadoBlue", (0.075, 0.19, 0.36), 0.32, wet=0)
stripe = M.color_mi("S7_DadoStripe", (0.05, 0.035, 0.03), 0.4, wet=0)
railm = M.color_mi("StairRailMetal", (0.035, 0.035, 0.035), 0.5, metal=0.6, wet=0)
pipe = M.color_mi("S7_PipePaint", (0.42, 0.43, 0.40), 0.45, metal=0.3, wet=0)
cable = M.color_mi("S7_Cable", (0.03, 0.03, 0.03), 0.6, wet=0)
panelm = M.color_mi("S7_ElPanel", (0.30, 0.33, 0.31), 0.45, metal=0.5, wet=0)
plastic = M.color_mi("S7_SwitchPlastic", (0.70, 0.68, 0.62), 0.4, wet=0)
gap = M.color_mi("S7_DarkGap", (0.02, 0.02, 0.02), 0.8, wet=0)
# ---------------- 1. repaint orange-beige walls -> whitewash (per-wall isotropic tiling)
n = 0
for a in EAS.get_all_level_actors():
    if lvn(a) != "L_Courtyard" or not a.get_actor_label().startswith("Op_"): continue
    c = a.get_component_by_class(unreal.StaticMeshComponent)
    if c is None or c.get_num_materials() == 0 or c.get_material(0) is None or "peeling_painted_wall" not in c.get_material(0).get_name(): continue
    o, e = a.get_actor_bounds(False); w = 2 * max(e.x, e.y); h = 2 * e.z
    a.modify(); c.set_material(0, plaster(w, h)); n += 1
log("whitewashed %d stairwell walls" % n)
# ---------------- 2. blue dado (150 cm above the walking surface) incl. sloped parts along flights
H, T = 150.0, 1.0
cnt = [0]
def flat_x(wall_x, side, y0, y1, zf):     # wall plane x=wall_x, room on +side
    x0, x1 = (wall_x, wall_x + side * T) if side > 0 else (wall_x - T, wall_x)
    x0, x1 = min(x0, x1), max(x0, x1)
    B("S7_Dado_%d" % cnt[0], x0, x1, y0, y1, zf, zf + H, blue); B("S7_DadoStripe_%d" % cnt[0], x0 - 0.2 * (side < 0), x1 + 0.2 * (side > 0), y0, y1, zf + H, zf + H + 2.5, stripe); cnt[0] += 1
def flat_y(wall_y, side, x0, x1, zf):
    y0, y1 = (wall_y, wall_y + side * T) if side > 0 else (wall_y - T, wall_y)
    B("S7_Dado_%d" % cnt[0], x0, x1, y0, y1, zf, zf + H, blue); B("S7_DadoStripe_%d" % cnt[0], x0, x1, y0 - 0.2 * (side < 0), y1 + 0.2 * (side > 0), zf + H, zf + H + 2.5, stripe); cnt[0] += 1
def slope_x(wall_x, side, yt, zt, yb, zb):     # flight from top (yt,zt) down to (yb,zb)
    L = math.hypot(yb - yt, zb - zt); uy, uz = (yb - yt) / L, (zb - zt) / L
    ny, nz = (-uz, uy) if uy > 0 else (uz, -uy)
    if nz < 0: ny, nz = -ny, -nz
    th = math.asin(abs(uz)); e = None
    for d, z_off, mat, lab, thick in ((H * math.cos(th), 0.0, blue, "S7_DadoSlope", T), (2.5 * math.cos(th), H, stripe, "S7_DadoSlopeStripe", T + 0.2)):
        e = d * math.tan(th)
        sy, sz = yt - e * uy, zt + z_off - e * uz      # extended uphill start (bottom line)
        ey, ez = yb, zb + z_off
        cy, cz = (sy + ey) / 2 + ny * d / 2, (sz + ez) / 2 + nz * d / 2
        rot = unreal.MathLibrary.make_rot_from_x(unreal.Vector(0, uy, uz))
        cx = wall_x + side * thick / 2
        K.box(s, "%s_%d" % (lab, cnt[0]), (cx, cy, cz), (L + e, thick, d), mat, rot, folder="Stairwell", collision=False, cast_shadow=False)
    cnt[0] += 1
NY0, NY1, FY0, FY1 = -5236.0, -5116.0, -5600.0, -5480.0
for zN in (680.0, 400.0, 120.0):
    flat_x(800, -1, NY0, NY1, zN); flat_x(400, +1, NY0, NY1, zN)
for zF in (540.0, 260.0):
    flat_x(800, -1, FY0, FY1, zF); flat_x(400, +1, FY0, FY1, zF); flat_y(-5600, +1, 400, 800, zF)
slope_x(800, -1, NY0, 680, FY1, 540); slope_x(800, -1, NY0, 400, FY1, 260)        # flights A (wall x=800)
slope_x(400, +1, FY1, 540, NY0, 400); slope_x(400, +1, FY1, 260, NY0, 120)        # flights B (wall x=400)
for zN in (680.0, 400.0):
    flat_y(-5116, -1, 400, 520, zN); flat_y(-5116, -1, 600, 800, zN)
for wx, sd in ((400, +1), (800, -1)):                                             # lobby: steps then floor
    slope_x(wx, sd, -5116, 120, -4966, 0); flat_x(wx, sd, -4966, -4516, 0)
flat_y(-4516, -1, 400, 464, 0); flat_y(-4516, -1, 576, 800, 0)
log("dado pieces %d" % cnt[0])
# ---------------- 3. plaster under landings (were terrazzo on the underside)
pl = plaster(400, 120, (0.76, 0.76, 0.73), "Ceil")
for lab, y0, y1, zb in (("N680", NY0, NY1, 665), ("F540", FY0, FY1, 525), ("N400", NY0, NY1, 385), ("F260", FY0, FY1, 245)):
    B("S7_Underside_" + lab, 400, 800, y0, y1, zb - 0.6, zb, pl)
# ---------------- 4. railings: lower + middle bars along each flight (balusters / handrail already metal + wood)
for lab, x, yt, zt, yb, zb in (("A1", 612, NY0, 680, FY1, 540), ("A2", 612, NY0, 400, FY1, 260), ("B1", 588, FY1, 540, NY0, 400), ("B2", 588, FY1, 260, NY0, 120)):
    L = math.hypot(yb - yt, zb - zt); rot = unreal.MathLibrary.make_rot_from_x(unreal.Vector(0, (yb - yt) / L, (zb - zt) / L))
    for k, off in enumerate((14.0, 52.0)):
        K.box(s, "S7_RailBar_%s_%d" % (lab, k), (x, (yt + yb) / 2, (zt + zb) / 2 + off), (L, 1.4, 2.2), railm, rot, folder="Stairwell/Rail", collision=False, cast_shadow=True)
# ---------------- 5. pipes: riser pair in the back-right corner, heating pipe to the lobby radiator
for k, (x, y, d) in enumerate(((408, -5592, 5.5), (417, -5592, 3.4))):
    Cy("S7_Riser_%d" % k, x, y, 480, d, 960, pipe)
    for z in (60, 340, 620, 900):
        B("S7_RiserClamp_%d_%d" % (k, z), x - d / 2 - 0.5, x + d / 2 + 0.5, y - d / 2 - 0.5, y + d / 2 + 0.5, z, z + 2, pipe)
Cy("S7_HeatPipe_V", 407, -4746, 190, 3.4, 380, pipe)
for k, z in enumerate((24.0, 64.0)):
    Cy("S7_HeatPipe_H%d" % k, 409, -4740, z, 2.6, 12, pipe, K.R(roll=90))
# ---------------- 6. electrical panel at N680 + surface wiring, lobby light switch
B("S7_ElPanel_N680", 690, 750, -5120, -5116, 790, 905, panelm)
B("S7_ElPanel_N680_Seam", 719.6, 720.4, -5120.4, -5120, 792, 903, gap)
B("S7_ElPanel_N680_Lock", 745, 747, -5121, -5120, 845, 851, gap)
B("S7_Wire_N680_up", 714, 715, -5117, -5116, 905, 945, cable)
B("S7_Wire_N680_ceil", 600, 715, -5117, -5116, 943, 944, cable)
B("S7_Switch_Lobby", 586, 594, -4517.6, -4516, 128, 138, plastic)
B("S7_Switch_Lobby_Key", 588.5, 591.5, -4518.2, -4517.6, 131, 135, plastic)
B("S7_Wire_Switch_up", 589.5, 590.5, -4517, -4516, 138, 378, cable)
B("S7_Wire_Lobby_ceil", 589.5, 590.5, -4760, -4517, 378, 379, cable)
# ---------------- 7. notices (original generated textures) on the lobby wall x=800 (facing -X) and near the entrance
for lab, tex, y, z, w, h in (("Voda", "T_S7_Notice_Voda", -4610, 160, 21, 30), ("Sobranie", "T_S7_Notice_Sobranie", -4580, 152, 21, 30), ("Kot", "T_S7_Notice_Hand", -4848, 168, 15, 17)):
    if EAL.does_asset_exist("/Game/Dvor2007/Textures/Generated/" + tex):
        K.sign(s, "S7_Notice_" + lab, (799.3, y, z), w, h, 180.0, M.sign_mi(tex, rough=0.85, wet=0), folder="Stairwell/Notices")
# ---------------- 8. lights: moderate warm bulbs, cold lobby tube
for a in EAS.get_all_level_actors():
    l = a.get_actor_label()
    if lvn(a) == "L_Courtyard" and l.endswith("_Light_LGT") and (l.startswith("Stair_") or l.startswith("Lobby_")):
        c = a.get_component_by_class(unreal.PointLightComponent); a.modify()
        c.set_intensity(32.0 if l.startswith("Stair_") else 18.0); c.set_temperature(2700.0)
B("S7_LobbyTube_Body", 560, 640, -4630, -4622, 374, 380, plastic)
tube = M.color_mi("S7_TubeGlow", (0.85, 0.92, 1.0), 0.3, wet=0, self_illum=6.0)
B("S7_LobbyTube_Glow", 562, 638, -4628.5, -4623.5, 372.5, 374, tube)
K.light(s, "S7_LobbyTube_LGT", unreal.PointLight, (600, -4626, 368), intensity=28.0, temperature=4300, attenuation=650, source_radius=4.0, folder="Stairwell")
# ---------------- 9. door hardware: apartment door (movable details on its hinge) + neighbour door N400 (static)
leather = M.color_mi("S7_Leatherette", (0.11, 0.045, 0.03), 0.55, wet=0)
brass = M.color_mi("S7_Brass", (0.55, 0.40, 0.18), 0.35, metal=1.0, wet=0)
chrome = M.color_mi("S7_Chrome", (0.75, 0.75, 0.75), 0.25, metal=1.0, wet=0)
def quilt(prefix, add, W, Hh, face):   # add(label, lx0,lx1, ly0,ly1, lz0,lz1, mat, rot) in leaf-local frame (x thickness, y width 0..W, z height)
    cols = [W * f for f in (0.22, 0.5, 0.78)]; rows = [Hh * f for f in (0.12, 0.27, 0.42, 0.57, 0.72, 0.87)]
    for i, y in enumerate(cols):
        for j, z in enumerate(rows):
            add("%s_Stud_%d%d" % (prefix, i, j), face - 0.6, face + 0.6, y - 0.8, y + 0.8, z - 0.8, z + 0.8, brass, None)
    for i in range(len(cols) - 1):
        for j in range(len(rows) - 1):
            for k, (ya, za, yb, zb) in enumerate(((cols[i], rows[j], cols[i + 1], rows[j + 1]), (cols[i + 1], rows[j], cols[i], rows[j + 1]))):
                L = math.hypot(yb - ya, zb - za); ang = math.degrees(math.atan2(zb - za, yb - ya))
                add("%s_Cord_%d%d%d" % (prefix, i, j, k), face - 0.3, face + 0.3, (ya + yb) / 2 - L / 2, (ya + yb) / 2 + L / 2, (za + zb) / 2 - 0.25, (za + zb) / 2 + 0.25, brass, ang)
    for lab, y0, y1, z0, z1 in (("B", 3, W - 3, 3, 4), ("T", 3, W - 3, Hh - 4, Hh - 3), ("L", 3, 4, 3, Hh - 3), ("R", W - 4, W - 3, 3, Hh - 3)):
        add("%s_Edge%s" % (prefix, lab), face - 0.4, face + 0.4, y0, y1, z0, z1, brass, None)
door = [a for a in EAS.get_all_level_actors() if a.get_actor_label() == "Door_Apartment"][0]
hinge = [c for c in door.get_components_by_class(unreal.SceneComponent) if c.get_name() == "Hinge"][0]
door.modify(); door.set_editor_property("leaf_material", leather)
for c in door.get_components_by_class(unreal.StaticMeshComponent):
    if c.get_name() == "Handle": c.modify(); c.set_visibility(False, False)
ls = door.get_editor_property("leaf_size"); W, Hh, Tk = ls.y, ls.z, ls.x
LES.set_current_level_by_name(lvn(door))
def add_h(label, x0, x1, y0, y1, z0, z1, mat, ang, cyl=False):
    a = K.box(s, label, (0, 0, 0), (x1 - x0, y1 - y0, z1 - z0), mat, folder="Doors/Apartment", collision=False, cast_shadow=False)
    a.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    a.attach_to_component(hinge, "", unreal.AttachmentRule.KEEP_RELATIVE, unreal.AttachmentRule.KEEP_RELATIVE, unreal.AttachmentRule.KEEP_RELATIVE, False)
    a.root_component.set_relative_location(unreal.Vector((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), False, False)
    a.root_component.set_relative_rotation(unreal.Rotator(roll=-(ang or 0.0)) if ang else unreal.Rotator(), False, False)
    return a
for side, face in (("Out", -Tk / 2 - 0.3), ("In", Tk / 2 + 0.3)):
    quilt("AptDoor_" + side, add_h, W, Hh, face)
    sg = -1 if side == "Out" else 1
    add_h("AptDoor_%s_Rosette" % side, face + sg * 0.2 - 0.6, face + sg * 0.2 + 0.6, W - 12, W - 6, 88, 106, chrome, None)
    add_h("AptDoor_%s_Lever" % side, face + sg * 4.5 - 1, face + sg * 4.5 + 1, W - 22, W - 7, 100, 102.5, chrome, None)
    add_h("AptDoor_%s_LeverNeck" % side, min(face, face + sg * 4.5), max(face, face + sg * 4.5), W - 10, W - 8, 100, 102.5, chrome, None)
    add_h("AptDoor_%s_Peephole" % side, face - 0.8, face + 0.8, W / 2 - 1, W / 2 + 1, 150, 152, chrome, None)
add_h("AptDoor_Out_LockCyl", -Tk / 2 - 1.4, -Tk / 2 - 0.2, W - 10, W - 7.6, 80, 83, brass, None)
add_h("AptDoor_Out_Lock2", -Tk / 2 - 1.4, -Tk / 2 - 0.2, W - 10, W - 7.6, 122, 125, brass, None)
add_h("AptDoor_Out_NumberPlate", -Tk / 2 - 0.9, -Tk / 2 - 0.3, W / 2 - 4, W / 2 + 4, 163, 168, brass, None)
# neighbour door N400 (static slab x 520..600, outer face y=-5118, faces -Y)
LES.set_current_level_by_name("L_Courtyard")
for a in EAS.get_all_level_actors():
    if a.get_actor_label() == "Op_NeighbourDoor_N400": a.modify(); a.static_mesh_component.set_material(0, leather)
def add_n(label, x0, x1, y0, y1, z0, z1, mat, ang):   # local x=thickness(y world, outward -), y=width (x world from 520), z from 400
    rot = unreal.Rotator(pitch=ang) if ang else None
    K.box(s, label, (520 + (y0 + y1) / 2, -5118 + (x0 + x1) / 2, 400 + (z0 + z1) / 2), (y1 - y0, x1 - x0, z1 - z0), mat, rot, folder="Doors/N400", collision=False, cast_shadow=False)
quilt("N400Door", add_n, 80, 203, -0.3)
add_n("N400Door_Rosette", -0.8, 0.0, 6, 12, 88, 106, chrome, None); add_n("N400Door_Lever", -5.5, -3.5, 7, 22, 100, 102.5, chrome, None)
add_n("N400Door_LeverNeck", -4.5, 0, 8, 10, 100, 102.5, chrome, None); add_n("N400Door_Peephole", -1, 0, 39, 41, 150, 152, chrome, None)
add_n("N400Door_LockCyl", -1.2, 0, 7.6, 10, 80, 83, brass, None); add_n("N400Door_NumberPlate", -0.7, 0, 36, 44, 163, 168, brass, None)
res["saved"] = unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
log("saved %s spawned %d" % (res["saved"], s.count))
json.dump(res, open(os.path.join(OUT, "s5.json"), "w"), indent=1)
unreal.SystemLibrary.quit_editor()
