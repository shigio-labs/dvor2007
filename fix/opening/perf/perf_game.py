# DVOR perf probe for standalone -game (uncooked). Measures flat and courtyard after warm-up.
import unreal, json, os, time, statistics
OUT = os.environ.get("DVOR_OUT", r"E:\dvor2007\fix\opening\perf")
os.makedirs(OUT, exist_ok=True)
MEAS = float(os.environ.get("DVOR_MEAS", "40"))
S = {"phase": "find", "t0": time.time(), "pt": time.time(), "dts": [], "stable": 0.0, "res": {}, "world": None, "pawn": None}
OUTSIDE = unreal.Vector(555.0, -4178.0, 100.0)
def log(m): unreal.log("DVOR_PERF " + m)
def cmd(c):
    unreal.SystemLibrary.execute_console_command(S["world"], c)
def find():
    w = None
    for o in unreal.ObjectIterator(unreal.World):
        n = o.get_name()
        if n == "L_Dvor2007_P" and unreal.GameplayStatics.get_player_pawn(o, 0):
            w = o; break
    if not w: return False
    S["world"] = w; S["pawn"] = unreal.GameplayStatics.get_player_pawn(w, 0)
    return True
def stats(d):
    d = sorted(d); n = len(d)
    if n == 0: return {}
    ms = [x * 1000 for x in d]
    return {"frames": n, "seconds": round(sum(d), 2), "avg_fps": round(n / sum(d), 1),
            "median_ms": round(statistics.median(ms), 2), "p95_ms": round(ms[int(n * 0.95) - 1], 2),
            "p99_ms": round(ms[int(n * 0.99) - 1], 2), "max_ms": round(ms[-1], 2)}
def rain_info():
    try:
        for a in unreal.GameplayStatics.get_all_actors_of_class(S["world"], unreal.DvorRain):
            return {"active": a.get_active_drop_count(), "respawns": a.get_respawn_count()}
    except Exception as e:
        return {"err": str(e)}
    return {}
def go(p):
    log("phase %s -> %s at %.1fs" % (S["phase"], p, time.time() - S["t0"]))
    S["phase"] = p; S["pt"] = time.time(); S["dts"] = []; S["stable"] = 0.0
def tick(dt):
    try:
        now = time.time(); el = now - S["pt"]; ph = S["phase"]
        if ph == "find":
            if find():
                gus = unreal.GameUserSettings.get_game_user_settings()
                r = gus.get_screen_resolution()
                S["res"]["settings"] = {"overall_scalability": gus.get_overall_scalability_level(),
                    "resolution_setting": [r.x, r.y], "vsync": gus.is_vsync_enabled(), "frame_limit": gus.get_frame_rate_limit(),
                    "view": [v for v in [unreal.WidgetLayoutLibrary.get_viewport_size(S["world"])]][0].to_tuple() if hasattr(unreal.Vector2D, "to_tuple") else str(unreal.WidgetLayoutLibrary.get_viewport_size(S["world"]))}
                for c in ["t.MaxFPS 0", "r.VSync 0", "r.GPUCsvStatsEnabled 1"]: cmd(c)
                log("settings " + json.dumps(S["res"]["settings"]))
                go("warm_flat")
            elif el > 120: go("fail")
        elif ph in ("warm_flat", "warm_yard"):
            # stable = accumulated time with frame dt < 100 ms; reset on a hitch (shader loading)
            S["stable"] = S["stable"] + dt if dt < 0.1 else 0.0
            if ph == "warm_flat" and el > 3 and S["pawn"].is_lying() and not S.get("e_sent"):
                pass
            if S["stable"] > 12 or el > 150:
                S["res"][ph] = {"waited_s": round(el, 1), "stable_s": round(S["stable"], 1)}
                if ph == "warm_flat": go("getup")
                else: cmd("csvprofile start"); go("meas_yard")
        elif ph == "getup":
            if not S.get("e1"):
                S["pawn"].dvor_test_key("E", True); S["e1"] = True
            elif not S.get("e2"):
                S["pawn"].dvor_test_key("E", False); S["e2"] = True
            if el > 8:
                S["res"]["getup"] = {"lying_after": S["pawn"].is_lying(), "loc": str(S["pawn"].get_actor_location())}
                cmd("csvprofile start"); go("meas_flat")
        elif ph in ("meas_flat", "meas_yard"):
            S["dts"].append(dt)
            if el > MEAS:
                cmd("csvprofile stop")
                r = stats(S["dts"]); r["rain"] = rain_info(); r["loc"] = str(S["pawn"].get_actor_location())
                S["res"][ph] = r; log(ph + " " + json.dumps(r))
                if ph == "meas_flat":
                    pc = unreal.GameplayStatics.get_player_controller(S["world"], 0)
                    S["pawn"].k2_set_actor_location(OUTSIDE, False, True)
                    pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=-4.0, yaw=95.0))
                    S["res"]["teleport_note"] = "measurement-only teleport to courtyard (555,-4178,100); route itself verified on foot in PIE D3"
                    go("warm_yard")
                else:
                    go("done")
        elif ph in ("done", "fail"):
            json.dump(S["res"], open(os.path.join(OUT, "perf.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
            log("WRITTEN " + ph)
            S["phase"] = "quit"; cmd("quit")
    except Exception as e:
        S["res"].setdefault("errors", []).append("%s: %s" % (S["phase"], e)); log("ERR " + str(e)); S["phase"] = "fail"
unreal.register_slate_post_tick_callback(tick)
log("registered")

