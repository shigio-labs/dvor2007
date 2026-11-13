# -*- coding: utf-8 -*-
"""Grocery products for the «Шестёрочка» shelves - free only (kit v2).
Default: instanced engine cubes/cylinders wearing generated FICTIONAL labels (Tools/gen_free_textures.py,
T_Groc_*). If a real mesh is mapped in assets_map.json (e.g. Poly Haven CC0 'russian_food_cans_01',
'cigarette_pack', 'long_life_food', Sketchfab CC-BY bread/milk), that mesh is instanced instead.
One ISM actor per product type -> thousands of items stay cheap."""
from . import config as C
from . import core as K
from . import materials as M

# key: (shape, size cm (x=width along shelf, y=depth, z=height), label texture, logical mesh override, category)
PRODUCTS = {
    "milk":       ("box",    (9.5, 6.5, 24), "T_Groc_Milk",        "groc.milk",       "dairy"),
    "kefir":      ("box",    (9.5, 6.5, 24), "T_Groc_Kefir",       "groc.kefir",      "dairy"),
    "ryazhenka":  ("box",    (7.0, 5.0, 17), "T_Groc_Ryazhenka",   None,              "dairy"),
    "smetana":    ("cyl",    (9.0, 9.0, 8),  "T_Groc_Smetana",     None,              "dairy"),
    "bread":      ("box",    (11, 24, 10),   "T_Groc_BreadBag",    "groc.bread",      "bread"),
    "borodinsky": ("box",    (9, 18, 9),     "T_Groc_Borodinsky",  "groc.bread_dark", "bread"),
    "pelmeni":    ("box",    (20, 5, 26),    "T_Groc_Pelmeni",     None,              "frozen"),
    "grechka":    ("box",    (12, 6, 19),    "T_Groc_Grechka",     None,              "dry"),
    "sugar":      ("box",    (12, 7, 18),    "T_Groc_Sugar",       None,              "dry"),
    "makarony":   ("box",    (13, 5, 22),    "T_Groc_Makarony",    None,              "dry"),
    "tea":        ("box",    (14, 7, 9),     "T_Groc_Tea",         None,              "dry"),
    "coffee":     ("cyl",    (8, 8, 11),     "T_Groc_Coffee",      None,              "dry"),
    "sgushenka":  ("cyl",    (7.5, 7.5, 9),  "T_Groc_Sgushenka",   None,              "cans"),
    "tushonka":   ("cyl",    (10, 10, 7.5),  "T_Groc_Tushonka",    "groc.tushonka",     "cans"),
    "shproty":    ("box",    (16, 10, 3),    "T_Groc_Shproty",     None,              "cans"),
    "beer":       ("bottle", (6.5, 6.5, 26), "T_Groc_Beer",        None,              "drinks"),
    "lemonade":   ("bottle", (9, 9, 32),     "T_Groc_Lemonade",    None,              "drinks"),
    "juice":      ("box",    (9.5, 6.5, 19), "T_Groc_Juice",       None,              "drinks"),
    "chips":      ("box",    (16, 5, 24),    "T_Groc_Chips",       None,              "snacks"),
    "choco":      ("box",    (16, 1.5, 7.5), "T_Groc_Choco",       None,              "snacks"),
    "cookies":    ("box",    (17, 5, 7),     "T_Groc_Cookies",     None,              "snacks"),
    "matches":    ("box",    (5, 3.5, 1.6),  "T_Groc_Matches",     None,              "tobacco"),
    "cig_perekur": ("box",   (5.5, 2.2, 8.5), "T_Groc_Cig_Perekur", None,             "tobacco"),
    "cig_sever":  ("box",    (5.5, 2.2, 8.5), "T_Groc_Cig_Sever",  None,              "tobacco"),
    "cig_zolotoy": ("box",   (5.5, 2.2, 8.5), "T_Groc_Cig_Zolotoy", None,             "tobacco"),
    "cig_lite":   ("box",    (5.5, 2.2, 8.5), "T_Groc_Cig_Lite",   None,              "tobacco"),
}
CATEGORY = {}
for k, v in PRODUCTS.items():
    CATEGORY.setdefault(v[4], []).append(k)

