# Dvor2007 play-setup + PIE walk verification (Grok Bot, 2026-11-08). Additive only: adds PlayerStart + GameMode override to L_Dvor2007_P.
import json, os, time, traceback
import unreal

OUT = os.environ.get("DVOR_FIX_OUT", r"E:\dvor2007\fix\out")
os.makedirs(OUT, exist_ok=True)
REPORT = {"steps": []}
MAP = "/Game/Dvor2007/Maps/L_Dvor2007_P"
GM = "/Game/FirstPerson/Blueprints/BP_FirstPersonGameMode"
IA_MOVE = "/Game/Input/Actions/IA_Move"
IMC = "/Game/Input/IMC_Default"
SPAWN_XY = (1700.0, -3100.0)
SPAWN_YAW = 90.0
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)

def log(m):
    unreal.log("[DvorFix] " + str(m)); REPORT["steps"].append(str(m))

def dump():
    with open(os.path.join(OUT, "report.json"), "w", encoding="utf-8") as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=2)

def v(x): return [round(x.x, 1), round(x.y, 1), round(x.z, 1)]

def setup():
    ok = LES.load_level(MAP); log("load_level %s -> %s" % (MAP, ok))
    world = UES.get_editor_world()
    actors = EAS.get_all_level_actors()
    per = {}
    for a in actors:
        lv = a.get_outer().get_outer().get_name() if a.get_outer() else "?"
        per[lv] = per.get(lv, 0) + 1
    REPORT["actors_per_level"] = per
    REPORT["levels"] = [str(l.get_path_name()) for l in unreal.EditorLevelUtils.get_levels(world)]
    REPORT["light_actors"] = sorted(set(a.get_class().get_name() for a in actors if isinstance(a, (unreal.Light, unreal.SkyLight, unreal.ExponentialHeightFog, unreal.SkyAtmosphere, unreal.PostProcessVolume))))
    ps = [a for a in actors if isinstance(a, unreal.PlayerStart)]
    REPORT["playerstarts_before"] = [(a.get_actor_label(), v(a.get_actor_location())) for a in ps]
    ws = world.get_world_settings()
    REPORT["gamemode_override_before"] = str(ws.get_editor_property("default_game_mode"))
    gnd = [a for a in actors if a.get_actor_label().startswith("Ground_Asphalt")]
    if gnd:
        sm = gnd[0].get_component_by_class(unreal.StaticMeshComponent)
        REPORT["ground_collision"] = str(sm.get_collision_enabled()) if sm else "no smc"
    # ground trace at spawn
    start = unreal.Vector(SPAWN_XY[0], SPAWN_XY[1], 3000.0); end = unreal.Vector(SPAWN_XY[0], SPAWN_XY[1], -1000.0)
    hit = unreal.SystemLibrary.line_trace_single(world, start, end, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
    z = 0.0
    if hit:
        t = hit.to_tuple(); loc = t[4]; actor = t[9]
        z = loc.z; REPORT["spawn_trace_hit"] = [v(loc), actor.get_actor_label() if actor else None]
    else:
        REPORT["spawn_trace_hit"] = None
    if not ps:
        p = EAS.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(SPAWN_XY[0], SPAWN_XY[1], z + 100.0), unreal.Rotator(0.0, 0.0, SPAWN_YAW))
        p.set_actor_label("PlayerStart_Courtyard"); p.set_folder_path("Gameplay")
        log("PlayerStart spawned at %s yaw %s" % (v(p.get_actor_location()), p.get_actor_rotation().yaw))
    else:
        log("PlayerStart already present, not adding")
    gmc = unreal.EditorAssetLibrary.load_blueprint_class(GM)
    ws.set_editor_property("default_game_mode", gmc)
    log("GameMode override -> %s" % gmc.get_name())
    saved = LES.save_current_level(); log("save_current_level -> %s" % saved)
    dump()

S = {"tick": 0, "phase": "start"}

def tick(dt):
    try:
        _tick(dt)
    except Exception:
        log("TICK FAIL " + traceback.format_exc()); finish()

