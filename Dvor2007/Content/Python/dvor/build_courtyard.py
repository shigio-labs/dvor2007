# -*- coding: utf-8 -*-
"""L_Courtyard: U-shaped 9-storey panel blocks, wet asphalt + puddles + maple leaves, parking with
Zhiguli, rusty playground with gazebo slide tower, benches with babushkas, pedestrians with bags,
laundry, antennas, lamp posts, NavMesh bounds and traffic route points (ref2_courtyard.jpg)."""
import math
import unreal
from . import config as C
from . import core as K
from . import materials as M
from . import props as PR

# ------------------------------------------------------------------ panel blocks
def _block_boxes(b):
    """Return list of (center, size) boxes for a block; Block_A gets a hole for the flat."""
    L = b["length"]; Dp = b.get("depth", C.BLOCK_DEPTH)
    H = C.PLINTH_H + b["floors"] * C.FLOOR_H + C.PARAPET
    if b["axis"] == "X":
        sx, sy = L, Dp
    else:
        sx, sy = Dp, L
    cx, cy = b["cx"], b["cy"]
    if b["name"] != "Block_A_West":
        return [((cx, cy, H / 2), (sx, sy, H))], H
    # hole around the flat (world coords), flat sits on the +Y (courtyard) face
    fx0 = C.FLAT_ORIGIN[0] - C.FLAT_W / 2 - 20; fx1 = C.FLAT_ORIGIN[0] + C.FLAT_W / 2 + 20
    fz0 = C.FLAT_ORIGIN[2] - 15; fz1 = C.FLAT_ORIGIN[2] + C.FLAT_H + 15
    fy0 = C.FLAT_ORIGIN[1] - 20                      # back of the room
    x0, x1 = cx - sx / 2, cx + sx / 2; y0, y1 = cy - sy / 2, cy + sy / 2
    boxes = [(((x0 + fx0) / 2, cy, H / 2), (fx0 - x0, sy, H)),
             (((fx1 + x1) / 2, cy, H / 2), (x1 - fx1, sy, H)),
             (((fx0 + fx1) / 2, cy, fz0 / 2), (fx1 - fx0, sy, fz0)),
             (((fx0 + fx1) / 2, cy, (fz1 + H) / 2), (fx1 - fx0, sy, H - fz1)),
             (((fx0 + fx1) / 2, (y0 + fy0) / 2, (fz0 + fz1) / 2), (fx1 - fx0, fy0 - y0, fz1 - fz0))]
    return boxes, H

