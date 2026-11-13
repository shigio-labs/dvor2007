# -*- coding: utf-8 -*-
"""L_Flat: the player's room, October 2007 evening (composition of ref1_room.jpg).
Room is placed at the real world position inside Block_A (3rd floor), so its window looks at
the actual courtyard when L_Flat + L_Courtyard are streamed together in L_Dvor2007_P.
Local frame: x in [-W/2, W/2] (+x = LEFT when facing the window), y in [0, D] (window wall at y=D), z up."""
import unreal
from . import config as C
from . import core as K
from . import materials as M

W, D, H = C.FLAT_W, C.FLAT_D, C.FLAT_H
OX, OY, OZ = C.FLAT_ORIGIN
WALL_T = 16.0

def P(x, y, z):
    return (OX + x, OY + y, OZ + z)

def build(scene=None):
    s = scene or K.Scene("Flat")
    s.clear()
    wall = M.mi("Flat_Wallpaper", scalars={"WetResponse": 0, "RoughMin": 0.8, "RoughMax": 0.95},
                vectors={"Tiling": (2.0, 1.4, 0, 0)}, textures={"BaseTex": "T_Wallpaper_Floral"})
    wall_short = M.mi("Flat_WallpaperShort", scalars={"WetResponse": 0, "RoughMin": 0.8, "RoughMax": 0.95},
                      vectors={"Tiling": (1.0, 1.4, 0, 0)}, textures={"BaseTex": "T_Wallpaper_Floral"})
    floor = M.mi("Flat_Parquet", scalars={"WetResponse": 0, "RoughMin": 0.35, "RoughMax": 0.6},
                 vectors={"Tiling": (3, 3, 0, 0)}, textures={"BaseTex": "T_Floor_Parquet"})
    ceil = M.color_mi("FlatCeiling", (0.78, 0.76, 0.7), 0.9, wet=0)
    white_paint = M.color_mi("WindowFrameWhite", (0.82, 0.82, 0.78), 0.45, wet=0)
    wood = M.color_mi("DeskWood", (0.26, 0.14, 0.07), 0.42, wet=0)
    beige = M.color_mi("PlasticBeige", (0.62, 0.58, 0.48), 0.5, wet=0)
    dark_plastic = M.color_mi("PlasticDark", (0.03, 0.03, 0.035), 0.4, wet=0)
    metal_black = M.color_mi("LampBlack", (0.02, 0.02, 0.02), 0.3, metal=0.6, wet=0)
    radiator = M.color_mi("RadiatorPaint", (0.75, 0.74, 0.7), 0.4, wet=0)
    chair = M.color_mi("ChairFabricNavy", (0.04, 0.05, 0.1), 0.85, wet=0)
    books = [M.color_mi("Book%d" % i, c, 0.7, wet=0) for i, c in enumerate([(0.08, 0.12, 0.25), (0.25, 0.06, 0.05), (0.1, 0.18, 0.1), (0.35, 0.28, 0.18)])]
    pot = M.color_mi("ClayPot", (0.35, 0.18, 0.1), 0.8, wet=0)
    plant = M.color_mi("PlantGreen", (0.12, 0.2, 0.05), 0.7, wet=0)
    curtain = M.mi("Flat_Curtain", scalars={"WetResponse": 0, "RoughMin": 0.9, "RoughMax": 1.0},
                   vectors={"Tiling": (1, 2.4, 0, 0)}, textures={"BaseTex": "T_Curtain_Floral"})
    screen = M.sign_mi("T_Screen_Desktop2007", self_illum=2.5, rough=0.15, wet=0)
    calendar = M.sign_mi("T_Calendar_2007_Oct", wet=0, rough=0.7)
    poster = M.sign_mi("T_Poster_Band_Polyus", wet=0, rough=0.75)
    glass = M.glass_mi("FlatWindow", opacity=0.08)

    # ---- shell (walls are boxes so Lumen gets thick, closed geometry)
    win_x0, win_x1 = -W / 2 + 30.0, W / 2 - 150.0
    sill_z, top_z = 85.0, 235.0
    K.box(s, "Floor", P(0, D / 2, -5), (W + 2 * WALL_T, D + 2 * WALL_T, 10), floor, folder="Shell")
    K.box(s, "Ceiling", P(0, D / 2, H + 5), (W + 2 * WALL_T, D + 2 * WALL_T, 10), ceil, folder="Shell")
    K.box(s, "Wall_Left_Calendar", P(W / 2 + WALL_T / 2, D / 2, H / 2), (WALL_T, D, H), wall_short, folder="Shell")
    K.box(s, "Wall_Right", P(-W / 2 - WALL_T / 2, D / 2, H / 2), (WALL_T, D, H), wall_short, folder="Shell")
    K.box(s, "Wall_Back_Door", P(0, -WALL_T / 2, H / 2), (W, WALL_T, H), wall, folder="Shell")
    # window wall split around the opening (exterior side is the facade)
    Y = D + WALL_T / 2
    K.box(s, "WinWall_Left", P((win_x1 + W / 2) / 2, Y, H / 2), (W / 2 - win_x1, WALL_T, H), wall_short, folder="Shell")
    K.box(s, "WinWall_Right", P((win_x0 - W / 2) / 2, Y, H / 2), (win_x0 + W / 2, WALL_T, H), wall_short, folder="Shell")
    K.box(s, "WinWall_Below", P((win_x0 + win_x1) / 2, Y, sill_z / 2), (win_x1 - win_x0, WALL_T, sill_z), wall_short, folder="Shell")
    K.box(s, "WinWall_Above", P((win_x0 + win_x1) / 2, Y, (top_z + H) / 2), (win_x1 - win_x0, WALL_T, H - top_z), wall_short, folder="Shell")
    # window: white frame, two sashes, sill, glass
    cx = (win_x0 + win_x1) / 2; ww = win_x1 - win_x0; wh = top_z - sill_z
    for nm, (x, z, sx, sz) in {"Top": (cx, top_z - 4, ww, 8), "Bottom": (cx, sill_z + 4, ww, 8),
                               "L": (win_x1 - 4, (sill_z + top_z) / 2, 8, wh), "R": (win_x0 + 4, (sill_z + top_z) / 2, 8, wh),
                               "Mid": (cx, (sill_z + top_z) / 2, 7, wh)}.items():
        K.box(s, "WinFrame_" + nm, P(x, D + 4, z), (sx, 12, sz), white_paint, folder="Window")
    K.box(s, "WinHandle", P(cx + 12, D - 3, (sill_z + top_z) / 2 + 10), (2, 3, 12), white_paint, folder="Window")
    K.plane(s, "WinGlass", P(cx, D + 5, (sill_z + top_z) / 2), (ww - 10, wh - 10), glass, K.R(pitch=-90, yaw=-90), folder="Window",
            cast_shadow=False, collision=False)
    K.box(s, "WindowSill", P(cx, D - 14, sill_z - 2), (ww + 20, 30, 4), white_paint, folder="Window")
    # radiator under window (fins)
    for i in range(12):
        K.box(s, "Radiator_Fin_%02d" % i, P(win_x0 + 40 + i * 9.5, D - 12, 45), (7, 9, 58), radiator, folder="Window")
    # curtains (floral, both sides)
    K.box(s, "Curtain_L", P(win_x1 + 22, D - 22, (top_z + 20) / 2 + 10), (40, 6, top_z + 15), curtain, folder="Window")
    K.box(s, "Curtain_R", P(win_x0 - 6, D - 22, (top_z + 20) / 2 + 10), (36, 6, top_z + 15), curtain, folder="Window")
    K.cyl(s, "CurtainRod", P(cx, D - 22, top_z + 22), 2.5, ww + 120, white_paint, K.R(roll=90.0, yaw=90.0), folder="Window")
    # plant on the sill (right side)
    K.cyl(s, "Plant_Pot", P(win_x0 + 25, D - 16, sill_z + 9), 18, 18, pot, folder="Window")
    for i, (dx, dz, sz) in enumerate([(0, 30, 26), (-6, 42, 18), (7, 40, 16)]):
        K.sphere(s, "Plant_Leaves_%d" % i, P(win_x0 + 25 + dx, D - 16, sill_z + dz), (sz, sz, sz * 0.8), plant, folder="Window")

    # ---- desk along the window wall, extending to the left (calendar) wall
    desk_x0, desk_x1 = -30.0, W / 2 - 2
    dcx = (desk_x0 + desk_x1) / 2; dw = desk_x1 - desk_x0
    desk_y = D - 45.0
    K.box(s, "Desk_Top", P(dcx, desk_y, 74), (dw, 80, 4), wood, folder="Desk")
    K.box(s, "Desk_Pedestal", P(desk_x1 - 25, desk_y, 36), (48, 76, 72), wood, folder="Desk")
    K.box(s, "Desk_LegL", P(desk_x0 + 4, desk_y, 36), (4, 76, 72), wood, folder="Desk")
    # CRT monitor (beige), facing the chair (-Y), turned slightly to the right
    mon = (dcx + 25, desk_y + 5, 76)
    K.box(s, "CRT_Body", (P(*mon)[0], P(*mon)[1] + 10, P(*mon)[2] + 20), (40, 38, 34), beige, K.R(yaw=-8), folder="Desk")
    K.box(s, "CRT_Front", (P(*mon)[0], P(*mon)[1] - 12, P(*mon)[2] + 21), (44, 8, 38), beige, K.R(yaw=-8), folder="Desk")
    K.sign(s, "CRT_Screen", (P(*mon)[0] + 0.5, P(*mon)[1] - 16.4, P(*mon)[2] + 22), 33, 25, -98.0, screen, folder="Desk")
    K.box(s, "CRT_Base", (P(*mon)[0], P(*mon)[1], P(*mon)[2] + 1.5), (26, 22, 3), beige, folder="Desk")
    K.box(s, "PC_Tower", P(dcx - 30, desk_y + 10, 96), (19, 42, 40), beige, folder="Desk")
    K.box(s, "Keyboard", P(dcx + 20, desk_y - 22, 77), (46, 16, 3), beige, K.R(yaw=-6), folder="Desk")
    K.box(s, "MousePad", P(dcx - 25, desk_y - 22, 76.3), (22, 19, 0.6), M.color_mi("MousePad", (0.12, 0.2, 0.18), 0.9, wet=0), folder="Desk")
    K.sphere(s, "Mouse", P(dcx - 25, desk_y - 22, 77.5), (6, 10, 3.5), beige, folder="Desk")
    K.cyl(s, "PencilCup", P(dcx - 48, desk_y + 18, 82), 8, 11, M.color_mi("CupGrey", (0.3, 0.3, 0.32), 0.5, metal=0.5, wet=0), folder="Desk")
    for i in range(3):
        K.box(s, "Books_Stack_%d" % i, P(dcx - 70, desk_y - 5, 77.5 + i * 3.6), (24 - i, 17, 3.4), books[i], K.R(yaw=4 * i), folder="Desk")
    for i in range(4):
        K.box(s, "Books_Left_%d" % i, P(desk_x1 - 30, desk_y - 30, 77.5 + i * 4), (26, 19, 3.8), books[(i + 1) % 4], K.R(yaw=-5 + 3 * i), folder="Desk")
    # desk lamp (black) on the left with warm key light (ref1: main light source)
    lamp_base = P(desk_x1 - 45, desk_y + 15, 76)
    K.cyl(s, "Lamp_Base", (lamp_base[0], lamp_base[1], lamp_base[2] + 1.5), 14, 3, metal_black, folder="Lamp")
    K.cyl(s, "Lamp_Arm1", (lamp_base[0], lamp_base[1] - 2, lamp_base[2] + 22), 1.5, 42, metal_black, K.R(pitch=-12), folder="Lamp")
    K.cyl(s, "Lamp_Arm2", (lamp_base[0] - 10, lamp_base[1] - 6, lamp_base[2] + 46), 1.5, 30, metal_black, K.R(pitch=60, yaw=200), folder="Lamp")
    shade = (lamp_base[0] - 22, lamp_base[1] - 10, lamp_base[2] + 50)
    K.cone(s, "Lamp_Shade", shade, 20, 16, metal_black, K.R(pitch=-150, yaw=200), folder="Lamp")
    K.light(s, "LGT_DeskLamp_Spot", unreal.SpotLight, (shade[0], shade[1], shade[2] - 4), K.R(pitch=-70, yaw=200),
            intensity=1200.0, temperature=2700, attenuation=600, source_radius=3.0, inner=25, outer=60, volumetric=0.6, folder="Lamp")
    K.light(s, "LGT_DeskLamp_Bounce", unreal.PointLight, (shade[0], shade[1], shade[2] + 4), intensity=60.0, temperature=2800,
            attenuation=350, source_radius=5.0, folder="Lamp")
    K.light(s, "LGT_CRT_Glow", unreal.RectLight, P(*mon)[0:2] + (P(*mon)[2] + 22,), K.R(yaw=-98), intensity=4.0,
            color=(0.6, 0.75, 1.0), attenuation=250, cast_shadows=False, folder="Lamp")
    # wall decor
    K.sign(s, "Calendar_2007", P(W / 2 - 0.5, 140, 185), 46, 62, 180.0, calendar, folder="Decor")
    K.sign(s, "Poster_Band", P(W / 2 - 0.5, 260, 150), 42, 58, 180.0, poster, folder="Decor")
    # office chair (seat facing desk), slightly right of the camera
    ch = P(dcx + 10, desk_y - 85, 0)
    K.cyl(s, "Chair_Base", (ch[0], ch[1], ch[2] + 6), 55, 4, dark_plastic, folder="Chair")
    K.cyl(s, "Chair_Post", (ch[0], ch[1], ch[2] + 25), 6, 36, metal_black, folder="Chair")
    K.box(s, "Chair_Seat", (ch[0], ch[1], ch[2] + 47), (48, 46, 9), chair, folder="Chair")
    K.box(s, "Chair_Back", (ch[0], ch[1] - 24, ch[2] + 80), (46, 8, 56), chair, K.R(roll=0, pitch=0, yaw=0), folder="Chair")
    # interactables (gameplay hooks): cigarettes + money on the desk
    K.box(s, "INT_Cigarettes", P(dcx - 50, desk_y - 25, 77.5), (5.5, 2.2, 8.5), M.color_mi("CigPack", (0.6, 0.1, 0.08), 0.4, wet=0), K.R(pitch=90, yaw=20), folder="Interact")
    K.box(s, "INT_Money", P(dcx - 62, desk_y - 18, 76.2), (15, 7, 0.4), M.color_mi("Banknote", (0.55, 0.5, 0.35), 0.8, wet=0), K.R(yaw=-15), folder="Interact")
    K.light(s, "LGT_Ceiling_Off", unreal.PointLight, P(0, D / 2, H - 20), intensity=0.0, temperature=3000, attenuation=600, folder="Lamp")
    K.log("Flat: %d actors" % s.count)
    return s