def shot(name):
    gw = UES.get_game_world()
    try:
        pcm = unreal.GameplayStatics.get_player_camera_manager(gw, 0)
        cl, cr = pcm.get_camera_location(), pcm.get_camera_rotation()
        REPORT.setdefault("cams", {})[name] = [v(cl), [round(cr.pitch,1), round(cr.yaw,1)]]
        rt = unreal.RenderingLibrary.create_render_target2d(gw, 1600, 900, unreal.TextureRenderTargetFormat.RTF_RGBA8_SRGB)
        cap = gw and unreal.EditorLevelLibrary
        sc = unreal.GameplayStatics.begin_deferred_actor_spawn_from_class(gw, unreal.SceneCapture2D, unreal.Transform(cl, cr, unreal.Vector(1,1,1)))
        sc = unreal.GameplayStatics.finish_spawning_actor(sc, unreal.Transform(cl, cr, unreal.Vector(1,1,1)))
        cc = sc.capture_component2d
        cc.set_editor_property("texture_target", rt)
        cc.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
        cc.set_editor_property("fov_angle", pcm.get_fov_angle())
        cc.capture_scene()
        unreal.RenderingLibrary.export_render_target(gw, rt, OUT, "capture_%s.png" % name)
        sc.destroy_actor()
        log("SceneCapture exported capture_%s" % name)
    except Exception as e:
        log("capture failed %s" % e)
    unreal.SystemLibrary.execute_console_command(gw, "HighResShot 1920x1080")
    log("HighResShot requested (%s) tick %d" % (name, S["tick"]))

