# -*- coding: utf-8 -*-
"""L_ShopInterior (kit v2): «Шестёрочка» sales floor, free-only.
Built at SHOP_INTERIOR origin (config) as a closed set; the street door of the pavilion will
load/teleport into it in the gameplay phase (GAMEPLAY_PLAN_RU.md). Layout (local, cm):
  x 0..1400 (depth, entrance at x=0), y -700..700; wall shelving on N/S/E walls, two gondolas,
  counter + cash register + cigarette wall on the entrance side, dairy fridge, bread rack.
Products: grocery.py (generated fictional labels or mapped CC0/CC-BY meshes)."""
import unreal
from . import config as C
from . import core as K
from . import materials as M
from . import grocery as G

OX, OY, OZ = C.SHOP_INTERIOR_ORIGIN
DX, DY, H = 1400.0, 1400.0, 330.0

def P(x, y, z):
    return (OX + x, OY + y, OZ + z)

def _shelf_unit(s, stock, rng, name, x, y, yaw, length, levels, keys, mat_frame, mat_board, tags_mi, depth=45.0):
    """Wall/gondola shelving: back panel, uprights, boards; fills boards with products; price strips."""
    import math
    nx, ny = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    tx, ty = -ny, nx
    along_x = abs(tx) > 0.5
    def sz(t_len, n_len, z_len):
        return (t_len, n_len, z_len) if along_x else (n_len, t_len, z_len)
    cx, cy = x + tx * length / 2, y + ty * length / 2
    hgt = 40 + levels * 38 + 20
    K.box(s, name + "_Back", P(cx - nx * (depth + 2), cy - ny * (depth + 2), hgt / 2), sz(length, 4, hgt), mat_frame, folder="Shop/Shelves")
    for k in (0, 1):
        ex, ey = x + tx * length * k, y + ty * length * k
        K.box(s, "%s_Up%d" % (name, k), P(ex - nx * depth / 2, ey - ny * depth / 2, hgt / 2), sz(4, depth, hgt), mat_frame, folder="Shop/Shelves")
    for lv in range(levels):
        z = 20 + lv * 38 + (6 if lv == 0 else 0)
        d = depth + (12 if lv == 0 else 0)
        K.box(s, "%s_Board%d" % (name, lv), P(cx - nx * d / 2, cy - ny * d / 2, z), sz(length, d, 2.5), mat_board, folder="Shop/Shelves")
        K.sign(s, "%s_Price%d" % (name, lv), P(cx + nx * 0.8 - nx * 0, cy + ny * 0.8, z - 3), length, 4.0, yaw, tags_mi, folder="Shop/PriceTags")
        G.fill_row(stock, rng, (OX + x + tx * 3, OY + y + ty * 3), OZ + z + 1.3, length - 6, yaw, keys, depth=d - 4, fill=0.86)

