# -*- coding: utf-8 -*-
"""World layout & constants (centimetres, UE axes: X forward/north, Y right/east, Z up)."""

ROOT = "/Game/Dvor2007"
DIRS = ["Maps", "Blueprints", "Blueprints/NPC", "Blueprints/Vehicles", "Blueprints/Interact",
        "Materials", "Materials/Master", "Materials/Instances", "Meshes", "Meshes/Placeholders",
        "Textures", "Textures/Generated", "Textures/CC0", "Characters", "Vehicles", "Audio", "UI",
        "PCG", "Data", "Cinematics"]

MAP_PERSISTENT = ROOT + "/Maps/L_Dvor2007_P"
MAP_COURTYARD = ROOT + "/Maps/L_Courtyard"      # courtyard + street + shop exterior + bus stop
MAP_FLAT = ROOT + "/Maps/L_Flat"                # player's flat interior (same world coordinates)
MAP_SHOP = ROOT + "/Maps/L_ShopInterior"        # later (gameplay phase)
MAP_LIGHTING = ROOT + "/Maps/L_Lighting"        # sky, sun, fog, post - separate so presets swap cleanly

TEX_GEN = ROOT + "/Textures/Generated"
TEX_CC0 = ROOT + "/Textures/CC0"
MAT_MASTER = ROOT + "/Materials/Master"
MAT_INST = ROOT + "/Materials/Instances"
MPC_PATH = ROOT + "/Materials/Master/MPC_Dvor_Weather"

# ---------------- basic shapes (placeholders)
CUBE = "/Engine/BasicShapes/Cube.Cube"          # 100x100x100, pivot centre
PLANE = "/Engine/BasicShapes/Plane.Plane"       # 100x100, normal +Z
CYL = "/Engine/BasicShapes/Cylinder.Cylinder"   # d=100, h=100, pivot centre
SPHERE = "/Engine/BasicShapes/Sphere.Sphere"    # d=100
CONE = "/Engine/BasicShapes/Cone.Cone"          # d=100, h=100

# ---------------- panel building dimensions
FLOOR_H = 280.0
PLINTH_H = 120.0
FLOORS = 9
BAY_W = 360.0
BLOCK_DEPTH = 1200.0
PARAPET = 80.0
BLOCK_H = PLINTH_H + FLOORS * FLOOR_H + PARAPET   # 2720

# series (kit v2): 1-515/9 | P-44 | 1-464 -> panel_blocks.SERIES (procedural free facades)
# Panel blocks: name, centre(x,y), length, axis('X' long side along X | 'Y'), facade texture, courtyard face sign
BLOCKS = [
    # U-shape around the courtyard
    dict(name="Block_A_West", series="1-515/9", cx=1000.0, cy=-5100.0, length=12000.0, axis="X", tex="T_Facade_Panel_A", floors=9, entrances=[-3500, -500, 2500, 5500]),
    dict(name="Block_B_North", series="1-515/9", cx=9500.0, cy=1000.0, length=10000.0, axis="Y", tex="T_Facade_Panel_B", floors=9, entrances=[-3000, 0, 3000]),
    dict(name="Block_C_East", series="1-464", cx=3500.0, cy=7500.0, length=9000.0, axis="X", tex="T_Facade_Panel_C", floors=9, entrances=[-2000, 1500]),
    # background silhouettes
    dict(name="Block_Far_1", series="1-515/9", cx=16000.0, cy=-2000.0, length=8000.0, axis="Y", tex="T_Facade_Panel_B", floors=9, entrances=[]),
    dict(name="Block_Far_2", series="P-44", cx=6000.0, cy=15000.0, length=7000.0, axis="X", tex="T_Facade_Panel_A", floors=12, entrances=[]),
    dict(name="Block_Far_3", series="1-464", cx=17000.0, cy=9000.0, length=6000.0, axis="X", tex="T_Facade_Panel_C", floors=9, entrances=[]),
    # 16-storey point tower behind the shop (ref3)
    dict(name="Tower_BehindShop", series="P-44", cx=-13000.0, cy=-500.0, length=2400.0, axis="X", tex="T_Facade_Panel_C", floors=16, entrances=[], depth=1800.0),
    dict(name="Block_Street_S", series="1-515/9", cx=-12500.0, cy=-9000.0, length=9000.0, axis="Y", tex="T_Facade_Panel_A", floors=9, entrances=[]),
]

# Player's flat: Block_A, 3rd floor (index 2), window on the courtyard facade (+Y side, y = -4500)
FLAT_W = 380.0      # along X (local X: + is LEFT when looking at the window)
FLAT_D = 420.0      # along Y (window wall at local Y = FLAT_D)
FLAT_H = 265.0
FLAT_FLOOR_INDEX = 2
FLAT_ORIGIN = (600.0, -4500.0 - FLAT_D, PLINTH_H + FLAT_FLOOR_INDEX * FLOOR_H)  # world of local (0,0,0)=centre-x of back wall, floor
# local x in [-FLAT_W/2, FLAT_W/2]; y in [0, FLAT_D]; z in [0, FLAT_H]

# Courtyard ground + driveways
GROUND = dict(x0=-11000.0, x1=12500.0, y0=-9500.0, y1=11000.0)
DRIVE_LOOP = [(-3000, -3700), (7600, -3700), (7600, 5900), (-3000, 5900)]   # closed loop (cars on spline)
PARKING = [  # (x, y, yaw, model, colour)
    (-1800, -3900, 90, "car.vaz2107", (0.08, 0.16, 0.42)),
    (-1100, -3900, 90, "car.vaz2105", (0.45, 0.06, 0.05)),
    (-300, -3880, 92, "car.vaz2107", (0.03, 0.03, 0.035)),
    (500, -3900, 88, "car.volga24", (0.55, 0.55, 0.5)),
    (2600, -3900, 90, "car.vaz2105", (0.75, 0.72, 0.62)),
    (3400, -3900, 270, "car.vaz2104", (0.2, 0.3, 0.18)),
    (900, -1200, 0, "car.vaz2107", (0.03, 0.03, 0.035)),    # 'black car in the middle' of ref2
]
PLAYGROUND = dict(cx=3600.0, cy=2600.0, sx=2200.0, sy=1500.0)
BENCH_SPOTS = [(-3100, -4250, 0), (-100, -4250, 0), (2900, -4250, 0), (8800, -2600, 90), (3600, 1650, 180)]

# Street "ул. Космонавтов" runs along Y at x = STREET_X (south edge of the district)
STREET_X = -7500.0
STREET_W = 1400.0
STREET_Y0, STREET_Y1 = -20000.0, 20000.0
SIDEWALK_W = 400.0

# «Шестёрочка» pavilion (west side of the street), facade faces +X
SHOP = dict(x_face=-9200.0, cy=0.0, width=1600.0, depth=1000.0, height=420.0)
# Shop interior set (kit v2, L_ShopInterior): closed room far from the district; door/teleport in gameplay phase
SHOP_INTERIOR_ORIGIN = (-30000.0, 0.0, 0.0)
# Bus stop (east side of the street, courtyard side), opening faces -X (road)
BUSSTOP = dict(x=-6650.0, y=-6000.0, length=420.0, depth=170.0, height=260.0)
BUS_LANE_X = STREET_X - 350.0   # lane used in the ref4 shot (bus heading +Y)

EYE_H = 165.0
SEED = 2007
