# Step A (Grok Bot 2026-11-08): import Poly Haven CC0 flat props + textures, dump scene facts for the opening build.
import json, os, sys, traceback
import unreal
sys.path.insert(0, os.path.join(unreal.Paths.project_content_dir(), "Python"))
from dvor import core as K, materials as M, import_free as IF, config as C
OUT = os.environ.get("DVOR_OUT", r"E:\dvor2007\fix\opening\out")
R = {"errors": []}
def dump():
    json.dump(R, open(os.path.join(OUT, "report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
def v(x): return [round(x.x, 1), round(x.y, 1), round(x.z, 1)]
NEW = ["old_bed_frame", "painted_wooden_nightstand", "alarm_clock_01", "painted_wooden_cabinet", "vintage_cabinet_01",
       "painted_wooden_chair_01", "wooden_bookshelf_worn", "book_encyclopedia_set_01", "potted_plant_02",
       "hanging_picture_frame_03", "wall_clock", "rubber_boots", "vintage_suitcase", "modern_ceiling_lamp_01",
       "pull_chain_light_socket", "WoodenTable_01", "jug_01"]
def bounds(path):
    o = K.EAL.load_asset(path)
    b = o.get_bounding_box()
    return [v(b.min), v(b.max)]
try:
    sa = os.path.join(K.project_dir(), "SourceArt", "CC0Models")
    auto = json.load(open(IF.AUTO_FILE, encoding="utf-8"))
    R["models"] = {}
    for pid in NEW:
        dest = IF.DEST_ROOT + "/" + IF._safe(pid)
        try:
            if not K.EAL.does_directory_exist(dest) or not K.EAL.list_assets(dest, recursive=True, include_folder=False):
                f = IF._pick_file(os.path.join(sa, pid))
                IF._import(f, dest)
            path, n = IF._best_mesh(dest)
            parts = list(getattr(IF._best_mesh, "parts", []))
            rec = {"path": path, "src": "Poly Haven CC0:" + pid}
            if len(parts) > 1:
                rec["parts"] = parts
            auto["flat3." + pid] = rec
            R["models"][pid] = {"path": path, "n": n, "parts": {p: bounds(p) for p in parts}}
        except Exception as e:
            R["errors"].append("model %s: %s" % (pid, traceback.format_exc()))
    json.dump(auto, open(IF.AUTO_FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    K.reset_asset_map()
    M.import_cc0_textures()
    R["tex_ok"] = {s: bool(M.cc0_tex(s, "Albedo")) for s in ["PH_peeling_painted_wall", "PH_painted_plaster_wall", "PH_concrete_floor_worn_001",
        "PH_terrazzo_tiles", "PH_cotton_jersey", "PH_dirty_carpet", "PH_linoleum_brown", "PH_white_plaster_rough_01", "PH_blue_painted_planks",
        "PH_decrepit_wallpaper", "PH_old_linoleum_flooring_01"]}
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
    dump()
    # ---- scene facts
    ok = K.level_sub().load_level(C.MAP_PERSISTENT); R["load"] = ok
    world = K.editor_world()
    R["levels"] = [str(l.get_path_name()) for l in unreal.EditorLevelUtils.get_levels(world)]
    acts = K.actor_sub().get_all_level_actors()
    def lvl(a):
        try: return a.get_outer().get_outer().get_name()
        except Exception: return "?"
    near, flat, isms, lights = [], [], [], []
    for a in acts:
        lab = a.get_actor_label(); L = a.get_actor_location()
        if lvl(a) == "L_Flat":
            flat.append([lab, a.get_class().get_name(), v(L)])
        if 250 < L.x < 900 and -5800 < L.y < -4100 and lvl(a) != "L_Flat":
            near.append([lab, a.get_class().get_name(), lvl(a), v(L)])
        if lab.startswith("Block_A_West_") and lvl(a) != "L_Flat":
            c = a.get_component_by_class(unreal.InstancedStaticMeshComponent)
            if c is not None:
                hits = []
                for i in range(c.get_instance_count()):
                    t = c.get_instance_transform(i, True)
                    if isinstance(t, tuple): t = t[-1]
                    p = t.translation
                    if 380 < p.x < 900 and (-4520 < p.y < -4400 or -5720 < p.y < -5680) and p.z < 1000:
                        hits.append([i, v(p), v(t.scale3d), v(t.rotation.rotator())])
                if hits:
                    isms.append([lab, lvl(a), c.get_instance_count(), hits])
        if isinstance(a, (unreal.Light, unreal.PostProcessVolume, unreal.SkyLight, unreal.ExponentialHeightFog)):
            e = {"label": lab, "cls": a.get_class().get_name(), "lvl": lvl(a), "loc": v(L)}
            lc_ = a.get_component_by_class(unreal.LightComponent)
            if lc_:
                e["int"] = lc_.get_editor_property("intensity")
                try: e["units"] = str(lc_.get_editor_property("intensity_units"))
                except Exception: pass
            lights.append(e)
    R["flat_actors"] = flat; R["near_entrance"] = near; R["ism"] = isms; R["lights"] = lights
    hits = {}
    for (x, y) in [(520, -4380), (520, -4300), (520, -4200), (650, -4450), (1700, -3100)]:
        h = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x, y, 3000.0), unreal.Vector(x, y, -500.0), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
        if h:
            t = h.to_tuple(); hits["%d,%d" % (x, y)] = [v(t[4]), t[9].get_actor_label() if t[9] else None]
    R["ground"] = hits
    ws = world.get_world_settings(); R["gm"] = str(ws.get_editor_property("default_game_mode"))
    R["cls_ok"] = [str(unreal.load_class(None, p)) for p in ["/Script/Dvor2007.DvorGameMode", "/Script/Dvor2007.DvorDoor", "/Script/Dvor2007.DvorRain", "/Script/Dvor2007.DvorCharacter"]]
except Exception:
    R["errors"].append(traceback.format_exc())
dump()
unreal.SystemLibrary.quit_editor()