def build(scene=None):
    s = scene or K.Scene("ShopInterior")
    s.clear()
    rng = s.rng
    floor = M.surf_mi("tiles_shop_in", DX, DY)
    wall = M.color_mi("ShopWallPaintGreen", (0.55, 0.62, 0.5), 0.8, wet=0)
    wall_low = M.color_mi("ShopWallTileLow", (0.75, 0.74, 0.7), 0.4, wet=0)
    ceil = M.color_mi("ShopCeilingTiles", (0.8, 0.8, 0.76), 0.9, wet=0)
    frame = M.color_mi("ShelfMetalGrey", (0.6, 0.6, 0.58), 0.45, metal=0.5, wet=0)
    board = M.color_mi("ShelfBoardWhite", (0.82, 0.82, 0.8), 0.5, wet=0)
    counter = M.color_mi("CounterLaminate", (0.45, 0.32, 0.2), 0.5, wet=0)
    fridge = M.color_mi("FridgeWhite", (0.86, 0.86, 0.84), 0.35, wet=0)
    glass = M.glass_mi("FridgeGlass", tint=(0.6, 0.7, 0.72), opacity=0.12)
    tags = M.sign_mi("T_Shop_PriceTags", rough=0.5, wet=0)
    lamp = M.color_mi("FluoLamp", (1.0, 0.98, 0.92), 0.5, wet=0, self_illum=6.0)
    # shell (thick boxes for Lumen)
    T = 20.0
    K.box(s, "Floor", P(DX / 2, 0, -5), (DX + 2 * T, DY + 2 * T, 10), floor, folder="Shop/Shell")
    K.box(s, "Ceiling", P(DX / 2, 0, H + 5), (DX + 2 * T, DY + 2 * T, 10), ceil, folder="Shop/Shell")
    K.box(s, "Wall_Back", P(DX + T / 2, 0, H / 2), (T, DY, H), wall, folder="Shop/Shell")
    K.box(s, "Wall_N", P(DX / 2, DY / 2 + T / 2, H / 2), (DX, T, H), wall, folder="Shop/Shell")
    K.box(s, "Wall_S", P(DX / 2, -DY / 2 - T / 2, H / 2), (DX, T, H), wall, folder="Shop/Shell")
    K.box(s, "Wall_Front_A", P(-T / 2, -DY / 4 - 90, H / 2), (T, DY / 2 - 180, H), wall, folder="Shop/Shell")
    K.box(s, "Wall_Front_B", P(-T / 2, DY / 4 + 90, H / 2), (T, DY / 2 - 180, H), wall, folder="Shop/Shell")
    K.box(s, "Wall_Front_Door", P(-T / 2, 0, (240 + H) / 2), (T, 360, H - 240), wall, folder="Shop/Shell")
    K.box(s, "Door_Closed", P(-T / 2, 0, 120), (6, 360, 240), M.glass_mi("ShopDoorIn", (0.4, 0.42, 0.42), 0.4), folder="Shop/Shell")
    for nm, (cy, ln) in {"N": (DY / 2 - 3, DX), "S": (-DY / 2 + 3, DX)}.items():
        K.box(s, "WallTile_" + nm, P(DX / 2, cy, 60), (ln, 4, 120), wall_low, folder="Shop/Shell")
    K.sign(s, "WallSigns", P(DX - 2, 0, H - 45), 900, 160, 180.0, M.sign_mi("T_Shop_WallSigns", self_illum=0.3, wet=0), folder="Shop/Shell")
    stock = G.Stock(s, "ShopGroc")
    # wall shelving: back wall (faces -X), side walls (face inwards)
    cat = G.CATEGORY
    _shelf_unit(s, stock, rng, "Shelf_Back", DX - 50, 600, 180, 1200, 5, cat["dry"] + cat["cans"], frame, board, tags)
    _shelf_unit(s, stock, rng, "Shelf_N", 450, DY / 2 - 50, -90, 850, 5, cat["drinks"], frame, board, tags)
    _shelf_unit(s, stock, rng, "Shelf_S", 1300, -DY / 2 + 50, 90, 850, 5, cat["snacks"] + cat["dry"], frame, board, tags)
    # two gondolas (double sided)
    for g, gy in enumerate((-170, 230)):
        # side A faces -Y (front at gy-44), side B faces +Y (front at gy+44); backs meet at gy
        _shelf_unit(s, stock, rng, "Gond%d_A" % g, 450, gy - 44, -90, 700, 4, cat["cans"] + cat["dry"], frame, board, tags, depth=40)
        _shelf_unit(s, stock, rng, "Gond%d_B" % g, 1150, gy + 44, 90, 700, 4, cat["snacks"] + cat["drinks"], frame, board, tags, depth=40)
    # dairy fridge (open front with glass doors) along the north wall near the entrance
    fx, fy = 120, DY / 2 - 60
    K.box(s, "Fridge_Body", P(fx + 150, fy, 100), (300, 80, 200), fridge, folder="Shop/Fridge")
    K.box(s, "Fridge_Glass", P(fx + 150, fy - 41, 100), (296, 2, 180), glass, folder="Shop/Fridge")
    K.light(s, "LGT_Fridge", unreal.RectLight, P(fx + 150, fy - 20, 195), K.R(pitch=-90), intensity=8, temperature=6000, attenuation=200, folder="Shop/Fridge")
    for lv in range(4):
        K.box(s, "Fridge_Board%d" % lv, P(fx + 150, fy, 23 + lv * 42), (290, 74, 2), board, folder="Shop/Fridge")
        G.fill_row(stock, rng, (OX + fx + 5, OY + fy - 38), OZ + 25 + lv * 42, 290, -90, cat["dairy"] + cat["frozen"], depth=60, fill=0.8)
    # bread rack (wooden, slanted boards) by the counter
    wood = M.color_mi("BreadRackWood", (0.4, 0.26, 0.14), 0.7, wet=0)
    bx, by = 40, -DY / 2 + 70
    for lv in range(4):
        K.box(s, "BreadRack_Board%d" % lv, P(bx + 150, by, 40 + lv * 35), (300, 70, 3), wood, K.R(roll=-8), folder="Shop/Bread")
        G.fill_row(stock, rng, (OX + bx + 300, OY + by + 30), OZ + 42 + lv * 35, 300, 90, cat["bread"], depth=60, fill=0.75)
    # counter + register + cigarette wall (behind the cashier)
    K.box(s, "Counter", P(260, 360, 50), (90, 360, 100), counter, folder="Shop/Counter")
    reg = K.spawn_logical(s, "shop.cash_register", "CashRegister", P(260, 300, 100), 180, folder="Shop/Counter")
    if reg is None:
        K.box(s, "CashRegister", P(260, 300, 115), (35, 40, 30), M.color_mi("RegisterBeige", (0.6, 0.57, 0.5), 0.5, wet=0), folder="Shop/Counter")
    cig = G.Stock(s, "ShopCig")
    for lv in range(6):
        K.box(s, "CigWall_Board%d" % lv, P(398, 365, 109 + lv * 16), (10, 340, 1.5), board, folder="Shop/Counter")
        G.fill_row(cig, rng, (OX + 395, OY + 530), OZ + 110 + lv * 16, 330, 180, cat["tobacco"], depth=8, fill=0.95)
    K.box(s, "CigWall_Back", P(405, 365, 160), (6, 340, 110), frame, folder="Shop/Counter")
    # fluorescent ceiling fixtures + lights (cool-white, slightly greenish = 2007 shop)
    for i in range(3):
        for j in range(3):
            lx, ly = 250 + i * 450, -450 + j * 450
            K.box(s, "Fluo_%d%d" % (i, j), P(lx, ly, H - 4), (120, 30, 6), lamp, folder="Shop/Lights", collision=False)
            K.light(s, "LGT_Fluo_%d%d" % (i, j), unreal.RectLight, P(lx, ly, H - 8), K.R(pitch=-90), intensity=25, temperature=4600,
                    attenuation=900, folder="Shop/Lights")
    # queue / cashier smart-object points (gameplay)
    for i in range(4):
        tp = K.actor_sub().spawn_actor_from_class(unreal.TargetPoint, K.V(*P(200, 120 - i * 70, 10)), K.R(yaw=90))
        if tp is not None:
            tp.tags = [unreal.Name("QUEUE_SLOT_IN"), unreal.Name("QUEUE_%d" % i)]
            s.finish_actor(tp, "SO_QueueIn_%d" % i, "SmartObjects")
    stock.flush(); cig.flush("Shop/Cigarettes")
    K.log("ShopInterior: %d actors" % s.count)
    return s
