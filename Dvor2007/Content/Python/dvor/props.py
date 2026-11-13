# -*- coding: utf-8 -*-
"""Placeholder prop factories (engine basic shapes) + real-asset swap via assets_map.json.
Each factory first tries core.spawn_logical(<logical name>); only if the asset is not mapped /
not yet imported does it build the grey-box version, so the same scripts work before and
after the user adds Fab / Sketchfab / MetaHuman content."""
import math
import unreal
from . import config as C
from . import core as K
from . import materials as M

def _w(base, yaw, dx, dy, dz):
    rx, ry = K.rotate2d(dx, dy, yaw)
    return (base[0] + rx, base[1] + ry, base[2] + dz)

# ------------------------------------------------------------------ cars
CAR_DIMS = {"car.vaz2107": (413, 162, 144), "car.vaz2105": (413, 162, 140), "car.vaz2104": (412, 162, 144),
            "car.volga24": (473, 180, 147)}

def car(scene, label, x, y, yaw, model="car.vaz2107", rgb=(0.1, 0.15, 0.4), plate_tex="T_Plate_Car_A"):
    a = K.spawn_logical(scene, model, label, (x, y, 0), yaw, folder="Cars")
    if a is not None:
        return [a]
    L, Wd, Hh = CAR_DIMS.get(model, (413, 162, 144))
    paint = M.color_mi("CarPaint_%s" % label, rgb, 0.25, metal=0.3, wet=1.0)
    glass = M.color_mi("CarGlass", (0.02, 0.025, 0.03), 0.05, wet=0.3)
    tyre = M.color_mi("Tyre", (0.02, 0.02, 0.02), 0.8)
    chrome = M.color_mi("Chrome", (0.7, 0.7, 0.7), 0.2, metal=1.0)
    lamp = M.color_mi("HeadLamp", (1.0, 0.95, 0.8), 0.2, self_illum=0.0)
    tail = M.color_mi("TailLamp", (0.6, 0.05, 0.03), 0.3)
    b = (x, y, 0)
    out = [K.box(scene, label + "_Body", _w(b, yaw, 0, 0, 58), (L, Wd, 66), paint, K.R(yaw=yaw), folder="Cars"),
           K.box(scene, label + "_Cabin", _w(b, yaw, -25, 0, 116), (L * 0.52, Wd * 0.92, 52), paint, K.R(yaw=yaw), folder="Cars"),
           K.box(scene, label + "_Glass", _w(b, yaw, -25, 0, 117), (L * 0.53, Wd * 0.93, 44), glass, K.R(yaw=yaw), folder="Cars")]
    for i, (dx, dy) in enumerate([(L * 0.32, Wd * 0.44), (L * 0.32, -Wd * 0.44), (-L * 0.32, Wd * 0.44), (-L * 0.32, -Wd * 0.44)]):
        out.append(K.cyl(scene, "%s_Wheel%d" % (label, i), _w(b, yaw, dx, dy, 30), 60, 18, tyre, K.R(roll=90.0, yaw=yaw), folder="Cars"))
    for sgn in (1, -1):
        out.append(K.box(scene, label + "_Bumper%d" % sgn, _w(b, yaw, sgn * L / 2, 0, 42), (8, Wd, 10), chrome, K.R(yaw=yaw), folder="Cars"))
        out.append(K.box(scene, label + "_Lamp%d" % sgn, _w(b, yaw, sgn * (L / 2 + 1), Wd * 0.35, 66), (3, 22, 14), lamp if sgn > 0 else tail, K.R(yaw=yaw), folder="Cars"))
        out.append(K.box(scene, label + "_LampB%d" % sgn, _w(b, yaw, sgn * (L / 2 + 1), -Wd * 0.35, 66), (3, 22, 14), lamp if sgn > 0 else tail, K.R(yaw=yaw), folder="Cars"))
        out.append(K.sign(scene, label + "_Plate%d" % sgn, _w(b, yaw, sgn * (L / 2 + 5), 0, 44), 52, 11.3, yaw + (0 if sgn > 0 else 180),
                          M.sign_mi(plate_tex), folder="Cars"))
    return out