def _tick(dt):
    S["tick"] += 1; t = S["tick"]
    if S["phase"] == "start":
        try:
            eps = unreal.get_default_object(unreal.EditorPerformanceSettings); eps.set_editor_property("throttle_cpu_when_not_foreground", False)
        except Exception as e: log("throttle off failed %s" % e)
        try:
            w = UES.get_editor_world(); base = unreal.Vector(SPAWN_XY[0], SPAWN_XY[1], 60.0)
            for name, d in (("fwd+Y", unreal.Vector(0,1,0)), ("back-Y", unreal.Vector(0,-1,0)), ("+X", unreal.Vector(1,0,0)), ("-X", unreal.Vector(-1,0,0))):
                h = unreal.SystemLibrary.line_trace_single(w, base, base + d * 3000.0, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
                if h:
                    tt = h.to_tuple(); REPORT.setdefault("traces_z60", {})[name] = [v(tt[4]), tt[9].get_actor_label() if tt[9] else None]
                else:
                    REPORT.setdefault("traces_z60", {})[name] = None
        except Exception as e: log("trace diag failed %s" % e)
        LES.editor_request_begin_play(); S["phase"] = "wait"; S["t0"] = t; log("PIE requested"); return
    gw = UES.get_game_world()
    if S["phase"] == "wait":
        if gw is None:
            if t - S["t0"] > 3000: log("PIE world never appeared"); finish()
            return
        pawn = unreal.GameplayStatics.get_player_pawn(gw, 0)
        if pawn is None: return
        S["phase"] = "settle"; S["t0"] = t; log("PIE world=%s pawn=%s" % (gw.get_name(), pawn.get_class().get_name())); return
    pawn = unreal.GameplayStatics.get_player_pawn(gw, 0) if gw else None
    pc = unreal.GameplayStatics.get_player_controller(gw, 0) if gw else None
    if pawn is None: log("pawn lost in phase %s" % S["phase"]); finish(); return
    if S["phase"] == "settle" and t - S["t0"] >= int(os.environ.get("DVOR_SETTLE","900")):
        REPORT["gamemode_runtime"] = unreal.GameplayStatics.get_game_mode(gw).get_class().get_name() if unreal.GameplayStatics.get_game_mode(gw) else None
        REPORT["controller"] = pc.get_class().get_name() if pc else None
        REPORT["pos_spawn_settled"] = v(pawn.get_actor_location())
        try:
            sub = unreal.SubsystemBlueprintLibrary.get_local_player_subsystem(pc, unreal.EnhancedInputLocalPlayerSubsystem)
            imc = unreal.load_asset(IMC)
            REPORT["imc_default_active"] = bool(sub.has_mapping_context(imc)) if sub else "no subsystem"
            S["sub"] = sub; S["ia"] = unreal.load_asset(IA_MOVE)
        except Exception as e:
            REPORT["imc_default_active"] = "err %s" % e
        shot("spawn"); S["phase"] = "walk"; S["t0"] = t; return
    if S["phase"] == "walk":
        injected = False
        if S.get("sub") and S.get("ia"):
            try:
                S["sub"].inject_input_vector_for_action(S["ia"], unreal.Vector(0.0, 1.0, 0.0), [], []); injected = True
            except Exception as e:
                if not S.get("inj_err"): S["inj_err"] = str(e); log("inject failed: %s" % e)
        if not injected:
            pawn.add_movement_input(pawn.get_actor_forward_vector(), 1.0, False)
        REPORT["walk_method"] = "EnhancedInput inject IA_Move" if injected else "add_movement_input"
        if t - S["t0"] >= 180:
            REPORT["pos_after_walk_forward"] = v(pawn.get_actor_location())
            shot("walked"); S["phase"] = "turn"; S["t0"] = t
        return
    if S["phase"] == "turn":
        if pc: pc.set_control_rotation(unreal.Rotator(0.0, 0.0, -90.0)); pawn.set_actor_location(unreal.Vector(2000.0, -3000.0, 100.0), False, True)
        S["phase"] = "wall"; S["t0"] = t; return
    if S["phase"] == "wall":
        if S.get("sub") and S.get("ia") and not S.get("inj_err"):
            S["sub"].inject_input_vector_for_action(S["ia"], unreal.Vector(0.0, 1.0, 0.0), [], [])
        else:
            pawn.add_movement_input(unreal.Vector(0.0, -1.0, 0.0), 1.0, False)
        if t - S["t0"] >= 600:
            REPORT["pos_after_walk_into_blockA"] = v(pawn.get_actor_location())
            shot("wall"); S["phase"] = "end"; S["t0"] = t
        return
    if S["phase"] == "end" and t - S["t0"] >= 90:
        finish()

def finish():
    if S.get("done"): return
    S["done"] = True
    try: LES.editor_request_end_play()
    except Exception: pass
    log("finished"); dump()
    unreal.unregister_slate_post_tick_callback(S["h"])
    unreal.EditorPythonScripting.set_keep_python_script_alive(False)
    unreal.SystemLibrary.quit_editor()

def setup2():
    ok = LES.load_level(MAP); log("load_level %s -> %s" % (MAP, ok))
    actors = EAS.get_all_level_actors(); pkgs = set()
    for a in actors:
        if isinstance(a, unreal.PostProcessVolume):
            s = a.get_editor_property("settings"); lvl = a.get_outer().get_outer().get_name()
            before = dict(min=s.auto_exposure_min_brightness, max=s.auto_exposure_max_brightness, bias=s.auto_exposure_bias, ovmin=s.override_auto_exposure_min_brightness, method=str(s.auto_exposure_method))
            REPORT.setdefault("ppv", []).append([a.get_actor_label(), lvl, before])
            if a.get_actor_label() == "PPV_Global":
                s.set_editor_property("override_auto_exposure_min_brightness", True)
                s.set_editor_property("auto_exposure_min_brightness", float(os.environ.get("DVOR_EV_MIN", "-1.0")))
                a.set_editor_property("settings", s); pkgs.add(a.get_outer().get_outermost())
                log("PPV_Global (%s) auto_exposure_min_brightness %s -> %s" % (lvl, before["min"], s.auto_exposure_min_brightness))
        if isinstance(a, unreal.DirectionalLight):
            REPORT.setdefault("sun", []).append([a.get_actor_label(), a.light_component.intensity])
        if isinstance(a, unreal.PlayerStart):
            a.set_actor_location_and_rotation(unreal.Vector(1700.0, -3100.0, 100.0), unreal.Rotator(0.0, 0.0, 75.0), False, False)
            pkgs.add(a.get_outer().get_outermost()); log("PlayerStart moved to [1700,-3100,100] yaw 75 (lamp pole was 93cm in front)")
    r = unreal.EditorLoadingAndSavingUtils.save_packages(list(pkgs), True); log("saved %s -> %s" % ([p.get_name() for p in pkgs], r))
    dump()

try:
    if os.environ.get("DVOR_FIX_SETUP2", "0") == "1":
        setup2()
    if os.environ.get("DVOR_FIX_SETUP", "1") == "1":
        setup()
    if os.environ.get("DVOR_FIX_PIE", "1") == "1":
        unreal.EditorPythonScripting.set_keep_python_script_alive(True)
        S["h"] = unreal.register_slate_post_tick_callback(tick)
    else:
        unreal.SystemLibrary.quit_editor()
except Exception:
    log("FAILED " + traceback.format_exc()); dump(); unreal.SystemLibrary.quit_editor()



