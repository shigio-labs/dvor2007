# -*- coding: utf-8 -*-
"""Shop «Шестёрочка» exterior (ref3_shop.jpg) + bus stop with PAZ 52 (ref4_busstop_hand.jpg).
Lives in L_Courtyard (same streaming cell as the street)."""
import unreal
from . import config as C
from . import core as K
from . import materials as M
from . import props as PR

def build_shop(s):
    sh = C.SHOP
    xf, cy, W, Dp, H = sh["x_face"], sh["cy"], sh["width"], sh["depth"], sh["height"]
    cx = xf - Dp / 2
    real = K.spawn_logical(s, "building.shop_pavilion", "Shop_Pavilion", (cx, cy, 0), 0, folder="Shop")
    tiles = M.surf_mi("tiles_shop", W, H)
    trim = M.color_mi("ShopTrim", (0.5, 0.48, 0.44), 0.7)
    frame = M.color_mi("ShopDoorFrame", (0.55, 0.55, 0.52), 0.4, metal=0.6)
    glass = M.glass_mi("ShopWindow", tint=(0.35, 0.38, 0.38), opacity=0.25)
    interior = M.sign_mi("T_ShopWindow_Interior", self_illum=1.2, rough=0.9, wet=0)
    if real is None:
        door_y0, door_y1 = cy - 330, cy + 30
        win_y0, win_y1 = cy + 160, cy + 640
        # facade split around door + vitrine (thick boxes, tiled)
        for nm, (y0, y1, z0, z1) in {"A": (cy - W / 2, door_y0, 0, H), "B": (door_y1, win_y0, 0, H), "C": (win_y1, cy + W / 2, 0, H),
                                     "DoorTop": (door_y0, door_y1, 240, H), "WinBot": (win_y0, win_y1, 0, 90), "WinTop": (win_y0, win_y1, 300, H)}.items():
            K.box(s, "Shop_Facade_" + nm, (xf - 10, (y0 + y1) / 2, (z0 + z1) / 2), (20, y1 - y0, z1 - z0), tiles, folder="Shop")
        K.box(s, "Shop_Body", (cx - 10, cy, H / 2), (Dp - 20, W, H), tiles, folder="Shop")   # closed volume behind (interior map later)
        K.box(s, "Shop_Roof", (cx, cy, H + 15), (Dp + 30, W + 30, 30), trim, folder="Shop")
        K.box(s, "Shop_SignBox", (xf + 25, cy + 80, H + 10), (40, W * 0.82, 210), M.color_mi("SignBox", (0.25, 0.25, 0.25), 0.5, metal=0.4), folder="Shop")
        # glazed double door
        for k, y in enumerate((door_y0 + 90, door_y1 - 90)):
            K.box(s, "Shop_DoorFrame%d" % k, (xf + 2, y, 120), (8, 175, 240), frame, folder="Shop")
            K.box(s, "Shop_DoorGlass%d" % k, (xf + 6, y, 135), (2, 140, 180), glass, folder="Shop")
        K.sign(s, "Shop_DoorInterior", (xf - 30, (door_y0 + door_y1) / 2, 130), door_y1 - door_y0, 220, 0.0, interior, folder="Shop")
        # vitrine
        K.box(s, "Shop_VitrineFrame", (xf + 1, (win_y0 + win_y1) / 2, 195), (6, win_y1 - win_y0, 210), frame, folder="Shop")
        K.box(s, "Shop_VitrineGlass", (xf + 5, (win_y0 + win_y1) / 2, 195), (2, win_y1 - win_y0 - 12, 196), glass, folder="Shop")
        K.sign(s, "Shop_VitrineInterior", (xf - 40, (win_y0 + win_y1) / 2, 195), win_y1 - win_y0, 210, 0.0, interior, folder="Shop")
    # signs (always generated textures; real pavilion meshes get them too)
    K.sign(s, "Sign_Shesterochka", (xf + 46, cy + 80, H + 10), W * 0.8, W * 0.2, 0.0, M.sign_mi("T_Sign_Shesterochka", self_illum=0.15), folder="Shop")
    K.sign(s, "Poster_HlebMoloko", (xf + 2, cy - 560, 190), 125, 156, 0.0, M.sign_mi("T_Poster_HlebMolokoBakaleya"), folder="Shop")
    K.sign(s, "Poster_Akciya", (xf + 2, cy + 720, 180), 110, 165, 0.0, M.sign_mi("T_Poster_Akciya"), folder="Shop")
    K.sign(s, "Sign_Schedule", (xf + 7, cy - 150, 165), 58, 44, 0.0, M.sign_mi("T_Sign_Schedule_8_22"), folder="Shop")
    # warm light spilling from the shop + entrance lamp
    K.light(s, "LGT_Shop_Interior", unreal.RectLight, (xf - 120, cy + 200, 250), K.R(yaw=0), intensity=40, temperature=3400,
            attenuation=1500, folder="Shop")
    K.light(s, "LGT_Shop_Entrance", unreal.PointLight, (xf + 60, cy - 150, 300), intensity=900, temperature=3000, attenuation=900, folder="Shop")
    # props: bins, crates, ATM-like box (ref3)
    for i, (dy, rgb) in enumerate([(-470, (0.35, 0.36, 0.38)), (900, (0.15, 0.25, 0.45))]):
        a = K.spawn_logical(s, "prop.trash_bin", "Shop_Bin%d" % i, (xf + 60, cy + dy, 0), 0, folder="ShopProps")
        if a is None:
            K.box(s, "Shop_Bin%d" % i, (xf + 60, cy + dy, 50), (60, 60, 100), M.color_mi("BinMetal%d" % i, rgb, 0.5, metal=0.5), folder="ShopProps")
    K.box(s, "Shop_Crates", (xf + 70, cy + 790, 35), (70, 90, 70), M.color_mi("CrateWood", (0.3, 0.2, 0.12), 0.8), folder="ShopProps")
    K.box(s, "Shop_Kiosk_Machine", (xf + 50, cy - 600, 70), (45, 60, 140), M.color_mi("MachineGrey", (0.45, 0.45, 0.45), 0.5, metal=0.4), folder="ShopProps")
    # entry/queue points for gameplay
    for i in range(4):
        tp = K.actor_sub().spawn_actor_from_class(unreal.TargetPoint, K.V(xf - 300 - i * 70, cy + 250, 10), K.R(yaw=0))
        if tp is not None:
            tp.tags = [unreal.Name("QUEUE_SLOT"), unreal.Name("QUEUE_%d" % i)]
            s.finish_actor(tp, "SO_Queue_%d" % i, "SmartObjects")