class Stock:
    """Accumulates product transforms; flush() -> one ISM per product (+ bottle necks)."""
    def __init__(self, s, prefix="Groc"):
        self.s, self.prefix, self.xf = s, prefix, {}
    def add(self, key, loc, yaw, jitter=0.0, rng=None):
        shape, (sx, sy, sz), _, _, _ = PRODUCTS[key]
        j = (rng.uniform(-jitter, jitter) if (rng and jitter) else 0.0)
        z = loc[2] + sz / 2.0
        if shape == "bottle":
            body = sz * 0.68
            self.xf.setdefault(key, []).append(K.xform((loc[0], loc[1], loc[2] + body / 2), K.R(yaw=yaw + j), (sx / 100, sy / 100, body / 100)))
            self.xf.setdefault(key + "#neck", []).append(K.xform((loc[0], loc[1], loc[2] + body + (sz - body) / 2), K.R(yaw=yaw), (sx * 0.35 / 100, sy * 0.35 / 100, (sz - body) / 100)))
        else:
            self.xf.setdefault(key, []).append(K.xform((loc[0], loc[1], z), K.R(yaw=yaw + j), (sx / 100, sy / 100, sz / 100)))
    def flush(self, folder="Shop/Products"):
        n = 0
        neck = M.glass_mi("BottleNeck", tint=(0.2, 0.35, 0.15), opacity=0.6)
        for key, xfs in sorted(self.xf.items()):
            base = key.split("#")[0]
            shape, size, tex, logical, _ = PRODUCTS[base]
            real = K.resolve(logical) if logical else None
            if key.endswith("#neck"):
                if real is not None:
                    continue
                K.ism_actor(self.s, "%s_%s" % (self.prefix, key.replace("#", "_")), K.mesh(C.CYL), xfs, neck, folder=folder, cast_shadow=False)
                n += len(xfs); continue
            try:
                import unreal
                if real is not None and isinstance(real, unreal.StaticMesh):
                    e = K.map_entry(logical); sc = float(e.get("scale", 1.0)) if not isinstance(e.get("scale"), list) else 1.0
                    xfs = [K.xform((t.translation.x, t.translation.y, t.translation.z - size[2] / 2), t.rotation.rotator(), (sc, sc, sc)) for t in xfs]
                    K.ism_actor(self.s, "%s_%s" % (self.prefix, key), real, xfs, None, folder=folder)
                    n += len(xfs); continue
            except Exception:
                pass
            mesh = K.mesh(C.CUBE if shape == "box" else C.CYL)
            K.ism_actor(self.s, "%s_%s" % (self.prefix, key), mesh, xfs, M.sign_mi(tex, rough=0.4, wet=0), folder=folder)
            n += len(xfs)
        K.log("grocery: %d items in %d product types" % (n, len(self.xf)))
        return n

def fill_row(stock, rng, x0, z, length, yaw, keys, depth=35.0, fill=0.85):
    """Fill one shelf board: products in facings (blocks of the same product), several deep.
    x0 = (x, y) of the board's front-left corner, products run 'length' cm along the board,
    yaw = direction the shelf faces (towards the customer), z = top of the board."""
    import math
    tx, ty = math.cos(math.radians(yaw + 90)), math.sin(math.radians(yaw + 90))     # along the shelf
    nx, ny = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))               # towards the customer
    t = 0.0
    while t < length:
        key = rng.choice(keys)
        _, (sx, sy, sz), _, _, _ = PRODUCTS[key]
        facings = rng.randint(2, 5)
        for f in range(facings):
            if t + sx > length:
                break
            deep = max(1, int(depth // (sy + 0.5)))
            for d in range(deep):
                if rng.random() > fill and d == 0:
                    continue                                    # gap at the front = sold out
                px = x0[0] + tx * (t + sx / 2) - nx * (sy / 2 + d * (sy + 0.5) + 2)
                py = x0[1] + ty * (t + sx / 2) - ny * (sy / 2 + d * (sy + 0.5) + 2)
                stock.add(key, (px, py, z), yaw - 90 if PRODUCTS[key][0] != "cyl" else rng.uniform(0, 360), 3.0, rng)
            t += sx + 0.6
        t += rng.uniform(1.0, 4.0)
