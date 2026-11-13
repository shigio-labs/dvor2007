# -*- coding: utf-8 -*-
"""Procedural Soviet panel houses from FREE content only (kit v2).
Replaces the paid Fab 'Soviet Panel House Generator'. Every wall panel is an instanced plane carrying one
generated panel texture (Tools/gen_free_textures.py -> T_Panel_<series>_<variant>_<n>), so a 9-storey block
is ~25 ISM actors instead of hundreds of meshes. Balconies, glazing, AC units, dishes, roof machine rooms,
entrances and antennas are instanced cubes/cylinders with colour materials.

Series presets (approximate, enough for a 2007 courtyard):
  1-515/9  9 floors, Moscow 70s, pebble-dash panels, glazed/open balconies mixed
  P-44     12-17 floors, 80s-90s, white tile cladding, loggias with brick-red band, big sections
  1-464    5 floors khrushchevka (also usable for 9), small-tile panels, dark mastic seams, open balconies
Block dicts come from config.BLOCKS (keys: name,cx,cy,length,axis,floors,entrances,[depth],[series],[seed]).
Mapping a real mesh in assets_map.json (building.<name>) still wins over this generator."""
import math
import random
import zlib
from . import config as C
from . import core as K
from . import materials as M
from . import props as PR

SERIES = {
    "1-515/9": dict(code="515", lit=0.30, balcony_cols=(1, 2), cycle=4, glazed=0.55, clad=0.15, rail_open=0.6,
                    lift_room=True, ac=0.06, dish=0.05),
    "P-44":    dict(code="P44", lit=0.34, balcony_cols=(1, 3), cycle=5, glazed=0.45, clad=0.20, rail_open=0.0,
                    lift_room=True, ac=0.08, dish=0.06, band=(0.40, 0.17, 0.12)),
    "1-464":   dict(code="464", lit=0.36, balcony_cols=(1,), cycle=3, glazed=0.35, clad=0.20, rail_open=0.8,
                    lift_room=False, ac=0.05, dish=0.04),
}
VARIANT_COUNT = {"W1": 4, "W2": 3, "BD": 3, "ST": 1, "BL": 2, "PL": 1}
WARM = [(1.0, 0.62, 0.32), (1.0, 0.75, 0.45), (0.95, 0.85, 0.7), (0.75, 0.85, 1.0)]   # incandescent .. TV-blue

# ------------------------------------------------------------------ materials
def panel_mi(tex_name, lit):
    sw, fu, fv = M.sign_fix()
    sc = {"UVSwap": sw, "RoughMin": 0.55, "RoughMax": 0.9, "WetResponse": 0.5, "WetDarken": 0.8,
          "EmissiveMask": 1.0 if lit >= 0 else 0.0, "EmissiveStrength": 7.0}
    vec = {"FlipUV": (fu, fv, 0, 0), "Tiling": (1, 1, 0, 0)}
    if lit >= 0:
        c = WARM[lit % len(WARM)]; vec["EmissiveColor"] = (c[0], c[1], c[2], 1)
    return M.mi("Panel_%s_%s" % (tex_name.replace("T_Panel_", ""), ("L%d" % lit) if lit >= 0 else "D"), "surface",
                scalars=sc, vectors=vec, textures={"BaseTex": tex_name})

