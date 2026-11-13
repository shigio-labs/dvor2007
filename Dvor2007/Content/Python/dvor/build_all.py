# -*- coding: utf-8 -*-
"""Orchestrates the build: maps L_Flat, L_Courtyard (+ shop exterior, bus stop, PCG leaves),
persistent L_Dvor2007_P (lighting, cameras) with both sublevels always loaded.
kit v2: step "import" (free CC0/CC-BY meshes -> assets_map.auto.json), step "shop" (L_ShopInterior)."""
import os
import unreal
from . import config as C
from . import core as K
from . import setup_project, build_flat, build_courtyard, build_shop_exterior, build_lighting, place_cameras
from . import import_free

def _use_pcg():
    v = os.environ.get("DVOR_PCG")
    if v is not None:
        return v == "1"
    return bool(K.asset_map().get("_use_pcg_leaves", False))

def step_flat():
    K.open_or_create_level(C.MAP_FLAT)
    build_flat.build()
    K.save_level()

def step_courtyard():
    K.open_or_create_level(C.MAP_COURTYARD)
    s = K.Scene("Courtyard")
    s.clear()
    pcg_ok = False
    if _use_pcg():
        try:
            from . import pcg_leaves
            pcg_ok = pcg_leaves.place_volumes(s)
        except Exception as e:
            K.warn("PCG failed (%s) -> ISM leaves" % e)
    build_courtyard.build(s, leaves=not pcg_ok, clear=False)
    build_shop_exterior.build()
    K.save_level()

def step_shop():
    """kit v2: «Шестёрочка» interior set with generated grocery labels (free only)."""
    from . import build_shop_interior
    K.open_or_create_level(C.MAP_SHOP)
    build_shop_interior.build()
    K.save_level()

def step_persistent():
    K.open_or_create_level(C.MAP_PERSISTENT)
    world = K.editor_world()
    existing = []
    try:
        existing = [str(l.get_editor_property("world_asset").get_path_name()) for l in unreal.EditorLevelUtils.get_levels(world)]
    except Exception:
        pass
    maps = [C.MAP_FLAT, C.MAP_COURTYARD]
    if K.EAL.does_asset_exist(C.MAP_SHOP):
        maps.append(C.MAP_SHOP)
    for path in maps:
        if any(path in e for e in existing):
            continue
        try:
            unreal.EditorLevelUtils.add_level_to_world(world, path, unreal.LevelStreamingAlwaysLoaded)
            K.log("sublevel added: " + path)
        except Exception as e:
            K.warn("add sublevel %s: %s" % (path, e))
    build_lighting.build()
    place_cameras.build()
    K.save_level()

def run(steps=("setup", "import", "flat", "courtyard", "shop", "persistent")):
    for st in steps:
        K.log("=== step %s ===" % st)
        if st == "setup":
            setup_project.run()
        elif st == "import":
            import_free.run()
        elif st == "shop":
            step_shop()
        elif st == "flat":
            step_flat()
        elif st == "courtyard":
            step_courtyard()
        elif st == "persistent":
            step_persistent()