def build_blocks(s):
    roof = M.color_mi("RoofBitumen", (0.08, 0.08, 0.08), 0.7)
    plinth = M.color_mi("PlinthConcrete", (0.28, 0.27, 0.25), 0.8)
    door = M.color_mi("EntranceDoor", (0.12, 0.16, 0.12), 0.5, metal=0.3)
    canopy = M.color_mi("CanopyConcrete", (0.45, 0.43, 0.4), 0.8)
    glaze = M.color_mi("BalconyGlazing", (0.18, 0.2, 0.21), 0.12, wet=0.6)
    frame = M.color_mi("BalconyFrame", (0.7, 0.68, 0.62), 0.6)
    antenna_m = M.color_mi("Antenna", (0.3, 0.3, 0.3), 0.4, metal=0.8)
    use_panels = bool(K.asset_map().get("_procedural_panels", True))
    pb_mats = None
    for b in C.BLOCKS:
        real = K.spawn_logical(s, "building." + b["name"], b["name"], (b["cx"], b["cy"], 0), 0 if b["axis"] == "X" else 90, folder="Buildings")
        if real is not None:
            continue
        if use_panels:      # kit v2: procedural panel house from free generated textures (panel_blocks.py)
            try:
                from . import panel_blocks as PB
                pb_mats = pb_mats or PB._mats()
                PB.build_block(s, b, pb_mats)
                continue
            except Exception as e:
                K.warn("panel_blocks failed for %s (%s) -> v1 grey-box facade" % (b["name"], e))
        boxes, H = _block_boxes(b)
        fac = M.facade_mi(b["tex"], b["length"], b["floors"])
        for i, (c, sz) in enumerate(boxes):
            K.box(s, "%s_Mass%d" % (b["name"], i), c, sz, fac, folder="Buildings/" + b["name"])
        L = b["length"]; Dp = b.get("depth", C.BLOCK_DEPTH)
        sx, sy = (L, Dp) if b["axis"] == "X" else (Dp, L)
        K.box(s, b["name"] + "_Roof", (b["cx"], b["cy"], H + 3), (sx + 20, sy + 20, 6), roof, folder="Buildings/" + b["name"])
        K.box(s, b["name"] + "_Plinth", (b["cx"], b["cy"], C.PLINTH_H / 2), (sx + 6, sy + 6, C.PLINTH_H), plinth, folder="Buildings/" + b["name"])
        # courtyard-facing side: entrances, canopies, protruding glazed balconies (instanced)
        face_sign = {"Block_A_West": +1, "Block_B_North": -1, "Block_C_East": -1}.get(b["name"], None)
        if face_sign is not None:
            if b["axis"] == "X":
                fy = b["cy"] + face_sign * Dp / 2
                along = lambda t: (b["cx"] + t, fy)
                yaw_out = 90 if face_sign > 0 else -90
            else:
                fx = b["cx"] + face_sign * Dp / 2
                along = lambda t: (fx, b["cy"] + t)
                yaw_out = 0 if face_sign > 0 else 180
            ox, oy = K.rotate2d(1, 0, yaw_out)
            for k, t in enumerate(b["entrances"]):
                px, py = along(t)
                K.box(s, "%s_Door%d" % (b["name"], k), (px + ox * 4, py + oy * 4, 110), (120 if b["axis"] == "X" else 8, 8 if b["axis"] == "X" else 120, 220), door, folder="Entrances")
                K.box(s, "%s_Canopy%d" % (b["name"], k), (px + ox * 70, py + oy * 70, 285), (220 if b["axis"] == "X" else 140, 140 if b["axis"] == "X" else 220, 14), canopy, folder="Entrances")
                PR.lamp_post(s, "%s_EntranceLamp%d" % (b["name"], k), px + ox * 60, py + oy * 60, yaw_out, height=300)
            xf_g, xf_f = [], []
            nb = int(L // C.BAY_W)
            for bay in range(nb):
                if bay % 4 not in (1, 2):
                    continue
                t = -L / 2 + (bay + 0.5) * C.BAY_W
                px, py = along(t)
                for fl in range(1, b["floors"]):
                    z = C.PLINTH_H + fl * C.FLOOR_H + 70
                    if b["name"] == "Block_A_West" and abs(px - C.FLAT_ORIGIN[0]) < 400 and fl == C.FLAT_FLOOR_INDEX:
                        continue   # keep the flat's window free
                    yaw = yaw_out
                    sz = (110, C.BAY_W * 0.9, 130) if b["axis"] == "Y" else (C.BAY_W * 0.9, 110, 130)
                    if b["axis"] == "Y":
                        sz = (110, C.BAY_W * 0.9, 130)
                    xf_g.append(K.xform((px + ox * 60, py + oy * 60, z + 20), K.R(), (sz[0] / 100, sz[1] / 100, 0.6)))
                    xf_f.append(K.xform((px + ox * 60, py + oy * 60, z - 40), K.R(), (sz[0] / 100 + 0.03, sz[1] / 100 + 0.03, 0.75)))
            K.ism_actor(s, b["name"] + "_BalconyGlazing", K.mesh(C.CUBE), xf_g, glaze)
            K.ism_actor(s, b["name"] + "_BalconySlabs", K.mesh(C.CUBE), xf_f, frame)
        # roof antennas (ref2: many TV antennas)
        for k in range(int(L // 1500) + 1):
            t = -L / 2 + 700 + k * 1500
            ax, ay = (b["cx"] + t, b["cy"]) if b["axis"] == "X" else (b["cx"], b["cy"] + t)
            K.cyl(s, "%s_Antenna%d" % (b["name"], k), (ax, ay, H + 220), 5, 440, antenna_m, folder="Antennas", collision=False)
            for j in range(3):
                K.box(s, "%s_Antenna%d_X%d" % (b["name"], k, j), (ax, ay, H + 300 + j * 50), (4, 160 - j * 30, 4), antenna_m, K.R(yaw=(0 if b["axis"] == "X" else 90)), folder="Antennas", collision=False)

# ------------------------------------------------------------------ ground, curbs, puddles, leaves
def build_ground(s):
    g = C.GROUND
    sx, sy = g["x1"] - g["x0"], g["y1"] - g["y0"]
    K.box(s, "Ground_Asphalt", ((g["x0"] + g["x1"]) / 2, (g["y0"] + g["y1"]) / 2, -10), (sx, sy, 20),
          M.surf_mi("asphalt_wet", sx, sy), folder="Ground")
    # outer ground west of the street (shop side) and far
    K.box(s, "Ground_West", (-16000, 0, -11), (10000, 40000, 20), M.surf_mi("asphalt_old", 10000, 40000), folder="Ground")
    K.box(s, "Ground_Far", (18000, 0, -12), (12000, 40000, 20), M.surf_mi("ground_mud", 12000, 40000), folder="Ground")
    curb = M.surf_mi("curb_concrete", 1000, 30)
    pg = C.PLAYGROUND
    # curbs around playground + lawn strips along blocks (ref2 right side)
    for nm, c, sz in [("PG_N", (pg["cx"] + pg["sx"] / 2 + 15, pg["cy"], 7), (15, pg["sy"] + 30, 14)),
                      ("PG_S", (pg["cx"] - pg["sx"] / 2 - 15, pg["cy"], 7), (15, pg["sy"] + 30, 14)),
                      ("PG_E", (pg["cx"], pg["cy"] + pg["sy"] / 2 + 15, 7), (pg["sx"] + 30, 15, 14)),
                      ("PG_W", (pg["cx"], pg["cy"] - pg["sy"] / 2 - 15, 7), (pg["sx"] + 30, 15, 14))]:
        K.box(s, "Curb_" + nm, c, sz, curb, folder="Curbs")
    K.box(s, "Playground_Ground", (pg["cx"], pg["cy"], 2), (pg["sx"], pg["sy"], 4), M.surf_mi("ground_mud", pg["sx"], pg["sy"]), folder="Ground")
    lawn = M.surf_mi("ground_mud", 12000, 400)
    K.box(s, "Lawn_BlockA", (1000, -4300, 3), (12000, 300, 6), lawn, folder="Ground")
    K.box(s, "Curb_BlockA", (1000, -4140, 7), (12000, 15, 14), curb, folder="Curbs")
    # sidewalks along the street
    walk = M.surf_mi("pavement_old", 400, 40000)
    for nm, x in (("E", C.STREET_X + C.STREET_W / 2 + C.SIDEWALK_W / 2), ("W", C.STREET_X - C.STREET_W / 2 - C.SIDEWALK_W / 2)):
        K.box(s, "Sidewalk_" + nm, (x, 0, 6), (C.SIDEWALK_W, 40000, 12), walk, folder="Street")
        K.box(s, "Curb_Street_" + nm, (x - (C.SIDEWALK_W / 2) * (1 if nm == "E" else -1), 0, 7), (16, 40000, 16), curb, folder="Street")
    K.box(s, "Street_Asphalt", (C.STREET_X, 0, -4), (C.STREET_W, 40000, 8), M.surf_mi("asphalt_wet", C.STREET_W, 40000), folder="Street")

def build_puddles(s, count=46):
    r = s.rng
    zones = [(-3000, 7600, -3800, 5800, 0.8), (C.STREET_X - 600, C.STREET_X + 600, -15000, 15000, 0.35), (-9100, -8650, -800, 800, 0.5)]
    i = 0
    for (x0, x1, y0, y1, dens) in zones:
        n = int(count * dens)
        for _ in range(n):
            x, y = r.uniform(x0, x1), r.uniform(y0, y1)
            pg = C.PLAYGROUND
            if abs(x - pg["cx"]) < pg["sx"] / 2 + 100 and abs(y - pg["cy"]) < pg["sy"] / 2 + 100:
                continue
            sz = r.uniform(180, 650)
            K.plane(s, "Puddle_%03d" % i, (x, y, 0.6), (sz, sz * r.uniform(0.5, 1.0)), M.puddle_mi(i), K.R(yaw=r.uniform(0, 360)),
                    folder="Puddles", cast_shadow=False, collision=False)
            i += 1
    # the big mirror sheet in front of the camera of ref2 / ref3
    K.plane(s, "Puddle_Hero_Courtyard", (500, -2300, 0.7), (1400, 900), M.puddle_mi(1), K.R(yaw=8), folder="Puddles", cast_shadow=False, collision=False)
    K.plane(s, "Puddle_Hero_Shop", (-8650, -150, 0.7), (900, 700), M.puddle_mi(2), K.R(yaw=-5), folder="Puddles", cast_shadow=False, collision=False)

def build_leaves(s, n_instances=3500, n_decals=140):
    """Fallback scatter without PCG (PCG version: pcg_leaves.py). Leaves are small masked planes."""
    r = s.rng
    leaf_mesh = K.mesh(C.PLANE)
    hot = [(500, -2600, 1800), (2600, 4300, 1500), (-8800, -500, 900), (C.STREET_X + 900, -6000, 900), (6500, -3900, 1200)]
    for m in range(4):
        xfs = []
        for _ in range(n_instances // 4):
            if r.random() < 0.65:
                hx, hy, rad = r.choice(hot)
                x, y = hx + r.gauss(0, rad * 0.5), hy + r.gauss(0, rad * 0.5)
            else:
                x, y = r.uniform(-9000, 9000), r.uniform(-4200, 6600)
            sc = r.uniform(0.09, 0.16)
            xfs.append(K.xform((x, y, 0.9 + r.uniform(0, 0.6)), K.R(yaw=r.uniform(0, 360), pitch=r.uniform(-4, 4), roll=r.uniform(-4, 4)), (sc, sc, 1)))
        if xfs:
            K.ism_actor(s, "Leaves_ISM_%d" % m, leaf_mesh, xfs, M.leaf_mi(m), folder="Leaves", cast_shadow=False)
    for i in range(n_decals):
        hx, hy, rad = r.choice(hot) if r.random() < 0.6 else (r.uniform(-8000, 8000), r.uniform(-4000, 6500), 300)
        x, y = hx + r.gauss(0, rad * 0.5), hy + r.gauss(0, rad * 0.5)
        sz = r.uniform(150, 420)
        K.decal(s, "LeafDecal_%03d" % i, (x, y, 5), (40, sz, sz), M.leaf_decal_mi(i), r.uniform(0, 360))

# ------------------------------------------------------------------ playground, parking, people, trees
def build_playground(s):
    pg = C.PLAYGROUND; cx, cy = pg["cx"], pg["cy"]
    a = K.spawn_logical(s, "prop.playground_tower", "Playground_Tower", (cx, cy, 0), 0, folder="Playground")
    rust = M.surf_mi("metal_rust", 200, 200)
    paint = M.color_mi("PlayRedBrown", (0.3, 0.12, 0.07), 0.6, metal=0.4)
    if a is None:
        for i, (dx, dy) in enumerate([(-120, -120), (120, -120), (-120, 120), (120, 120)]):
            K.box(s, "PG_TowerPost%d" % i, (cx + dx, cy + dy, 200), (10, 10, 400), rust, folder="Playground")
        K.box(s, "PG_TowerDeck", (cx, cy, 170), (260, 260, 8), paint, folder="Playground")
        K.cone(s, "PG_TowerRoof", (cx, cy, 470), 380, 160, paint, K.R(yaw=45), folder="Playground")
        K.box(s, "PG_Slide", (cx - 330, cy, 90), (420, 70, 6), rust, K.R(pitch=-23), folder="Playground")
        K.box(s, "PG_Slide2", (cx, cy + 330, 90), (70, 420, 6), rust, K.R(roll=23), folder="Playground")
        K.box(s, "PG_Ladder", (cx + 170, cy, 90), (6, 60, 180), rust, K.R(pitch=-15), folder="Playground")
        # swings
        sx = cx + 650
        for i, dy in enumerate((-160, 160)):
            K.box(s, "PG_SwingA%d" % i, (sx, cy + dy, 125), (8, 8, 250), rust, K.R(pitch=12), folder="Playground")
        K.box(s, "PG_SwingBar", (sx, cy, 245), (8, 330, 8), rust, folder="Playground")
        K.box(s, "PG_SwingSeat", (sx, cy, 55), (40, 50, 5), paint, folder="Playground")
    # low rusty fence around (ref2 right foreground)
    fence = M.surf_mi("metal_rust", 300, 100)
    x0, x1, y0, y1 = cx - pg["sx"] / 2, cx + pg["sx"] / 2, cy - pg["sy"] / 2, cy + pg["sy"] / 2
    xfs_post, xfs_rail = [], []
    for (ax, ay, bx, by) in [(x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)]:
        L = math.hypot(bx - ax, by - ay); n = int(L // 200)
        yaw = math.degrees(math.atan2(by - ay, bx - ax))
        for k in range(n + 1):
            t = k / max(1, n)
            xfs_post.append(K.xform((ax + (bx - ax) * t, ay + (by - ay) * t, 50), K.R(), (0.06, 0.06, 1.0)))
        for z in (20, 95):
            xfs_rail.append(K.xform(((ax + bx) / 2, (ay + by) / 2, z), K.R(yaw=yaw), (L / 100, 0.04, 0.04)))
        for k in range(int(L // 14)):
            t = k * 14 / L
            xfs_post.append(K.xform((ax + (bx - ax) * t, ay + (by - ay) * t, 57), K.R(), (0.015, 0.015, 0.75)))
    K.ism_actor(s, "PG_Fence_Posts", K.mesh(C.CUBE), xfs_post, fence)
    K.ism_actor(s, "PG_Fence_Rails", K.mesh(C.CUBE), xfs_rail, fence)

def build_parking_and_cars(s):
    plates = ["T_Plate_Car_A", "T_Plate_Car_B", "T_Plate_Car_C"]
    for i, (x, y, yaw, model, rgb) in enumerate(C.PARKING):
        PR.car(s, "Car_Parked_%02d" % i, x, y, yaw, model, rgb, plates[i % 3])
    # traffic route points (BP_TrafficCar follows TargetPoints with tag ROUTE_Courtyard in order)
    pts = []
    loop = C.DRIVE_LOOP + [C.DRIVE_LOOP[0]]
    for a, b in zip(loop[:-1], loop[1:]):
        for k in range(4):
            t = k / 4.0
            pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    for i, (x, y) in enumerate(pts):
        tp = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(unreal.TargetPoint, K.V(x, y, 30), K.R())
        if tp is not None:
            tp.tags = [unreal.Name("ROUTE_Courtyard"), unreal.Name("ROUTE_IDX_%02d" % i)]
            s.finish_actor(tp, "ROUTE_Courtyard_%02d" % i, "Traffic")
    for i, y in enumerate(range(-18000, 18001, 2000)):   # street route, both directions
        for lane, x in (("N", C.STREET_X - 350), ("S", C.STREET_X + 350)):
            tp = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(unreal.TargetPoint, K.V(x, y if lane == "N" else -y, 30), K.R())
            if tp is not None:
                tp.tags = [unreal.Name("ROUTE_Street_" + lane), unreal.Name("ROUTE_IDX_%02d" % i)]
                s.finish_actor(tp, "ROUTE_Street_%s_%02d" % (lane, i), "Traffic")

def build_people(s):
    r = s.rng
    # babushkas on benches (Smart Object spots later: SO_Bench_*)
    for i, (x, y, yaw) in enumerate(C.BENCH_SPOTS):
        PR.bench(s, "Bench_%02d" % i, x, y, yaw)
        sp = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(unreal.TargetPoint, K.V(x, y, 45), K.R(yaw=yaw))
        if sp is not None:
            sp.tags = [unreal.Name("SO_BENCH")]
            s.finish_actor(sp, "SO_Bench_%02d" % i, "SmartObjects")
        if i < 3:
            fx, fy = K.rotate2d(-5, 0, yaw)
            for k, dy in enumerate((-45, 40)):
                ox, oy = K.rotate2d(0, dy, yaw)
                PR.person(s, "Babushka_%d_%d" % (i, k), x + fx + ox, y + fy + oy, yaw, "npc.babushka", sitting=True)
    # walkers with bags (ref2: two people walking away between cars)
    walkers = [(1800, -2800, 0, "npc.woman_coat", (0.6, 0.12, 0.1)), (2000, -2600, 2, "npc.man_jacket", (0.15, 0.25, 0.55)),
               (4500, 800, 120, "npc.man_old_cap", (0.3, 0.3, 0.3)), (-1500, 2000, -60, "npc.teen_tracksuit", (0.1, 0.1, 0.1)),
               (6500, 4200, 200, "npc.woman_coat", (0.5, 0.45, 0.4))]
    for i, (x, y, yaw, kind, bag) in enumerate(walkers):
        PR.person(s, "Walker_%02d" % i, x, y, yaw, kind, bag_rgb=bag)
    # errand points for NPC daily behaviour (BP_NPC_Errand picks targets by tag)
    errands = {"ERRAND_Shop": (-8700, 0), "ERRAND_BusStop": (C.BUSSTOP["x"], C.BUSSTOP["y"]), "ERRAND_EntranceA1": (-3500, -4400),
               "ERRAND_EntranceA3": (2500, -4400), "ERRAND_EntranceB2": (8800, 1000), "ERRAND_EntranceC1": (1500, 6800),
               "ERRAND_Kiosk": (C.STREET_X + 900, 3000), "ERRAND_Playground": (3600, 1700)}
    for nm, (x, y) in errands.items():
        tp = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(unreal.TargetPoint, K.V(x, y, 10), K.R())
        if tp is not None:
            tp.tags = [unreal.Name("ERRAND"), unreal.Name(nm)]
            s.finish_actor(tp, nm, "Errands")

def build_trees_laundry_lamps(s):
    r = s.rng
    spots = [(x, -4300) for x in range(-4500, 7000, 1100)] + [(8700, y) for y in range(-3000, 6000, 1300)] + \
            [(x, 6600) for x in range(-2000, 8000, 1400)] + [(2200, 1200), (5200, 4200), (-2500, 300), (-1500, 4600)] + \
            [(C.STREET_X + 1000, y) for y in range(-14000, 14000, 1800)]
    for i, (x, y) in enumerate(spots):
        PR.tree(s, "Tree_%03d" % i, x + r.uniform(-150, 150), y + r.uniform(-100, 100), "tree.maple_autumn" if r.random() < 0.7 else "tree.birch_autumn", rng=r)
    # laundry line between two poles in front of Block A (ref2 left)
    pole = M.color_mi("LaundryPole", (0.3, 0.3, 0.3), 0.5, metal=0.5)
    x0, x1, y = -3800, -1400, -4250
    K.cyl(s, "Laundry_Pole0", (x0, y, 120), 6, 240, pole, folder="Laundry")
    K.cyl(s, "Laundry_Pole1", (x1, y, 120), 6, 240, pole, folder="Laundry")
    K.box(s, "Laundry_Line", ((x0 + x1) / 2, y, 225), (x1 - x0, 1, 1), pole, folder="Laundry", collision=False)
    cols = [(0.1, 0.15, 0.4), (0.5, 0.08, 0.08), (0.8, 0.8, 0.76), (0.1, 0.1, 0.12), (0.3, 0.45, 0.6), (0.6, 0.5, 0.2)]
    x = x0 + 60
    while x < x1 - 60:
        w = r.uniform(40, 90); h = r.uniform(50, 110)
        K.box(s, "Laundry_Cloth_%d" % int(x), (x + w / 2, y, 225 - h / 2), (w, 1.5, h), M.color_mi("Cloth_%d" % (int(x) % 6), cols[int(x) % 6], 0.9, wet=0.7),
              folder="Laundry", collision=False, cast_shadow=True)
        x += w + r.uniform(8, 25)
    for i, (x, y) in enumerate([(-2500, -2900), (2000, -2900), (6600, -2900), (7900, 1500), (7900, 5000), (-2400, 5200), (C.STREET_X + 820, -9000),
                                (C.STREET_X + 820, -3000), (C.STREET_X + 820, 3000), (C.STREET_X - 820, 9000)]):
        PR.lamp_post(s, "LampPost_%02d" % i, x, y, yaw=(180 if x < -6000 else 0))

def build_nav_and_volumes(s):
    try:
        nav = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(unreal.NavMeshBoundsVolume, K.V(-1000, 500, 200), K.R())
        nav.set_actor_scale3d(K.V(140, 110, 6))    # brush is 200uu -> 280 x 220 x 12 m
        s.finish_actor(nav, "NavMeshBounds_District", "Volumes")
    except Exception as e:
        K.warn("navmesh volume: %s" % e)

def build(scene=None, leaves=True, clear=True):
    s = scene or K.Scene("Courtyard")
    if clear:
        s.clear()
    build_ground(s)
    build_blocks(s)
    build_puddles(s)
    if leaves:
        build_leaves(s)
    else:
        build_leaves(s, n_instances=0)      # decals only, PCG does the scatter
    build_playground(s)
    build_parking_and_cars(s)
    build_people(s)
    build_trees_laundry_lamps(s)
    build_nav_and_volumes(s)
    K.log("Courtyard: %d actors" % s.count)
    return s
