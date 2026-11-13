# Step B (read-only inspection, nothing saved): scene facts + height profiles of CC0 props via temporary spawns.
import json, os, sys, traceback
import unreal
sys.path.insert(0, os.path.join(unreal.Paths.project_content_dir(), "Python"))
from dvor import core as K, config as C
OUT = os.environ.get("DVOR_OUT", r"E:\dvor2007\fix\opening\out")
R = {"errors": []}
def dump():
    json.dump(R, open(os.path.join(OUT, "report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
def v(x):
    if isinstance(x, unreal.Rotator): return [round(x.pitch, 1), round(x.yaw, 1), round(x.roll, 1)]
    return [round(x.x, 1), round(x.y, 1), round(x.z, 1)]
def lvl(a):
    try: return a.get_outer().get_outer().get_name()
    except Exception: return "?"
def trace(world, x, y, z0=3000.0, z1=-500.0, cplx=False, ignore=None):
    h = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x, y, z0), unreal.Vector(x, y, z1), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, cplx, ignore or [], unreal.DrawDebugTrace.NONE, True)
    if not h: return None
    t = h.to_tuple(); return [v(t[4]), t[9].get_actor_label() if t[9] else None]
try:
    K.level_sub().load_level(C.MAP_PERSISTENT)
    world = K.editor_world()
    acts = K.actor_sub().get_all_level_actors()
    near, flat, isms, lights = [], [], [], []
    for a in acts:
        try:
            lab = a.get_actor_label(); L = a.get_actor_location(); lv = lvl(a)
            if lv == "L_Flat":
                flat.append([lab, a.get_class().get_name(), v(L)])
            elif 200 < L.x < 1000 and -5800 < L.y < -4000:
                near.append([lab, a.get_class().get_name(), lv, v(L)])
            if lab.startswith("Block_A_West_") and lv != "L_Flat":
                c = a.get_component_by_class(unreal.InstancedStaticMeshComponent)
                if c is not None:
                    hits = []
                    for i in range(c.get_instance_count()):
                        t = c.get_instance_transform(i, True)
                        if isinstance(t, tuple): t = t[-1]
                        p = t.translation
                        if 50 < p.x < 900 and (-4520 < p.y < -4380 or -5720 < p.y < -5680) and p.z < 1000:
                            hits.append([i, v(p), v(t.scale3d), v(t.rotation.rotator())])
                    if hits:
                        mats = c.get_materials()
                        isms.append([lab, lv, c.get_instance_count(), str(c.static_mesh.get_name()) if c.static_mesh else "", [m.get_name() for m in mats if m], hits])
            if isinstance(a, (unreal.Light, unreal.PostProcessVolume, unreal.SkyLight, unreal.ExponentialHeightFog)):
                e = {"label": lab, "cls": a.get_class().get_name(), "lvl": lv, "loc": v(L)}
                lc_ = a.get_component_by_class(unreal.LightComponent)
                if lc_:
                    e["int"] = lc_.get_editor_property("intensity")
                    for p in ("intensity_units", "attenuation_radius", "temperature", "use_temperature", "cast_shadows"):
                        try: e[p] = str(lc_.get_editor_property(p))
                        except Exception: pass
                if isinstance(a, unreal.PostProcessVolume):
                    s = a.get_editor_property("settings")
                    for p in ("auto_exposure_min_brightness", "auto_exposure_max_brightness", "auto_exposure_bias", "auto_exposure_method"):
                        try: e[p] = str(s.get_editor_property(p))
                        except Exception: pass
                    e["unbound"] = a.get_editor_property("unbound")
                lights.append(e)
        except Exception as ex:
            R["errors"].append("actor %s" % ex)
    R["flat_actors"] = flat; R["near"] = near; R["ism"] = isms; R["lights"] = lights; dump()
    R["ground"] = {"%d,%d" % (x, y): trace(world, x, y) for (x, y) in [(520, -4380), (520, -4300), (520, -4200), (650, -4450), (520, -4470), (1700, -3100), (600, -4700), (600, -5300)]}
    ws = world.get_world_settings(); R["gm"] = str(ws.get_editor_property("default_game_mode"))
    R["cls_ok"] = [str(unreal.load_class(None, p)) for p in ["/Script/Dvor2007.DvorGameMode", "/Script/Dvor2007.DvorDoor", "/Script/Dvor2007.DvorRain", "/Script/Dvor2007.DvorCharacter"]]
    dump()
    # ---- prop height profiles (temporary, destroyed, never saved)
    K.reset_asset_map()
    s = K.Scene("TmpProbe")
    prof = {}
    for i, lg in enumerate(["flat3.old_bed_frame", "flat3.wooden_bookshelf_worn", "flat3.painted_wooden_nightstand", "flat3.painted_wooden_cabinet",
                            "flat.tv_ph", "flat.crt_pc", "flat.desk_lamp_ph", "flat.kettle_ph", "flat3.WoodenTable_01", "flat3.painted_wooden_chair_01"]):
        X, Y, Z = 20000.0 + i * 600, 20000.0, -20000.0
        a = K.spawn_logical(s, lg, "PROBE_" + lg, (X, Y, Z), 0.0)
        if a is None:
            prof[lg] = "unresolved"; continue
        e = K.map_entry(lg)
        o, ext = a.get_actor_bounds(False, True)
        pts = {}
        for gx in range(-6, 7):
            for gy in range(-6, 7):
                px, py = X + gx * ext.x / 6.0, Y + gy * ext.y / 6.0
                h = trace(world, px, py, Z + 400, Z - 10, True)
                if h: pts["%d,%d" % (gx, gy)] = round(h[0][2] - Z, 1)
        prof[lg] = {"origin": v(o), "ext": v(ext), "entry": e, "grid_dx": round(ext.x / 6, 1), "grid_dy": round(ext.y / 6, 1), "h": pts}
    R["profiles"] = prof
    s.clear()
except Exception:
    R["errors"].append(traceback.format_exc())
dump()
unreal.SystemLibrary.quit_editor()