def paz_bus(scene, label, x, y, yaw, lights_on=True):
    a = K.spawn_logical(scene, "bus.paz3205", label, (x, y, 0), yaw, folder="Bus")
    if a is not None:
        return [a]
    L, Wd, Hh = 700, 248, 295
    body = M.color_mi("PAZ_Beige", (0.62, 0.58, 0.48), 0.45, wet=1.0)
    blue = M.color_mi("PAZ_Blue", (0.08, 0.2, 0.45), 0.4)
    glass = M.color_mi("CarGlass", (0.02, 0.025, 0.03), 0.05, wet=0.3)
    tyre = M.color_mi("Tyre", (0.02, 0.02, 0.02), 0.8)
    b = (x, y, 0)
    out = [K.box(scene, label + "_Body", _w(b, yaw, 0, 0, 165), (L, Wd, 250), body, K.R(yaw=yaw), folder="Bus"),
           K.box(scene, label + "_Stripe", _w(b, yaw, 0, 0, 95), (L + 2, Wd + 2, 22), blue, K.R(yaw=yaw), folder="Bus"),
           K.box(scene, label + "_Windows", _w(b, yaw, -20, 0, 200), (L - 90, Wd + 3, 75), glass, K.R(yaw=yaw), folder="Bus"),
           K.box(scene, label + "_Windscreen", _w(b, yaw, L / 2 + 1, 0, 195), (4, Wd * 0.9, 95), glass, K.R(yaw=yaw), folder="Bus"),
           K.sign(scene, label + "_Route", _w(b, yaw, L / 2 + 4, 0, 262), 170, 32, yaw, M.sign_mi("T_Bus_RouteSign_52", self_illum=1.5), folder="Bus"),
           K.sign(scene, label + "_Plate", _w(b, yaw, L / 2 + 4, 0, 60), 52, 11.3, yaw, M.sign_mi("T_Plate_Bus"), folder="Bus")]
    for i, (dx, dy) in enumerate([(L * 0.3, Wd * 0.45), (L * 0.3, -Wd * 0.45), (-L * 0.28, Wd * 0.45), (-L * 0.28, -Wd * 0.45)]):
        out.append(K.cyl(scene, "%s_Wheel%d" % (label, i), _w(b, yaw, dx, dy, 45), 90, 26, tyre, K.R(roll=90.0, yaw=yaw), folder="Bus"))
    if lights_on:
        for dy in (-Wd * 0.33, Wd * 0.33):
            p = _w(b, yaw, L / 2 + 10, dy, 75)
            out.append(K.light(scene, label + "_Headlight", unreal.SpotLight, p, K.R(pitch=-6, yaw=yaw), intensity=8000, temperature=3600,
                               attenuation=4000, inner=12, outer=35, folder="Bus", volumetric=2.0))
    return out

# ------------------------------------------------------------------ people (grey-box humanoids, NOT cubes)
OUTFITS = {
    "npc.babushka": dict(coat=(0.28, 0.2, 0.14), legs=(0.12, 0.1, 0.1), head=(0.42, 0.12, 0.12), skirt=True, height=158, bag=True),
    "npc.man_jacket": dict(coat=(0.06, 0.07, 0.1), legs=(0.08, 0.08, 0.1), head=(0.05, 0.05, 0.05), skirt=False, height=178, bag=True),
    "npc.woman_coat": dict(coat=(0.33, 0.22, 0.12), legs=(0.05, 0.05, 0.06), head=(0.2, 0.15, 0.1), skirt=True, height=166, bag=True),
    "npc.teen_tracksuit": dict(coat=(0.05, 0.08, 0.2), legs=(0.05, 0.08, 0.2), head=(0.05, 0.05, 0.05), skirt=False, height=172, bag=False),
    "npc.man_old_cap": dict(coat=(0.2, 0.2, 0.18), legs=(0.1, 0.1, 0.1), head=(0.15, 0.15, 0.14), skirt=False, height=170, bag=False),
}

