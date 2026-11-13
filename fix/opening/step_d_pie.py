# Step D: (1) put books on the real shelf surfaces (complex traces), save L_Flat; (2) PIE route test with screenshots.
# Movement in PIE is driven by simulated key events (ADvorCharacter::DvorTestKey -> APlayerController::InputKey ->
# Enhanced Input mapping). Camera direction is SET by the script (control rotation), not by mouse. No OS keyboard input.
import json, math, os, sys, time, traceback
import unreal
sys.path.insert(0, os.path.join(unreal.Paths.project_content_dir(), "Python"))
from dvor import core as K, config as C, build_opening as BO
OUT = os.environ.get("DVOR_OUT", r"E:\dvor2007\fix\opening\out")
R = {"events": [], "shots": [], "errors": []}
UES = K.ue_sub(); LES = K.level_sub()
def v(x): return [round(x.x, 1), round(x.y, 1), round(x.z, 1)]
def log(m):
    R["events"].append("%.2f %s" % (time.time() - T0[0], m)); unreal.log("[DvorPIE] " + m)
def dump():
    json.dump(R, open(os.path.join(OUT, "report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
T0 = [time.time()]

def fix_books():
    w = K.editor_world()
    bs = BO.find("Bookshelf")
    if bs is None:
        R["books"] = "no bookshelf"; return
    for a in K.actor_sub().get_all_level_actors():
        if a.get_actor_label().startswith("Books_Shelf"): K.actor_sub().destroy_actor(a)
    hits = []
    z = 680 + 215.0
    for _ in range(12):
        h = unreal.SystemLibrary.line_trace_single(w, K.V(437, -4636, z), K.V(437, -4636, 675), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
        if not h: break
        t = h.to_tuple(); p = t[4]; n = t[6] if len(t) > 6 else None
        lab = t[9].get_actor_label() if t[9] else None
        hits.append([round(p.z - 680, 1), lab, v(n) if n is not None and hasattr(n, "z") else None])
        z = p.z - 3.0
        if p.z < 690: break
    R["shelf_hits"] = hits
    tops = [hz for hz, lab, n in hits if lab == "Bookshelf" and (n is None or n[2] > 0.8)]
    tops = sorted(set(round(t_) for t_ in tops))
    sel = []
    for i, t_ in enumerate(tops):
        above = [u for u in tops if u > t_ + 5]
        gap = (min(above) - t_) if above else 999
        if 20 <= t_ <= 170 and gap >= 28: sel.append(t_)
    sel = sorted([t_ for t_ in sel if 80 <= t_ <= 140], reverse=True)[:2] or sel[:2]
    BO.set_level("L_Flat")
    s = K.Scene("Opening")
    for j, t_ in enumerate(sel):
        BO.prop(s, "flat3.book_encyclopedia_set_01", "Books_Shelf%d" % j, (436, -4636 + 26.5 - j * 6, 680 + t_ + 0.2), -90.0, collision=False)
    R["books_on"] = sel
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)

S = {"phase": "start", "i": 0, "held": False}
WP = [("warm",), ("shot", "01_wake_lying", 0.3), ("prompt", "lying"), ("key", "E"), ("wait_stand",), ("shot", "02_room_standing", 0.8),
      ("hint",),
      ("look", 95.0, -8.0), ("shot", "03_room_window", 0.6), ("rain", "in_room"),
      ("look", -50.0, 0.0), ("livetest",),
      ("goto", 680, -4870), ("goto", 702, -4985), ("goto", 560, -5045),
      ("face", 560, -5108, -5.0), ("prompt", "apt_door"), ("shot", "04_hall_aptdoor", 0.4), ("key", "E"), ("sleep", 1.3), ("doors", "apt"),
      ("goto", 560, -5180), ("goto", 705, -5200), ("look", -90.0, -28.0), ("shot", "05_stair_down", 0.5),
      ("goto", 705, -5535), ("goto", 495, -5545), ("goto", 495, -5185), ("goto", 705, -5185), ("goto", 705, -5535),
      ("goto", 495, -5545), ("goto", 495, -5185), ("goto", 600, -5080), ("goto", 520, -4640),
      ("face", 520, -4508, -3.0), ("prompt", "entrance"), ("shot", "06_lobby_entrance", 0.4), ("key", "E"), ("sleep", 1.5), ("doors", "entrance"),
      ("goto", 520, -4410), ("goto", 560, -4150), ("look", 80.0, -2.0), ("sleep", 1.0), ("rain", "outside"), ("shot", "07_courtyard_rain", 0.8),
      ("look", -95.0, 6.0), ("shot", "08_entrance_back", 0.8), ("end",)]

def pawn_pc(gw):
    return unreal.GameplayStatics.get_player_pawn(gw, 0), unreal.GameplayStatics.get_player_controller(gw, 0)

def hold(pawn, on):
    if on != S["held"]:
        ok = pawn.dvor_test_key("W", on); S["held"] = on
        if not ok and on: log("WARN InputKey(W) returned False")

def shot(gw, name):
    pawn, pc = pawn_pc(gw)
    cm = unreal.GameplayStatics.get_player_camera_manager(gw, 0)
    R["shots"].append({"name": name, "t": round(time.time() - T0[0], 2), "cam": v(cm.get_camera_location()),
                       "rot": [round(cm.get_camera_rotation().pitch, 1), round(cm.get_camera_rotation().yaw, 1)],
                       "pawn": v(pawn.get_actor_location()), "prompt": pawn.get_prompt_string(), "hint": pawn.get_hint_string()})
    unreal.SystemLibrary.execute_console_command(gw, "HighResShot 1600x900")
    log("shot " + name)

def rain_stats(gw, tag):
    cls = unreal.load_class(None, "/Script/Dvor2007.DvorRain")
    rs = unreal.GameplayStatics.get_all_actors_of_class(gw, cls)
    if not rs:
        R["rain_" + tag] = "NO RAIN ACTOR"; return
    r = rs[0]; V = K.V
    R["rain_" + tag] = {"active": r.get_active_drop_count(), "respawns": r.get_respawn_count(),
        "in_flat": r.count_live_drops_in_box(V(410, -4920, 680), V(790, -4500, 945)),
        "in_hall": r.count_live_drops_in_box(V(400, -5116, 680), V(800, -4936, 945)),
        "in_stair": r.count_live_drops_in_box(V(400, -5600, 0), V(800, -5116, 945)),
        "in_lobby": r.count_live_drops_in_box(V(400, -5116, 0), V(800, -4516, 380)),
        "under_canopy": r.count_live_drops_in_box(V(390, -4500, 0), V(610, -4360, 278)),
        "outside_front": r.count_live_drops_in_box(V(-500, -4480, 0), V(1700, -2500, 1500))}
    log("rain %s %s" % (tag, R["rain_" + tag]))

def tick(dt):
    try:
        _tick()
    except Exception:
        R["errors"].append(traceback.format_exc()); finish()

def _tick():
    now = time.time()
    gwx = UES.get_game_world()
    if gwx is not None and S["phase"] == "run":
        now = unreal.GameplayStatics.get_time_seconds(gwx)
    if S["phase"] == "start":
        LES.editor_request_begin_play(); S["phase"] = "wait"; S["t"] = now; log("PIE requested"); return
    gw = UES.get_game_world()
    if S["phase"] == "wait":
        if gw is None:
            if now - S["t"] > 120: log("PIE world never appeared"); finish()
            return
        pawn, pc = pawn_pc(gw)
        if pawn is None: return
        gm = unreal.GameplayStatics.get_game_mode(gw)
        R["runtime"] = {"gamemode": gm.get_class().get_name() if gm else None, "pawn": pawn.get_class().get_name(),
                        "hud": pc.get_hud().get_class().get_name() if pc and pc.get_hud() else None,
                        "spawn": v(pawn.get_actor_location()), "lying": pawn.is_lying()}
        log("PIE up %s" % R["runtime"]); S["phase"] = "run"; S["step_t"] = unreal.GameplayStatics.get_time_seconds(gw); return
    if gw is None:
        log("game world lost"); finish(); return
    pawn, pc = pawn_pc(gw)
    if pawn is None:
        log("pawn lost"); finish(); return
    st = WP[S["i"]]; op = st[0]; el = now - S["step_t"]
    def nxt():
        S["i"] += 1; S["step_t"] = unreal.GameplayStatics.get_time_seconds(gw); S.pop("sub", None)
    if op == "warm":
        if now >= 4.5 and pawn.get_prompt_string():
            R["warm_game_time"] = round(now, 2); R["warm_wall"] = round(time.time() - T0[0], 2); nxt()
        elif el > 60:
            log("FAIL no lying prompt after 60s game time"); nxt()
        return
    if op == "doors":
        cls = unreal.load_class(None, "/Script/Dvor2007.DvorDoor")
        R.setdefault("doors", {})[st[1]] = {d.get_actor_label(): [d.is_open(), round(d.get_current_angle(), 1)] for d in unreal.GameplayStatics.get_all_actors_of_class(gw, cls)}
        nxt(); return
    if op == "shot":
        if el >= st[2]:
            shot(gw, st[1]); nxt()
        return
    if op == "prompt":
        R.setdefault("prompts", {})[st[1]] = [pawn.get_prompt_string(), pawn.get_focused_name()]; nxt(); return
    if op == "hint":
        R["hint_after_getup"] = pawn.get_hint_string(); nxt(); return
    if op == "key":
        if "sub" not in S:
            ok = pawn.dvor_test_key(st[1], True); S["sub"] = 1; log("key %s down -> %s" % (st[1], ok)); return
        pawn.dvor_test_key(st[1], False); log("key %s up" % st[1]); nxt(); return
    if op == "wait_stand":
        if not pawn.is_lying():
            R["getup_seconds"] = round(el, 2); log("standing after %.2fs, pos %s" % (el, v(pawn.get_actor_location()))); nxt()
        elif el > 8:
            log("FAIL still lying after 8s"); R["errors"].append("get-up failed"); nxt()
        return
    if op == "sleep":
        if el >= st[1]: nxt()
        return
    if op == "look":
        pc.set_control_rotation(K.R(pitch=st[2], yaw=st[1])); nxt(); return
    if op == "face":
        p = pawn.get_actor_location(); yaw = math.degrees(math.atan2(st[2] - p.y, st[1] - p.x))
        pc.set_control_rotation(K.R(pitch=st[3], yaw=yaw)); nxt(); return
    if op == "rain":
        rain_stats(gw, st[1]); nxt(); return
    if op == "livetest":
        sub = S.setdefault("sub", {"k": 0})
        if sub["k"] == 0:
            sub["p0"] = pawn.get_actor_location(); sub["r0"] = pc.get_control_rotation().yaw
            pawn.dvor_test_key("W", True); sub["k"] = 1; sub["t"] = now; return
        if sub["k"] == 1 and now - sub["t"] >= 0.6:
            pawn.dvor_test_key("W", False); p1 = pawn.get_actor_location()
            d = math.hypot(p1.x - sub["p0"].x, p1.y - sub["p0"].y)
            R["livetest_W_0p6s_cm"] = round(d, 1)
            sub["p1"] = p1; pawn.dvor_test_key("D", True); sub["k"] = 2; sub["t"] = now; return
        if sub["k"] == 2 and now - sub["t"] >= 0.3:
            pawn.dvor_test_key("D", False); p2 = pawn.get_actor_location()
            R["livetest_D_0p3s_cm"] = round(math.hypot(p2.x - sub["p1"].x, p2.y - sub["p1"].y), 1)
            yb = pc.get_control_rotation().yaw; ok = pawn.dvor_test_mouse(40.0, 0.0); sub["yb"] = yb; sub["k"] = 3; sub["t"] = now
            R["livetest_mouse_call"] = ok; return
        if sub["k"] == 3 and now - sub["t"] >= 0.2:
            ya = pc.get_control_rotation().yaw; R["livetest_mouseX40_yaw_delta"] = round(((ya - sub["yb"] + 180) % 360) - 180, 2)
            log("livetest W %.1fcm, D %.1fcm, mouse yaw %.2f" % (R["livetest_W_0p6s_cm"], R["livetest_D_0p3s_cm"], R["livetest_mouseX40_yaw_delta"]))
            pc.set_control_rotation(K.R(yaw=-50.0)); nxt()
        return
    if op == "goto":
        p = pawn.get_actor_location(); dx, dy = st[1] - p.x, st[2] - p.y; dist = math.hypot(dx, dy)
        sub = S.setdefault("sub", {"best": dist, "bt": now})
        if dist < 30:
            hold(pawn, False); R.setdefault("route", []).append([st[1], st[2], "ok", round(el, 2), v(p)]); nxt(); return
        if dist < sub["best"] - 5: sub["best"] = dist; sub["bt"] = now
        if now - sub["bt"] > 4.0:
            hold(pawn, False)
            R.setdefault("route", []).append([st[1], st[2], "STUCK", round(el, 2), v(p)])
            R["errors"].append("stuck before %s at %s" % ((st[1], st[2]), v(p)))
            pawn.set_actor_location(K.V(st[1], st[2], p.z + 20), False, True)
            log("STUCK -> teleported to %s,%s (flagged)" % (st[1], st[2])); nxt(); return
        pc.set_control_rotation(K.R(pitch=0.0, yaw=math.degrees(math.atan2(dy, dx))))
        hold(pawn, True); return
    if op == "end":
        hold(pawn, False)
        R["final_pos"] = v(pawn.get_actor_location())
        if el > 1.5: finish()
        return

def finish():
    if S.get("done"): return
    S["done"] = True
    try: LES.editor_request_end_play()
    except Exception: pass
    log("finished"); dump()
    try: unreal.unregister_slate_post_tick_callback(S["h"])
    except Exception: pass
    unreal.EditorPythonScripting.set_keep_python_script_alive(False)
    unreal.SystemLibrary.quit_editor()

try:
    K.level_sub().load_level(C.MAP_PERSISTENT)
    if os.environ.get("DVOR_SKIP_BOOKS", "0") != "1":
        fix_books()
    for lab, loc, yaw in (("Door_Room", (744.5, -4928, 680), 90.0), ("Door_Apartment", (520.5, -5108, 680), -90.0)):
        d = BO.find(lab)
        if d is not None and abs(d.get_actor_location().x - loc[0]) > 1:
            d.modify(); d.set_actor_location_and_rotation(K.V(*loc), K.R(yaw=yaw), False, False)
            d.set_editor_property("open_angle", -100.0)
            try: d.rerun_construction_scripts()
            except Exception: pass
            R.setdefault("door_patch", []).append([lab, v(d.get_actor_location()), d.get_actor_rotation().yaw, d.get_editor_property("open_angle")])
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    dump()
    unreal.EditorPythonScripting.set_keep_python_script_alive(True)
    S["h"] = unreal.register_slate_post_tick_callback(tick)
except Exception:
    R["errors"].append(traceback.format_exc()); dump(); unreal.SystemLibrary.quit_editor()