def build_street_bits(s):
    # «ул. Космонавтов» street name plate on a pole (ref3 left)
    pole = M.color_mi("SignPole", (0.2, 0.2, 0.2), 0.5, metal=0.5)
    px, py = C.STREET_X - C.STREET_W / 2 - 80, 1400
    K.cyl(s, "StreetSign_Pole", (px, py, 170), 7, 340, pole, folder="Street")
    K.sign(s, "StreetSign_Kosmonavtov", (px + 5, py, 300), 130, 32, 0.0, M.sign_mi("T_Sign_UlKosmonavtov"), folder="Street", backing=pole)
    # graffiti concrete fence (ref3 behind the cars)
    fence = M.mi("FenceGraffiti", scalars={"RoughMin": 0.6, "RoughMax": 0.9, "WetResponse": 0.6},
                 vectors={"Tiling": (1, 1, 0, 0)}, textures={"BaseTex": "T_Fence_Graffiti"})
    for i in range(10):
        y = 1700 + i * 1000
        K.box(s, "GraffitiFence_%02d" % i, (-10200, y, 110), (18, 1000, 220), fence, folder="Street")
    # cars parked by the shop (beige 2107 + brown 2105)
    PR.car(s, "Car_Shop_Beige", -8900, 2600, 90, "car.vaz2107", (0.72, 0.68, 0.56), "T_Plate_Car_B")
    PR.car(s, "Car_Shop_Brown", -9600, 4300, 75, "car.vaz2105", (0.22, 0.14, 0.1), "T_Plate_Car_C")
    r = s.rng
    for i, (x, y) in enumerate([(-9900, -1500), (-10500, 1200), (-8700, 6000), (-9800, 8000), (-8800, -3500)]):
        PR.tree(s, "BareTree_%d" % i, x, y, "tree.bare", rng=r)