def person(scene, label, x, y, yaw, kind="npc.man_jacket", sitting=False, bag_rgb=(0.6, 0.1, 0.1)):
    a = K.spawn_logical(scene, kind, label, (x, y, 0), yaw, folder="People")
    if a is not None:
        return [a]
    o = OUTFITS.get(kind, OUTFITS["npc.man_jacket"])
    h = o["height"] / 175.0
    coat = M.color_mi("Cloth_%s" % kind.split(".")[1], o["coat"], 0.85, wet=0.4)
    legs = M.color_mi("Legs_%s" % kind.split(".")[1], o["legs"], 0.85, wet=0.4)
    hat = M.color_mi("Hat_%s" % kind.split(".")[1], o["head"], 0.9, wet=0.3)
    skin = M.color_mi("Skin", (0.55, 0.38, 0.3), 0.55, wet=0.2)
    shoes = M.color_mi("Shoes", (0.03, 0.025, 0.02), 0.5)
    b = (x, y, 0)
    z_hip = (0 if not sitting else -38) + 92 * h
    out = []
    if sitting:
        for s_ in (-1, 1):
            out.append(K.cyl(scene, "%s_Thigh%d" % (label, s_), _w(b, yaw, 20, s_ * 10 * h, 50), 15 * h, 42 * h, legs, K.R(pitch=90, yaw=yaw), folder="People"))
            out.append(K.cyl(scene, "%s_Shin%d" % (label, s_), _w(b, yaw, 40, s_ * 10 * h, 24), 12 * h, 46 * h, legs, K.R(yaw=yaw), folder="People"))
        z_torso = 50 + 30 * h
    else:
        for s_ in (-1, 1):
            out.append(K.cyl(scene, "%s_Leg%d" % (label, s_), _w(b, yaw, 0, s_ * 10 * h, 45 * h), 14 * h, 88 * h, legs, K.R(yaw=yaw), folder="People"))
            out.append(K.box(scene, "%s_Shoe%d" % (label, s_), _w(b, yaw, 5, s_ * 10 * h, 5), (26 * h, 11 * h, 10), shoes, K.R(yaw=yaw), folder="People"))
        z_torso = z_hip + 30 * h
    if o["skirt"] and not sitting:
        out.append(K.cone(scene, label + "_CoatSkirt", _w(b, yaw, 0, 0, z_hip - 10 * h), 52 * h, 60 * h, coat, K.R(yaw=yaw), folder="People"))
    out.append(K.cyl(scene, label + "_Torso", _w(b, yaw, 0, 0, z_torso), 40 * h, 62 * h, coat, K.R(yaw=yaw), folder="People"))
    out.append(K.sphere(scene, label + "_Shoulders", _w(b, yaw, 0, 0, z_torso + 28 * h), (30 * h, 46 * h, 20 * h), coat, K.R(yaw=yaw), folder="People"))
    out.append(K.cyl(scene, label + "_Neck", _w(b, yaw, 0, 0, z_torso + 40 * h), 11 * h, 10 * h, skin, folder="People"))
    out.append(K.sphere(scene, label + "_Head", _w(b, yaw, 0, 0, z_torso + 55 * h), (21 * h, 19 * h, 25 * h), skin, folder="People"))
    out.append(K.sphere(scene, label + "_Hat", _w(b, yaw, -1, 0, z_torso + 62 * h), (24 * h, 22 * h, 17 * h), hat, folder="People"))
    for s_ in (-1, 1):
        arm_pitch = 8 if not sitting else 35
        out.append(K.cyl(scene, "%s_Arm%d" % (label, s_), _w(b, yaw, 4, s_ * 25 * h, z_torso - 2 * h), 11 * h, 58 * h, coat,
                         K.R(pitch=arm_pitch, yaw=yaw, roll=s_ * 6), folder="People"))
        out.append(K.sphere(scene, "%s_Hand%d" % (label, s_), _w(b, yaw, 8 + (20 if sitting else 0), s_ * 27 * h, z_torso - 32 * h), 9 * h, skin, folder="People"))
    if o.get("bag") and not sitting:
        bag = M.color_mi("Bag_%d" % int(bag_rgb[0] * 100), bag_rgb, 0.4, wet=0.8)
        out.append(K.box(scene, label + "_Bag", _w(b, yaw, 8, 30 * h, z_torso - 52 * h), (12, 26, 30), bag, K.R(yaw=yaw), folder="People"))
    for a_ in out:
        if a_ is not None:
            a_.tags = list(a_.tags) + [unreal.Name("NPC_" + label)]
    return out