def _mats():
    return dict(
        core=M.color_mi("PanelCore", (0.25, 0.24, 0.22), 0.85, wet=0.4),
        slab=M.color_mi("BalconySlab", (0.42, 0.41, 0.38), 0.85),
        parapet=M.color_mi("BalconyParapet", (0.55, 0.53, 0.49), 0.8),
        band=M.color_mi("LoggiaBandBrick", (0.40, 0.17, 0.12), 0.8),
        rail=M.color_mi("BalconyRailRust", (0.16, 0.1, 0.07), 0.6, metal=0.5),
        frame_w=M.color_mi("GlazingFrameWood", (0.62, 0.58, 0.5), 0.6),
        frame_p=M.color_mi("GlazingFramePVC", (0.85, 0.85, 0.83), 0.35),
        clad=M.color_mi("BalconyCladSheet", (0.45, 0.47, 0.44), 0.45, metal=0.6),
        clad2=M.color_mi("BalconyCladSheetBrown", (0.25, 0.16, 0.1), 0.45, metal=0.6),
        glass=M.glass_mi("BalconyGlass", tint=(0.4, 0.45, 0.47), opacity=0.35),
        roof=M.color_mi("RoofBitumen", (0.08, 0.08, 0.08), 0.7),
        plinth=M.color_mi("PlinthConcrete", (0.28, 0.27, 0.25), 0.8),
        door=M.color_mi("EntranceDoor", (0.12, 0.16, 0.12), 0.5, metal=0.3),
        canopy=M.color_mi("CanopyConcrete", (0.45, 0.43, 0.4), 0.8),
        ac=M.color_mi("ACUnitWhite", (0.8, 0.8, 0.78), 0.4),
        dish=M.color_mi("SatDishGrey", (0.7, 0.7, 0.72), 0.35, metal=0.3),
        antenna=M.color_mi("Antenna", (0.3, 0.3, 0.3), 0.4, metal=0.8),
        laundry=[M.color_mi("Laundry%d" % i, c, 0.9) for i, c in enumerate([(0.6, 0.6, 0.58), (0.4, 0.08, 0.06), (0.1, 0.15, 0.35), (0.3, 0.35, 0.2)])],
    )

# ------------------------------------------------------------------ geometry helpers
class _Bucket:
    """Collects transforms per (mesh, material-key) and flushes them into ISM actors."""
    def __init__(self, s, prefix):
        self.s, self.prefix, self.d = s, prefix, {}
    def add(self, key, mesh_path, mat, xf):
        self.d.setdefault(key, [mesh_path, mat, []])[2].append(xf)
    def flush(self, folder):
        n = 0
        for key, (mesh_path, mat, xfs) in sorted(self.d.items(), key=lambda kv: kv[0]):
            K.ism_actor(self.s, "%s_%s" % (self.prefix, key), K.mesh(mesh_path), xfs, mat, folder=folder, max_fallback=2500)
            n += len(xfs)
        return n

def _frame(b):
    yaw = 0.0 if b["axis"] == "X" else 90.0
    def W(lx, ly, z):
        dx, dy = K.rotate2d(lx, ly, yaw)
        return (b["cx"] + dx, b["cy"] + dy, z)
    return yaw, W

def _box_xf(center, size, yaw):
    return K.xform(center, K.R(yaw=yaw), (size[0] / 100.0, size[1] / 100.0, size[2] / 100.0))

def _faces(b, L, Dp):
    """Faces in local coords: (name, origin(lx,ly), along unit (ux,uy), outward normal (nx,ny), width)."""
    return [("F", (0, Dp / 2), (1, 0), (0, 1), L), ("B", (0, -Dp / 2), (-1, 0), (0, -1), L),
            ("R", (L / 2, 0), (0, -1), (1, 0), Dp), ("Lf", (-L / 2, 0), (0, 1), (-1, 0), Dp)]

def _front_sign(b):
    # which local face looks into the courtyard (has entrances); Block_A: +Y, B/C: -Y (see v1 build_blocks)
    return {"Block_A_West": +1, "Block_B_North": -1, "Block_C_East": -1}.get(b["name"], b.get("front", +1))

def _flat_hole(b):
    """(shell, opening) world AABBs (x0,x1,z0,z1) of the player's flat on Block_A, or None.
    shell = outer extents of the flat walls (panels there are replaced by fill pieces),
    opening = the window (left open so the flat's own window is visible)."""
    if b["name"] != "Block_A_West":
        return None
    ox, oy, oz = C.FLAT_ORIGIN
    wt = 16.0                                                            # build_flat.WALL_T
    shell = (ox - C.FLAT_W / 2 - wt, ox + C.FLAT_W / 2 + wt, oz - 10.0, oz + C.FLAT_H + 10.0)
    opening = (ox - C.FLAT_W / 2 + 30.0, ox + C.FLAT_W / 2 - 150.0, oz + 85.0, oz + 235.0)   # same numbers as build_flat
    return shell, opening