def build_bus_stop(s):
    b = C.BUSSTOP
    x, y, L, Dp, H = b["x"], b["y"], b["length"], b["depth"], b["height"]
    real = K.spawn_logical(s, "prop.bus_shelter_ussr", "BusShelter", (x, y, 0), 180, folder="BusStop")
    steel = M.color_mi("ShelterSteel", (0.12, 0.13, 0.14), 0.5, metal=0.6)
    if real is None:
        for i, dy in enumerate((-L / 2, L / 2)):
            for j, dx in enumerate((-Dp / 2, Dp / 2)):
                K.box(s, "Shelter_Post%d%d" % (i, j), (x + dx, y + dy, H / 2), (8, 8, H), steel, folder="BusStop")
        K.box(s, "Shelter_Roof", (x - 15, y, H + 6), (Dp + 60, L + 40, 10), steel, K.R(roll=0, pitch=-4), folder="BusStop")
        K.box(s, "Shelter_Back", (x + Dp / 2, y, H / 2 + 20), (4, L, H - 60), M.glass_mi("ShelterPanel", (0.4, 0.42, 0.42), 0.3), folder="BusStop")
        K.box(s, "Shelter_Side", (x, y + L / 2, H / 2 + 20), (Dp, 4, H - 60), M.glass_mi("ShelterPanel", (0.4, 0.42, 0.42), 0.3), folder="BusStop")
        K.box(s, "Shelter_Bench", (x + Dp / 2 - 30, y, 45), (35, L - 40, 6), M.color_mi("BenchWood", (0.22, 0.16, 0.1), 0.6), folder="BusStop")
    # ПАМЯТКА ПАССАЖИРА under the roof front, timetable + bus-stop sign on the pole (ref4 right)
    K.sign(s, "BusStop_Pamyatka", (x - Dp / 2 + 20, y - L / 2 + 6, H - 35), 120, 80, 90.0, M.sign_mi("T_Sign_PamyatkaPassazhira"), folder="BusStop")
    pole = M.color_mi("SignPole", (0.2, 0.2, 0.2), 0.5, metal=0.5)
    px, py = x - Dp / 2 - 40, y - L / 2 - 60
    K.cyl(s, "BusStop_SignPole", (px, py, 160), 7, 320, pole, folder="BusStop")
    K.sign(s, "BusStop_Sign", (px, py + 5, 270), 60, 90, 90.0, M.sign_mi("T_Sign_BusStop"), folder="BusStop", backing=pole)
    K.sign(s, "BusStop_Raspisanie", (px, py + 5, 175), 55, 70, 90.0, M.sign_mi("T_Sign_Raspisanie"), folder="BusStop", backing=pole)
    # PAZ 52 approaching in the far lane (heading +Y towards the camera of ref4)
    PR.paz_bus(s, "PAZ_52", C.BUS_LANE_X, y - 2600, 90)
    sp = K.actor_sub().spawn_actor_from_class(unreal.TargetPoint, K.V(C.STREET_X + 350, y, 30), K.R(yaw=-90))
    if sp is not None:
        sp.tags = [unreal.Name("BUS_STOP_POINT")]
        s.finish_actor(sp, "BUS_StopPoint", "Traffic")

def build(scene=None):
    s = scene or K.Scene("ShopExterior")
    s.clear()
    build_shop(s)
    build_street_bits(s)
    build_bus_stop(s)
    K.log("ShopExterior+BusStop: %d actors" % s.count)
    return s