# ------------------------------------------------------------------ street furniture
def bench(scene, label, x, y, yaw):
    a = K.spawn_logical(scene, "prop.bench_ussr", label, (x, y, 0), yaw, folder="Benches")
    if a is not None:
        return [a]
    wood = M.color_mi("BenchWood", (0.22, 0.16, 0.1), 0.6)
    iron = M.color_mi("BenchIron", (0.08, 0.08, 0.08), 0.5, metal=0.5)
    b = (x, y, 0); out = []
    for i in range(3):
        out.append(K.box(scene, "%s_Slat%d" % (label, i), _w(b, yaw, -15 + i * 13, 0, 45), (11, 180, 4), wood, K.R(yaw=yaw), folder="Benches"))
    for i in range(2):
        out.append(K.box(scene, "%s_Back%d" % (label, i), _w(b, yaw, -26, 0, 62 + i * 14), (3, 180, 10), wood, K.R(yaw=yaw), folder="Benches"))
    for s_ in (-1, 1):
        out.append(K.box(scene, "%s_Leg%d" % (label, s_), _w(b, yaw, -5, s_ * 80, 22), (40, 5, 44), iron, K.R(yaw=yaw), folder="Benches"))
    return out

def lamp_post(scene, label, x, y, yaw=0.0, height=800, on=True):
    a = K.spawn_logical(scene, "prop.lamp_post", label, (x, y, 0), yaw, folder="LampPosts")
    pole = M.color_mi("LampPole", (0.25, 0.25, 0.25), 0.5, metal=0.4)
    out = []
    if a is None:
        out.append(K.cyl(scene, label + "_Pole", (x, y, height / 2), 14, height, pole, folder="LampPosts"))
        hx, hy = K.rotate2d(120, 0, yaw)
        out.append(K.box(scene, label + "_Arm", (x + hx / 2, y + hy / 2, height - 10), (120, 6, 6), pole, K.R(yaw=yaw), folder="LampPosts"))
        out.append(K.box(scene, label + "_Head", (x + hx, y + hy, height - 20), (55, 24, 14), M.color_mi("LampHead", (1, 0.85, 0.6), 0.3, self_illum=3.0), K.R(yaw=yaw), folder="LampPosts"))
    else:
        out.append(a)
        hx, hy = K.rotate2d(120, 0, yaw)
    # sodium-vapour orange light (dusk preset raises intensity)
    L = K.light(scene, label + "_LGT", unreal.SpotLight, (x + hx, y + hy, height - 35), K.R(pitch=-90),
                intensity=6000 if on else 0, temperature=2200, attenuation=2500, inner=40, outer=75, volumetric=1.5, folder="LampPosts")
    if L is not None:
        L.tags = list(L.tags) + [unreal.Name("STREETLIGHT")]
    out.append(L)
    return out

def tree(scene, label, x, y, kind="tree.maple_autumn", height=None, rng=None):
    a = K.spawn_logical(scene, kind, label, (x, y, 0), (rng.uniform(0, 360) if rng else 0), folder="Trees")
    if a is not None:
        return [a]
    h = height or (rng.uniform(800, 1300) if rng else 1000)
    bark = M.color_mi("Bark", (0.12, 0.1, 0.08), 0.85)
    out = [K.cyl(scene, label + "_Trunk", (x, y, h * 0.3), 30, h * 0.6, bark, folder="Trees")]
    if kind != "tree.bare":
        crown = M.mi("TreeCrown_Autumn", "masked", scalars={"RoughMin": 0.5, "RoughMax": 0.7, "WetResponse": 0.6},
                     vectors={"Tiling": (3, 3, 0, 0)}, textures={"BaseTex": "T_LeafDecal_Cluster_C"})
        for i in range(4):
            dx = rng.uniform(-150, 150) if rng else 0; dy = rng.uniform(-150, 150) if rng else 0
            sz = rng.uniform(350, 520) if rng else 420
            out.append(K.sphere(scene, "%s_Crown%d" % (label, i), (x + dx, y + dy, h * 0.68 + i * 60), (sz, sz, sz * 0.8), crown,
                                K.R(yaw=i * 47), folder="Trees", collision=False))
    else:
        for i in range(5):
            out.append(K.cyl(scene, "%s_Branch%d" % (label, i), (x, y, h * 0.65 + i * 40), 8, h * 0.4, bark,
                             K.R(pitch=35, yaw=i * 72), folder="Trees", collision=False))
    return out
