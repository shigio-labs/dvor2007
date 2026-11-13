# Stage 8 stairwell: nosings, stringers, rail anchors, caged wall lamps, modelled apartment / neighbour doors (Panelki pack). Tag DVOR_STAGE8S.
import unreal, json, os, sys, math
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
from dvor import core as K, materials as M
OUT = os.environ["DVOR_OUT"]; TAG = "DVOR_STAGE8S"
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
S.index("/Game/PostSovietWorld/Meshes")
res = {"log": [], "spawned": [], "hidden": [], "moved": []}
res["log"].append("cleared %d" % S.clear(TAG))
lvn = lambda a: a.get_level().get_outer().get_name()
def hide(a):
    a.modify(); a.set_actor_hidden_in_game(True); a.set_is_temporarily_hidden_in_editor(False)
    for c in a.get_components_by_class(unreal.PrimitiveComponent):
        c.set_editor_property("visible", False)
    res["hidden"].append(a.get_actor_label())
S.LES.set_current_level_by_name("L_Courtyard")
sc = K.Scene("Stage8S")
def box(label, x0, x1, y0, y1, z0, z1, mat, rot=None, center=None, size=None):
    c = center or ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2); sz = size or (x1 - x0, y1 - y0, z1 - z0)
    a = K.box(sc, label, c, sz, mat, rot, folder="Stairwell/Stage8", collision=False, cast_shadow=False) if rot else \
        K.box(sc, label, c, sz, mat, folder="Stairwell/Stage8", collision=False, cast_shadow=False)
    a.tags = list(a.tags) + [unreal.Name(TAG)]
    return a
nos = M.color_mi("S8_StepNosingSteel", (0.05, 0.05, 0.048), 0.55, metal=0.8, wet=0)
strg = M.color_mi("S8_StringerPaint", (0.30, 0.31, 0.30), 0.85, wet=0)
anch = M.color_mi("StairRailMetal", (0.035, 0.035, 0.035), 0.5, metal=0.6, wet=0)
# ---- flights (same geometry as build_opening.flight): 8 steps 30.5 x 17.5
def flight(name, x0, x1, ztop, toward_neg, rail_x, str_x0, str_x1):
    ystart = -5236.0 if toward_neg else -5480.0; sgn = -1.0 if toward_neg else 1.0
    for k in range(8):
        ya = ystart + sgn * 30.5 * k; yb = ystart + sgn * 30.5 * (k + 1); top = ztop - 17.5 * (k + 1)
        front = yb                                   # descending direction = sgn; the nosing is on the downhill edge
        y0, y1 = (front - 1.5, front + 3.0) if sgn > 0 else (front - 3.0, front + 1.5)
        box("%s_Nosing%d" % (name, k), x0 + 1, x1 - 1, y0, y1, top - 3.2, top + 0.3, nos)
        yk = ystart + sgn * (30.5 * k + 15.25)
        box("%s_Anchor%d" % (name, k), rail_x - 2.6, rail_x + 2.6, yk - 2.6, yk + 2.6, top, top + 0.9, anch)
    ang = math.atan2(140.0, 244.0)
    yv = K.V(0, -sgn * math.cos(ang), math.sin(ang)); zv = K.V(0, sgn * math.sin(ang), math.cos(ang))
    if yv.z < 0: yv = K.V(0, -yv.y, -yv.z)
    rot = unreal.MathLibrary.make_rot_from_yz(yv, zv)
    yc = ystart + sgn * 122.0
    box(name + "_Stringer", 0, 0, 0, 0, 0, 0, strg, rot, center=((str_x0 + str_x1) / 2, yc, ztop - 70.0 - 14.0), size=(str_x1 - str_x0, 282.0, 44.0))
    # handrail brackets every ~third baluster (wall-free inner rail: short posts under the rail)
flight("S8_FlightA1", 610, 800, 680, True, 612, 604, 610)
flight("S8_FlightB1", 400, 590, 540, False, 588, 590, 596)
flight("S8_FlightA2", 610, 800, 400, True, 612, 604, 610)
flight("S8_FlightB2", 400, 590, 260, False, 588, 590, 596)
# lobby steps N120 -> 0 nosings
for k in range(5):
    ya = -5116.0 + 30.0 * k; top = 120.0 - 20.0 * (k + 1)
    box("S8_LobbyStep_Nosing%d" % k, 401, 799, ya + 30.0 - 3.0, ya + 30.0 + 1.5, top - 3.2, top + 0.3, nos)