# ------------------------------------------------------------------ main
def build_block(s, b, mats=None):
    sp = SERIES.get(b.get("series", "1-515/9"), SERIES["1-515/9"])
    code = sp["code"]
    r = random.Random(b.get("seed", zlib.crc32(b["name"].encode()) & 0xffff))
    mats = mats or _mats()
    L = b["length"]; Dp = b.get("depth", C.BLOCK_DEPTH); floors = b["floors"]
    FH, PL = C.FLOOR_H, C.PLINTH_H
    H = PL + floors * FH + C.PARAPET
    yaw, W = _frame(b)
    folder = "Buildings/" + b["name"]
    bk = _Bucket(s, b["name"])
    fs = _front_sign(b)
    hole = _flat_hole(b)

    # --- core mass (closed volume for Lumen; v1 boxes incl. the hole for the flat)
    from .build_courtyard import _block_boxes
    boxes, _ = _block_boxes(b)
    for i, (c, sz) in enumerate(boxes):
        K.box(s, "%s_Core%d" % (b["name"], i), c, sz, mats["core"], folder=folder)
    K.box(s, b["name"] + "_Roof", (b["cx"], b["cy"], H + 3), ((L + 20, Dp + 20, 6) if b["axis"] == "X" else (Dp + 20, L + 20, 6)), mats["roof"], folder=folder)

    entrances = list(b.get("entrances", []))
    lit_tex = {}
    for fname, (ox, oy), (ux, uy), (nx, ny), width in _faces(b, L, Dp):
        is_end = fname in ("R", "Lf")
        is_front = (fname == "F" and fs > 0) or (fname == "B" and fs < 0)
        nb = max(1, int(round(width / (C.BAY_W if not is_end else 300.0))))
        bw = width / nb
        nyaw = yaw + math.degrees(math.atan2(ny, nx))
        for col in range(nb):
            t = -width / 2 + (col + 0.5) * bw          # position along the face (in 'along' direction)
            # 'along' for the front face is +local X when face is F; entrances are given in local X
            lx_along = ox + ux * t; ly_along = oy + uy * t
            stair = is_front and any(abs(lx_along - e) < bw * 0.5 for e in entrances) and not is_end
            for fl in range(-1, floors):                # -1 = plinth row
                z0 = PL + fl * FH if fl >= 0 else 0.0
                h = FH if fl >= 0 else PL
                zc = z0 + h / 2
                if is_end:
                    var = "BL" if fl >= 0 else "PL"
                elif fl < 0:
                    var = "PL"
                elif stair:
                    var = "ST"
                else:
                    k = col % sp["cycle"]
                    if k in sp["balcony_cols"] and fl >= 1:
                        var = "BD"
                    else:
                        var = "W2" if (col + (0 if is_front else 1)) % 2 else "W1"
                cx_, cy_, _ = W(lx_along + nx * 3.0, ly_along + ny * 3.0, 0)
                if hole is not None and fname == ("F" if fs > 0 else "B") and fl >= 0:
                    sx0, sx1, sz0, sz1 = hole[0]
                    ov = min(z0 + h, sz1) - max(z0, sz0)
                    if cx_ + bw / 2 > sx0 and cx_ - bw / 2 < sx1 and ov > 0:
                        if ov >= 40.0:
                            _hole_frame(s, b, bk, mats, (cx_, cy_), bw, z0, h, hole[1], nyaw, var)
                            continue
                        # flat floor/ceiling slab pokes 10 cm into this row: cover just that strip
                        a0, a1 = max(cx_ - bw / 2, sx0), min(cx_ + bw / 2, sx1)
                        zz0, zz1 = max(z0, sz0), min(z0 + h, sz1)
                        bk.add("HoleFill", C.CUBE, M.color_mi("PanelHoleFill_515", (0.52, 0.5, 0.46), 0.85, wet=0.5),
                               K.xform(((a0 + a1) / 2, cy_ + 15, (zz0 + zz1) / 2), K.R(), ((a1 - a0) / 100.0, 0.04, (zz1 - zz0) / 100.0)))
                idx = r.randrange(VARIANT_COUNT[var])
                tex = "T_Panel_%s_%s_%d" % (code, var, idx)
                lit = -1
                if var in ("W1", "W2", "BD", "ST") and r.random() < sp["lit"]:
                    lit = r.randrange(len(WARM))
                key = "P_%s_%s_%s" % (var, idx, ("L%d" % lit) if lit >= 0 else "D")
                if key not in lit_tex:
                    lit_tex[key] = panel_mi(tex, lit)
                bk.add(key, C.PLANE, lit_tex[key], K.xform((cx_, cy_, zc), K.R(pitch=-90.0, yaw=nyaw), (h / 100.0, bw / 100.0, 1)))
                # --- balcony on BD panels
                if var == "BD":
                    _balcony(bk, mats, sp, r, W, lx_along, ly_along, nx, ny, yaw, bw, z0, fl, floors)
                elif var in ("W1", "W2") and fl >= 1:
                    if r.random() < sp["ac"]:
                        p = W(lx_along + ux * bw * 0.36 + nx * 20, ly_along + uy * bw * 0.36 + ny * 20, z0 + FH * 0.45)
                        bk.add("AC", C.CUBE, mats["ac"], _box_xf(p, (75, 28, 52) if not abs(nx) else (28, 75, 52), yaw))
                    if r.random() < sp["dish"]:
                        p = W(lx_along - ux * bw * 0.38 + nx * 30, ly_along - uy * bw * 0.38 + ny * 30, z0 + FH * 0.75)
                        bk.add("Dish", C.SPHERE, mats["dish"], K.xform(p, K.R(yaw=nyaw), (0.12, 0.6, 0.6)))
        # --- entrances on the front face
        if is_front:
            for k, e in enumerate(entrances):
                p = W(e, oy + ny * 4, 110)
                sz = (120, 8, 220)
                bk.add("Door", C.CUBE, mats["door"], _box_xf(p, sz, yaw))
                bk.add("Canopy", C.CUBE, mats["canopy"], _box_xf(W(e, oy + ny * 70, 285), (220, 140, 14), yaw))
                lp = W(e, oy + ny * 60, 0)
                PR.lamp_post(s, "%s_EntranceLamp%d" % (b["name"], k), lp[0], lp[1], nyaw, height=300)
    # --- plinth skirt, parapet, roof furniture
    sx, sy = (L, Dp) if b["axis"] == "X" else (Dp, L)
    K.box(s, b["name"] + "_Parapet", (b["cx"], b["cy"], H - C.PARAPET / 2 + 10), (sx + 14, sy + 14, 20), mats["plinth"], folder=folder)
    if sp["lift_room"] or floors > 5:
        for e in (entrances or [0.0]):
            bk.add("LiftRoom", C.CUBE, mats["plinth"], _box_xf(W(e, 0, H + 160), (420, 600, 320), yaw))
    for k in range(int(L // 1500) + 1):
        t = -L / 2 + 700 + k * 1500
        a = W(t, r.uniform(-Dp / 4, Dp / 4), H + 220)
        bk.add("AntennaMast", C.CYL, mats["antenna"], K.xform(a, K.R(), (0.05, 0.05, 4.4)))
        for j in range(3):
            bk.add("AntennaX", C.CUBE, mats["antenna"], _box_xf((a[0], a[1], H + 300 + j * 50), (4, 160 - j * 30, 4), yaw + r.choice((0, 90))))
    n = bk.flush(folder)
    K.log("panel block %s (%s, %d fl): %d instances" % (b["name"], b.get("series", "1-515/9"), floors, n))
    return True

def _balcony(bk, mats, sp, r, W, lx, ly, nx, ny, yaw, bw, z0, fl, floors):
    FH = C.FLOOR_H
    depth = 110.0 if sp["code"] != "464" else 80.0
    wid = bw * 0.92
    def at(off_n, off_t, z):
        # off_t along the face (perpendicular to the normal)
        tx, ty = -ny, nx
        return W(lx + nx * off_n + tx * off_t, ly + ny * off_n + ty * off_t, z)
    along_x = abs(ny) > 0.5          # face runs along local X
    def size(n_len, t_len, z_len):
        return (t_len, n_len, z_len) if along_x else (n_len, t_len, z_len)
    # slab
    bk.add("BalSlab", C.CUBE, mats["slab"], _box_xf(at(depth / 2, 0, z0 - 6), size(depth, wid + 10, 14), yaw))
    style = r.random()
    if sp["code"] == "P44":                         # loggia front: tiled parapet with red band
        bk.add("LogParapet", C.CUBE, mats["parapet"], _box_xf(at(depth, 0, z0 + 50), size(10, wid, 100), yaw))
        bk.add("LogBand", C.CUBE, mats["band"], _box_xf(at(depth + 6, 0, z0 + 85), size(2, wid, 18), yaw))
    elif style < sp["clad"]:                        # 2007 DIY profiled-sheet cladding
        bk.add("BalClad%d" % (fl % 2), C.CUBE, mats["clad" if r.random() < 0.6 else "clad2"], _box_xf(at(depth, 0, z0 + 55), size(4, wid, 110), yaw))
    elif style < sp["clad"] + sp["rail_open"] * (1 - sp["glazed"]):   # open balcony with rusty railing
        bk.add("BalRailTop", C.CUBE, mats["rail"], _box_xf(at(depth, 0, z0 + 100), size(5, wid, 5), yaw))
        n_b = int(wid // 14)
        for i in range(n_b):
            bk.add("BalRailBar", C.CUBE, mats["rail"], _box_xf(at(depth, -wid / 2 + (i + 0.5) * wid / n_b, z0 + 50), size(2, 2, 100), yaw))
        if r.random() < 0.3:                        # laundry line
            for i in range(r.randint(2, 5)):
                bk.add("Laundry%d" % (i % 4), C.CUBE, mats["laundry"][i % 4], _box_xf(at(depth * 0.6, r.uniform(-wid / 2.5, wid / 2.5), z0 + 150), size(1, r.uniform(25, 50), r.uniform(40, 70)), yaw))
    else:                                           # concrete parapet (+ glazing on most)
        bk.add("BalParapet", C.CUBE, mats["parapet"], _box_xf(at(depth, 0, z0 + 50), size(8, wid, 100), yaw))
    if r.random() < sp["glazed"] and fl < floors:
        pvc = r.random() < 0.35
        fr = mats["frame_p"] if pvc else mats["frame_w"]
        bk.add("BalGlass", C.CUBE, mats["glass"], _box_xf(at(depth + 2, 0, z0 + 100 + (FH - 110) / 2), size(2, wid - 8, FH - 120), yaw))
        bk.add("BalFrame%s" % ("P" if pvc else "W"), C.CUBE, fr, _box_xf(at(depth + 3, 0, z0 + FH - 14), size(6, wid, 8), yaw))
        n_m = 4 if pvc else 6
        for i in range(n_m + 1):
            bk.add("BalMull%s" % ("P" if pvc else "W"), C.CUBE, fr, _box_xf(at(depth + 3, -wid / 2 + i * wid / n_m, z0 + 100 + (FH - 110) / 2), size(5, 5, FH - 115), yaw))
    if fl == floors - 1 and r.random() < 0.5:     # top-floor DIY roof over the balcony
        bk.add("BalRoof", C.CUBE, mats["clad"], _box_xf(at(depth / 2 + 10, 0, z0 + FH + 10), size(depth + 30, wid + 20, 4), yaw))

def _hole_frame(s, b, bk, mats, c, bw, z0, h, hole, nyaw, var):
    """Around the player's window: plain panel pieces so the flat's own window is the only opening."""
    hx0, hx1, hz0, hz1 = hole
    x0, x1 = c[0] - bw / 2, c[0] + bw / 2
    y = c[1]
    pieces = []
    if hz0 > z0:
        pieces.append((x0, x1, z0, min(hz0, z0 + h)))
    if hz1 < z0 + h:
        pieces.append((x0, x1, max(hz1, z0), z0 + h))
    lo, hi = max(z0, hz0), min(z0 + h, hz1)
    if hi > lo:
        if hx0 > x0:
            pieces.append((x0, min(hx0, x1), lo, hi))
        if hx1 < x1:
            pieces.append((max(hx1, x0), x1, lo, hi))
    mat = M.color_mi("PanelHoleFill_515", (0.52, 0.5, 0.46), 0.85, wet=0.5)
    for (a0, a1, z_0, z_1) in pieces:
        if a1 - a0 < 1 or z_1 - z_0 < 1:
            continue
        bk.add("HoleFill", C.CUBE, mat, K.xform(((a0 + a1) / 2, y + 15, (z_0 + z_1) / 2), K.R(), ((a1 - a0) / 100.0, 0.04, (z_1 - z_0) / 100.0)))   # in front of the flat shell (face+16)

def build_all(s):
    mats = _mats()
    for b in C.BLOCKS:
        if K.resolve("building." + b["name"]) is not None:
            continue
        build_block(s, b, mats)