# landing edges (N680/N400/N120 towards the well, F540/F260)
for zN in (680.0, 400.0, 120.0):
    box("S8_LandingEdge_N%d" % zN, 401, 799, -5237.5, -5233.0, zN - 3.2, zN + 0.3, nos)
for zF in (540.0, 260.0):
    box("S8_LandingEdge_F%d" % zF, 401, 799, -5483.0, -5478.5, zF - 3.2, zF + 0.3, nos)
# ---- caged wall lamps (Panelki SM_CagedLampOn) and lights moved under them; ceiling pull-chain sockets hidden
LAMPS = {"Stair_N680_Light": ((640, -5116, 905), 180, (640, -5152, 893)), "Stair_N400_Light": ((640, -5116, 625), 180, (640, -5152, 613)),
         "Stair_N120_Light": ((640, -5116, 345), 180, (640, -5152, 333)), "Stair_F540_Light": ((600, -5600, 765), 0, (600, -5564, 753)),
         "Stair_F260_Light": ((600, -5600, 485), 0, (600, -5564, 473))}
for base, (loc, yaw, lloc) in LAMPS.items():
    a = S.spawn(res, TAG, "S8_" + base + "_Caged", "SM_CagedLampOn", loc, yaw, 1, folder="Stairwell/Stage8", cast_shadow=False)
    for a2 in S.EAS.get_all_level_actors():
        l = a2.get_actor_label()
        if lvn(a2) != "L_Courtyard": continue
        if l == base + "_LGT":
            a2.modify(); a2.set_actor_location(unreal.Vector(*lloc), False, False); res["moved"].append(l)
        elif l.startswith(base + "_Socket") or l == base + "_Bulb":
            hide(a2)
# ---- neighbour door N400: modelled Door02_Enterance instead of the box + procedural quilt
for a in S.EAS.get_all_level_actors():
    l = a.get_actor_label()
    if lvn(a) == "L_Courtyard" and (l == "Op_NeighbourDoor_N400" or l.startswith("N400Door")):
        hide(a)
sx = 79.5 / 95.7
S.spawn(res, TAG, "S8_N400_Door02", "SM_Door02_Enterance", (520.5 + 0.9 * sx, -5118.0, 398.0), 0, (sx, 1.0, 1.0), folder="Stairwell/Stage8")
# ---- apartment door: Door02_Enterance skin on the DvorDoor hinge (leaf stays the collider, hidden), procedural quilt hidden
door = S.find("Door_Apartment", "L_Dvor2007_P")
hinge = [c for c in door.get_components_by_class(unreal.SceneComponent) if c.get_name() == "Hinge"][0]
S.LES.set_current_level_by_name("L_Dvor2007_P")
for a in S.EAS.get_all_level_actors():
    l = a.get_actor_label()
    if lvn(a) == "L_Dvor2007_P" and l.startswith("AptDoor_") and not l.startswith("AptDoorTrim"):
        p = a.get_attach_parent_actor()
        hide(a)
door.modify()
for c in door.get_components_by_class(unreal.StaticMeshComponent):
    if c.get_name() in ("Leaf", "Handle"):
        c.set_editor_property("visible", False); res["hidden"].append("Door_Apartment." + c.get_name())
ls = door.get_editor_property("leaf_size")
skin = S.spawn(res, TAG, "S8_AptDoor_Skin_Door02", "SM_Door02_Enterance", (0, 0, 0), 0, 1, folder="Doors/Apartment")
skin.root_component.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
skin.attach_to_component(hinge, "", unreal.AttachmentRule.KEEP_RELATIVE, unreal.AttachmentRule.KEEP_RELATIVE, unreal.AttachmentRule.KEEP_RELATIVE, False)
wsc = ls.y / 95.7; hsc = ls.z / 203.6
rc = skin.root_component
rc.set_editor_property("relative_location", unreal.Vector(-2.1, 0.9 * wsc, -2.0 * hsc))
rc.set_editor_property("relative_rotation", unreal.Rotator(yaw=90.0))
rc.set_editor_property("relative_scale3d", unreal.Vector(wsc, 1.0, hsc))
res["log"].append("apt skin parent=%s world bounds %s (leaf %s)" % (skin.get_attach_parent_actor().get_actor_label() if skin.get_attach_parent_actor() else None, S.bounds(skin), ls))
S.save()
json.dump(res, open(os.path.join(OUT, "s8_stair.json"), "w"), indent=0, default=str)
unreal.SystemLibrary.quit_editor()

